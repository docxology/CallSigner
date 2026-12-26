# Testing

Tests live under `tests/` and run with:

```bash
python -m pytest tests/ -q
```

CI in `.github/workflows/` invokes the test suite. Keep tests deterministic,
offline, and based on real files or crafted temporary fixtures.
