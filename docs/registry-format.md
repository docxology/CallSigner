# Registry snapshots

A registry is a bounded, immutable **local mapping snapshot**. It maps one
128-bit code value to one canonical UUIDv7 and one callsign within a namespace
and epoch. Rendering the same value as proquint, z-base-32 or `emoji16-v1` does
not create three identities. Expansion first validates the full envelope and
then looks up its decoded value in the explicitly selected snapshot.

The packaged [JSON Schema](../src/callsigner/schemas/registry-v1.schema.json)
uses Draft 2020-12. Every `$ref` in that schema is local. Registry input cannot
choose a schema, resolver, URL or executable. No operation in this module
downloads a registry or verifies a publisher signature.

## Document contract

The eight required root fields are:

| Field | Validation rule |
| --- | --- |
| `format` | Literal `callsigner-registry` |
| `schema_version` | Literal `1.0.0` |
| `namespace` | One to 32 ASCII characters, first a lowercase letter, then lowercase letters, digits or hyphens |
| `version` | Stable SemVer core `X.Y.Z`, no leading zeros, at most 32 characters; only the three numeric components are accepted |
| `epoch` | Python integer, excluding `bool`, from 1 through 4,294,967,295 |
| `generated` | Real UTC date/time, exact whole-second form `YYYY-MM-DDTHH:MM:SSZ` |
| `expires` | Same timestamp format, strictly later than `generated` |
| `entries` | Zero to 100,000 identity objects, subject also to the byte limit |

Each entry requires `canonical_id`, `callsign` and `code_value`; `tags` is
optional. UUIDs must use lowercase canonical RFC UUIDv7 text with the RFC
variant. Callsigns contain one to 64 uppercase ASCII letters, digits or hyphens
and start with a letter or digit. `code_value` is exactly 32 lowercase hex
characters representing 16 bytes; all-zero and all-`ff` values are reserved.
There are at most 16 distinct tags, each one to 32 lowercase ASCII letters,
digits or hyphens, starting with a letter or digit. Objects are closed:
unrecognized fields are errors.

The [example snapshot](../examples/registry-v1.json) contains **assigned example
values**. It does not claim those values were derived with a particular HMAC
seed. Use the deterministic codec vectors for derivation conformance.

## Structural and semantic validation

`Registry.from_json()` accepts UTF-8 bytes or text and rejects input larger than
5 MiB (5,242,880 bytes), a BOM, duplicate object keys at any depth, non-finite
numbers, unpaired surrogates and malformed or excessively nested JSON. The JSON
copy pass allows at most 16 nesting levels; the accepted schema itself is much
shallower. All malformed-input errors use `RegistryError` or its
`CollisionError` subclass and do not reproduce arbitrary input values.

`Registry.from_dict()` copies caller-owned mappings within the same canonical
byte budget. Each occurrence of a shared value counts toward the copied tree's
size. The copy stops when the tree is already too large to encode within the
limit, and an exact byte check follows for completed copies.

Admission uses a fast acceptance check compiled from the bundled schema.
Inconclusive results go to `Draft202012Validator` with an explicit
`FormatChecker`. `registry_format_checker()` supplies the exact UTC timestamp
assertion through the standard library. An independent schema consumer must
enable date/time and UUID assertions because Draft 2020-12 implementations may
treat `format` as annotation. Package admission also applies the semantic checks
below.

These additional semantic checks are required:

- `canonical_id`, `code_value` and `callsign` must each be unique across the
  entire snapshot. Checking whole-object `uniqueItems` cannot express this.
- `generated` must precede `expires`. Timestamps accept seconds `00` through `59`.
- The Python API requires `type(epoch) is int`; Draft 2020-12 also considers
  an integral number such as `7.0` an integer.
- Canonical bytes must fit the same 5 MiB budget. JSON normalization can add
  explicit empty tag lists and therefore can increase input length.
- A requested digest pin must match the canonical snapshot.

Uniqueness uses hash indexes rather than a quadratic whole-entry comparison.
The 100,000-entry count cap and 5 MiB byte cap are independent upper bounds;
the size of fully populated entries determines how many can fit under both caps.

