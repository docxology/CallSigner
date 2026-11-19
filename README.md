# CallSigner

CallSigner derives a 128-bit value from a UUIDv7 and a secret seed in a named namespace and epoch. It renders the value as proquints, z-base-32, or a fixed experimental emoji alphabet. A selected registry resolves any of the three forms to the same identity. A selected project graph adds typed records and relationships. A portfolio export compares chosen envelopes across several snapshot pairs and emits structured JSON alongside a hashable PNG.

[Graphical abstract](manuscript/figures/graphical-abstract.png) · [Harbor project](examples/project/README.md) · [Callsign portfolios](examples/portfolios/README.md) · [Worked exports](examples/supplement/README.md)

## Install and try

Requires Python 3.12 or later. From a source checkout or unpacked source distribution, create a virtual environment and install the package. Use the Python 3.12 or later interpreter available on your system.

~~~sh
python -m venv .venv
. .venv/bin/activate
python -m pip install .
callsigner --version
callsigner decode cs1:harbor:7:b:trbp43qh6amskji5s6nqb6zwph:a55hh2
callsigner registry validate examples/registry-v1.json
~~~

The Harbor walkthrough resolves a project envelope and one task with its document and assignment links. The portfolio replay distinguishes a typed result, a registry binding without a graph record, and a registry miss. The worked exports produce a separate JSON and PNG pair for each small case. Their published fixture pins and fixed UTC times make the results reproducible. Follow the [publication portfolio audit](docs/portfolio-export.md#export-and-audit-a-publication-portfolio) to compare a complete project roster, trace task dependencies and document credits, and verify both output files.

## Interfaces and contracts

| Layer | Entry point | Contract |
| --- | --- | --- |
| Codec | `derive`, `decode`, `verify` | Exact derivation inputs, canonical envelopes, surfaces, and checksums. [Protocol](docs/protocol.md) |
| Registry | `schema`, `registry`, `expand` | Canonical bytes, local membership, freshness, and update policy. [Registry snapshots](docs/registry-format.md) |
| Project graph | `project schema`, `project validate`, `project resolve` | Typed records and relationships under registry and graph pins. [Project graphs](docs/project-graph.md) |
| Portfolio export | `portfolio export` | Ordered rows and columns, structured results, deterministic PNG, and SHA-256. [Export contract](docs/portfolio-export.md) |
| Reference | Console command and Python package | [Command reference](docs/cli.md) · [Python API](docs/python-api.md) |
| Development | Tests, independent oracles, packaging, and rendering | [Validation and packaging](docs/testing.md) · [Manuscript build](docs/manuscript-build.md) |

The codec uses Python's standard library. Registry and graph validation use bundled JSON Schemas through `jsonschema`. Export uses the same offline lookup pipeline. A checksum supports transcription checks. Keyed derivation checks a static match with the supplied seed. Registry and graph lookups establish membership in selected local data. Static envelopes are replayable. The application chooses the pins, controls access, and authenticates counterparties. [Design and assurance](docs/design-decisions.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)
