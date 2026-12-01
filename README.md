# Cloud Application Monitoring and Incident Management

Runnable FastAPI sample that exposes application latency, availability, error-rate, and resource-adjacent health signals. It includes local Docker monitoring, a Grafana SLA dashboard, Jira incident creation, a P1/P2/P3 workflow, and an AWS ECS/CloudWatch deployment template.

## Architecture

```text
Client -> ALB -> ECS/Fargate FastAPI -> CloudWatch Logs/Metrics/Alarms -> SNS -> on-call/Jira
                         |                                      
                         +-> /metrics -> Prometheus -> Grafana SLA dashboard
```

## Run locally

```powershell
Copy-Item .env.example .env
docker compose up --build
```

- API docs: http://localhost:8000/docs
- Grafana: http://localhost:3000 (`admin` / `admin`)
- Prometheus: http://localhost:9090

Generate normal traffic with `Invoke-WebRequest -Method POST http://localhost:8000/api/checkout`. Set `FAILURE_RATE=0.20` in `.env` to produce controlled 503s and see the error-rate panels respond.

Create a classified incident:

```powershell
$body = @{ title = 'Checkout unavailable'; description = 'ALB 5xx alarm triggered.'; affected_users_percent = 100; service_unavailable = $true } | ConvertTo-Json
Invoke-RestMethod -Method Post http://localhost:8000/incidents -ContentType 'application/json' -Body $body
```

## Jira integration

Populate `JIRA_BASE_URL`, `JIRA_EMAIL`, `JIRA_API_TOKEN`, and `JIRA_PROJECT_KEY` in `.env`. The API creates a Jira Cloud issue only when all three credential values are present. Ensure the configured project has an issue type named `Incident`; otherwise change `app/integrations.py` to use the project’s available type.

## Vercel deployment

Vercel detects the FastAPI app at `app/main.py`; the root URL redirects to the interactive API documentation. Configure optional Jira credentials in the Vercel project environment. Vercel runs the API as a serverless function: incidents and Prometheus counters are held in process memory and are not durable or shared between instances. The Docker monitoring stack, ECS service, CloudWatch alarms, and Grafana are separate resources and are not deployed by Vercel. Use durable storage and an external metrics collector before relying on this for operations.

## AWS deployment

1. Build and push the image to ECR.
2. Deploy `infra/cloudformation.yml`, passing `ImageUri`, `VpcId`, `PublicSubnets`, and a security group that allows HTTP 80 to the ALB and port 8000 from that ALB to tasks.
3. Subscribe the on-call endpoint to the emitted `IncidentTopicArn` output.
4. Use the `CloudWatchDashboard` output for production health. Grant Grafana’s AWS identity read-only CloudWatch access to add the same metrics as production panels.

The template uses CloudWatch alarms for API 5xx errors, failed task availability, and p95 ALB target latency. It sends all alarm actions to the SNS incident topic. See `docs/incident-workflow.md` and `docs/post-incident-template.md` for the operational workflow and investigation record.

## Verification

```powershell
python -m compileall app
docker compose config
```

