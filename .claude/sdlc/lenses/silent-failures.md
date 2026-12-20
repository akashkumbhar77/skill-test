# Lens: silent failures

The worst bugs here don't crash; they quietly do the wrong thing. Look for:
- `catch` blocks that are empty, only log, or return `null`/`[]`/a default so the caller can't tell it failed.
- `.catch(() => fallback)` or `?? default` on a result that can legitimately fail: the fallback hides the failure.
- Errors rethrown without the original (`throw new Error("failed")` drops cause and stack). Use `{ cause }`.
- Async work started without `await` or a `.catch` (unhandled rejection), unless it's clearly fire-and-forget (`void`, comment).
- Multi-step writes (sale + ledger + outbox, debit + credit) not wrapped in one transaction, or a transaction that
  catches and continues instead of rolling back.
- Retries without idempotency: a retried request can apply its effect twice. Check for an idempotency key or a unique constraint.
- Network/file/db calls with no timeout, and partial results treated as complete (paging stopped early, truncated reads).
- A "success" response or status written before the work actually committed.
Evidence for a finding = the failing input/state and what the user or data ends up seeing.
