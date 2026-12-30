"""Shared approval gate for direct tool execution and MCP."""

import json
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from gateway.core.config import settings
from gateway.models import Agent, Approval


async def require_approval(
    db: AsyncSession,
    agent: Agent,
    tool_id: str,
    doc: dict[str, Any],
) -> Approval | None:
    """Consume an exact approval or return the pending request for the owner."""
    action = doc["what"]["action"]
    parameters = doc["what"]["parameters"]
    digest = Approval.hash_parameters(parameters)
    chain = json.dumps(
        {
            "requesting_agent": {"id": agent.id, "name": agent.name},
            "owner_id": agent.owner_id,
            "organization_id": agent.organization_id,
            "session_id": doc["context"]["session_id"],
            "data_labels": sorted(doc["context"]["data_labels"]),
            "tool": doc["what"]["tool"],
        },
        sort_keys=True,
    )
    now = datetime.now(UTC)
    match = (
        select(Approval)
        .where(
            Approval.agent_id == agent.id,
            Approval.tool_id == tool_id,
            Approval.action == action,
            Approval.parameters_hash == digest,
            Approval.delegation_chain == chain,
            Approval.expires_at > now,
            Approval.status.in_(["approved", "pending"]),
        )
        .order_by(Approval.status, Approval.created_at)
        .limit(1)
        .with_for_update()
    )
    existing = await db.scalar(match.execution_options(populate_existing=True))
    if existing and existing.is_usable:
        existing.status = "used"
        await db.flush()
        return None
    if existing and existing.status == "pending":
        return existing
    approval = Approval(
        agent_id=agent.id,
        tool_id=tool_id,
        action=action,
        parameters_hash=digest,
        parameters_json=json.dumps(parameters, sort_keys=True),
        delegation_chain=chain,
        status="pending",
        expires_at=now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    db.add(approval)
    await db.flush()
    return approval
