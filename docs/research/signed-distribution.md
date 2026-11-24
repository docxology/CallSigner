# Proposal: authenticated distribution of snapshots and evidence

Status: proposal with executable vectors; adoption deferred. The package gains no signature code and no cryptographic dependency. `experiments/signing/` holds the acceptance logic and a vector file so the proposal can be checked, using a plain-arithmetic Ed25519 that is for vectors only. A deployment that needs publisher authority decides first, and chooses a vetted implementation then.

## The gap this would close

A digest pin tells a recipient which bytes the sender means. It says nothing about who published them or whether a newer snapshot exists. Today the caller obtains the pin out of band and the package compares it. That stays supported unchanged.

## Design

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
| Key separation | Signing keys are independent of derivation seeds. Compromise of a seed lets an attacker derive values. It does not let them publish. Compromise of a signing key does the reverse. |
| Rollover | A statement signed by the current key names the next key and the sequence number from which it applies. Recipients keep both during the overlap. |
| Rollback | A recipient stores the highest sequence number accepted per namespace and refuses a lower one. |
| Freshness | `expires` on the statement bounds how long a withheld update can go unnoticed. It is separate from the registry's own validity interval. |
| Threshold and roles | Out of scope for version 1. The Update Framework separates root, targets, snapshot, and timestamp roles; a deployment that needs them should use it directly. |
| Digest checks | Unchanged. The signature covers digests, and the package still recomputes every digest it uses. |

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

The scheme is Ed25519 over the canonical JSON of the statement. The implementation in `experiments/signing/ed25519.py` follows RFC 8032 in plain integer arithmetic and reproduces two of its published test vectors. It is variable-time and unreviewed. The vector keys are derived from public labels, so the signatures authenticate nothing. A refused statement never changes the recipient's rollback state.

## Decision

Adoption is deferred. The current users select pins by hand from reviewed sources, and no workflow in this repository has a publisher that recipients cannot reach out of band.
