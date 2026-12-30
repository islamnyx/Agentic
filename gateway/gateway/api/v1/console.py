"""Owner-only data for the Agentic Control Center."""

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel
from sqlalchemy import Integer, cast, delete, extract, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from gateway.api.deps import authenticate_owner, console_key, get_current_user, get_db
from gateway.core.audit import AuditService
from gateway.models import (
    Agent,
    Approval,
    AuditEntry,
    ConsoleSession,
    Organization,
    SessionAwareRule,
    ToolCall,
    User,
)
from gateway.schemas.agent import AgentResponse
from gateway.schemas.approval import ApprovalResponse
from gateway.schemas.session_context import SessionAwareRuleResponse

router = APIRouter(prefix="/console")
LIFETIME = 1800


@router.post("/session")
async def sign_in(
    response: Response, user: User = Depends(authenticate_owner), db: AsyncSession = Depends(get_db)
) -> dict[str, str | int]:
    """Exchange owner credentials for an opaque, time-limited session."""
    token = secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    await db.execute(delete(ConsoleSession).where(ConsoleSession.expires_at <= now))
    db.add(
        ConsoleSession(
            digest=hashlib.sha256(token.encode()).hexdigest(),
            user_id=user.id,
            expires_at=now + timedelta(seconds=LIFETIME),
        )
    )
    await db.commit()
    response.headers["Cache-Control"] = "no-store"
    return {"token": token, "lifetime": LIFETIME}


@router.delete("/session", status_code=204)
async def sign_out(
    session: Annotated[str | None, Depends(console_key)], db: AsyncSession = Depends(get_db)
) -> Response:
    """Revoke this session immediately, including when the browser cookie is cleared."""
    if session:
        await db.execute(
            delete(ConsoleSession).where(
                ConsoleSession.digest == hashlib.sha256(session.encode()).hexdigest()
            )
        )
        await db.commit()
    return Response(status_code=204)


class Bucket(BaseModel):
    hour: int
    decision: str
    count: int


class Overview(BaseModel):
    email: str
    organization: str
    organization_id: str | None
    owner_id: str
    agents: list[AgentResponse]
    buckets: list[Bucket]
    pending: list[ApprovalResponse]
    history: list[ApprovalResponse]
    start_hour: int


@router.get("/overview")
async def overview(
    owner: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> Overview:
    """Count decisions per UTC hour across the owner's agents, including revoked ones."""
    scope = (Agent.organization_id == owner.organization_id, Agent.owner_id == owner.id)
    agents = await db.scalars(select(Agent).where(*scope).order_by(Agent.name))
    org = await db.get(Organization, owner.organization_id) if owner.organization_id else None
    now = datetime.now(UTC)
    start = now.replace(minute=0, second=0, microsecond=0) - timedelta(hours=23)
    hour = cast(func.floor(extract("epoch", ToolCall.created_at) / 3600), Integer).label("hour")
    rows = await db.execute(
        select(hour, ToolCall.decision, func.count().label("count"))
        .join(Agent, Agent.id == ToolCall.agent_id)
        .where(*scope, ToolCall.created_at >= start, ToolCall.created_at <= now)
        .group_by(hour, ToolCall.decision)
    )
    approvals = select(Approval).join(Agent).where(*scope)
    pending = await db.scalars(
        approvals.where(
            Approval.status == "pending", Approval.expires_at > now, Agent.revoked_at.is_(None)
        ).order_by(Approval.expires_at)
    )
    history = await db.scalars(
        approvals.where(Approval.decided_at.is_not(None))
        .order_by(Approval.decided_at.desc())
        .limit(100)
    )
    return Overview(
        email=owner.email,
        organization=org.name if org else "Workspace",
        organization_id=owner.organization_id,
        owner_id=owner.id,
        agents=agents.all(),
        buckets=[Bucket.model_validate(row) for row in rows.mappings()],
        pending=pending.all(),
        history=history.all(),
        start_hour=int(start.timestamp() / 3600),
    )


class Event(BaseModel):
    sequence: int
    timestamp: datetime
    action: str
    actor_id: str
    actor_type: str
    entry_hash: str


@router.get("/audit")
async def audit(
    owner: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> list[Event]:
    """Show the owner's events and their agents' events without raw payloads."""
    ids = select(Agent.id).where(
        Agent.owner_id == owner.id, Agent.organization_id == owner.organization_id
    )
    events = await db.scalars(
        select(AuditEntry)
        .where(
            or_(
                (AuditEntry.actor_type == "agent") & AuditEntry.actor_id.in_(ids),
                (AuditEntry.actor_type == "user") & (AuditEntry.actor_id == owner.id),
            )
        )
        .order_by(AuditEntry.sequence.desc())
        .limit(100)
    )
    return [Event.model_validate(event, from_attributes=True) for event in events]


@router.post("/verify")
async def verify(
    owner: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)
) -> dict[str, bool]:
    """Verify the installation's full hash chain without exposing other tenants' entries."""
    ok, _ = await AuditService().verify(db)
    return {"ok": ok}


@router.get("/rules", response_model=list[SessionAwareRuleResponse])
async def rules(owner: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """List the deployment's session rules for owner review."""
    return (
        await db.scalars(select(SessionAwareRule).order_by(SessionAwareRule.priority.desc()))
    ).all()
