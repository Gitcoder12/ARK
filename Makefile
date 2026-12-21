.PHONY: install test lint format format-check docs smoke run clean

PYTHON ?= python

install:
	$(PYTHON) -m pip install -e ".[dev]"

test:
	$(PYTHON) -m pytest -q

lint:
	ruff check src tests

format:
	ruff format src tests

format-check:
	ruff format --check src tests

docs:
	$(PYTHON) -c "from pathlib import Path; files = ['README.md', 'START_HERE.md', 'docs/USER_GUIDE.md', 'docs/SUPPORTED_SURFACE.md', 'docs/RESEARCH_PROTOCOL.md']; missing = [f for f in files if not Path(f).is_file()]; print('Missing documentation:', ', '.join(missing)) if missing else print('Required documentation files present'); raise SystemExit(bool(missing))"

smoke:
	ark --help
	ark-run --help

run:
	ark run --agent goal_following --perturbation none --monitor safety --episodes 5 --seed 42

clean:
	rm -rf .pytest_cache .ruff_cache dist build *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
