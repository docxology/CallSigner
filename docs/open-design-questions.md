# Open design questions

These notes accompany the proposed v1.0 specification. They identify decisions required before implementation; the original draft is preserved unchanged in [the specification](specification-v1.0-draft.md).

1. **Verification authority (§§1.2, 3.2).** HMAC recomputation requires the secret seed. Define whether verification means a signed registry lookup, shared-secret recomputation, or public-key verification. A registry without the seed cannot recompute HMACs.
2. **Derivation, rendering, and collisions (§§3.2–3.3).** A truncated HMAC is an opaque derived identifier, not a reversible encoding of the canonical identity. Define lossless rendering of those bytes separately from registry-assisted identity resolution, and specify how issuance handles collisions.
3. **Wire format (§§3.1–3.3).** Specify domain separation, epoch width and byte order, canonical UUID bytes, alphabet versions, checksum inputs and placement, and strict parsing rules. The shown envelopes currently omit the required checksum. Deterministic emoji rendering also needs an exact ordered alphabet or dictionary.
4. **Recovery scope (§3.7).** A seed mnemonic alone cannot reconstruct independently created UUIDs, names, groups, notes, or historical registry entries. Define what is derived, which encryption keys are recoverable, and what needs a separate encrypted backup.
5. **Readback and authentication (§3.9).** Distinguish transcription confirmation from proof of secret possession. Repeating a static code can help catch errors but does not by itself provide replay-resistant authentication. Define fresh challenges if authentication is intended.
6. **Executable vectors (§5.2).** Replace the illustrative vectors after the format is fixed. Two proquints encode 32 bits, rather than the full 128-bit value; the example identity is not UUIDv7, the epochs differ, and the mnemonic is incomplete. Include exact input bytes, expected derived bytes, complete envelopes, rejection cases, and recovery tests.

Before treating the draft as normative, also verify its external references and the licenses and versions of any imported corpora.
