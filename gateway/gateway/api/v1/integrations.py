"""Owner setup and authenticated client check-ins for the Integration Hub."""

from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from gateway.api.deps import get_current_agent, get_current_user, get_db, tenant_record
from gateway.api.v1.auth import _owned_agent, issue_agent_token
from gateway.api.v1.n8n import load_account, public
from gateway.core.audit import AuditService
from gateway.models import Agent, AgentToken, Department, DepartmentAgent, Tool, User
from gateway.schemas.agent import TokenResponse

router = APIRouter(prefix="/integrations")


class Setup(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    source: Literal["n8n", "python", "rest"]
    name: str = Field(min_length=1, max_length=100)
    department_id: UUID | None = None
    role: str = Field(default="Assistant", min_length=1, max_length=50)
    tools: list[str] = Field(default_factory=list, max_length=100)


async def available_tools(db: AsyncSession) -> list[str]:
    # Scopes use comma-separated names. Never expose connector configuration.
    names = await db.scalars(select(Tool.name).where(Tool.is_active.is_(True)).order_by(Tool.name))
    return [name for name in names if name and name.strip() == name and "," not in name]


@router.get("")
async def inventory(owner: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    scope = (
        Agent.owner_id == owner.id,
        Agent.organization_id == owner.organization_id,
        Agent.integration_source.is_not(None),
    )
    rows = await db.execute(
        select(Agent, AgentToken)
        .outerjoin(AgentToken, (Agent.id == AgentToken.agent_id) & AgentToken.revoked_at.is_(None))
        .where(*scope)
        .order_by(Agent.created_at.desc())
    )
    assignments = await db.execute(
        select(DepartmentAgent.agent_id, Department.name, DepartmentAgent.role)
        .join(Agent, Agent.id == DepartmentAgent.agent_id)
        .join(Department, Department.id == DepartmentAgent.department_id)
        .where(*scope, Department.organization_id == owner.organization_id)
        .order_by(Department.name)
    )
    teams: dict[str, list[dict[str, str]]] = {}
    for agent_id, name, role in assignments:
        teams.setdefault(agent_id, []).append({"name": name, "role": role})
    departments = []
    if owner.role == "admin":
        departments = (
            (
                await db.execute(
                    select(Department.id, Department.name)
                    .where(Department.organization_id == owner.organization_id)
                    .order_by(Department.name)
                )
            )
            .mappings()
            .all()
        )
    return {
        "tools": await available_tools(db),
        "n8n": public(await load_account(db, owner)),
        "departments": departments,
        "connections": [
            {
                "id": agent.id,
                "name": agent.name,
                "source": agent.integration_source,
                "tools": agent.scope_list,
                "assignments": teams.get(agent.id, []),
                "revoked": agent.is_revoked,
                "expires_at": token.expires_at if token else None,
                "checked_at": token.checked_at if token else None,
            }
            for agent, token in rows
        ],
    }


@router.post("", status_code=201)
async def register_connection(
    setup: Setup, owner: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    if not owner.organization_id:
        raise HTTPException(403, "An organization is required.")
    if setup.department_id:
        if owner.role != "admin":
            raise HTTPException(403, "Ask your administrator to assign a department.")
        await tenant_record(db, Department, str(setup.department_id), owner.organization_id)
    if not set(setup.tools).issubset(await available_tools(db)):
        raise HTTPException(
            422, "A selected tool is unavailable. Refresh and select the tools again."
        )
    agent = Agent(
        name=setup.name,
        integration_source=setup.source,
        owner_id=owner.id,
        organization_id=owner.organization_id,
        scopes=",".join(dict.fromkeys(setup.tools)),
    )
    db.add(agent)
    await db.flush()
    if setup.department_id:
        db.add(
            DepartmentAgent(
                agent_id=agent.id, department_id=str(setup.department_id), role=setup.role
            )
        )
    await AuditService().append(
        db,
        "integration.registered",
        actor_type="user",
        actor_id=owner.id,
        resource_type="agent",
        resource_id=agent.id,
        details=setup.model_dump(mode="json"),
    )
    return {"id": agent.id}


@router.post("/{agent_id}/token")
async def token(
    agent_id: UUID,
    response: Response,
    owner: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    agent = await _owned_agent(db, owner, agent_id)
    if not agent.integration_source:
        raise HTTPException(404, "Connection not found")
    response.headers["Cache-Control"] = "no-store"
    return await issue_agent_token(db, agent, agent.id)


@router.post("/check-in")
async def check_in(
    request: Request, agent: Agent = Depends(get_current_agent), db: AsyncSession = Depends(get_db)
):
    """A receipt proves contact with this token, never workflow completion or provider identity."""
    if not agent.integration_source:
        raise HTTPException(404, "Register this client in Integrations first.")
    now = datetime.now(UTC)
    changed = await db.scalar(
        update(AgentToken)
        .where(
            AgentToken.id == request.state.agent_token_id,
            AgentToken.agent_id == agent.id,
            AgentToken.revoked_at.is_(None),
            AgentToken.expires_at > now,
        )
        .values(checked_at=now)
        .returning(AgentToken.id)
    )
    if not changed:
        raise HTTPException(401, "Inactive agent token")
    await AuditService().append(
        db,
        "integration.checked_in",
        actor_type="agent",
        actor_id=agent.id,
        resource_type="agent",
        resource_id=agent.id,
        details={"source": agent.integration_source},
    )
    return {"agent_id": agent.id, "checked_at": now}
