# PRD: Neon Life

**A Conway's Game of Life sandbox in Python, built by an agent team**
Status: draft v1 · Date: 2026-12-20 · "Neon Life" is a working name

## 1. Summary and goals

Neon Life is an interactive Game of Life sandbox with a dark neon look, a large pan-and-zoom world, a pattern library, custom rules and live statistics. It runs on desktop and in the browser.

It is a portfolio piece. It shows that an agent team can take a written specification to tested, working software, with a record a reviewer can check.

| Goal | Measure of success |
|---|---|
| G1 A polished, playable sandbox | All P0 requirements pass their acceptance checks |
| G2 Playable from a link | The browser build runs the demo flow (section 3) |
| G3 Credible engineering | The quality bar in section 7 is green in CI |
| G4 Visible agent process | A reviewer can trace any feature from requirement to task, test and review |

**Non-goals for v1:** touch input, in-app LLM features, packaged executables, sound, saving and loading worlds, infinite (unbounded) worlds, multi-state automata.

## 2. Users

- **Reviewer** (recruiter or engineer): has about two minutes. Opens the link or watches the GIF, then skims the repo.
- **Explorer:** draws cells, loads patterns, changes rules and watches what happens.

## 3. Demo flow (end-to-end acceptance)

1. The app opens on a preloaded, moving pattern.
2. The user pans and zooms.
3. The user pauses, draws cells, and resumes.
4. The user places a Gosper glider gun from the library.
5. The user switches the rule to HighLife.
6. The population graph and age colors update throughout.

## 4. Functional requirements

Priority: P0 must ship, P1 should ship.

### 4.1 Simulation engine

| ID | P | Requirement | Acceptance check |
|---|---|---|---|
| FR-01 | P0 | Apply a B/S rule over the 8-cell neighborhood; default B3/S23 | Block stays still; blinker has period 2; glider moves (+1,+1) every 4 generations |
| FR-02 | P0 | Toroidal world, default 1000x1000 desktop; size is configurable | A glider leaving one edge reappears on the opposite edge, corners included |
| FR-03 | P0 | Engine has no pygame dependency and sits behind a `Engine` interface (step, get/set cells, clear, population, generation) | Engine tests run with pygame not imported; one contract test suite runs against every backend |
| FR-04 | P0 | Track each live cell's age in generations, capped at 255 | A newborn has age 1; a surviving cell increments; a dead cell is 0 |
| FR-05 | P0 | Seeded random fill at a chosen density | The same seed, size and density give an identical grid |

### 4.2 Rules

| ID | P | Requirement | Acceptance check |
|---|---|---|---|
| FR-10 | P0 | Parse B/S notation (`B36/S23`), case-insensitive, digits 0 to 8 | Valid strings round-trip; `B9/S23` (digit 9), `B33/S23` (digit 3 repeated) and `3/23/1` (no B/S prefixes) are rejected with a message naming the problem |
| FR-11 | P0 | Presets: Life, HighLife (B36/S23), Seeds (B2/S), Day & Night (B3678/S34678) | Selecting a preset changes the next generation accordingly |
| FR-13 | P0 | Choose a preset from a toolbar picker, or cycle presets with `[` and `]` | Each preset is reachable by key; the shown rule matches the engine's rule |
| FR-12 | P1 | Type a custom rule in the UI | An invalid rule shows an error and keeps the previous rule |

### 4.3 View and rendering

| ID | P | Requirement | Acceptance check |
|---|---|---|---|
| FR-20 | P0 | Pan by right-drag or arrow keys | Screen-to-cell conversion is correct after any pan |
| FR-21 | P0 | Zoom with the wheel around the cursor, 1 to 40 px per cell | The cell under the cursor stays under it while zooming |
| FR-22 | P0 | Draw only the visible part of the world | Render time depends on window size, not world size (benchmark) |
| FR-23 | P0 | Dark neon theme; color follows cell age | A documented age-to-color palette, tested as a pure function |
| FR-24 | P1 | Glow effect at 4 px per cell and above, can be toggled | Glow off and on both render; glow never changes simulation state |
| FR-25 | P1 | Grid lines at high zoom | Shown only at 8 px per cell and above |

The minimum zoom is 1 px per cell. The whole world may not fit in the window; v1 does not downsample, so the user pans.

### 4.4 Controls and editing

| ID | P | Requirement | Acceptance check |
|---|---|---|---|
| FR-30 | P0 | Play/pause (Space), single step (N), clear (C), random fill (R) | Each key has the stated effect on engine state |
| FR-31 | P0 | Speed from 1 to 60 gen/s, independent of frame rate (`+` / `-`) | With a fake clock, the number of steps matches the set speed |
| FR-32 | P0 | Left-drag paints; starting the drag on a live cell erases | A fast drag leaves a continuous line with no gaps |
| FR-33 | P0 | On-screen toolbar and a help overlay (H) listing all controls | Every keyboard action is listed |
| FR-34 | P0 | Start running, with a Gosper gun preloaded and centered in view | A new app state has a population above 0, is unpaused, and its cells change on step |

### 4.5 Pattern library

| ID | P | Requirement | Acceptance check |
|---|---|---|---|
| FR-40 | P0 | Built-in patterns: block, blinker, toad, beacon, pulsar, pentadecathlon, glider, lightweight spaceship, Gosper gun, R-pentomino, acorn | Oscillators and spaceships match their known period and displacement |
| FR-41 | P0 | Pick a pattern, preview it at the cursor, rotate (Q/E), flip (F), click to place | Four rotations or two flips return the original |
| FR-42 | P0 | RLE parser supporting header, comments, run counts and rule field | Fixtures parse to expected cells; malformed input gives a clear error and leaves the world unchanged |
| FR-43 | P1 | Import `.rle` files: a path or drag-and-drop on desktop | A valid file loads; an oversized one (larger than the world) is rejected |

