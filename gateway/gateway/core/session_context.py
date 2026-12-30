"""Accumulate provenance in the request transaction before evaluating policy."""

import json
from typing import Any

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from gateway.models import Agent, DataLabel, SessionAwareRule, SessionContext, TrustLabel


async def find_session(db: AsyncSession, agent: Agent, session_id: str) -> SessionContext | None:
    """Lock the session until its labels and decision are recorded."""
    return await db.scalar(
        select(SessionContext)
        .where(
            SessionContext.session_id == session_id,
            SessionContext.agent_id == agent.id,
            SessionContext.organization_id == agent.organization_id,
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )


async def new_session(db: AsyncSession, agent: Agent, session_id: str) -> SessionContext:
    """Create an agent-owned session. Never adopt another agent's session."""
    session = SessionContext(
        session_id=session_id,
        agent_id=agent.id,
        organization_id=agent.organization_id,
        labels=json.dumps([TrustLabel.INTERNAL]),
        current_label=TrustLabel.INTERNAL,
    )
    db.add(session)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, "Session ID unavailable") from exc
    return session


async def _resource_labels(
    db: AsyncSession,
    agent: Agent,
    resource_type: str,
    resource_ids: list[str],
) -> list[str]:
    assigned = await db.scalars(
        select(DataLabel.label)
        .distinct()
        .join(Agent, Agent.id == DataLabel.assigned_by)
        .where(
            Agent.organization_id == agent.organization_id,
            DataLabel.resource_type == resource_type,
            DataLabel.resource_id.in_(resource_ids),
        )
    )
    return list(assigned)


async def _merge_labels(
    db: AsyncSession, agent: Agent, session_id: str, labels: list[str]
) -> SessionContext:
    session = await find_session(db, agent, session_id)
    if session is None:
        session = await new_session(db, agent, session_id)
    for label in dict.fromkeys(labels):
        session.add_label(TrustLabel(label))
    return session


async def record_knowledge_read(
    db: AsyncSession,
    agent: Agent,
    session_id: str,
    visible_ids: list[str],
) -> None:
    """Carry labels only from items actually released by the ACL check."""
    if not visible_ids:
        return
    labels = await _resource_labels(db, agent, "knowledge_item", visible_ids)
    if labels:
        await _merge_labels(db, agent, session_id, labels)
        await db.commit()


async def prepare_context(
    db: AsyncSession,
    agent: Agent,
    doc: dict[str, Any],
    connector: str,
    bound_session: str | None = None,
) -> None:
    """Merge request, resource and gateway labels into the same policy input."""
    params = doc["what"]["parameters"]
    session_id = params.get("session_id", bound_session or agent.id)
    if not isinstance(session_id, str) or not session_id.strip() or len(session_id) > 64:
        raise HTTPException(422, "Invalid session_id")
    if bound_session and session_id != bound_session:
        raise HTTPException(403, "Session does not match agent token")
    labels = params.get("data_labels", [])
    if isinstance(labels, str):
        labels = [labels]
    if not isinstance(labels, list) or any(label not in list(TrustLabel) for label in labels):
        raise HTTPException(422, "Invalid data_labels")
    labels = list(labels)
    tool = doc["what"]["tool"]
    if tool == "read_invoices":
        labels.append(TrustLabel.CUSTOMER_SUPPLIED)
    if connector in {"http", "playwright"}:
        labels.append(TrustLabel.WEB)

    resource = doc["on_what"]
    if any(
        not isinstance(resource.get(key), str)
        for key in ("resource_id", "resource_type", "tenant_id")
    ):
        raise HTTPException(422, "Invalid resource identifiers")
    if doc["context"]["risk_level"] not in ("low", "medium", "high", "critical"):
        raise HTTPException(422, "Invalid risk level")
    if resource.get("resource_id") and resource.get("resource_type"):
        labels.extend(
            await _resource_labels(db, agent, resource["resource_type"], [resource["resource_id"]])
        )

    session = await _merge_labels(db, agent, session_id, labels)
    doc["context"].update(
        session_id=session_id,
        data_labels=session.get_labels(),
        external_send=(
            tool == "email_customers"
            or connector == "smtp"
            or doc["what"]["action"] in {"send", "external_send"}
            or (connector == "http" and str(params.get("method", "GET")).upper() != "GET")
            or (connector == "mcp" and doc["what"]["action"] == "tools/call")
        ),
    )


async def session_rule(
    db: AsyncSession, doc: dict[str, Any], connector: str
) -> tuple[str, str] | None:
    """Evaluate deployment rules without letting an allow rule relax a restriction."""
    context = doc["context"]
    labels = context["data_labels"]
    required = None
    if context["external_send"] and any(label != TrustLabel.INTERNAL for label in labels):
        required = (
            "require_approval",
            "Untrusted session data requires approval for external send",
        )

    categories = {"smtp": "email", "http": "web", "playwright": "web", "postgres": "database"}
    category = "email" if doc["what"]["tool"] == "email_customers" else categories.get(connector)
    rules = await db.scalars(
        select(SessionAwareRule)
        .where(SessionAwareRule.is_active.is_(True))
        .order_by(SessionAwareRule.priority.desc())
    )
    for rule in rules:
        condition = json.loads(rule.condition)
        if "session_label" in condition and condition["session_label"] not in labels:
            continue
        if "tool_category" in condition:
            expected = condition["tool_category"]
            if expected != category and not (expected == "external" and context["external_send"]):
                continue
        if "action" in condition and doc["what"]["action"] != condition["action"]:
            continue
        if (
            "resource_type" in condition
            and doc["on_what"].get("resource_type") != condition["resource_type"]
        ):
            continue
        if rule.action == "deny":
            return ("denied", f"Session rule: {rule.name}")
        if rule.action == "require_approval" and not required:
            required = ("require_approval", f"Session rule: {rule.name}")
    return required
