.PHONY: test test-cov test-ingestion

test:
	uv run --extra test pytest

test-cov:
	uv run --extra test pytest --cov --cov-report=term-missing

test-ingestion:
	uv run --extra test pytest tests/ingestion/test_collector.py --log-cli-level=DEBUG

test-configs:
	uv run --extra test pytest tests/ingestion/test_configs.py --log-cli-level=DEBUG

test-checkpoint:
	uv run --extra test pytest tests/ingestion/test_checkpoint.py --log-cli-level=DEBUG


test-storage:
	uv run --extra test pytest tests/ingestion/test_storage.py --log-cli-level=DEBUG

test-collector:
	uv run --extra test pytest tests/ingestion/test_collector.py --log-cli-level=DEBUG