"""Pydantic schemas for tools and tool invocation."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ToolCreate(BaseModel):
    name: str
    description: str | None = None
    connector_type: Literal["native", "mcp", "http", "smtp", "postgres", "playwright"] = "native"
    config: str | None = None
    is_active: bool = True


class ToolResponse(BaseModel):
    id: UUID
    name: str
    description: str | None
    connector_type: str
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ToolInvokeRequest(BaseModel):
    parameters: dict[str, Any] = {}
    lease_token: str | None = None


class ToolInvokeResponse(BaseModel):
    decision: str
    reason: str
    result: dict[str, Any] | None = None
    tool_call_id: UUID
