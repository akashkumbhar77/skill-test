# F-00 spike results: browser go/no-go

## How to run
1. `make setup`
2. `make web`
3. `.venv/bin/python -m pygbag build/webapp`
4. Open `http://localhost:8000` in current Chrome. Click the page if asked.
   It needs internet, because the runtime comes from a CDN.
5. If the screen stays blank, append `#debug` to the URL to see errors.

## Threshold
"NumPy imports and 500x500 reaches at least 15 gen/s with rendering."

## Results (human fields, leave empty until run)
- Date:
- Machine:
- Chrome version:
- NumPy imports (yes/no):
- CPython version shown:
- NumPy version shown:
- gen/s at 500x500:
- step ms:
- draw ms:
- Seconds to first frame:
- Go/no-go:
- Decision and D2 target:

## Build facts
- pygbag version: 0.9.3
- CPython the build targets: 3.12 (pygbag default)
- Bundle files in `build/webapp/build/web/webapp.apk` (`assets/` prefix):
  - `assets/main.py` (1809 bytes)
  - `assets/neonlife/__init__.py` (50 bytes)
  - `assets/neonlife/spike.py` (1762 bytes)
- Apk size: 2022 bytes. Web output also has `index.html`, `favicon.png` and `webapp.tar.gz`.
