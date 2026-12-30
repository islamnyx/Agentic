"""Tool registry and invoke routes.

Phase 1: tool registry (native tools + MCP tools) and a plain pass-through
invoke endpoint with logging. Every invoke is recorded as a ToolCall.

Phase 2: every invoke is evaluated by the OPA policy engine before execution.
The decision (allowed / denied / require_approval) and deny reasons are logged
to the ToolCall record and returned to the caller.
"""

import json
import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from gateway.api.deps import get_current_agent, get_db, require_operator
from gateway.connectors import build_connector
from gateway.connectors.playwright import PlaywrightConnector
from gateway.core.approvals import require_approval
from gateway.core.audit import AuditService
from gateway.core.broker import CredentialBroker
from gateway.core.config import settings
from gateway.core.opa import enforce_session_policy, evaluate_policy
from gateway.core.session_context import prepare_context
from gateway.mcp.proxy import McpApprovalRequired, McpProxyError
from gateway.models import Agent, ConnectorCredential, Tool, ToolCall, User
from gateway.schemas.tool import ToolCreate, ToolInvokeRequest, ToolInvokeResponse, ToolResponse

CONNECTOR_TYPES = {"http", "postgres", "smtp", "playwright"}

router = APIRouter()

MOCK_RESULTS: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
    "read_invoices": lambda params: {
        "invoices": [
            {"id": "inv-001", "amount": 1250.00, "status": "paid"},
            {"id": "inv-002", "amount": 430.00, "status": "open"},
        ],
        "count": 2,
        "echo": params,
    },
    "query_db": lambda params: {
        "rows": [{"id": 1, "name": "sample-row"}],
        "row_count": 1,
        "echo": params,
    },
    "email_customers": lambda params: {
        "sent": True,
        "message_id": str(uuid.uuid4()),
        "echo": params,
    },
    "issue_refunds": lambda params: {
        "refunded": True,
        "amount": params.get("amount"),
        "currency": params.get("currency", "USD"),
        "echo": params,
    },
}


def _mock_result(tool_name: str, parameters: dict[str, Any]) -> dict[str, Any]:
    generator = MOCK_RESULTS.get(tool_name)
    if generator:
        return generator(parameters)
    return {"status": "ok", "tool": tool_name, "echo": parameters}


async def _build_policy_input(
    agent: Agent,
    tool: str,
    action: str,
    parameters: dict[str, Any],
    db: AsyncSession,
) -> dict[str, Any]:
    """Build the normalized policy input (who/what/on_what/context) for OPA."""
    scopes = agent.scope_list

    # Resolve owner role for the `who.owner` block.
    owner_role = None
    if agent.owner_id:
        result = await db.execute(select(User).where(User.id == agent.owner_id))
        owner = result.scalar_one_or_none()
        if owner:
            owner_role = owner.role

    # Resource / tenant context carried on the invocation parameters.
    resource_type = parameters.get("resource_type", "tool")
    resource_id = parameters.get("resource_id", tool)
    tenant_id = parameters.get("tenant_id") or agent.organization_id

    risk_level = parameters.get("risk_level", "medium")

    return {
        "who": {
            "agent": {
                "id": agent.id,
                "name": agent.name,
                "scopes": scopes,
            },
            "owner": {
                "id": agent.owner_id,
                "role": owner_role,
            },
            "org": {
                "id": agent.organization_id,
            },
        },
        "what": {
            "tool": tool,
            "action": action,
            "parameters": parameters,
        },
        "on_what": {
            "resource_type": resource_type,
            "resource_id": resource_id,
            "tenant_id": tenant_id,
        },
        "context": {
            "timestamp": datetime.now(UTC).isoformat(),
            "risk_level": risk_level,
        },
    }


# --- Tool registry ---


@router.post(
    "/",
    response_model=ToolResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_operator)],
)
async def create_tool(
    tool_in: ToolCreate,
    db: AsyncSession = Depends(get_db),
):
    """Register a new tool (native or MCP)."""
    result = await db.execute(select(Tool).where(Tool.name == tool_in.name))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Tool already registered",
        )
    tool = Tool(
        name=tool_in.name,
        description=tool_in.description,
        connector_type=tool_in.connector_type,
        config=tool_in.config,
        is_active=tool_in.is_active,
    )
    db.add(tool)
    await db.commit()
    await db.refresh(tool)
    return tool


