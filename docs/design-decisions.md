# M0 design decisions

The [M0 protocol](m0-protocol.md), implemented code, and executable vectors resolve the six initial questions. The [original proposal](specification-v1.0-draft.md) remains unchanged as historical input.

| Initial question | M0 decision | Later work |
| --- | --- | --- |
| Seedless HMAC verification | Recomputing HMAC requires the seed. Public registry membership is a separate API and CLI assurance label. | Public-key issuance proofs require a new explicit protocol. |
| Losslessness and collisions | Render 128 derived bits reversibly; resolve identities only through an explicit registry. Reject reserved values and duplicate bindings. | Evaluate namespace allocation and issuance workflows. |
| Wire format | Fix domain separation, length-prefixed ASCII namespace, uint32 epoch, UUIDv7 network bytes, exact alphabets, strict envelope, and metadata-bound checksum. | New alphabets or derivation layouts require explicit versioning. |
| Recovery | A seed does not regenerate independent identity metadata. No recovery or encryption implementation is included. | Design a complete authenticated backup and recovery format before a vault. |
| Readback | Repeating a static code checks transcription, not identity or message freshness. | Specify and review any nonce-based authentication separately. |
| Test vectors | Commit complete public inputs, message bytes, full HMAC, 128-bit output, and all surfaces. Check with a standalone oracle and external primitive vectors. | Cross-language conformance against the same frozen vectors. |

## Additional implementation choices

The registry uses a closed Draft 2020-12 schema plus semantic validation for uniqueness, timestamp ordering, canonical identity rules, and update relationships. Raw and canonical inputs are bounded at 5 MiB, with an additional 100,000-entry ceiling. The entry ceiling is not a promise that 100,000 verbose JSON records fit the byte budget. M0 measures smaller representative workloads and does not claim the draft's 100,000-entry p99 latency target.

Three strict encodings share one derived value. The 16-character emoji alphabet is deliberately small and fixed; it makes no claim to have the draft's 3,790-emoji capacity or a validated human-confusability model. Lossy, learned, Morse, phonetic, QR, and corpus-backed semantic modes are deferred. A deterministic reference should not silently substitute a guessed dictionary or unvalidated pronunciation heuristic into the trust path.

Registry digest pinning establishes content equality under an externally supplied trust decision. SemVer and epoch checks describe local compatibility and update policy. They are not TUF roles, signatures, a root of trust, or a persistent monotonic counter. An older independently selected snapshot remains selectable in M0.

The core uses the standard library; the registry uses `jsonschema` with a bundled schema and an explicit timestamp checker. The CLI is an offline adapter and reads secrets only from bounded files. Builds and manuscript rendering are developer workflows with OS process permissions, independent of the library's input boundary.
