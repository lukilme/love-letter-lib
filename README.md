# Love Letter Library

## Dependencies

- numpy
- matplotlib
- pandas

## Tests

Install the test dependencies and run the complete suite with:

```sh
uv sync --extra test
uv run --extra test pytest
```

Use `make test` for the full suite, `make test-ingestion` for ingestion tests,
or `make test-cov` to run the suite with coverage reporting.
