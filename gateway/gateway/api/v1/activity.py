"""Owner-visible tool decisions for the Control Center."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from gateway.api.deps import get_current_user, get_db
from gateway.models import Agent, Tool, ToolCall, User

router = APIRouter()
Decision = Literal["allowed", "denied", "require_approval", "pending"]


class ActivityItem(BaseModel):
    """Decision metadata only. Execution outcomes are separate from authorization."""

    id: UUID
    agent_id: UUID
    agent_name: str
    tool: str
    decision: str
    created_at: datetime


@router.get("/activity")
async def list_activity(
    owner: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    agent_id: UUID | None = None,
    decision: Decision | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> list[ActivityItem]:
    """List recent decisions for agents owned by the authenticated user."""
    query = (
        select(
            ToolCall.id,
            ToolCall.agent_id,
            Agent.name.label("agent_name"),
            Tool.name.label("tool"),
            ToolCall.decision,
            ToolCall.created_at,
        )
        .join(Agent, Agent.id == ToolCall.agent_id)
        .join(Tool, Tool.id == ToolCall.tool_id)
        .where(Agent.owner_id == owner.id, Agent.organization_id == owner.organization_id)
        .order_by(ToolCall.created_at.desc(), ToolCall.id.desc())
    )
    if agent_id:
        query = query.where(ToolCall.agent_id == str(agent_id))
    if decision:
        query = query.where(ToolCall.decision == decision)
    rows = await db.execute(query.limit(limit).offset(offset))
    return [ActivityItem.model_validate(row) for row in rows.mappings()]
