# Versioning and releases

Use `YYYY.MM.DD` for a development version and append `.N` for a further
revision on the same day. The date identifies the development snapshot.
Until release, keep its [changelog](../../CHANGELOG.md) heading marked
`(planned)` and omit the software release date and DOI.

Keep the version in `pyproject.toml`, `callsigner.__version__`, the CLI,
`codemeta.json`, the top level of `CITATION.cff` and the
[development overview](../manuscript/config.yaml) in sync. Cite the exact
Git commit alongside the version. Protocol, registry and graph versions
follow their own compatibility contracts.

The [published paper](../publication/README.md) and its preferred citation
stay at edition 1.0.1 with [the version DOI](https://doi.org/10.5281/zenodo.24955337).
Its source lives in the root `manuscript/` directory. A software version
change alone leaves this edition and its deposit record untouched.

Follow the [verification guide](../verification.md) and [release checklist](../publication/README.md).
Release only with maintainer approval. Date the released changelog entry and
software citation when publication occurs. Preserve all earlier tags and DOIs.
