# Design and assurance

The [protocol](protocol.md) defines the codec. The [registry contract](registry-format.md) and [graph contract](project-graph.md) define the selected data and joins. Each layer answers a distinct question.

| Layer | Decision | Caller supplies |
| --- | --- | --- |
| Derivation | Length-prefix the namespace and encode the epoch and UUID in network order. Compute and truncate HMAC-SHA-256. Reject reserved values. | A 32-byte seed, canonical UUIDv7, namespace, and epoch. |
| Representation | Use one of three reversible alphabets and a metadata-bound public checksum. Require canonical spelling. | A surface choice or a complete envelope to decode. |
| Lookup | Resolve the decoded value through one immutable registry. Treat freshness and update policy as separate checks. | A selected snapshot, trusted digest, and policy time. |
| Lookup structure | Keep the hash map. No measured alternative met the adoption rule for an end-to-end workload at a supported registry size. [Decision record](research/decision-record.md) | Nothing. An optional index stays experimental and must preserve exact lookup results. |
| Work context | Join the resolved UUID to a typed graph with its own digest and a registry binding. | A selected graph and its trusted digest. |
| Portfolio comparison | Record lookup stages across chosen snapshot pairs. Render selected rows and columns with a deterministic profile and record the PNG byte digest in structured metadata. | Ordered snapshot columns, envelope rows, and one explicit evaluation time. [Export contract](portfolio-export.md) |
| Verification | Recompute the derivation for an explicit identity and context when the seed is available. | The claimed identity, envelope, seed, namespace, and epoch. |
| Conformance | Record the entire derivation frame, full HMAC, truncated value, and all emitted envelopes. | Public [vectors](../vectors/codec-v1.json) and an [independent oracle](../scripts/generate_vectors.py). |

The codec uses the standard library. Registry and graph validation use bundled schemas with semantic checks for typed links, uniqueness, resource bounds, and canonical bytes. Admission tries a fast acceptance check compiled from each schema and falls back to the full validator whenever that check does not confirm the data, so rejections and diagnostics come from the validator alone. The CLI reads its inputs locally and applies the selected clock policy. Rendering and package builds are separate developer workflows.

A snapshot pin identifies the canonical registry or graph bytes. Export verification checks the exact JSON and PNG bytes and their digest binding. In both cases the caller must obtain the expected digests from a trusted source. Static codes can be copied and replayed. Secret custody, package trust, distribution authenticity, and live authentication belong to the surrounding application. Recovery needs the seed and the independently assigned identities, callsigns, tags, snapshots, and trust anchors. [Verify an export](portfolio-export.md#verify-a-handoff)
