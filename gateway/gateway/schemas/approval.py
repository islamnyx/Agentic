"""Pydantic schemas for approvals (Phase 4)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ApprovalResponse(BaseModel):
    id: UUID
    agent_id: str
    tool_id: str
    action: str
    parameters_hash: str
    parameters_json: str
    delegation_chain: str
    status: str
    approver_id: str | None = None
    decided_at: datetime | None = None
    expires_at: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ApprovalAction(BaseModel):
    """Approve or deny a pending approval."""

    reason: str | None = None


class ApprovalList(BaseModel):
    items: list[ApprovalResponse]
