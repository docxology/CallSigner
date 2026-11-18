# CallSigner

CallSigner derives a 128-bit value from a UUIDv7 and a secret seed in a named namespace and epoch. It renders the value as proquints, z-base-32, or a fixed experimental emoji alphabet. A selected registry maps any of the three forms to the same identity. An optional project graph supplies the record kind and typed relationships.

[Graphical abstract](manuscript/figures/graphical-abstract.png) · [Harbor project walkthrough](examples/project/README.md) · [Callsign portfolios](examples/portfolios/README.md)

## Install and try

Requires Python 3.12 or newer. Use a virtual environment and install the project with its test tools.

~~~sh
python -m pip install -e '.[dev]'
callsigner --version
callsigner registry validate examples/registry-v1.json
~~~

The Harbor Access Survey is a complete fixture with a project, its tasks, a shared checklist, and the groups responsible for the work. The walkthrough resolves a project envelope and then resolves an individual task with its document and assignment links.

## Modules and contracts

| Module | Interface | Contract |
| --- | --- | --- |
| Codec | `callsigner.codec`, `derive`, `decode`, `verify` | Exact inputs, framing, alphabets, checksums, and seed-based verification. [Protocol](docs/protocol.md) |
| Registry | `callsigner.registry`, `schema`, `registry`, `expand` | Canonical JSON, lookup, freshness, and update policy. [Registry snapshots](docs/registry-format.md) |
| Project graph | `callsigner.project`, `project schema`, `project validate`, `project resolve` | Typed records and relations selected through registry and graph digests. [Project graphs](docs/project-graph.md) |
| Validation | Independent oracles, fixtures, and tests | Byte-level known answers and installed-package checks. [Validation](docs/testing.md) |
| Manuscript | Numbered methods, analysis, and reproducible examples | PDF and offline HTML rendered with a pinned template. [Build the manuscript](docs/manuscript-build.md) |

`decode` checks canonical syntax and the public checksum. `verify` recomputes a value using a supplied seed and identity. `expand` resolves membership in a pinned registry after a freshness check. Each result has a distinct meaning. Static envelopes are replayable, and applications own any counterparty authentication, access control, or trusted digest distribution. See [design and assurance](docs/design-decisions.md).

## Validate

~~~sh
python scripts/generate_vectors.py --check
python scripts/generate_project_example.py --check
python -m pytest --cov --cov-branch --cov-report=term-missing
python scripts/render_manuscript.py --check
~~~

The codec uses the Python standard library, and the local registry and graph use bundled JSON schemas through `jsonschema`. The runtime works offline. See [third-party notices](THIRD_PARTY_NOTICES.md) for dependencies and attribution.
