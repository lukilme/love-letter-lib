.PHONY: test test-cov test-ingestion

test:
	uv run --extra test pytest

test-cov:
	uv run --extra test pytest --cov --cov-report=term-missing

test-ingestion:
	uv run --extra test pytest tests/ingestion