# Kubernetes workload incidents

## OOMKilled or memory pressure

Inspect pod restart count, container memory usage, recent workload changes, and the configured memory request and limit. Compare heap or runtime metrics with container memory. Roll back a recent change when evidence ties it to the incident; do not raise limits without checking node capacity.

## Readiness and liveness failures

Check probe events, startup duration, dependency readiness, and application logs around the first failed probe. A liveness probe can create restart loops when it depends on a downstream service. Confirm the probe target and timeout match expected startup behavior.
