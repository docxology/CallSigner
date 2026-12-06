# CallSigner release notes

## 1.0.0

The distribution, `callsigner.__version__`, and `callsigner --version` report
`1.0.0`. The [Python API](docs/python-api.md) and [CLI](docs/cli.md) describe
the supported codec, registry, graph, and portfolio interfaces. CallSigner
requires Python 3.12 or newer and `jsonschema>=4.25.1,<5` for snapshot admission.
First-party CallSigner code and documentation are available under the
[MIT License](LICENSE). The wheel and source archive include the license
and [third-party notices](THIRD_PARTY_NOTICES.md).

The [paper edition](docs/manuscript-build.md) is 1.0.0. Review builds show the
UTC render date, and publication records a fixed edition date.

The 1.0.0 paper edition, dated 2026-12-06, is published on Zenodo under the
version DOI [10.5281/zenodo.24908940](https://doi.org/10.5281/zenodo.24908940).
The concept DOI [10.5281/zenodo.24908939](https://doi.org/10.5281/zenodo.24908939)
always resolves to the latest version. The record holds the PDF rendered from
the `v1.0.0` tag and its `SHA256SUMS` manifest. The
[GitHub release](https://github.com/docxology/CallSigner/releases/tag/v1.0.0)
carries the same two files.

### Migrating from 0.1.0

1. Install the 1.0.0 distribution in a Python 3.12 or newer environment and
   check `callsigner --version`. Replace any package-version or CLI-version
   checks that require the literal `0.1.0`.
2. Carry forward the existing namespace, epoch, enrolled envelopes, and
   canonical registry and graph pins. The `cs1` derivation and envelope,
   snapshot schema versions, and portfolio profiles retain their existing
   bytes and meanings. Keep control of the existing seed if you still need
   keyed derivation or verification.
3. Keep the approved portfolio specification, selected snapshots, UTC instant
   and exact output hashes together. Verify the received files with the two
   independently trusted digests, then replay into a fresh directory when you
   need to confirm the selection. Use the recorded UTC instant for historical
   replay. See [portfolio handoff](docs/portfolio-export.md#verify-a-handoff).
4. Pass canonical lowercase UUIDv7 text to `Registry.verify_mapping`. For
   string subclasses, membership compares the validated text. To distribute
   graph titles containing newly assigned Unicode characters, validate the
   snapshot with each supported Python runtime first.
