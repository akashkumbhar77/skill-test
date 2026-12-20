# Lens: API and contracts

- Request validation at the boundary; clear 4xx for bad input vs 5xx for server faults; consistent error shape with the
  rest of the API.
- Response shape matches the task's interface exactly; no internal fields leaked; backward compatible if clients exist
  (no renamed/removed fields without a version).
- Idempotency for state-changing calls that clients may retry (POST with idempotency key, or naturally idempotent PUT).
- Pagination, filtering and sorting consistent with existing endpoints; list endpoints bounded.
- Auth and scope checks applied (see security lens); rate limits where the endpoint can be abused.
- IPC/desktop bridges: only whitelisted channels exposed; arguments validated in the main process.
