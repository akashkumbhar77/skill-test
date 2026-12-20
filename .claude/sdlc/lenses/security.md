# Lens: security

- **Authorization:** every new endpoint/IPC handler/action checks the caller's role and scope (tenant, branch, owner),
  server-side. Hiding a button is not authorization. Check object-level access (can user A read user B's record by ID?).
- **Input:** validated at the trust boundary with a schema (type, length, range, enum); IDs from clients never trusted
  for ownership.
- **Injection:** SQL parameterized; no shell commands built from input; no user-controlled file paths without
  normalizing and checking they stay inside an allowed directory; HTML rendered from user data is escaped/sanitized.
- **Secrets:** none in code, tests, logs, error messages or client bundles; read from env/secure storage.
- **Sessions/tokens:** expiry enforced; constant-time comparison for secrets/PINs; lockout or rate limit on guessing.
- **Data exposure:** error responses don't leak internals or other users' data; logs don't contain PII, tokens or PINs.
- **Crypto:** standard library primitives only; no custom crypto; random values for security use a CSPRNG.
