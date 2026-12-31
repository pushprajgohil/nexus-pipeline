# HTTP service errors

## Elevated 5xx responses

Group errors by route, upstream, and deployment revision. Check dependency health, saturation, recent deploys, and request traces. If a rollback is considered, follow the service's change procedure and validate the error rate afterward.

## Request timeouts

Compare application, proxy, and upstream timeout settings with observed latency. Check queue depth, connection pool waits, DNS, and dependency response time. Preserve request identifiers and a narrow time window for escalation.
