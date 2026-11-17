# Model and design decisions

## Objects and authorities

Let $K$ be a 32-byte namespace secret, $N$ a canonical ASCII namespace, $E$ an integer epoch, and $U$ a canonical UUIDv7 identity. The namespace matches `[a-z][a-z0-9-]{0,31}`. The epoch is in $1\leq E\leq 2^{32}-1$. A language-level Boolean is not accepted as an epoch even when the host language treats Boolean values as integers. The UUID text is lowercase, hyphenated, and carries the RFC variant and version-7 bits. Its binary representation is the 16 network-order octets specified for UUID interchange [@rfc9562]. A UUIDv7 timestamp may reveal approximate identity creation time when the canonical ID is disclosed; a deployment must account for that metadata exposure.

The seed holder can derive a code for any accepted tuple. A registry maintainer can publish an association between a code value and an identity. A registry consumer can verify that an association is present in the exact snapshot it selected. These are distinct authorities. An unsigned registry snapshot, even if internally consistent and content-addressed, does not identify the person who authorized its contents.

## Resolving the draft's six open questions

| Question | M0 decision |
|---|---|
| Who can verify a derivation? | A party with $K$ can recompute it. A seedless consumer can check a selected registry's membership, which is a different claim. |
| What is lossless? | Rendering of an existing 128-bit code value is reversible. The keyed derivation of an identity into that value is not reversible. |
| What bytes are normative? | A fixed domain string, length-prefixed namespace, four-byte big-endian epoch, UUID octets, ordered alphabets, strict padding, and checksum context. |
| What can a mnemonic recover? | A future seed mnemonic could recover the seed. Independent identities, labels, groups, and registry history need a separate backup design. |
| What does readback prove? | Repetition can help detect a communication error. A static code alone proves neither freshness nor possession of a secret. |
| Which examples are test vectors? | Only complete machine-readable fixtures with exact bytes and independently checked expected outputs. The proposal's abbreviated illustrations remain non-normative. |

## Boundaries of verification

HMAC is a shared-secret construction: both computing and checking its value require the key [@rfc2104]. CallSigner therefore names a keyed comparison separately from public registry resolution. A successful keyed comparison says that the supplied identity and context produce the supplied code under the supplied key. It does not attest how the identity was enrolled or whether a remote sender currently possesses that key.

A checksum is public and recomputable by anyone. It is useful for rejecting accidental corruption and mismatched context, but an adversary can modify a value and compute a new checksum. A content digest similarly identifies a snapshot's bytes, not its provenance. A registry entry is meaningful only relative to the caller's prior choice of that snapshot.

For a future authentication protocol, a verifier would need to define a fresh challenge, a response secret or private key, a transcript binding, a replay policy, and an enrollment model. M0 declines to approximate those requirements with a static readback loop. For a future encrypted vault, key derivation, encryption, metadata recovery, and backup integrity need their own tested format and threat analysis.

## Collision policy

Truncating a pseudorandom output to 128 bits permits collisions. For $n$ independently distributed values, the usual small-probability approximation is

$$
P(\text{at least one collision})\approx\frac{n(n-1)}{2^{129}}.
$$

This is a design calculation under a pseudorandom-output assumption, not a uniqueness proof or an observed rate. Registry construction rejects duplicate code values, canonical IDs, and callsigns. It does not silently select one record, alter the truncation width, or append an undocumented suffix. If a collision occurs, issuance must stop for explicit operator action, such as a reviewed epoch transition. The all-zero and all-one 128-bit values are reserved and rejected; they are not remapped automatically.
