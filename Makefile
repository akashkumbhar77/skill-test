PY ?= .venv/bin/python
export SDL_VIDEODRIVER = dummy

.PHONY: setup check test-one

setup:
	python3 -m venv .venv
	.venv/bin/pip install -e '.[dev]'

check:
	$(PY) -m ruff check .
	$(PY) -m mypy
	$(PY) -m pytest -q --cov --cov-report=term-missing

test-one:
	$(PY) -m pytest -q $(T)
