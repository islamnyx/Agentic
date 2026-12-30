"""Pydantic schemas for business metrics (Phase 5)."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DashboardMetricBase(BaseModel):
    metric_name: str
    metric_value: float
    metric_unit: str | None = None
    organization_id: str | None = None


class DashboardMetricCreate(DashboardMetricBase):
    pass


class DashboardMetricResponse(DashboardMetricBase):
    id: UUID
    recorded_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SecurityIncidentBase(BaseModel):
    incident_type: str
    severity: str
    description: str | None = None
    actor_id: str | None = None
    actor_type: str | None = None
    resource_type: str | None = None
    resource_id: str | None = None
    organization_id: str | None = None


class SecurityIncidentCreate(SecurityIncidentBase):
    pass


class SecurityIncidentResponse(SecurityIncidentBase):
    id: UUID
    detected_at: datetime
    resolved: bool
    resolved_at: datetime | None = None
    resolved_by: str | None = None

    model_config = ConfigDict(from_attributes=True)


class AgentCostBase(BaseModel):
    agent_id: str
    organization_id: str | None = None
    cost_type: str
    amount: float
    currency: str | None = "USD"


class AgentCostCreate(AgentCostBase):
    pass


class AgentCostResponse(AgentCostBase):
    id: UUID
    recorded_at: datetime

    model_config = ConfigDict(from_attributes=True)
