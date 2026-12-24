# Python API

CallSigner separates deterministic codec operations from snapshot validation, freshness, lookup, and export. The codec and public error types can be imported using only Python's standard library. Registry and graph modules use the installed `jsonschema` dependency and the bundled local schemas.

## Codec

Import these names from `callsigner` or `callsigner.codec`.

| API | Result |
| --- | --- |
| `derive_value(seed, canonical_id, *, namespace, epoch)` | The 16 key-derived bytes. Reserved results fail without a retry. |
| `derive(seed, canonical_id, *, namespace, epoch, surface="v")` | The checksummed envelope on the selected surface. |
| `encode(value, *, namespace, epoch, surface)` | The canonical envelope for an already selected 16-byte value. |
| `decode(code)` | A frozen `Code(namespace, epoch, surface, value)` after syntax, canonicality and checksum checks. |
| `verify(seed, canonical_id, code, *, namespace, epoch)` | A Boolean check of the derived value and expected context. |

The seed must be exactly 32 raw bytes and the value must be exactly 16 raw bytes. The codec reads string subclasses, such as string-valued enums, as their underlying characters. Decode rejects noncanonical spelling. Re-encode a decoded value with `encode(decoded.value, namespace=decoded.namespace, epoch=decoded.epoch, surface=...)` to select another canonical representation. `verify` raises for invalid trusted derivation parameters and returns false for malformed envelopes or a valid envelope with a different scope or value. These calls are pure functions of their arguments. The codec module also exposes `validate_namespace(value)`, `validate_epoch(value)`, and `validate_identity(value)` for strict input validation. The first two return the admitted value and the identity validator returns a `UUID`. [Wire and byte contract](protocol.md)

## Registry

Import `Registry`, `Identity`, `registry_schema`, `registry_format_checker`, `diff_registries`, and `validate_update` from `callsigner.registry`.

| API | Inputs and result |
| --- | --- |
| `Registry.from_json(payload, *, expected_sha256=None)` | Validates bounded UTF-8 JSON bytes or text and returns a frozen snapshot. |
| `Registry.from_dict(mapping, *, expected_sha256=None)` | Validates a mapping and isolates the snapshot from later caller mutations. |
| `registry.to_json()` | Returns canonical UTF-8 bytes without a final newline. `registry.sha256` is the digest of these exact bytes. |
| `registry.check_freshness(now)` | Requires a timezone-aware UTC `datetime` and the snapshot validity interval. Returns `None` or raises `RegistryError`. |
| `registry.expand(code)` | Validates and resolves the exact envelope to a frozen `Identity`. Invalid envelopes, wrong scope and missing values raise `RegistryError`. |
| `registry.expand_decoded(parsed)` | Resolves a `Code` with the same scope and membership checks as `expand`. Decode the envelope once to check its spelling and checksum, then pass the result to several selected snapshots. Constructing a `Code` directly validates its fields. |
| `registry.verify_mapping(canonical_id, code)` | Compares the validated canonical UUIDv7 text with the local binding. Accepts strings (including subclasses by their underlying text). Returns false for an invalid UUID, malformed or out-of-scope envelope, missing binding, or identity mismatch. |
| `diff_registries(old, new)` | Reports changes and both snapshots' identities. Requires matching namespaces. |
| `validate_update(old, new)` | Enforces update policy on this pair. Returns `None` or raises `RegistryError`. |
| `registry_schema()`, `registry_format_checker()` | An independent copy of the bundled schema and the exact registry date/time check for independent inspection. Runtime validation additionally applies semantic checks. |

`Registry.entries` is a UUID-ordered tuple. Each `Identity` exposes `canonical_id`, `callsign`, `code_value` in lowercase hexadecimal, and a sorted tuple of `tags`. Its `to_dict()` constructs a detached dictionary with a list of tags. Snapshots also expose `namespace`, `epoch`, `version`, `generated`, and `expires`. Membership checks take no clock by themselves. [Registry contract](registry-format.md)

Admission first runs a check compiled from the bundled schema that can only confirm clearly valid data. Anything it does not confirm goes to `jsonschema`, which issues every rejection, so error classes and messages are unchanged.

`callsigner.limits` defines every input ceiling once: registry bytes and entries, graph bytes, portfolio specification bytes, grid size, and seed length. The registry, graph, portfolio, and CLI modules import them. [The lookup invariants](lookup-invariants.md) give the decision table for hits, misses, wrong scope, malformed envelopes, and invalid or stale snapshots.

## Project graph

Import `ProjectGraph`, `ProjectRecord`, `ProjectRelation`, and `project_graph_schema` from `callsigner.project`.

