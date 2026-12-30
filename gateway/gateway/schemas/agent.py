"""Pydantic schemas for agents and auth."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


# Organization schemas
class OrganizationCreate(BaseModel):
    name: str


class OrganizationResponse(BaseModel):
    id: UUID
    name: str
    created_at: datetime

    class Config:
        from_attributes = True


# User schemas
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)
    role: str = "user"
    organization_id: UUID

    @field_validator("password")
    @classmethod
    def validate_password_size(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("Password exceeds bcrypt byte limit")
        return value


class UserResponse(BaseModel):
    id: UUID
    email: EmailStr
    role: str
    organization_id: UUID | None
    created_at: datetime

    class Config:
        from_attributes = True


# Agent schemas
class AgentCreate(BaseModel):
    name: str
    organization_id: UUID
    owner_id: UUID
    scopes: str = ""


class AgentResponse(BaseModel):
    id: UUID
    name: str
    scopes: str
    revoked_at: datetime | None
    organization_id: UUID
    owner_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


# Token schemas
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    agent_id: UUID
    session_id: str


class AgentLogin(BaseModel):
    agent_id: UUID
    session_id: str | None = Field(None, min_length=1, max_length=64, pattern=r"^\S+$")
