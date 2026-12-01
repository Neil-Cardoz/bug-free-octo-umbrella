# Incident workflow

## Classification and ownership

| Priority | Trigger | First response target | Update cadence | Example |
| --- | --- | ---: | ---: | --- |
| P1 | Total outage, data/security risk, or >=50% of users affected | 30 minutes | Every 30 minutes | All checkout requests fail |
| P2 | Major degradation or 10–49% of users affected | 2 hours | Every 2 hours | Latency or errors confined to one region |
| P3 | Limited impact, workaround exists, or <10% of users affected | 8 business hours | Daily | Non-critical reporting job delay |

1. CloudWatch alarm or an operator reports a symptom.
2. The incident commander creates a Jira incident (or calls `POST /incidents`); the service assigns P1/P2/P3 consistently.
3. Acknowledge, assess blast radius, and start the incident timeline.
4. Mitigate first (rollback, scale, feature flag, or fail over), then investigate root cause.
5. Resolve only after error rate, latency, availability, and resource signals stay normal through the agreed observation window.
6. Close with a blameless post-incident review for P1/P2 or recurring P3 incidents.

## Investigation checklist

- Start with the Grafana health view: availability, p95 latency, 5xx rate, request volume, and open incident count.
- Correlate the alarm timestamp with ECS task restarts, ALB target health, CloudWatch application logs, deployments, and upstream dependencies.
- Record a tested root cause, not just a symptom. Include the trigger, customer impact, timeline, mitigation, permanent fix, and prevention owner/due date.
- Link the review and evidence to the Jira incident. This makes mean-time-to-acknowledge and mean-time-to-resolve reportable from Jira.

