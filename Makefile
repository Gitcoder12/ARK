.PHONY: install test smoke lint check ui run clean

install:
	pip install -e ".[dev]"

test:
	pytest tests -v --strict-markers

smoke:
	ark smoke

lint:
	ruff check src tests pages examples scripts app.py arkworld.py

check: lint test smoke

ui:
	streamlit run arkworld.py

run:
	python -m ark.experiments.runner --episodes 20

clean:
	rm -rf .pytest_cache .ruff_cache dist build *.egg-info
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
