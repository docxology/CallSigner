# Using a CallSigner reference

CallSigner is a Python package and command-line tool for portable record
references. A CallSigner code carries a scoped value and a transcription
checksum. The registry maps the value to a UUID and callsign, and the matching
project graph adds record type, title, and links.

For software snapshots, cite the version
reported by `callsigner --version` and the exact Git commit. The published
paper, *Portable Record References with CallSigner*, has its own [edition
1.0.1 DOI](https://doi.org/10.5281/zenodo.24955337).

## Following a record

Start with `callsigner decode` to read the scope and value and check the
transcription checksum. A valid checksum alone cannot establish the sender's
identity. To check a derivation with a shared secret, use `callsigner verify`
with the expected scope and identifier.

To find the record, supply a registry snapshot and its independently obtained
SHA-256 digest to `callsigner expand`. The registry maps the value to its
identifier at the chosen evaluation time. To follow relationships, give
`callsigner project resolve` the matching graph and its digest as well.

For a handoff, `callsigner portfolio export` produces structured JSON and a
PNG. A recipient with the expected digests can use `callsigner portfolio verify`
to check both files.

## Verification

From a checkout with Python 3.12 or later, install the development tools,
run the source gate with coverage, then run the tests directly.

```bash
python -m pip install -c constraints.txt '.[dev]'
python scripts/check_source.py
python -m pytest tests/ -q
```

The full native manuscript (sections, figures, config, bibliography) remains
in the repository-root `manuscript/` directory. Use
`python scripts/render_manuscript.py --check` for its source preflight.
The development overview renders separately from `docs/manuscript/`.
