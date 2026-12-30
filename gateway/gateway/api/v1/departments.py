"""Department and team routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from gateway.api.deps import get_admin, get_db, tenant_record
from gateway.models import Agent, User
from gateway.models.department import Department
from gateway.models.department_agent import DepartmentAgent
from gateway.models.team import Team
from gateway.schemas.department import (
    DepartmentAgentCreate,
    DepartmentAgentResponse,
    DepartmentCreate,
    DepartmentResponse,
    TeamCreate,
    TeamResponse,
)

router = APIRouter()


# --- Departments ---


@router.post("/", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
async def create_department(
    dept_in: DepartmentCreate,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new department within an organization."""
    if dept_in.organization_id != admin.organization_id:
        raise HTTPException(403, "Organization mismatch")
    if dept_in.manager_agent_id:
        await tenant_record(db, Agent, dept_in.manager_agent_id, admin.organization_id)
    dept = Department(
        name=dept_in.name,
        organization_id=dept_in.organization_id,
        manager_agent_id=dept_in.manager_agent_id,
    )
    db.add(dept)
    await db.commit()
    await db.refresh(dept)
    return dept


@router.get("/{dept_id}", response_model=DepartmentResponse)
async def get_department(
    dept_id: str,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get a department by ID."""
    return await tenant_record(db, Department, dept_id, admin.organization_id)


@router.get("/organizations/{org_id}", response_model=list[DepartmentResponse])
async def list_departments(
    org_id: str,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    """List departments for an organization."""
    result = await db.execute(
        select(Department).where(
            Department.organization_id == org_id,
            Department.organization_id == admin.organization_id,
        )
    )
    return result.scalars().all()


# --- Teams ---


@router.post("/teams", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
async def create_team(
    team_in: TeamCreate,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new team within a department."""
    if team_in.organization_id != admin.organization_id:
        raise HTTPException(403, "Organization mismatch")
    await tenant_record(db, Department, team_in.department_id, admin.organization_id)
    team = Team(
        name=team_in.name,
        department_id=team_in.department_id,
        organization_id=team_in.organization_id,
    )
    db.add(team)
    await db.commit()
    await db.refresh(team)
    return team


@router.get("/teams/{team_id}", response_model=TeamResponse)
async def get_team(
    team_id: str,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get a team by ID."""
    return await tenant_record(db, Team, team_id, admin.organization_id)


# --- Department agent assignments ---


@router.post(
    "/assignments",
    response_model=DepartmentAgentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def assign_agent_to_department(
    assignment_in: DepartmentAgentCreate,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    """Assign an agent to a department and/or team."""
    await tenant_record(db, Agent, assignment_in.agent_id, admin.organization_id)
    if not assignment_in.department_id and not assignment_in.team_id:
        raise HTTPException(422, "Department or team required")
    if assignment_in.department_id:
        await tenant_record(db, Department, assignment_in.department_id, admin.organization_id)
    if assignment_in.team_id:
        team = await tenant_record(db, Team, assignment_in.team_id, admin.organization_id)
        if assignment_in.department_id and team.department_id != assignment_in.department_id:
            raise HTTPException(422, "Team does not belong to department")
    assignment = DepartmentAgent(
        agent_id=assignment_in.agent_id,
        department_id=assignment_in.department_id,
        team_id=assignment_in.team_id,
        role=assignment_in.role,
    )
    db.add(assignment)
    await db.commit()
    await db.refresh(assignment)
    return assignment


@router.get("/agents/{agent_id}/assignments", response_model=list[DepartmentAgentResponse])
async def list_agent_departments(
    agent_id: str,
    admin: User = Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    """List department assignments for an agent."""
    await tenant_record(db, Agent, agent_id, admin.organization_id)
    result = await db.execute(select(DepartmentAgent).where(DepartmentAgent.agent_id == agent_id))
    return result.scalars().all()
