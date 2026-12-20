# Needs a human

## F-00-T02 is blocked: `docs/` is owned by root (action needed)
- **Question:** `docs/` and everything in it belongs to root, but agents run as `admin`, so they cannot create
  `docs/process/spike-results.md`. May ownership be given to `admin`?
- **Options:** (a) run `sudo chown -R admin:admin /home/admin/skill-test/docs`; (b) if `docs/` is meant to stay
  read-only, run `sudo install -d -o admin -g admin /home/admin/skill-test/docs/process`. Moving the form is not
  offered: PRD lines 150 and 158 put it in `docs/process/`, and `docs/PRD.md` is root-owned too.
- **Recommendation:** (a), or (b) if the PRD and architecture files are protected on purpose.
- **Then:** run `python3 scripts/run_pipeline.py resolve F-00-T02`, then `go` or `build`.
- **Waits on it:** F-00-T02, and so the F-00 review.
- Answer : a
- **Answer (2026-12-20):** (a): docs/ is now owned by admin (verified: docs/process/spike-results.md exists, admin:admin).

## F-00: browser go/no-go (human-verified, after F-00-T02)
- **Question:** does NumPy import in the browser, and does 500x500 reach at least 15 gen/s with rendering?
- **How:** follow `docs/process/spike-results.md` in current Chrome and record the numbers there.
- **Waits on it:** no F-00 task. F-07 (browser release) depends on it.

## F-00: if the answer is no-go
- **Question:** what replaces the planned 500x500 NumPy browser build?
- **Options:** (a) smaller browser world; (b) pure-Python browser backend, only if measurably faster;
  (c) ship desktop first.
- **Recommendation:** if NumPy imports but is slow, (a). If NumPy does not import, (c), then measure (b) later.
- **Waits on it:** no F-00 task. F-07.
- **Answer (2026-12-20):** If no-go: NumPy imports but slow -> smaller browser world; NumPy does not import -> ship desktop first, measure a pure-Python backend later.

## D2: browser gen/s target (NFR-04)
- **Question:** what gen/s target does the browser build commit to?
- **Options:** (a) 15, the go/no-go floor; (b) a higher value chosen from the spike's measurement.
- **Recommendation:** (b), about 80% of the measured gen/s, never below 15, to leave room for UI and stats.
- **Waits on it:** no F-00 task. F-07 acceptance.
- **Answer (2026-12-20):** Target about 80% of the spike's measured gen/s, never below 15.

## `[tool.pyright]` in `pyproject.toml`: did you add it?
- **Question:** commit 068004b added `[tool.pyright]` (`venvPath`, `venv`). No task asks for it. Did you add it for
  your editor?
- **Options:** (a) keep it; (b) remove it in a separate change.
- **Recommendation:** (a) if you added it, otherwise (b).
- **Waits on it:** nothing.
- **Answer (2026-12-20):** Keep [tool.pyright].
