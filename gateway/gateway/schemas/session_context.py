"""Public schemas for trust labels and session context."""

import json
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from gateway.models.session_context import TrustLabel


class DataLabelBase(BaseModel):
    resource_type: str = Field(min_length=1, max_length=50)
    resource_id: str = Field(min_length=1, max_length=36)
    label: TrustLabel


class DataLabelCreate(DataLabelBase):
    metadata: dict[str, Any] | None = None


class StoredResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    @field_validator("metadata", "labels", "condition", mode="before", check_fields=False)
    @classmethod
    def decode_json(cls, value: Any) -> Any:
        return json.loads(value) if isinstance(value, str) else value


class DataLabelResponse(DataLabelBase, StoredResponse):
    id: UUID
    assigned_by: str
    assigned_at: datetime
    metadata: dict[str, Any] | None = Field(None, validation_alias="label_metadata")


class SessionContextUpdate(BaseModel):
    labels: list[TrustLabel] = Field(default_factory=list)
    current_label: TrustLabel | None = None
    metadata: dict[str, Any] | None = None


class SessionContextCreate(SessionContextUpdate):
    session_id: str = Field(min_length=1, max_length=64, pattern=r"^\S+$")
    agent_id: str | None = None
    organization_id: str | None = None


class SessionContextResponse(StoredResponse):
    id: UUID
    session_id: str
    agent_id: str
    organization_id: str
    labels: list[TrustLabel]
    current_label: TrustLabel
    metadata: dict[str, Any] | None = Field(None, validation_alias="session_metadata")
    created_at: datetime
    updated_at: datetime


class SessionRuleCondition(BaseModel):
    model_config = ConfigDict(extra="forbid")
    session_label: TrustLabel
    tool_category: Literal["external", "email", "web", "database"] | None = None
    action: str | None = None
    resource_type: str | None = None


class SessionAwareRuleCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None
    condition: SessionRuleCondition
    action: Literal["deny", "require_approval"] = "require_approval"
    priority: int = Field(default=100, ge=0, le=10000)
    is_active: bool = True


class SessionAwareRuleResponse(StoredResponse):
    id: UUID
    name: str
    description: str | None
    condition: dict[str, Any]
    action: str
    priority: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
