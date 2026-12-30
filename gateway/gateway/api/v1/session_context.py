"""Session context and trust label routes (Phase 6)."""

import json

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from gateway.api.deps import get_current_agent, get_db, require_operator
from gateway.core.audit import AuditService
from gateway.core.session_context import find_session, new_session
from gateway.models.agent import Agent
from gateway.models.session_context import DataLabel, SessionAwareRule, SessionContext, TrustLabel
from gateway.schemas.session_context import (
    DataLabelCreate,
    DataLabelResponse,
    SessionAwareRuleCreate,
    SessionAwareRuleResponse,
    SessionContextCreate,
    SessionContextResponse,
    SessionContextUpdate,
)

router = APIRouter()


# ---------------------------------------------------------------------------
# Data Labels
# ---------------------------------------------------------------------------


@router.post(
    "/labels",
    response_model=DataLabelResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_data_label(
    body: DataLabelCreate,
    current_agent=Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    """Assign a trust label to a resource."""
    label = DataLabel(
        resource_type=body.resource_type,
        resource_id=body.resource_id,
        label=body.label,
        assigned_by=str(current_agent.id),
    )
    if body.metadata is not None:
        label.label_metadata = json.dumps(body.metadata)
    db.add(label)
    await db.commit()
    await db.refresh(label)
    return label


@router.get("/labels", response_model=list[DataLabelResponse])
async def list_data_labels(
    resource_type: str | None = Query(None),
    resource_id: str | None = Query(None),
    label: TrustLabel | None = Query(None),
    current_agent=Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    """List data labels."""
    query = (
        select(DataLabel)
        .join(Agent, Agent.id == DataLabel.assigned_by)
        .where(Agent.organization_id == current_agent.organization_id)
    )
    if resource_type:
        query = query.where(DataLabel.resource_type == resource_type)
    if resource_id:
        query = query.where(DataLabel.resource_id == resource_id)
    if label:
        query = query.where(DataLabel.label == label)
    result = await db.execute(query)
    return result.scalars().all()


# ---------------------------------------------------------------------------
# Session Context
# ---------------------------------------------------------------------------


@router.post(
    "/sessions",
    response_model=SessionContextResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_session_context(
    request: Request,
    body: SessionContextCreate,
    current_agent=Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    """Create a new session context with initial trust labels."""
    if body.session_id != request.state.session_id:
        raise HTTPException(403, "Session does not match agent token")
    if body.agent_id not in (None, current_agent.id) or body.organization_id not in (
        None,
        current_agent.organization_id,
    ):
        raise HTTPException(403, "Session owner mismatch")
    session = await new_session(db, current_agent, body.session_id)
    return await _apply_update(db, session, body)


async def _apply_update(
    db: AsyncSession, session: SessionContext, body: SessionContextUpdate
) -> SessionContext:
    for label in body.labels:
        session.add_label(label)
    if body.current_label:
        session.add_label(body.current_label)
    if body.metadata is not None:
        session.session_metadata = json.dumps(body.metadata)
    await db.commit()
    await db.refresh(session)
    return session


@router.get("/sessions/{session_id}", response_model=SessionContextResponse)
async def get_session_context(
    request: Request,
    session_id: str,
    current_agent=Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    """Get session context."""
    if session_id != request.state.session_id:
        raise HTTPException(404, "Session context not found")
    session = await find_session(db, current_agent, session_id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Session context not found"
        )
    return session


@router.patch("/sessions/{session_id}", response_model=SessionContextResponse)
async def update_session_context(
    request: Request,
    session_id: str,
    body: SessionContextUpdate,
    current_agent=Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    """Update session context (add labels, update current_label, etc.)."""
    session = await get_session_context(request, session_id, current_agent, db)
    return await _apply_update(db, session, body)


@router.post(
    "/session-rules",
    response_model=SessionAwareRuleResponse,
    status_code=201,
    dependencies=[Depends(require_operator)],
)
async def create_session_rule(
    body: SessionAwareRuleCreate,
    db: AsyncSession = Depends(get_db),
) -> SessionAwareRule:
    """Install an additional restrictive rule and log the change atomically."""
    rule = SessionAwareRule(
        **body.model_dump(exclude={"condition"}),
        condition=body.condition.model_dump_json(exclude_none=True),
    )
    db.add(rule)
    try:
        await db.flush()
    except IntegrityError as exc:
        await db.rollback()
        raise HTTPException(409, "Session rule already exists") from exc
    await AuditService().append(
        db,
        "session_rule.created",
        actor_type="operator",
        resource_type="session_rule",
        resource_id=rule.id,
        details=body.model_dump(mode="json"),
    )
    await db.refresh(rule)
    return rule


# Deployment-wide rules are read-only to agents.
@router.get("/session-rules", response_model=list[SessionAwareRuleResponse])
async def list_session_rules(
    is_active: bool | None = Query(None),
    current_agent=Depends(get_current_agent),
    db: AsyncSession = Depends(get_db),
):
    """List session-aware rules."""
    query = select(SessionAwareRule).order_by(SessionAwareRule.priority.desc())
    if is_active is not None:
        query = query.where(SessionAwareRule.is_active == is_active)
    result = await db.execute(query)
    return result.scalars().all()
