from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, Field


class Severity(StrEnum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"


class IncidentRequest(BaseModel):
    title: str = Field(min_length=5, max_length=140)
    description: str = Field(min_length=10)
    affected_users_percent: float = Field(ge=0, le=100)
    service_unavailable: bool = False
    data_loss_or_security_risk: bool = False


class Incident(BaseModel):
    id: str
    severity: Severity
    title: str
    description: str
    created_at: datetime
    jira_key: str | None = None
    sla_target_minutes: int

