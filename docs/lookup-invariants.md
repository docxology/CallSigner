# Canonical lookup and acceleration invariants

One exact lookup decides every result. `Registry.expand_decoded` maps an admitted decoded value to one identity in one validated snapshot. `Registry.expand`, `ProjectGraph.resolve`, `ProjectGraph.resolve_decoded`, the CLI, and every portfolio cell reach it. An optional accelerator may shorten the search for that same answer. It cannot supply an answer of its own.

## Stages, preconditions, and outputs

| Stage | Precondition | Output | Reads a clock or file |
| --- | --- | --- | --- |
| Decode | A text envelope of at most 256 characters and 512 UTF-8 bytes | `Code(namespace, epoch, surface, value)` after the checksum passes | No |
| Registry admission | Raw and canonical bytes within their respective limits, valid schema and cross-entry rules, and a canonical SHA-256 matching any supplied pin | An immutable `Registry` | The loader performs a bounded read for each file input |
| Freshness | An explicit UTC instant | Nothing, or a rejection when the instant is outside `generated <= t < expires` | Uses only the instant the caller passes |
| Scope selection | A `Code` and a `Registry` | Continue when namespace and epoch are equal; otherwise reject | No |
| Registry membership | Scope matched | The `Identity` bound to the 128-bit value, or a miss | No |
| Typed join | A `ProjectGraph` bound to the registry's canonical digest | The `ProjectRecord` for the identity's UUID, or a graph miss | No |
| Editorial verification | Example-level only: pinned document bytes, a locator, a quotation, and the typed roles and edges | A citation result under one named selection | The example reads its own fixture files |

Scope is compared before membership. Two registries in different scopes may hold the same raw value, and an envelope for one never resolves in the other. Membership never consults the clock: an expired snapshot still answers, and freshness is a separate explicit check that the CLI always runs for `expand` and `project resolve`.

For envelope inputs, call `decode` before reusing a value with `expand_decoded` or `resolve_decoded`. Constructing a `Code` directly checks its fields and value. The checksum is checked by `decode` when it admits the envelope. [Codec contract](protocol.md#envelope-and-surfaces) · [Python API](python-api.md)

## Decision table

| Case | Python API | CLI | Portfolio cell | Accelerator |
| --- | --- | --- | --- | --- |
| Valid hit with a graph record | `Identity`; `ProjectRecord` | Exit 0, JSON on standard output | `typed` | May locate the value; the full 128-bit value is compared before the record is returned |
| Valid hit without a graph record | `Identity`; `ProjectGraphError` "identity is not present in this project graph" | `expand` exits 0; `project resolve` exits 2 | `registry-only` | Same as a hit |
| Valid miss in the same scope | `RegistryError` "code is not present in this registry snapshot" | Exit 2, JSON error on standard error | `absent` | May prove the miss only through a window verified to contain every member; otherwise the exact path decides |
| Wrong namespace or epoch | `RegistryError` "code namespace or epoch does not match this registry" | Exit 2 | `out-of-scope` | Not consulted |
| Malformed envelope or failed checksum | `decode` raises `CodeFormatError` or `ChecksumError`; `expand` raises `RegistryError` "code is not a valid canonical CallSigner envelope" | Exit 2 | The export fails as a whole and writes nothing | Not consulted |
| Invalid source snapshot | `RegistryError`, `CollisionError`, or `ProjectGraphError` at admission | Exit 2 | The export fails as a whole | Never built for a snapshot that was not admitted |
| Pin mismatch | `RegistryError` or `ProjectGraphError` "... does not match the trusted pin" | Exit 2 | The export fails as a whole | Not consulted |
| Stale or not-yet-valid snapshot | `check_freshness` raises `RegistryError` | Exit 2 for `expand`, `project resolve`, `project validate`, and `registry validate --at` | The export fails as a whole | Unaffected. Freshness is decided before lookup. |
| Graph bound to another registry | `ProjectGraphError` "project graph does not identify the supplied registry snapshot" | Exit 2 | The export fails as a whole | Not consulted |
| Accelerator missing, stale, damaged, or over budget | The same result or error as the exact path | Unchanged exit status and output | Unchanged cell | Records a stable reason code and a fallback count |
| Keyed verification is false | `verify` returns `False` | Exit 1 | Not applicable | Not applicable |

After command-line parsing succeeds, the CLI reports these validation and lookup errors as one JSON object on standard error, with the exception class in `error` and its text in `message`. The diagnostics above omit entry fields. Invalid command syntax produces the argument parser's usage text. [CLI reference](cli.md)

## What an alternative implementation must preserve

- The single oracle is `Registry.expand_decoded` on a validated snapshot. A candidate is compared with it on every probe, including both ends of the sorted key range and values adjacent to members.
- The public API, CLI arguments, exit statuses, and error classes and messages above.
- The conformance vectors in `vectors/codec-v1.json`.
- Canonical registry and graph bytes and their SHA-256 identifiers.
- Graph bindings: a graph names exactly one registry digest.
- Portfolio metadata bytes and PNG bytes for existing version 1 inputs.

`tests/test_lookup_core.py` checks the rejection order and the shared lookup. `tests/test_conformance.py` exercises the lookup and accelerator substitution across the Python API, the CLI, and export on the checked fixtures. The separate experiment suite checks backend parity on its test populations. [Lookup tests](../tests/test_lookup_core.py) · [Conformance tests](../tests/test_conformance.py) · [Experiment tests](../tests/test_lookup_experiments.py)

## Where an accelerator may participate

An accelerator is admitted per snapshot, after that snapshot is validated, and only between scope selection and the final equality check. [The sidecar format](research/sidecar-format.md) defines the binding and the checks. It takes no part in decoding, admission, freshness, scope, the typed join, or editorial verification, and it is absent from the installed package: the shipped resolver is the dictionary inside `Registry`. [The decision record](research/decision-record.md) gives the measured basis.
