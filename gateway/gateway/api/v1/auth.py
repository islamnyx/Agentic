"""Agent token issuance, rotation and emergency revocation."""

import hashlib
import uuid
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from gateway.api.deps import get_current_user, get_db
from gateway.core.audit import AuditService
from gateway.core.config import settings
from gateway.core.security import create_access_token
from gateway.models import Agent, AgentToken, Approval, User
from gateway.schemas.agent import AgentLogin, TokenResponse

router = APIRouter()


async def _owned_agent(db: AsyncSession, owner: User, agent_id: uuid.UUID) -> Agent:
    agent = await db.scalar(
        select(Agent)
        .where(
            Agent.id == str(agent_id),
            Agent.owner_id == owner.id,
            Agent.organization_id == owner.organization_id,
        )
        .with_for_update()
    )
    if not agent:
        raise HTTPException(404, "Agent not found")
    return agent


async def _revoke_tokens(db: AsyncSession, agent: Agent) -> None:
    await db.execute(
        update(AgentToken)
        .where(AgentToken.agent_id == agent.id, AgentToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )


async def issue_agent_token(db: AsyncSession, agent: Agent, session_id: str) -> TokenResponse:
    """Rotate the agent's token and bind its replacement to the owner's chosen session."""
    if agent.is_revoked:
        raise HTTPException(403, "Agent is revoked")
    await _revoke_tokens(db, agent)
    token_id = str(uuid.uuid4())
    ttl = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    token = create_access_token(
        data={
            "sub": agent.id,
            "agent_id": agent.id,
            "jti": token_id,
            "typ": "agent",
            "session_id": session_id,
        },
        expires_delta=ttl,
    )
    db.add(
        AgentToken(
            id=token_id,
            agent_id=agent.id,
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            expires_at=datetime.now(UTC) + ttl,
        )
    )
    if agent.integration_source:
        await AuditService().append(
            db,
            "integration.token_issued",
            actor_id=agent.owner_id,
            actor_type="user",
            resource_id=agent.id,
            resource_type="agent",
        )
    else:
        await db.commit()
    return TokenResponse(
        access_token=token,
        expires_in=int(ttl.total_seconds()),
        agent_id=agent.id,
        session_id=session_id,
    )


@router.post("/login")
async def agent_login(
    login: AgentLogin,
    owner: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Issue a short-lived token after authenticating the registered owner."""
    agent = await _owned_agent(db, owner, login.agent_id)
    return await issue_agent_token(db, agent, login.session_id or agent.id)


@router.post("/revoke/{agent_id}")
async def revoke_agent_tokens(
    agent_id: uuid.UUID,
    owner: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Disable an owned agent and revoke all its tokens."""
    agent = await _owned_agent(db, owner, agent_id)
    agent.revoked_at = datetime.now(UTC)
    await _revoke_tokens(db, agent)
    await db.execute(
        update(Approval)
        .where(Approval.agent_id == agent.id, Approval.status.in_(["approved", "pending"]))
        .values(status="expired")
    )
    await AuditService().append(
        db,
        "agent.revoked",
        actor_id=owner.id,
        actor_type="user",
        resource_id=agent.id,
        resource_type="agent",
    )
    return {"status": "revoked", "agent_id": agent.id}
