# Architecture

Source: PRD section 6. Items marked (assumed) may change after planning or the F-00 spike.

## Modules
| Module | Responsibility | May import pygame |
|---|---|---|
| `main.py` | Async entry point for desktop and browser | yes |
| `neonlife/engine/` | `Engine` interface; NumPy backend first | no |
| `neonlife/rules.py` | B/S parsing and presets | no |
| `neonlife/rle.py` | RLE parsing | no |
| `neonlife/patterns/` | Bundled patterns and `SOURCES.md` | no |
| `neonlife/camera.py` | Pan, zoom, screen/cell conversion | no |
| `neonlife/clock.py` | Fixed-timestep scheduling | no |
| `neonlife/render.py` | Draw the visible viewport, age colors, glow | yes |
| `neonlife/input.py` | Events to commands (assumed) | yes |
| `neonlife/ui.py` | Toolbar, help overlay, stats, graph | yes |

## Data flow
input events -> commands -> app state (engine, camera, clock) -> render. Rendering only reads state.

## Engine
- Grid of cell ages (uint8, 0 = dead), toroidal; one structure serves both life and age (assumed).
- Every backend passes the same contract tests; a simple reference implementation checks NumPy by property test.

## Loop
`async` loop: handle events, step as many generations as the clock says, draw, `await asyncio.sleep(0)`.
pygbag's need for this is not yet verified (F-00).

## Testing
Logic is pure and unit tested; 90% coverage on it. pygame runs with dummy drivers. Benchmarks live in `benchmarks/`.
