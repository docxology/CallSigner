# Discussion and remaining work

## Relationship to prior work

CallSigner composes established primitives around a contract for displaying and resolving a deterministic identifier. An application can choose a compact ASCII, pronounceable, or visual rendering while selecting the same snapshot and consuming the same decoded bytes. [@tbl:scholarly-boundaries] distinguishes the borrowed techniques from the boundaries M0 defines.

| Prior work | Technique used | M0 boundary |
|---|---|---|
| HMAC [@bellare1996; @rfc2104] | Keyed hash with published test cases | Fixed message frame and 128-bit truncation |
| Proquint and z-base-32 [@proquint; @zbase32] | Reversible textual representations | Exact alphabets and canonical payloads |
| Bech32m [@bech32m] | Public polynomial checksum | Context-bound custom envelope |
| JSON canonicalization [@rfc8785] | Deterministic bytes for hashing | Closed registry data and order rules |
| Signed update design [@tuf] | Role and freshness model for comparison | Future distribution authority |

: Technical precedents and where the CallSigner contract begins. {#tbl:scholarly-boundaries}

## Deployment and research questions

The Harbor case gives a concrete use for the distinction between rendering and lookup. A task code can lead to a document record and a responsible entity because the selected graph supplies typed links. Preserving the code while selecting different graph bytes can change those links. A deployment that needs historical interpretation therefore has to retain the graph pin alongside the registry pin. Evidence about the document body, assignments, or approvals needs its own authoring and custody policy.

M0 replaces a broad set of linked aspirations with a small conformance boundary. It is useful precisely because a code value, its three encodings, the envelope checksum, and the registry binding can be examined independently. An implementation that agrees on one layer does not automatically agree on another. For example, a decoder can round-trip a base-32 payload while accepting nonzero padding aliases; a registry can satisfy its schema while containing duplicate semantic bindings; and a checksummed code can be syntactically perfect while naming no record in the selected snapshot.

The explicit snapshot digest makes historical replay reproducible, but it deliberately leaves trust selection visible. Pinning a digest out of band can support a controlled deployment; it cannot by itself decide which publisher, update, or retirement policy should be trusted. A later signed-distribution milestone should therefore evaluate a complete root-of-trust and update workflow rather than reinterpret the current unsigned loader as a partial authentication system.

The 128-bit value is long enough to produce substantial human-facing payloads. Eight proquints are pronounceable units, not a promise of concise speech. The emoji payload uses four bits per symbol rather than the much larger entropy estimate suggested by an uncurated Unicode repertoire. Its small fixed alphabet makes the mapping implementable and reversible; it does not establish superior accessibility or transcription fidelity. Future human-factors work should compare formats at matched information content and include screen readers, font variation, low-vision use, multilingual speakers, and noisy channels.

Lossy abbreviation is deferred because its acceptance criteria depend on a live population, a phonetic model, and a deployment's tolerance for error. A ranked fuzzy expansion result would have a different type and different caller obligations from exact resolution. Learned metadata compression is also deferred; it must not become an implicit identity authority. M0 provides no channel-adaptive policy that automatically decides when a human can safely use a shorter identifier.

The next storage milestone needs an authenticated encryption format, explicit KDF parameters and resource limits, atomic persistence, backup/export rules, and recovery tests. A mnemonic describing a seed cannot recreate independent metadata that was never deterministically derived from it. The design should distinguish loss of the password, loss of the seed, loss of the registry, and loss of the whole device, since their recovery prerequisites differ.

A later Rust implementation can use the fixtures as a cross-language oracle, but passing them will be only the first compatibility check. It should also exercise strict errors, resource limits, malformed encodings, registry transition rules, and canonical serialization. FFI boundaries and long-lived secret memory would add attack surfaces absent from this Python-only M0.

# Conclusion

CallSigner M0 defines deterministic keyed identity codes and exact registry resolution without merging their trust claims. Its reference contribution is a complete byte contract, reversible surfaces, a strict envelope, bounded registry validation, and a reproducible evidence workflow. The method leaves authentication, encrypted recovery, signed distribution, and human usability studies as explicit future work. This separation makes the present artifact reviewable while keeping later guarantees from being claimed before their controls and evidence exist.
