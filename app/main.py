import asyncio
import json
import logging
import random
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse, RedirectResponse

from .config import get_settings
from .incidents import create_incident
from .integrations import create_jira_issue, publish_cloudwatch_metric
from .metrics import IN_FLIGHT, LATENCY, REQUESTS, render_metrics
from .models import Incident, IncidentRequest

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("cloudops")
incidents: list[Incident] = []


@asynccontextmanager
async def lifespan(_: FastAPI):
    logger.info(json.dumps({"event": "service_started", "timestamp": datetime.now(UTC).isoformat()}))
    yield


app = FastAPI(title="CloudOps Checkout API", version="1.0.0", lifespan=lifespan)


@app.get("/", include_in_schema=False)
async def index() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.middleware("http")
async def instrument_request(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)
    started = time.perf_counter()
    IN_FLIGHT.inc()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        duration = time.perf_counter() - started
        IN_FLIGHT.dec()
        REQUESTS.labels(request.method, request.url.path, str(status)).inc()
        LATENCY.labels(request.method, request.url.path).observe(duration)
        logger.info(json.dumps({
            "event": "http_request", "method": request.method, "path": request.url.path,
            "status": status, "latency_ms": round(duration * 1000, 2),
        }))
        publish_cloudwatch_metric(get_settings(), "RequestCount", 1)
        if status >= 500:
            publish_cloudwatch_metric(get_settings(), "ServerError", 1)


@app.get("/health")
async def health() -> dict[str, str]:
    settings = get_settings()
    return {"status": "healthy", "service": settings.app_name, "environment": settings.environment}


@app.get("/metrics", include_in_schema=False)
async def metrics() -> Response:
    body, content_type = render_metrics()
    return Response(content=body, media_type=content_type)


@app.post("/api/checkout")
async def checkout() -> dict[str, str]:
    await asyncio.sleep(random.uniform(0.02, 0.15))
    if random.random() < get_settings().failure_rate:
        raise HTTPException(status_code=503, detail="upstream payment provider unavailable")
    return {"status": "accepted"}


@app.post("/incidents", response_model=Incident, status_code=201)
async def report_incident(request: IncidentRequest) -> Incident:
    incident = create_incident(request)
    incidents.append(incident)
    try:
        jira_key = await create_jira_issue(get_settings(), incident)
    except Exception as exc:
        logger.exception("jira_issue_create_failed")
        logger.warning("incident_recorded_without_jira", extra={"incident_id": incident.id, "error": str(exc)})
        return incident
    if jira_key:
        incident.jira_key = jira_key
    return incident


@app.get("/incidents", response_model=list[Incident])
async def list_incidents() -> list[Incident]:
    return incidents


@app.exception_handler(Exception)
async def unhandled_error(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled_error")
    return JSONResponse(status_code=500, content={"detail": "internal server error"})