| API | Inputs and result |
| --- | --- |
| `ProjectGraph.from_json(payload, *, registry, expected_sha256=None)` | Validates bounded UTF-8 graph bytes or text against a validated registry. An expected graph digest is optional at the API boundary. |
| `ProjectGraph.from_dict(mapping, *, registry, expected_sha256=None)` | Validates a caller-owned mapping with the same graph fields and canonical byte limit. Returns a frozen snapshot isolated from later mutations. |
| `graph.to_json()` | Returns canonical graph bytes without a final newline. `graph.sha256` identifies them and `graph.registry_sha256` identifies the bound registry. |
| `graph.record(canonical_id)` | Takes the exact canonical UUID text as a built-in `str`. Returns the matching record or raises `ProjectGraphError`. |
| `graph.resolve(code)` | Joins the registry binding to a typed record. An invalid envelope, scope mismatch, or registry miss raises `RegistryError`. A missing graph record raises `ProjectGraphError`. |
| `graph.resolve_decoded(parsed)` | Joins an already decoded envelope to a typed record via `registry.expand_decoded`, with the same scope, membership and graph lookup errors as `resolve`. |
| `graph.members(project_id)` | Returns the project's directly contained records in canonical UUID order. A missing or nonproject identifier raises `ProjectGraphError`. |
| `project_graph_schema()` | Returns an independent copy of the bundled graph schema. |

`graph.records` is a UUID-ordered tuple. The frozen record fields are `canonical_id`, `kind`, `title`, `callsign`, and `relations`. Each frozen relation has a `relation` type and `target` UUID. `ProjectRecord.to_dict()` emits graph fields, so the callsign from the registry is excluded. `ProjectRelation.to_dict()` returns a detached wire-format dictionary. Check freshness on the selected registry at the application's decision time before using library lookup. [Project graph contract](project-graph.md)

### Resolve a selected project

Run from the checkout or unpacked source archive root with CallSigner installed. The public Harbor fixture supplies the expected pins, evaluation instant, and envelope.

```python
from datetime import datetime
import json
from pathlib import Path

from callsigner import decode
from callsigner.project import ProjectGraph
from callsigner.registry import Registry

root = Path("examples/project")
fixture = json.loads((root / "codes.json").read_bytes())
registry = Registry.from_json(
    (root / "registry.json").read_bytes(), expected_sha256=fixture["registry_sha256"]
)
registry.check_freshness(datetime.fromisoformat(fixture["at"]))
graph = ProjectGraph.from_json(
    (root / "graph.json").read_bytes(), registry=registry,
    expected_sha256=fixture["graph_sha256"],
)

parsed = decode(fixture["codes"]["HARBOR"]["surfaces"]["b"])
project = graph.resolve_decoded(parsed)
assert project.callsign == "HARBOR"
assert len(graph.members(project.canonical_id)) == 6
```

The registry and graph share an exact snapshot binding. Reuse a decoded envelope across separately selected views after admitting their snapshots and checking freshness. [Harbor example](../examples/project/README.md) · [Lookup invariants](lookup-invariants.md)

## Portfolio export

Use `ExportColumn`, `ExportRow`, and `build_export` from `callsigner.portfolio` to obtain the same structured JSON and PNG bytes that the command writes. The API takes validated snapshots and a caller-supplied UTC time, with row and column labels constrained by the display profile. It returns both serializations without selecting files or writing them. [Export arguments, statuses and output bytes](portfolio-export.md)

`verify_export(metadata, png, *, expected_metadata_sha256, expected_png_sha256)` takes the exact `bytes` from both files and two lowercase SHA-256 digest strings obtained through a trusted channel. It compares both pins, checks canonical metadata, the versioned output shape, and the JSON-to-PNG binding, and returns a frozen `PortfolioReceipt` with `metadata_sha256`, `png_sha256`, `width`, `height`, `rows`, and `columns`. It checks the received file pair without reading the input specification or source snapshots. [Handoff verification](portfolio-export.md#verify-a-handoff)

## Errors and trust

`CallSignerError` extends `ValueError`. `CodeFormatError` covers invalid format and context, and `ChecksumError` specializes it. `RegistryError` covers invalid records and operations on snapshots, and `CollisionError` specializes duplicate UUID, callsign, or value admission errors. `ProjectGraphError` covers invalid graph content, binding errors, and graph lookup misses. `build_export` and `verify_export` raise `CallSignerError` or a subclass for rejected inputs. In a successful export, a scope, binding, or graph miss is a cell status.

A selected data pin is a digest comparison. Obtain it independently of the bytes whose authority you need to establish. These calls establish local results without acquiring trust anchors, managing secrets, or authenticating a live counterparty. [Design and assurance](design-decisions.md)
