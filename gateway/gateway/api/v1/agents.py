"""Agent registry routes: create, list, get agents."""

import asyncio
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from gateway.api.deps import get_admin, get_current_user, get_db
from gateway.core.security import hash_password
from gateway.models.agent import Agent
from gateway.models.organization import Organization
from gateway.models.user import User
from gateway.schemas.agent import (
    AgentCreate,
    AgentResponse,
    OrganizationCreate,
    OrganizationResponse,
    UserCreate,
    UserResponse,
)

router = APIRouter()
optional_basic = HTTPBasic(auto_error=False)


# --- Organizations ---


@router.post(
    "/organizations", response_model=OrganizationResponse, status_code=status.HTTP_201_CREATED
)
async def create_organization(
    org_in: OrganizationCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new organization."""
    org = Organization(name=org_in.name)
    db.add(org)
    await db.commit()
    await db.refresh(org)
    return org


@router.get("/organizations/{org_id}", response_model=OrganizationResponse)
async def get_organization(
    org_id: UUID,
    owner: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get an organization by ID."""
    result = await db.execute(
        select(Organization).where(
            Organization.id == str(org_id), Organization.id == owner.organization_id
        )
    )
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    return org


# --- Users ---


@router.post("/users", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user_in: UserCreate,
    credentials: HTTPBasicCredentials | None = Depends(optional_basic),
    db: AsyncSession = Depends(get_db),
):
    """Bootstrap a first administrator, then require an administrator for enrollment."""
    org_id = str(user_in.organization_id)
    org = await db.scalar(select(Organization).where(Organization.id == org_id).with_for_update())
    if not org:
        raise HTTPException(404, "Organization not found")
    existing = await db.scalar(select(User.id).where(User.organization_id == org_id).limit(1))
    if existing:
        if not credentials:
            raise HTTPException(401, "Administrator credentials required")
        admin = await get_admin(await get_current_user(credentials, db))
        if admin.organization_id != org_id:
            raise HTTPException(403, "Organization mismatch")
    elif user_in.role != "admin":
        raise HTTPException(422, "The first organization user must have role admin")

    result = await db.execute(select(User).where(User.email == user_in.email))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    user = User(
        email=user_in.email,
        password_hash=await asyncio.to_thread(hash_password, user_in.password),
        role=user_in.role,
        organization_id=org_id,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    owner: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a user by ID."""
    result = await db.execute(select(User).where(User.id == str(user_id), User.id == owner.id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user


# --- Agents ---


@router.post("/", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(
    agent_in: AgentCreate,
    owner: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Register a new agent."""
    if owner.id != str(agent_in.owner_id) or owner.organization_id != str(agent_in.organization_id):
        raise HTTPException(403, "Agent owner mismatch")
    agent = Agent(
        name=agent_in.name,
        scopes=agent_in.scopes,
        organization_id=owner.organization_id,
        owner_id=owner.id,
    )
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    return agent


@router.get("/", response_model=list[AgentResponse])
async def list_agents(
    owner: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List this owner’s agents."""
    result = await db.execute(
        select(Agent).where(
            Agent.owner_id == owner.id, Agent.organization_id == owner.organization_id
        )
    )
    return result.scalars().all()


@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: UUID,
    owner: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get an agent by ID."""
    result = await db.execute(
        select(Agent).where(
            Agent.id == str(agent_id),
            Agent.owner_id == owner.id,
            Agent.organization_id == owner.organization_id,
        )
    )
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Agent not found")
    return agent
