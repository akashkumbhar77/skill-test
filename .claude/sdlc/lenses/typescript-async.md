# Lens: TypeScript and async

- Promises: every promise is awaited, returned, or explicitly detached with `void` and its own `.catch`.
- `Promise.all` where one failure should not lose the others → `Promise.allSettled`; parallel writes that must be ordered aren't run in parallel.
- No `any`/`as` casts that hide a real type mismatch at a boundary (parsed JSON, IPC, DB rows): parse with a schema instead.
- Narrowing: optional values checked before use; exhaustive `switch` over unions (`never` check) so new cases fail to compile.
- Shared types changed in one place are updated at every caller (use findReferences); no duplicate near-identical types.
- Numbers: money and quantities aren't floats; integer division/rounding is explicit and matches the spec.
- Dates: no local-time assumptions on the server; parsing is explicit about timezone.