## Canonical bytes and snapshot identity

Canonicalization sorts entries by `canonical_id` and tags lexically. Every
canonical entry includes `tags`, using an empty array when omitted in input.
Object keys are sorted. JSON uses UTF-8, `ensure_ascii=False`, compact comma and
colon separators, no non-finite numbers, and **no final newline**. This defines
the exact canonical form used for this schema version.

`Registry.to_json()` returns those bytes and `.sha256` returns their lowercase
SHA-256 digest. `expected_sha256` must be exactly 64 lowercase hexadecimal
characters. Its comparison is constant-time. The pin identifies canonical
content rather than source whitespace or object-key order.

A digest obtained from an attacker along with that attacker's registry adds no
authenticity. Obtain it through a trusted channel or treat the mapping as
untrusted input. Neither a version string nor an epoch prevents an authorized
or malicious publisher from distributing a different document with the same
labels. Pure expansion is consequently a function of **the code and the exact
selected snapshot**, identified by its digest, rather than the version string
alone.

## Resolution and assurance

`Registry.expand(code)` validates checksum, canonical spelling, namespace and
epoch, then returns a frozen `Identity`. It does not read a clock, file, network
or secret. The registry's entries are immutable tuples and its indexes are
read-only mappings. Loading from a caller-owned dictionary deep-isolates JSON
values, so later caller mutation cannot change a snapshot or its digest.

`Registry.verify_mapping(canonical_id, code)` checks **public local registry
membership**. It compares canonical UUIDv7 text, including the underlying text
of a string subclass, and returns false for malformed, absent or
context-mismatched inputs. It does not recompute the HMAC. Seed holders use the separate codec
verification API to recompute a derivation. Neither operation proves that a
current speaker possesses a secret because static codes can be copied and
replayed. The checksum detects some transcription damage; it is not a MAC.

## Freshness and time-independent resolution

`Registry.check_freshness(now)` is a separate policy check. It requires an
explicit timezone-aware UTC `datetime` and accepts exactly
`generated <= now < expires`. Before-generation and expired snapshots are
rejected by the freshness check. Pure expansion remains a deterministic
function of the selected snapshot and envelope. The CLI checks freshness
before resolving. The application owns any persistent rollback floor and
trusted snapshot selection.

## Snapshot comparison and updates

Choose a snapshot independently for each column when [exporting a portfolio](portfolio-export.md). A partial registry can be selected for a local portfolio. Selection does not apply or authorize an update to another registry. The [command reference](cli.md) distinguishes validation, expansion, and diff.

`diff_registries(old, new)` returns deterministic added, removed and changed
bindings, sorted by canonical UUID. The JSON fields `from` and `to` each give
`version`, `epoch`, and `sha256`. `added` and `removed` contain full identity
objects. Each `changed` entry names its `canonical_id` and both complete
identity objects as `before` and `after`. The result also reports `namespace`
and `epoch_changed`. The diff accepts two snapshots in the same namespace.
Use `validate_update` or `registry diff --check-update` when the pair must also
satisfy the update rule below.

`validate_update(old, new)` accepts an identical canonical snapshot as a no-op.
Every other update must keep the namespace, increase its stable numeric SemVer,
and not decrease the epoch or generated timestamp. Within an epoch, existing
identity/value/callsign/tag bindings are immutable: only new entries may be
appended. Removing a binding, reassigning a value, renaming a callsign or
changing tags requires an explicit higher epoch. That transition may rotate
values or remove entries, while both supplied snapshots remain immutable.

This function checks one supplied old/new pair. It writes no state, selects no
trusted predecessor, verifies no signatures, and grants no authority to publish
or install the proposed snapshot.

When an update changes the canonical registry digest, existing graph bytes
remain bound to the old snapshot. Build and validate a new graph against the
updated registry before distributing the new pair. [Graph binding and lookup](project-graph.md#select-and-resolve)

## Primary references

- [JSON Schema validation, Draft 2020-12](https://json-schema.org/draft/2020-12/json-schema-validation)
- [RFC 9562 UUIDs](https://www.rfc-editor.org/rfc/rfc9562.html)
