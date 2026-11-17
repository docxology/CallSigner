# Codec methods

## Derivation message

The derivation message has a byte-level definition:

$$
M=D\;\|\;\operatorname{u8}(\lvert N\rvert)\;\|\;\operatorname{ASCII}(N)
\;\|\;\operatorname{u32be}(E)\;\|\;\operatorname{UUIDbytes}(U),
$$

where $D$ is the literal byte sequence represented by `b'CallSigner\x00M0\x00derive\x00'`. Its internal zero octets are bytes, not printed backslash characters. Namespace length is measured in ASCII bytes. This unambiguous framing avoids a dependence on JSON, locale, platform integer width, or a host UUID object's little-endian convenience representation.

The 16-byte code value is

$$
V=\operatorname{HMAC}_{\mathrm{SHA256}}(K,M)[0:16].
$$

The truncation takes the first 16 digest bytes in their normal digest order. The reference uses the host cryptographic library for HMAC rather than reimplementing the compression function. Primitive conformance uses published SHA-256 HMAC vectors in addition to application-specific fixtures [@rfc4231]. No entropy estimate is inferred from human labels, and a password is not accepted in place of the required seed bytes.

## Envelope and parsing

The complete envelope is

```text
cs1:<namespace>:<epoch>:<surface>:<payload>:<checksum>
```

The namespace and decimal epoch are canonical. There are no leading zeros in the epoch, surrounding spaces, alternative separators, case folding, or Unicode normalization. Surface tags are `v`, `b`, and `e`. Unsupported versions and tags are errors. Parsing first bounds the input, splits the exact envelope fields, validates canonical context, decodes the selected payload, and checks the checksum. It returns explicit data or an error; it does not search a registry for a likely interpretation.

The decoder's precision is exact. A damaged code is not a request for fuzzy expansion. Applications that want spelling suggestions must keep those suggestions outside identity resolution and require the user to select and verify a new complete input. This boundary prevents a friendly correction mechanism from becoming a silent reassignment mechanism.

## Reversible surfaces

All three surfaces encode all 128 bits of $V$. They vary only in representation; switching a surface does not derive a different identity value.

| Tag | Representation | Payload length | Status |
|---|---|---:|---|
| `v` | Eight 16-bit proquints separated by seven hyphens | 47 ASCII characters | Reference surface |
| `b` | z-base-32, most-significant bits first, no `=` padding | 26 ASCII characters | Reference surface |
| `e` | Two high-to-low nibble symbols per byte | 32 Unicode code points | Experimental surface |

Each proquint has consonant-vowel-consonant-vowel-consonant form. The consonant alphabet is `bdfghjklmnprstvz`; the vowel alphabet is `aiou`. The fields carry 4, 2, 4, 2, and 4 bits respectively. The original proquint proposal supplies the human-facing encoding precedent, but does not establish empirical performance for CallSigner's full envelope or audience [@proquint].

The base-32 alphabet is `ybndrfg8ejkmcpqxot1uwisza345h769`. Twenty-six symbols provide 130 bit positions; the final two low padding bits must be zero. The decoder rejects alternative final symbols that would decode to the same 128 data bits. This strictness makes a valid payload a canonical representation instead of one member of a family of aliases. z-base-32's original design motivates human manipulation of identifiers; M0 uses its alphabet without adopting permissive case-insensitive parsing [@zbase32].

The experimental visual alphabet has 16 fixed, single-code-point entries. In nibble order their English names are bee, turtle, dolphin, fox, octopus, owl, cactus, sunflower, red apple, lemon, balloon, die, rocket, anchor, key, and light bulb. The normative code-point table lives in the protocol and source, not in the appearance of this PDF. A platform can render these symbols differently. Variation selectors, joined sequences, and semantically similar alternatives are not accepted aliases. A claim that these symbols outperform text or avoid all confusion would require a separate study.

## Checksum construction

The checksum uses the Bech32m polynomial procedure and final constant `0x2bc830a3`, with a six-character output in the Bech32 alphabet [@bech32m]. Its human-readable context is the exact ASCII string `cs1:<namespace>:<epoch>:<surface>`. The 16 raw code bytes are converted to five-bit groups with zero padding before the polynomial is evaluated. The payload's display text is not used as a second independent source of bytes.

This is a custom CallSigner envelope, not a Bitcoin address or a generic Bech32 string. Error-detection statements proved for another format, alphabet, maximum length, or channel cannot simply be transferred to it. M0 tests defined mutations and context substitutions, reports those observations, and makes no universal correction guarantee. A checksum success is not an authentication verdict.
