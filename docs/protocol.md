# CallSigner protocol, version 1

This contract defines deterministic identifier derivation, canonical envelopes, and the checks that support local resolution. The [registry](registry-format.md) and [project graph](project-graph.md) define the separate data used for lookup.

## Inputs and derivation

- A seed is exactly 32 raw bytes. Test seeds are public fixtures; production seed generation, storage, rotation authorization, and erasure are caller responsibilities.
- A namespace is 1–32 lowercase ASCII characters matching `[a-z][a-z0-9-]{0,31}`. It is a public context label, not an access-control boundary.
- An epoch is an integer in `1..4294967295`; booleans and non-integer API values are rejected.
- An identity is the canonical lowercase, hyphenated string representation of an RFC 9562 UUIDv7 with the RFC variant. Validation establishes the encoding and version of the UUID. Its provenance and physical creation time are caller assertions.

The exact message is the concatenation below. No textual UUID, decimal epoch, implicit Unicode conversion, separator guessing, or platform byte order is involved.

| Field | Encoding |
| --- | --- |
| Domain | The fixed 21-byte sequence `43 61 6c 6c 53 69 67 6e 65 72 00 4d 30 00 64 65 72 69 76 65 00` in hexadecimal |
| Namespace length | One unsigned byte |
| Namespace | Exact ASCII bytes |
| Epoch | Four unsigned bytes, big endian |
| Identity | Sixteen UUID bytes in network order |

The domain bytes are fixed by version 1 and participate in every derived value. Compute HMAC-SHA-256 over this message using the seed, retaining its first 16 bytes. The all-zero and all-`ff` values are reserved and rejected, with no retry or implicit counter. HMAC itself is supplied by Python's standard library. The result is an opaque 128-bit identifier: its rendering is reversible, but the derivation is not reversible into the UUID.

## Envelope and surfaces

`cs1:<namespace>:<epoch>:<surface>:<payload>:<checksum>` has exactly six colon-delimited fields. The epoch is canonical decimal without leading zeros. Parsing accepts at most 256 Unicode code points and 512 UTF-8 bytes. It rejects trimming, case folding, Unicode normalization, repair, alternate alphabet spellings, empty fields, extra fields, and unsupported versions or tags.

| Tag | Encoding of the same 16 bytes | Payload length |
| --- | --- | --- |
| `v` | Eight big-endian 16-bit proquints, joined by ASCII hyphens | 47 ASCII characters |
| `b` | z-base-32, most significant bits first, with two zero padding bits | 26 ASCII characters |
| `e` | `emoji16-v1`, high nibble then low nibble for each byte | 32 Unicode code points |

Proquint consonants in index order are `bdfghjklmnprstvz`; vowels are `aiou`. Each 16-bit word is split into fields of 4, 2, 4, 2, and 4 bits, producing CVCVC. z-base-32 uses `ybndrfg8ejkmcpqxot1uwisza345h769`; nonzero padding and extra characters are invalid.

The immutable emoji16-v1 table, in nibble order 0 through 15, is: 🐝 🐢 🐬 🦊 🐙 🦉 🌵 🌻 🍎 🍋 🎈 🎲 🚀 ⚓ 🔑 💡. Each item is one exact Unicode code point. Variation selectors and joiners are not accepted. This small synthetic alphabet is an experimental rendering: neither visual distinctiveness, accessibility, radio usability, nor transcription-error rates have been established. It does not incorporate a CLDR/emojilib dictionary.

## Checksum

Use the Bech32m polymod algorithm from BIP 350, with constant `0x2bc830a3`. The human-readable part is exactly `cs1:<namespace>:<epoch>:<surface>`. The data is the raw 16-byte identifier converted from eight-bit values to five-bit values, padding the last two bits with zero. Expand the human-readable part as specified by Bech32, append the 26 data values and six zero values, apply polymod and XOR the Bech32m constant, then render the six five-bit checksum values with `qpzry9x8gf2tvdw0s3jn54khce6mua7l`.

This is a **custom envelope using the Bech32m checksum primitive**, not a Bech32m address. The human payload is checked by strict decode and canonical re-encoding. Bitcoin address validity rules and error-detection theorems are not asserted for this custom composition. The checksum is public error control, not a MAC or a signature; an attacker can recompute it after changing a code.

