# Contributing

Thanks for helping improve OpenStockData.

## Development setup

```bash
git clone https://github.com/Litton-Lei/OpenStockData.git
cd OpenStockData
pip install -e ".[dev]"
pytest
```

## Live tests

Most tests are offline and deterministic. Live upstream tests are opt-in:

```bash
OPENSTOCKDATA_LIVE=1 PYTHONPATH=src pytest -q tests/test_live_endpoints.py
```

Please keep live tests tolerant of upstream empty data, weekends, holidays, and network variance.

## Pull requests

- Keep changes focused.
- Add or update tests for parser and endpoint changes.
- Do not commit credentials, API keys, generated reports, caches, or downloaded PDFs.
- Prefer stable, explicit output fields over leaking raw upstream field names unless the raw payload is useful as a fallback.