Each bundled pattern file records its source and license in `neonlife/patterns/SOURCES.md`.

### 4.6 Statistics

| ID | P | Requirement | Acceptance check |
|---|---|---|---|
| FR-50 | P0 | Show generation, population, rule, speed, actual gen/s and FPS | Values match engine state |
| FR-51 | P1 | Population graph of the last 500 generations | History is bounded and resets on clear |

## 5. Performance

Measured on one reference machine, named in the README. World is 25% random fill, fixed seed.

| ID | Target | How it is measured |
|---|---|---|
| NFR-01 | Desktop engine: at least 30 gen/s at 1000x1000, age tracking included | Headless benchmark, no rendering |
| NFR-02 | Desktop app: at least 30 gen/s while rendering at 30 FPS or better | 1280x720 window, 4 px per cell, glow on |
| NFR-03 | Input stays responsive | UI frame under 50 ms at the 95th percentile |
| NFR-04 | Browser: about 500x500, gen/s target set by the F-00 spike | Current Chrome (human-verified) |
| NFR-05 | Browser build reaches first frame in under 15 s on broadband | Human-verified |

Absolute thresholds run in `make bench`, not in the gate, because shared runners are noisy. CI only flags large regressions.

## 6. Architecture

```
main.py            async entry point, shared by desktop and browser
neonlife/
  engine/          Engine interface and backends (NumPy first)
  rules.py         B/S parsing and presets
  rle.py           RLE parsing
  patterns/        bundled patterns
  camera.py        pan/zoom math (pure)
  clock.py         fixed-timestep scheduling (pure)
  render.py        pygame-ce drawing
  input.py         events to commands
  ui.py            toolbar, overlay, graph
tests/  benchmarks/
```

- **Stack:** Python, pygame-ce, NumPy, pytest, hypothesis, ruff, mypy, pygbag.
- **Dependencies point inward:** engine, rules, RLE, camera and clock never import pygame.
- **Main loop:** `async`, yielding once per frame (`await asyncio.sleep(0)`), which pygbag is understood to require. F-00 confirms this.
- **Python version:** 3.12 or later for now. F-00 records which CPython pygbag runs, and ruff and mypy are adjusted to match.
- **No native extensions** beyond what the browser build supports (no Numba or custom C).

## 7. Quality bar

`make check` runs lint, type check and tests, and must pass before any task is done.

- `mypy --strict` and `ruff` clean.
- At least 90% coverage for engine, rules, RLE, camera and clock. Drawing code is excluded.
- Tests run headless (`SDL_VIDEODRIVER=dummy`).
- Property test: the NumPy engine agrees with a simple reference implementation on random small grids.
- CI runs `make check` and builds the browser bundle.

## 8. Agent process (portfolio evidence)

- Built with the `sdlc-agent-team` pipeline: plan, tests first, code, gate, independent review.
- The repo keeps feature plans, task files, lessons learned and the baseline under `.sdlc/`.
- Raw logs are not committed; a few short excerpts go in `docs/process/`, including at least one case where review rejected work.
- README contains: demo GIF, play link, run instructions, architecture diagram, a "How agents built this" section, and what the human decided or corrected.
- Claims about the process must match the recorded history.

## 9. Delivery plan

| Feature | Scope | Depends on | Done when |
|---|---|---|---|
| F-00 Browser spike | pygbag + pygame-ce + NumPy, 500x500 stepping, gen/s shown on screen | none | Agents: bundle builds. Human: result recorded in `docs/process/spike-results.md` |
| F-01 Engine | FR-01 to FR-05 | none | Engine tests and NFR-01 pass |
| F-02 Rules | FR-10, FR-11 | F-01 | Rule tests pass |
| F-03 Camera and rendering | FR-20 to FR-23, FR-25 | F-01 | World can be explored |
| F-04 Controls and editing | FR-30 to FR-34, FR-12, FR-13 | F-02, F-03 | Draw, run and step work |
| F-05 Patterns | FR-40 to FR-43 | F-04 | Gun can be placed |
| F-06 Stats and glow | FR-24, FR-50, FR-51 | F-04 | NFR-02 and NFR-03 pass |
| F-07 Browser release | Web build and hosting | F-00, F-05, F-06 | Bundle builds in CI; demo flow from a link is human-verified |
| F-08 Portfolio write-up | README, GIF, process excerpts | F-07 | G4 met |

**F-00 go/no-go (human-verified):** NumPy imports in the browser, and 500x500 reaches at least 15 gen/s with rendering. If not, choose between a smaller browser world, a pure-Python browser backend (only if it is measurably faster), or shipping desktop first.

## 10. Risks

| Risk | Response |
|---|---|
| NumPy fails or is slow under pygbag | F-00 runs first; engine backends are swappable |
| Glow costs too much frame time | Cached sprites, visible cells only, toggle |
| Browser lacks drag-and-drop or file paths | FR-43 is desktop only |
| Process write-up overstates agent autonomy | Record human interventions as they happen |

## 11. Open decisions

| # | Question | Current default |
|---|---|---|
| D1 | World edges | Wrap around; no dead-edge option in v1 |
| D2 | Browser gen/s target | Set after F-00 |
| D3 | Hosting | GitHub Pages |
| D4 | Project name | Neon Life |
| D5 | Reference machine | The development Mac |