## Registry and verification authority

The [command reference](cli.md) and [Python API](python-api.md) describe how to call the codec. [Portfolio export](portfolio-export.md) assembles observations from existing envelopes and selected snapshots. The export has its own format and leaves this envelope contract unchanged.

The [registry format](registry-format.md) maps a raw code value to one canonical identity within one namespace and epoch. All three surfaces resolve to that same value. Registry snapshots are immutable objects with an exact canonical SHA-256 identity; a SemVer label alone is not a content identity or trust anchor.

| Operation | What it establishes | What it cannot establish |
| --- | --- | --- |
| `decode` | Valid canonical syntax, payload, and public checksum | Issuance authority, identity membership, secret possession |
| `verify(seed, id, code, namespace, epoch)` | The supplied seed derives this code for these exact inputs | The current speaker's identity or freshness of a message |
| `Registry.expand(code)` | Membership in this explicit snapshot | That the snapshot is authentic or HMAC-derived |
| SHA-256 snapshot pin | Equality to content identified by a trusted out-of-band digest | Who supplied that digest |

The CLI requires a trusted snapshot digest for `expand` and checks freshness at an explicit `--at` instant or current UTC. Library expansion is pure and does not consult a clock; freshness is a separate operation with an explicit aware UTC argument. The caller supplies the registry and decides how to manage distribution authenticity, rollback state, and updates.

To inspect a code without loading a snapshot, run `decode` with the complete envelope. The checked Harbor example yields namespace `harbor`, epoch `7`, surface `b`, and the hexadecimal value `6ba495e68bab3552452b67b673f2b52b`.

```sh
callsigner decode cs1:harbor:7:b:pq1jm3wmic4irtjmc6588hiifc:n7dxgg
```

The example's pinned registry maps that value to the callsign `INSPECT` and the task UUID. The matching graph then uses the UUID to return the task title and outgoing links. [Harbor files and lookup commands](../examples/project/README.md)

## Collision and update policy

Registries reject duplicate UUIDs, callsigns, and raw code values, including duplicates rendered through different surfaces. Issuance must check the target registry before accepting a new binding. On a collision, refuse; selecting a new identity or rotating a seed/epoch requires an explicit owner decision. Nothing silently truncates a value, chooses a candidate, or reassigns an existing binding.

For `n` distinct derivation inputs modeled as independent uniform 128-bit outputs, the probability of a duplicate raw value is at most `n(n-1)/2^129` by the union bound over input pairs. The probability statement applies before reserved-value rejection. The test suite exercises registry refusal using constructed duplicate values.

An update check requires matching namespace, an increasing stable SemVer version, a nondecreasing epoch, and nondecreasing generation time. An identical snapshot is a no-op. Within one epoch, existing identity/code/callsign/tag bindings are append-only; rotation or reassignment needs a new epoch. The comparison is local policy over two supplied snapshots. The caller owns the trust decision for distribution and independent snapshot selection.

## Secrets, recovery, and privacy

The CLI reads a seed from a file and never places it in an argument or emits it. Python cannot promise secure memory erasure, constant-time behavior of the complete program, or isolation from another process with the same OS account. Only equal-length cryptographic value comparisons use `hmac.compare_digest`.

Preserve independently chosen UUIDs, callsigns, tags, snapshots, and trust anchors alongside the seed when the application needs recovery. Codes can be replayed and correlated across surfaces. Registry readers can see identities and UUIDv7 timestamps. The application owns access, backup protection, and transport confidentiality.

## Primary sources

- [RFC 2104: HMAC](https://www.rfc-editor.org/rfc/rfc2104)
- [RFC 4231: HMAC-SHA-256 test cases](https://www.rfc-editor.org/rfc/rfc4231)
- [RFC 9562: UUIDs, including UUIDv7](https://www.rfc-editor.org/rfc/rfc9562.html)
- [BIP 350: Bech32m](https://github.com/bitcoin/bips/blob/master/bip-0350.mediawiki)
- [Wilkerson, Proquint, 2009](https://arxiv.org/abs/0901.4016)
- [z-base-32 design](https://philzimmermann.com/docs/human-oriented-base-32-encoding.txt)
- [JSON Schema Draft 2020-12](https://json-schema.org/draft/2020-12/json-schema-validation)
