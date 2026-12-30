# Verification — CallSigner

Run these commands from a clean CallSigner checkout with Python 3.12+ and pip.

```bash
python -m pip install -c constraints.txt '.[dev]'
python scripts/check_source.py
python scripts/render_manuscript.py --check
python scripts/check_publication.py
python -m pytest tests/ -q
```

| Surface | Verified by |
| --- | --- |
| Source gate | `python scripts/check_source.py` (CI matrix 3.12–3.15) |
| Tests | `python -m pytest tests/ -q` (CI step added alongside the source gate) |
| Native manuscript | `python scripts/render_manuscript.py --check` over root `manuscript/` |
| Publication metadata | `python scripts/check_publication.py` checks software metadata separately from the published report, preferred citation and deposit |
| Standard manuscript view | `docs/manuscript/config.yaml` lists `standard_overview.md`; `references.bib` is the native bibliography |
| Versioning | Planned software CalVer across `pyproject.toml`, `callsigner.__version__`, `CITATION.cff`, and `CHANGELOG.md` |

## Expected results

All commands above should exit 0. See the [source gate](testing.md) for the
coverage threshold and the reports it writes.

The [fleet compliance audit](repository-standard.md#10-fleet-conformance-workflow)
is separate from the CallSigner source gate. Run it from a checkout of
`docxology/template_docxology_public` with `--root` pointing to the absolute
path of the CallSigner checkout. The audit script ships with that template.
