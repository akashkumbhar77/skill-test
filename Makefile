PY ?= .venv/bin/python
export SDL_VIDEODRIVER = dummy

.PHONY: setup check test-one web

setup:
	python3 -m venv .venv
	.venv/bin/pip install -e '.[dev]'

check:
	$(PY) -m ruff check .
	$(PY) -m mypy
	$(PY) -m pytest -q --cov --cov-report=term-missing

test-one:
	$(PY) -m pytest -q $(T)

web:
	rm -rf build/webapp
	mkdir -p build/webapp
	cp main.py build/webapp/
	cp -R neonlife build/webapp/
	find build/webapp -name __pycache__ -type d -prune -exec rm -rf {} +
	$(PY) -m pygbag --build build/webapp
