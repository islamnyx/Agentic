"""Pydantic schemas for departments and teams."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


# Department schemas
class DepartmentCreate(BaseModel):
    name: str
    organization_id: str
    manager_agent_id: str | None = None


class DepartmentUpdate(BaseModel):
    name: str | None = None
    manager_agent_id: str | None = None


class DepartmentResponse(BaseModel):
    id: UUID
    name: str
    organization_id: UUID
    manager_agent_id: UUID | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Team schemas
class TeamCreate(BaseModel):
    name: str
    department_id: str
    organization_id: str


class TeamResponse(BaseModel):
    id: UUID
    name: str
    department_id: UUID
    organization_id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Department agent assignment schemas
class DepartmentAgentCreate(BaseModel):
    agent_id: str
    department_id: str | None = None
    team_id: str | None = None
    role: str = "specialist"


class DepartmentAgentResponse(BaseModel):
    id: UUID
    agent_id: UUID
    department_id: UUID | None
    team_id: UUID | None
    role: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
