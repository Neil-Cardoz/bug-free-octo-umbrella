import logging
from collections.abc import Mapping

import boto3
import httpx

from .config import Settings
from .models import Incident

logger = logging.getLogger(__name__)


def publish_cloudwatch_metric(settings: Settings, metric_name: str, value: float) -> None:
    """Best-effort metric publishing; failures never take the API down."""
    if not settings.publish_cloudwatch_metrics:
        return
    try:
        boto3.client("cloudwatch", region_name=settings.aws_region).put_metric_data(
            Namespace=settings.cloudwatch_namespace,
            MetricData=[{
                "MetricName": metric_name,
                "Value": value,
                "Unit": "Count",
                "Dimensions": [
                    {"Name": "Service", "Value": settings.app_name},
                    {"Name": "Environment", "Value": settings.environment},
                ],
            }],
        )
    except Exception:
        logger.exception("cloudwatch_metric_publish_failed", extra={"metric": metric_name})


async def create_jira_issue(settings: Settings, incident: Incident) -> str | None:
    if not all([settings.jira_base_url, settings.jira_email, settings.jira_api_token]):
        return None
    payload: Mapping[str, object] = {
        "fields": {
            "project": {"key": settings.jira_project_key},
            "summary": f"[{incident.severity}] {incident.title}",
            "description": {
                "type": "doc", "version": 1,
                "content": [{"type": "paragraph", "content": [{"type": "text", "text": incident.description}]}],
            },
            "issuetype": {"name": "Incident"},
            "labels": ["automated", incident.severity.lower()],
        }
    }
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(
            f"{settings.jira_base_url.rstrip('/')}/rest/api/3/issue",
            json=payload,
            auth=(settings.jira_email, settings.jira_api_token),
        )
        response.raise_for_status()
        return response.json().get("key")

