# Proposal: authenticated distribution of snapshots and evidence

Status: proposal, deferred. No signature code or cryptographic dependency is added. A deployment that needs publisher authority decides first; the dependency follows that decision.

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

## Vectors to write when a deployment proceeds

Valid signature; valid signature by a key that is not an anchor for the namespace; correct key over different digests; expired statement; sequence number lower than one already accepted; rollover statement accepted, then a statement by the retired key refused; a statement whose `evidence_manifest_sha256` does not match the bundle.

These need a signature scheme. The Python standard library has none, and the package's only dependency is `jsonschema`. Choosing a scheme and a vetted implementation is the deployment decision this proposal waits for.

## Decision

Deferred. The current users select pins by hand from reviewed sources, and no workflow in this repository has a publisher that recipients cannot reach out of band.
