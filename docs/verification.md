# Verification — CallSigner

Run from a clean checkout with Python 3.12+ and [uv]/pip:

```bash
python -m pip install -c constraints.txt '.[dev]'
python scripts/check_source.py
python -m pytest tests/ -q
python scripts/render_manuscript.py --check
```

| Surface | Verified by |
| --- | --- |
| Source gate | `python scripts/check_source.py` (CI matrix 3.12–3.15) |
| Tests | `python -m pytest tests/ -q` (CI step added alongside the source gate) |
| Native manuscript | `python scripts/render_manuscript.py --check` over root `manuscript/` |
| Standard manuscript view | `docs/manuscript/config.yaml` lists `standard_overview.md`; `references.bib` is the native bibliography |
| Versioning | `1.0.1` across `pyproject.toml`, `callsigner.__version__`, `CITATION.cff`, and `CHANGELOG.md` |

## Expected results

All commands exit 0 and `check_compliance.py --root .` reports all required checks passed.
