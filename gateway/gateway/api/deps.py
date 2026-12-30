"""Authentication dependencies shared by the gateway routes."""

import asyncio
import hashlib
from datetime import UTC, datetime
from secrets import compare_digest
from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import (
    APIKeyHeader,
    HTTPAuthorizationCredentials,
    HTTPBasic,
    HTTPBasicCredentials,
    HTTPBearer,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from gateway.core.config import settings
from gateway.core.security import decode_token, verify_password
from gateway.db.session import get_db
from gateway.models import Agent, AgentToken, ConsoleSession, User

security = HTTPBearer(auto_error=False)
basic = HTTPBasic(auto_error=False)
required_basic = HTTPBasic()
console_key = APIKeyHeader(name="X-Console-Session", auto_error=False)
operator_key = APIKeyHeader(name="X-Operator-Key", auto_error=False)


async def get_current_user(
    credentials: Annotated[HTTPBasicCredentials | None, Depends(basic)],
    db: AsyncSession = Depends(get_db),
    session: Annotated[str | None, Depends(console_key)] = None,
) -> User:
    """Resolve a human identity without accepting agent tokens."""
    if session:
        user = await db.scalar(
            select(User)
            .join(ConsoleSession)
            .where(
                ConsoleSession.digest == hashlib.sha256(session.encode()).hexdigest(),
                ConsoleSession.expires_at > datetime.now(UTC),
            )
        )
        if user:
            return user
        raise HTTPException(401, "Session expired")
    if credentials is None:
        raise HTTPException(401, "Owner authentication required")
    return await authenticate_owner(credentials, db)


async def authenticate_owner(
    credentials: Annotated[HTTPBasicCredentials, Depends(required_basic)],
    db: AsyncSession = Depends(get_db),
) -> User:
    """Authenticate a human separately from the agent bearer token."""
    user = await db.scalar(select(User).where(User.email == credentials.username))
    if user and await asyncio.to_thread(verify_password, credentials.password, user.password_hash):
        return user
    raise HTTPException(401, "Invalid user credentials", headers={"WWW-Authenticate": "Basic"})


async def get_current_agent(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)],
    db: AsyncSession = Depends(get_db),
) -> Agent:
    """Require a live, unrotated agent token bound to one session."""
    if not credentials:
        raise HTTPException(401, "Agent token required")
    try:
        payload = decode_token(credentials.credentials)
    except jwt.InvalidTokenError as exc:
        raise HTTPException(401, "Invalid or expired token") from exc

    if payload.get("typ") != "agent" or not payload.get("session_id"):
        raise HTTPException(401, "Agent token required")
    agent = await db.scalar(
        select(Agent)
        .join(AgentToken)
        .where(
            Agent.id == payload.get("agent_id"),
            AgentToken.id == payload.get("jti"),
            AgentToken.token_hash == hashlib.sha256(credentials.credentials.encode()).hexdigest(),
            AgentToken.revoked_at.is_(None),
            AgentToken.expires_at > datetime.now(UTC),
        )
    )
    if not agent:
        raise HTTPException(401, "Inactive agent token")
    if agent.is_revoked:
        raise HTTPException(403, "Agent is revoked")
    request.state.agent_token_id = payload["jti"]
    request.state.session_id = payload["session_id"]
    return agent


async def get_admin(user: User = Depends(get_current_user)) -> User:
    """Require an organization administrator for membership and ACL management."""
    if user.role != "admin" or not user.organization_id:
        raise HTTPException(403, "Organization administrator required")
    return user


async def tenant_record(db: AsyncSession, model, record_id: str, organization_id: str):
    """Resolve a referenced organization-owned row without disclosing other tenants."""
    row = await db.scalar(
        select(model).where(model.id == record_id, model.organization_id == organization_id)
    )
    if row is None:
        raise HTTPException(404, "Record not found")
    return row


async def require_operator(
    key: Annotated[str | None, Depends(operator_key)],
) -> None:
    """Reserve deployment-wide configuration for the installation operator."""
    expected = settings.OPERATOR_KEY.get_secret_value()
    if not expected:
        raise HTTPException(503, "Set OPERATOR_KEY to enable registry changes")
    if not key or not compare_digest(key.encode(), expected.encode()):
        raise HTTPException(403, "Operator credentials required")
