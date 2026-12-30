# API index — CallSigner

The maintained Python reference is [`../python-api.md`](../python-api.md) and
the CLI/protocol references are [`../cli.md`](../cli.md) and
[`../protocol.md`](../protocol.md).

| Layer | Entry points / modules | Contract docs |
| --- | --- | --- |
| Codec | `callsigner.codec` (`derive`, `decode`, `verify`); CLI `derive`, `decode`, `verify` | `docs/protocol.md`, `docs/lookup-invariants.md` |
| Registry | `callsigner.registry` (`Registry.from_json`, `check_freshness`, `expand`); CLI `schema`, `registry`, `expand` | `docs/registry-format.md` |
| Project graph | `callsigner.project`; CLI `project schema`, `project canonicalize`, `project validate`, `project resolve` | `docs/project-graph.md` |
| Portfolio exports | `callsigner.portfolio`; CLI `portfolio export`, `portfolio verify` — JSON export plus deterministic PNG, digest verification | `docs/portfolio-export.md`, `docs/design-decisions.md` |
| Package | `callsigner` (see [software version](../../pyproject.toml)), `callsigner.cli:main` console entry point | `pyproject.toml`, `docs/python-api.md` |

See [`README.md`](README.md) for the API documentation layout.