@router.get("/", response_model=list[ToolResponse])
async def list_tools(
    current_agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    """List tools in the authenticated agent’s scopes."""
    result = await db.execute(select(Tool).where(Tool.name.in_(current_agent.scope_list)))
    return result.scalars().all()


@router.get("/{tool_id}", response_model=ToolResponse)
async def get_tool(
    tool_id: uuid.UUID,
    current_agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    """Get a registered tool by ID."""
    result = await db.execute(
        select(Tool).where(Tool.id == str(tool_id), Tool.name.in_(current_agent.scope_list))
    )
    tool = result.scalar_one_or_none()
    if not tool:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tool not found",
        )
    return tool


# --- Invoke ---


@router.post("/{tool}/invoke", response_model=ToolInvokeResponse)
async def invoke_tool(
    tool: str,
    invoke: ToolInvokeRequest,
    request: Request,
    current_agent: Agent = Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    """Invoke a registered tool, governed by the OPA policy engine."""
    result = await db.execute(select(Tool).where(Tool.name == tool, Tool.is_active.is_(True)))
    db_tool = result.scalar_one_or_none()
    if not db_tool:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Tool not found or inactive",
        )

    if db_tool.connector_type == "mcp":
        raise HTTPException(400, "Use the MCP endpoint for registered MCP servers")
    action = invoke.parameters.get("action", "read")
    if not isinstance(action, str) or not 1 <= len(action) <= 50:
        raise HTTPException(422, "Invalid action")
    policy_input = await _build_policy_input(current_agent, tool, action, invoke.parameters, db)
    await prepare_context(
        db, current_agent, policy_input, db_tool.connector_type, request.state.session_id
    )
    parameters_json = json.dumps(invoke.parameters, sort_keys=True)
    base = await evaluate_policy(policy_input)
    decision = await enforce_session_policy(db, policy_input, db_tool.connector_type, base)
    if settings.POLICY_DRY_RUN:
        decision.reasons.insert(0, "dry-run: policy simulation")

    pending = None
    if decision.require_approval and not decision.deny:
        pending = await require_approval(db, current_agent, db_tool.id, policy_input)
    blocked = decision.deny or pending is not None
    outcome = decision.decision if blocked else "allowed"
    reason = "; ".join(decision.reasons) or outcome
    if not blocked and decision.require_approval:
        reason = "Owner approved: " + reason
    tool_call = ToolCall(
        id=str(uuid.uuid4()),
        agent_id=current_agent.id,
        tool_id=db_tool.id,
        parameters=parameters_json,
        decision=outcome,
        decision_reason=reason,
    )
    db.add(tool_call)
    # Persist the decision and any approval consumption before external I/O.
    await AuditService().append(
        db,
        "tool.decision",
        actor_id=current_agent.id,
        actor_type="agent",
        resource_type="tool",
        resource_id=db_tool.id,
        details={
            "tool_call_id": tool_call.id,
            "tool": tool,
            "decision": outcome,
            "reason": reason,
            "session_id": policy_input["context"]["session_id"],
            "data_labels": policy_input["context"]["data_labels"],
        },
    )
    if blocked:
        detail = {"decision": outcome, "reasons": decision.reasons, "tool_call_id": tool_call.id}
        if pending:
            detail["approval_id"] = pending.id
        raise HTTPException(403 if decision.deny else 409, detail)

    # Allowed: execute the tool. Native tools return mock results; connector
    # types (http, postgres, smtp, playwright) execute for real using a secret
    # injected via a credential lease -- the agent never sees the secret.
    if settings.POLICY_DRY_RUN and db_tool.connector_type in CONNECTOR_TYPES:
        connector_result = {"simulated": True}
    elif db_tool.connector_type in CONNECTOR_TYPES:
        if not invoke.lease_token:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Connector tool requires a lease_token",
            )
        try:
            payload = jwt.decode(
                invoke.lease_token,
                settings.SECRET_KEY,
                algorithms=[settings.ALGORITHM],
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid lease token",
            ) from exc

        result = await db.execute(
            select(ConnectorCredential).where(
                ConnectorCredential.id == payload.get("credential_id")
            )
        )
        credential = result.scalar_one_or_none()
        if not credential:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Credential not found",
            )
        if str(credential.organization_id) != str(current_agent.organization_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not your organization's credential",
            )
        if credential.connector_type != db_tool.connector_type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "Credential connector type "
                    f"{credential.connector_type} does not match tool "
                    f"{db_tool.connector_type}"
                ),
            )

        broker = CredentialBroker()
        try:
            secret = await broker.get_secret(invoke.lease_token, current_agent, db=db)
        except Exception as exc:  # LeaseError or validation failure
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Cannot obtain credential",
            ) from exc

        try:
            tool_config = json.loads(db_tool.config) if db_tool.config else None
            if db_tool.connector_type == "playwright":
                connector = PlaywrightConnector(
                    tool_config, db=db, agent=current_agent, session_id=request.state.session_id
                )
            else:
                connector = build_connector(db_tool.connector_type, tool_config)
            connector_result = await connector.execute(invoke.parameters, secret)
        except McpApprovalRequired as exc:
            raise HTTPException(409, exc.detail) from exc
        except McpProxyError as exc:
            raise HTTPException(403, "MCP request blocked") from exc
        except Exception as exc:
            tool_call.decision_reason = "Connector execution failed"
            await db.commit()
            raise HTTPException(
                502,
                {
                    "decision": "allowed",
                    "error": "Connector execution failed",
                    "tool_call_id": tool_call.id,
                },
            ) from exc
    else:
        connector_result = _mock_result(tool, invoke.parameters)

    tool_call.result = json.dumps(connector_result)
    await db.commit()
    return ToolInvokeResponse(
        decision="allowed",
        reason=reason,
        result=connector_result,
        tool_call_id=uuid.UUID(tool_call.id),
    )
