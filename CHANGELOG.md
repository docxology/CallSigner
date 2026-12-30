# CallSigner release notes

## [Unreleased]

## [2026.12.30] (planned)

- Adopt calendar versions for development builds. The published 1.0.1
  paper retains its own version and DOI. Registry formats and protocol
  versions are unchanged.

- Reject non-string namespace and key identifiers in experimental signed
  statements as `malformed` before any trust-anchor lookup.
- Align CodeMeta with the package version, MIT license and description, and
  distinguish the local verification commands from the separate fleet audit.

## 1.0.1

The distribution, `callsigner.__version__`, and `callsigner --version` report
`1.0.1`. The Python API, CLI, `cs1` derivation and envelope, snapshot schema
versions, and portfolio profiles are unchanged from 1.0.0, so no migration is
needed. This edition revises the paper, its figures, and its release metadata.

- Every number in the manuscript prose comes from its source: fixtures,
  receipts, package constants, schemas, the audited claim ledger, or declared
  example inputs. Counts the prose spells out as words follow their sources
  too. `scripts/generate_manuscript.py --check` refuses a number typed into a
  template or a value module.
- The lookup supplement gives the exact size of the fast-admission
  counterexample search, the largest registry the capacity measurement
  admitted, and the dataset sizes of the cited learned-index evaluations,
  where it previously gave approximate magnitudes.
- The portfolio PNG renderer names its minimum width and column width as
  module constants, so the manuscript reads its layout rule from the package.
  The rendered images are unchanged.
- The lookup supplement states that every key population is synthetic, names
  the generator, and explains how to regenerate the keys and compare them with
  the digests the measurement receipt records.
- The cover and the abstract, handoff, verification, and case plates are laid
  out for the DejaVu fonts their SVGs request and rasterized with them. The
  [figure guide](docs/figures/README.md) records the toolchain.
- The registry chapter's graph-resolution and citation-evidence subsections
  carry the callsigns RESOLVE and CITATION, and the heading index pins them.
- [`constraints.txt`](constraints.txt) pins the package versions that qualified
  the source gates on CPython 3.12 through 3.15. The
  [publication guide](docs/publication/README.md) records the Template commit
  and PDF digest of the 1.0.0 edition.
- The Zenodo description is the manuscript abstract, and
  `scripts/check_publication.py` refuses any difference.
- The paper and documentation use American spelling throughout.
- The 1.0.1 paper edition is dated 2026-12-07. Its cover and the manuscript
  entry of `CITATION.cff` carry the version DOI
  [10.5281/zenodo.24955337](https://doi.org/10.5281/zenodo.24955337).

The 1.0.1 paper edition is published on Zenodo under the version DOI
[10.5281/zenodo.24955337](https://doi.org/10.5281/zenodo.24955337).
The concept DOI [10.5281/zenodo.24908939](https://doi.org/10.5281/zenodo.24908939)
always resolves to the latest version. The record holds the PDF rendered from
the `v1.0.1` tag and its `SHA256SUMS` manifest. The
[GitHub release](https://github.com/docxology/CallSigner/releases/tag/v1.0.1)
carries the same two files.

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
