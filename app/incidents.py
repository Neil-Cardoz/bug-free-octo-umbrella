from datetime import UTC, datetime
from uuid import uuid4

from .metrics import INCIDENTS
from .models import Incident, IncidentRequest, Severity

SLA_MINUTES = {Severity.P1: 30, Severity.P2: 120, Severity.P3: 480}


def classify(request: IncidentRequest) -> Severity:
    if request.service_unavailable or request.data_loss_or_security_risk or request.affected_users_percent >= 50:
        return Severity.P1
    if request.affected_users_percent >= 10:
        return Severity.P2
    return Severity.P3


def create_incident(request: IncidentRequest, jira_key: str | None = None) -> Incident:
    severity = classify(request)
    INCIDENTS.labels(severity=severity.value).inc()
    return Incident(
        id=f"inc-{uuid4().hex[:8]}",
        severity=severity,
        title=request.title,
        description=request.description,
        created_at=datetime.now(UTC),
        jira_key=jira_key,
        sla_target_minutes=SLA_MINUTES[severity],
    )

