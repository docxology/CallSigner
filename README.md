# CallSigner

CallSigner M0 provides a Python reference codec and an immutable local registry for identity, callsign, and derived-code mappings. It renders the same 128-bit value as proquints, z-base-32, or a fixed experimental emoji alphabet. A project graph can link those identities to tasks, documents, and responsible entities.

**Status:** M0 reference implementation. The [M0 protocol](docs/m0-protocol.md) defines implemented behavior and resolves contradictions in the [preserved original proposal](docs/specification-v1.0-draft.md). Encrypted vaults, signed distribution, lossy/learned compression, GUI, MCP, and authentication are later milestones.

## Install and try

Requires Python 3.12 or newer; development validation includes Python 3.15. Use a virtual environment and install the project, or use `uv sync --extra dev`.

```sh
python -m pip install -e '.[dev]'
callsigner --version
callsigner schema
callsigner registry validate examples/registry-v1.json
```

For a reproducible example, create a **public test seed**, then derive a code. This seed is deliberately known and must not be used for real identities:

```sh
python -c 'from pathlib import Path; Path("public-test.seed").write_bytes(bytes(range(32)))'
callsigner derive 01890f3e-7c00-7000-8000-000000000001 --seed-file public-test.seed --namespace demo --epoch 1 --surface v
```

`decode CODE` checks syntax and checksum. `verify ID CODE --seed-file FILE --namespace NAME --epoch N` recomputes the shared-secret derivation. `expand CODE --registry FILE --sha256 TRUSTED_DIGEST` performs pinned registry membership lookup and a freshness check. These operations have distinct authority; none authenticates a current speaker or makes a static code replay-resistant. The synthetic example registry demonstrates assigned mappings and is not an assertion of HMAC issuance.

## Read the design

- [Run the Harbor project walkthrough](examples/project/README.md)
- [Project graph contract and Python API](docs/project-graph.md)
- [Protocol and assurance boundaries](docs/m0-protocol.md)
- [Design decisions and resolved questions](docs/design-decisions.md)
- [Registry JSON Schema and semantic validation](docs/registry-format.md)
- [Testing, vectors, coverage, and benchmarks](docs/testing.md)
- [Methods manuscript and rendering via docxology/template](docs/manuscript-build.md)
- [Milestones and requirement map](docs/milestones.md)
- [Original draft, preserved verbatim](docs/specification-v1.0-draft.md)

The codec imports only the standard library. Registry validation adds `jsonschema`; its schema is bundled and uses no network references. No runtime telemetry, shell invocation, registry sync, encryption, or persistent secret store is present.

## Validate

```sh
python scripts/generate_vectors.py --check
python scripts/generate_project_example.py --check
python -m pytest --cov --cov-branch --cov-report=term-missing
python scripts/render_manuscript.py --check
```

See [testing](docs/testing.md) for the complete gate and [manuscript build](docs/manuscript-build.md) for PDF/HTML rendering and provenance. When working inside GitVault, follow its governed execution and repository-lease workflow.

## Licensing

The original draft proposes MPL-2.0 for core code and CC-BY-4.0 for registry corpora. Those choices remain proposed; no grant over third-party corpora or source materials is implied. See [third-party notices](THIRD_PARTY_NOTICES.md) for references and dependency boundaries.
