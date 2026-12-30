"""Human review of pending actions, limited to the registered agent owner."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from gateway.api.deps import get_current_user, get_db
from gateway.core.audit import AuditService
from gateway.models import Agent, Approval, User
from gateway.schemas.approval import ApprovalAction, ApprovalList, ApprovalResponse

router = APIRouter()


def _owned(user: User):
    return (
        select(Approval)
        .join(Agent)
        .where(Agent.owner_id == user.id, Agent.organization_id == user.organization_id)
    )


@router.get("/approvals/pending")
async def list_pending_approvals(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ApprovalList:
    """List the owner's pending requests in order of expiry."""
    items = await db.scalars(
        _owned(user)
        .where(Approval.status == "pending", Approval.expires_at > datetime.now(UTC))
        .order_by(Approval.expires_at)
    )
    return ApprovalList(items=items.all())


@router.get("/approvals/{approval_id}", response_model=ApprovalResponse)
async def get_approval(
    approval_id: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Approval:
    """Return parameters and delegation details for the owner to review."""
    approval = await db.scalar(_owned(user).where(Approval.id == approval_id))
    if not approval:
        raise HTTPException(404, "Approval not found")
    return approval


async def _decide(
    db: AsyncSession, user: User, approval_id: str, decision: str, action: ApprovalAction
) -> Approval:
    approval = await db.scalar(_owned(user).where(Approval.id == approval_id).with_for_update())
    if not approval:
        raise HTTPException(404, "Approval not found")
    if approval.status != "pending":
        raise HTTPException(400, f"Approval is already {approval.status}")
    if approval.is_expired:
        approval.status = "expired"
        await db.commit()
        raise HTTPException(400, "Approval has expired")
    approval.status = decision
    approval.approver_id = user.id
    approval.decided_at = datetime.now(UTC)
    await AuditService().append(
        db,
        f"approval.{decision}",
        actor_id=user.id,
        actor_type="user",
        resource_type="approval",
        resource_id=approval.id,
        details={"parameters_hash": approval.parameters_hash, "reason": action.reason},
    )
    return approval


@router.post("/approvals/{approval_id}/approve", response_model=ApprovalResponse)
async def approve_approval(
    approval_id: str,
    action_in: ApprovalAction | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Approval:
    """Approve one exact action."""
    return await _decide(db, user, approval_id, "approved", action_in or ApprovalAction())


@router.post("/approvals/{approval_id}/deny", response_model=ApprovalResponse)
async def deny_approval(
    approval_id: str,
    action_in: ApprovalAction | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Approval:
    """Deny a pending action."""
    return await _decide(db, user, approval_id, "denied", action_in or ApprovalAction())
