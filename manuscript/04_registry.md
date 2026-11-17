# Registry methods

## Structure and validation layers

A registry snapshot is a UTF-8 JSON object with the format identifier `callsigner-registry`, schema version `1.0.0`, a namespace, a stable semantic version, an epoch, generation and expiry timestamps, and an entries array. Each entry binds one canonical UUIDv7, one uppercase ASCII callsign, and one 32-character lowercase hexadecimal code value. Optional tags are sorted. Additional properties are rejected at the document and entry boundaries.

The structural contract uses JSON Schema Draft 2020-12 [@jsonschema2020]. Schema validation and parser/runtime validation remain separate layers. A JSON Schema operates on an already parsed data model; it cannot recover duplicate object keys that a permissive parser discarded. It also does not, by itself, provide a convenient assertion that three separate fields are each unique across all entries. M0 therefore checks byte input, parsing behavior, structure, and cross-record invariants explicitly.

The loader admits at most 5 MiB of encoded input and at most 100,000 entries. These are two independent ceilings. They do not assert that a registry containing 100,000 records fits in 5 MiB. Input that exceeds either ceiling is rejected before it can be treated as a usable registry. Strict UTF-8, duplicate-key rejection, and rejection of non-finite numeric extensions avoid multiple interpretations of the same nominal JSON document.

Runtime checks ensure that canonical IDs, code values, and callsigns are individually unique. They validate timestamps and their ordering, canonical identifiers and values, and all domain constraints needed by exact lookup. A registry constructor must fail on conflicting bindings rather than retain a first or last duplicate. Human labels are constrained to a documented ASCII grammar; that constraint is not a phonetic or cross-language collision audit.

## Canonical content identity

Canonicalization sorts object keys, orders entries by their canonical identity, orders tags, emits a specified compact JSON form, and appends no newline. SHA-256 of those bytes is the snapshot identity. The canonicalization is an application contract over the accepted restricted data model; it is not a claim of general conformance to another JSON canonicalization standard.

Semver communicates an intended compatibility transition. It does not identify immutable data: two different documents can carry the same version label. Consumers select the snapshot digest and check that the loaded snapshot has that digest. A later file at the same pathname or version cannot borrow the former snapshot's identity. The resolution operation uses that selected immutable object rather than re-reading a mutable path during a lookup.

The mapping from an envelope to a registry entry is exact in namespace, epoch, and code bytes. A valid checksum with no matching record is an unknown code, not evidence that the closest-looking identity is intended. A matching code in a different namespace or epoch is not a match in the selected context. The registry never contains a seed, and membership lookup does not imply that the runtime has verified the derivation of every stored value.

## Time and transitions

Pure resolution does not read the ambient clock. Given the same valid code and the same snapshot, it returns the same membership result. A separate freshness check accepts an explicit evaluation time and reports whether the snapshot is usable under that temporal policy. This makes deterministic replay possible while preserving the caller's responsibility to reject expired or not-yet-valid metadata at a live trust boundary.

Within one namespace and epoch, a supported append-only transition preserves every existing binding; it may add new nonconflicting records. A rebind cannot be disguised as an ordinary append. A reviewed new epoch changes derivation context and invalidates old codes in the new epoch. Cross-epoch continuity and retirement policy require explicit records and application decisions; M0 does not silently resolve an old code through a new registry.

M0's content checks do not authenticate the update source or keep a persistent rollback floor. Future signed distribution should use a complete update framework with root trust, delegated authorities, thresholds, expiry, length and hash checks, and stateful rollback decisions. TUF describes those role and metadata relationships [@tuf]. Implementing a few similarly named manifest fields would not establish TUF's guarantees, so M0 makes no TUF-conformance claim.
