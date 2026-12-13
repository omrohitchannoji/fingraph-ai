# Local API readiness checkpoint

Evidence endpoints return JSON 503 when the canonical ledger or derived projection cannot
refresh. `/api/health` remains a liveness endpoint; `/api/status` indicates readiness.
Requests do not silently receive an old graph when refresh fails. A subsequent request
attempts refresh again. Failed ingestion projection rebuilds retain the existing
`pending_rebuild` response because accepted ledger writes remain durable.

Startup and projection failures log exception type only; connection strings, SQL parameters
and memo values are not included by these new log statements. Detailed diagnostics should
be collected privately when investigating a failure.

Verification: 26 API/core/import checks passed on 13 December 2026. HTTP contract tests use
FastAPI TestClient with injected dependencies (no actual database outage and no AWS calls).
They cover safe failure JSON, liveness, auth rejection including non-ASCII header bytes,
invalid input and semaphore release after a failed investigation. The service-level test
checks that refresh errors prevent stale snapshot returns. This is not a load test.

The frontend production build passes with FinGraph AI branding. Vite still reports a large
JavaScript bundle warning (about 687 kB before compression); bundle splitting and browser
verification of this branding change remain separate release work.

AWS preflight: `python -m scripts.check_aws --verify-identity` verified the existing identity
without displaying identifiers or secrets. Region is currently us-east-1; no model is
configured. User deferred model, inference budget and paid testing. STS success does not
prove Bedrock permissions, model availability, quota or inference capability.
