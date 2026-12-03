# Proposal: authenticated distribution of snapshots and evidence

The proposal has executable source examples and remains deferred for package adoption. The experimental recipient and plain-arithmetic Ed25519 serve the public vectors. A deployment needs its own reviewed signing implementation and trust policy. [Experimental recipient](../../experiments/signing/statement.py) · [Checked vectors](../../experiments/signing/vectors.json)

## The gap this would close

A digest pin tells a recipient which bytes the sender means. It says nothing about who published them or whether a newer snapshot exists. Today the caller obtains the pin out of band and the package compares it. That stays supported unchanged.

<a name="design"></a>

## Signed statement and recipient policy

A publisher signs a small statement and distributes it beside the files.

```json
{
  "format": "callsigner-signed-manifest-v1",
  "namespace": "harbor",
  "sequence": 12,
  "issued": "2026-11-24T00:00:00Z",
  "expires": "2026-12-24T00:00:00Z",
  "registry_sha256": "…",
  "graph_sha256": "…",
  "evidence_manifest_sha256": "…",
  "key_id": "…"
}
```

| Question | Answer |
| --- | --- |
| What does a signature vouch for? | That the holder of the signing key named these digests for this namespace at this sequence number and time. Nothing about the truth of any record. |
| Who accepts it? | A recipient who configured that key as a trust anchor for that namespace. |
| Signer authority | One or more keys per namespace, listed in recipient-side configuration. A key for one namespace has no authority over another. |
| Key separation | Keep signing keys independent of derivation seeds. A seed governs derivation. A recipient-configured signing key governs the authority to endorse new statements for its namespace. |
| Rollover | A statement signed by the current key names the successor and an activation sequence above the statement's own sequence. The successor becomes active at that boundary, and the predecessor retires at the same boundary. |
| Rollback | A recipient stores the highest sequence number accepted per namespace and requires subsequent statements to have a higher number. |
| Freshness | The recipient accepts a statement only during `issued <= now < expires`. This bounds acceptance of that statement. Discovery of a newer statement and the registry's own freshness check remain separate. |
| Threshold and roles | Out of scope for version 1. The Update Framework separates root, targets, snapshot, and timestamp roles; a deployment that needs them should use it directly. |
| Digest checks | The statement covers the selected digests. The recipient compares the registry and graph digest values supplied by its caller, and compares the evidence digest when the caller supplies one. |

## Vectors

`experiments/signing/vectors.json` is a sequence of statements replayed in order through one recipient. `python -m experiments.signing.vectors --check` regenerates and replays it.

| Case | Outcome |
| --- | --- |
| Valid signature by the namespace's anchor | `accepted` |
| The same sequence number again | `rollback` |
| A key that is an anchor for another namespace | `key-not-authorized-for-namespace` |
| A statement altered after signing | `bad-signature` |
| The right key over digests the recipient did not compute | `digest-mismatch` |
| A statement after its expiry, and one before its issue time | `expired`, `not-yet-valid` |
| An evidence manifest digest that differs from the bundle | `evidence-mismatch` |
| A rollover statement naming the next key, then that key signing | `accepted` twice |
| The retired key signing at or after the handover | `retired-key` |

The scheme is Ed25519 over the canonical JSON of the statement. The vector implementation follows RFC 8032 in plain integer arithmetic and reproduces two published test vectors. It is variable-time and unreviewed. The fixture keys come from public labels and support repeatable test signatures. The unit tests exercise successor activation and refusal without changes to the recipient's accepted sequence or authorized keys. The prototype stores state in memory. A deployment needs durable, transactionally updated trust and rollback state. [Vector implementation](../../experiments/signing/ed25519.py) · [Unit tests](../../tests/test_extensions.py)

## Decision

Adoption is deferred. The current users select pins by hand from reviewed sources, and no workflow in this repository has a publisher that recipients cannot reach out of band.
