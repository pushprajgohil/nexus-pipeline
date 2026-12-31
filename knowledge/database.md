# Database connection failures

## Connection refused or reset

Check database availability, endpoint and port, DNS resolution, network policies, and connection pool saturation. Compare the first failure time with database restarts or network changes. Avoid repeatedly increasing retry counts before confirming the database is healthy.

## Query timeouts

Check database CPU, storage latency, lock waits, slow query logs, and connection pool wait time. Identify whether the timeout is isolated to a query or affects all requests. Use traces and query plans before changing timeout thresholds.
