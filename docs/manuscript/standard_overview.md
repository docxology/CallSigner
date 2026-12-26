# CallSigner — repository-standard manuscript overview

CallSigner is a Python package and command-line tool for portable record
references. A CallSigner code carries a scoped value and a transcription
checksum; the registry maps the value to a UUID and callsign, and the matching
project graph adds record type, title, and links. CallSigner is archived on
Zenodo (10.5281/zenodo.24908939; version DOI 10.5281/zenodo.24955337 for the
preferred report citation).

## Method and interfaces

- **Codec** (`callsigner.codec`; CLI `derive`, `decode`, `verify`) derives and
  checks canonical `cs1` envelopes from a UUIDv7, secret seed, namespace, and
  epoch.
- **Registry** (`callsigner.registry`; CLI `schema`, `registry`, `expand`):
  snapshot loading with expected SHA-256 digest, time policy/freshness checks,
  and local membership resolution.
- **Project graph** (`callsigner.project`; CLI `project schema|canonicalize|
  validate|resolve`): typed records and relationships under registry and graph
  pins.
- **Portfolio exports** (`callsigner.portfolio`; CLI `portfolio export|verify`):
  applies the same codes to selected registry/graph pairs, writes structured
  JSON plus a deterministic PNG, and verifies received exports against expected
  digests.

## Verification

The source gate runs the standard-library checks and test suite:

```bash
python -m pip install -c constraints.txt '.[dev]'
python scripts/check_source.py
python -m pytest tests/ -q
```

The full native manuscript (sections, figures, config, bibliography) remains
in the repository-root `manuscript/` directory and is validated with
`python scripts/render_manuscript.py --check`; this overview is the
placeholder-free section for the standalone repository-standard view.
