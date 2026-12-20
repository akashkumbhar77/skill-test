# Lens: database and migrations

- **Migrations:** new migration instead of editing an applied/frozen one; reversible or explicitly one-way; safe on
  existing rows (defaults/backfill for new NOT NULL columns); no long locks on big tables; data migrations idempotent.
- **Indexes:** every new filter/sort/join column on a large or growing table has an index; composite order matches the query.
- **Queries:** parameterized (no string-built SQL); bounded (LIMIT/pagination) on user-facing lists; no N+1 inside loops
  over unbounded data; cursor pagination uses a unique tiebreaker (e.g. `(created_at, id)`).
- **Transactions:** all writes of one business operation in one transaction; correct isolation for read-modify-write
  (or `SELECT … FOR UPDATE` / optimistic version check); no external calls (HTTP, email) inside an open transaction.
- **Integrity:** uniqueness and foreign keys enforced in the schema, not only in code; money as integer minor units or
  decimal, never float; timestamps in UTC with timezone.
- **Ledgers/append-only tables:** never updated or deleted in place; corrections are new rows.
