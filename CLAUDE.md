# Project: Neon Life

A Conway's Game of Life sandbox (desktop and browser). Every agent reads this file, so keep it short and stable.

## Stack
- Python 3.12+ (target 3.12; local venv is 3.14), pygame-ce, NumPy; pytest, hypothesis, ruff, mypy; pygbag for the browser (from F-00). No database.
- Layout: `main.py` (async entry), package `neonlife/`, tests in `tests/`, benchmarks in `benchmarks/`. Module table: `docs/ARCHITECTURE.md`.

## Commands
- `make check` — ruff + mypy --strict + pytest with 90% coverage. This is THE gate. It must pass before anything is reviewed.
- `make test-one T=<path>` — run one test file
- `make setup` — create `.venv` and install dependencies (new dependencies go in `pyproject.toml`)
- Extra checks, not in the gate, run by the team lead per feature once they exist: `make bench` (F-01 adds it), pygbag bundle build (F-00 adds it).

## Conventions
- Logic (engine, rules, RLE, camera, clock) is pure and unit tested; pygame code stays in render, input, ui and main.
- Errors from parsing and loading name the problem and leave the world unchanged.
- No new dependencies without a line in the task file saying why.

## Engineering rules (every agent)
- Simplest thing that meets the spec: no speculative features, options, layers or abstractions used only once.
- Change only what the task needs. Don't reformat, rename or "tidy" other code; mention problems you notice instead.
- Don't guess. If the spec is ambiguous or contradicts the code, stop and say what is unclear.
- Not done until checked: run the relevant tests, and re-read your diff against the task before you report.
- Third-party library APIs change: when unsure of one, check current docs (`ctx7 docs`, see below) instead of recalling.

## Project rules
- `engine/`, `rules.py`, `rle.py`, `camera.py`, `clock.py` never import pygame.
- No native extensions beyond what the browser build supports (no Numba, no custom C).
- `mypy --strict` and ruff clean; tests run headless (`SDL_VIDEODRIVER=dummy`).
- Performance thresholds (NFRs) live in `make bench`, never in the gate.
- Each bundled pattern records source and license in `neonlife/patterns/SOURCES.md`.
- "Human-verified" items in the PRD are never marked passed by an agent; put them in `.sdlc/HUMAN.md`.
- Don't commit raw logs. Record human interventions as they happen; process claims must match recorded history.

## Workflow
- Requirements index: `docs/prd/INDEX.md` (points into `docs/PRD.md`). Architecture: `docs/ARCHITECTURE.md`.
- Plans and task files live in `.sdlc/`. Do not edit another task's files.
- Test files are written by `sdlc-test-author` and must never be edited by a coder.
- Library docs: if `ctx7` is installed, `ctx7 library <name> "<question>"` finds the library ID, then
  `ctx7 docs <libraryId> "<question>"` returns current docs. Use it for version-specific APIs, not for basics.
- Review lenses: `.claude/sdlc/lenses/` (checklists the verifier opens by area; coders may read them too).
- Lessons: `.sdlc/LESSONS.md` holds rules learned from earlier reviews. Coders follow them; verifiers check them.
- Navigation: prefer the `LSP` tool (goToDefinition, findReferences) over reading whole files. If `graphify-out/`
  exists, `graphify query|def|callers|importers` answers structure questions; it may lag the code by one task.
