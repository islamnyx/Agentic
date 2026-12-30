"""Pydantic schemas for Company Brain knowledge items and access."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


# Knowledge item schemas
class KnowledgeItemCreate(BaseModel):
    title: str
    content: str | None = None
    category: str = "internal"
    department_id: str | None = None
    organization_id: str
    is_confidential: bool = False


class KnowledgeItemUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    category: str | None = None
    department_id: str | None = None
    is_confidential: bool | None = None


class KnowledgeItemResponse(BaseModel):
    id: UUID
    title: str
    content: str | None
    category: str
    department_id: UUID | None
    organization_id: UUID
    is_confidential: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Knowledge access (ACL) schemas
class KnowledgeAccessCreate(BaseModel):
    knowledge_item_id: str
    department_id: str | None = None
    team_id: str | None = None
    agent_id: str | None = None
    permission: str = "read"
    granted_by: str | None = None


class KnowledgeAccessResponse(BaseModel):
    id: UUID
    knowledge_item_id: UUID
    department_id: UUID | None
    team_id: UUID | None
    agent_id: UUID | None
    permission: str
    granted_by: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# Knowledge access check (used by policy engine / security)
class KnowledgeAccessCheck(BaseModel):
    agent_id: UUID
    knowledge_item_id: UUID
    permission: str = "read"

    class Config:
        arbitrary_types_allowed = True

    def has_access(self, granted: bool) -> bool:
        return granted


# Knowledge ingestion pipeline (Phase 3)
class KnowledgeAccessGrantIn(BaseModel):
    department_id: str | None = None
    team_id: str | None = None
    agent_id: str | None = None
    permission: str = "read"


class KnowledgeIngestRequest(BaseModel):
    title: str
    content: str | None = None
    category: str = "internal"
    department_id: str | None = None  # owning department
    organization_id: str
    is_confidential: bool = False
    access_grants: list[KnowledgeAccessGrantIn] = []  # ACL tags at ingest time


class KnowledgeIngestResponse(BaseModel):
    id: UUID
    title: str
    access_grants_created: int

    model_config = ConfigDict(from_attributes=True)
