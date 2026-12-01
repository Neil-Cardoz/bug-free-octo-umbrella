from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest

REQUESTS = Counter(
    "api_requests_total", "HTTP requests", ["method", "path", "status"]
)
LATENCY = Histogram(
    "api_request_duration_seconds",
    "HTTP request latency",
    ["method", "path"],
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5),
)
IN_FLIGHT = Gauge("api_requests_in_flight", "Requests currently executing")
INCIDENTS = Counter(
    "incidents_created_total", "Incidents created", ["severity"]
)


def render_metrics() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST

