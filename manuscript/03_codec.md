# Deterministic derivation and reversible envelope formats `(CODEC)` {#codec-methods}

## Frame the inputs and derive 128 bits `(FRAME/e85p)` {#derivation-message}

::: {.definition #def:framed-message title="Byte serialization"}
Let $n$ be the length of $N$ in ASCII octets, and let $\Vert$ denote concatenation. The fixed domain $D$ consists of exactly these 21 hexadecimal octets. The spaces delimit octets in the notation.

~~~text
43 61 6c 6c 53 69 67 6e 65 72 00 4d 30 00 64 65 72 69 76 65 00
~~~
The resulting message is

$$
M(N,E,U)=D\;\Vert\;\operatorname{u8}(n)\;\Vert\;\operatorname{ASCII}(N)
\;\Vert\;\operatorname{u32be}(E)\;\Vert\;\operatorname{UUIDbytes}(U).
$$ {#eq:derivation-frame}

The epoch occupies four unsigned big-endian bytes. The UUID occupies 16 network-order bytes. The total message length is $42+n$ bytes.
:::

[@fig:message-bytes] shows the fields of [@eq:derivation-frame] in transmission order.

![Schematic byte layout of the version 1 HMAC message. The namespace-length byte locates the later boundaries. The lower strip shows the exact hexadecimal bytes of the fixed domain.](../output/figures/message-bytes.png){#fig:message-bytes width=95%}

::: {.theorem #thm:frame-injective title="Unambiguous framing"}
The serialization in [@def:framed-message] is injective on valid $(N,E,U)$ tuples.
:::

**Argument.** Equal serialized messages have equal namespace-length bytes at the fixed offset after $D$. Those lengths locate the namespace bytes and the two fixed-width fields that follow. Equality of the ASCII strings, unsigned big-endian epoch bytes, and UUID network bytes then implies equality of all three inputs. The equality argument concerns the complete input to the keyed function. The output range is finite. The PRF and truncation analysis in [@prop:prf-issuance-bound] quantifies a different event, equality of outputs for distinct admitted frames.

::: {.definition #def:derived-value title="Truncated keyed value"}
Compute HMAC using SHA-256, then take the first 16 bytes in standard digest order. A reserved result fails as described in [@def:issuance-input]. RFC 2104 specifies HMAC and FIPS 180-4 specifies SHA-256. [@rfc2104; @fips1804]

$$
V_K(N,E,U)=\operatorname{HMAC}_{\mathrm{SHA256}}\bigl(K,M(N,E,U)\bigr)[0:16].
$$ {#eq:derived-value}
:::

The reference delegates HMAC to Python's standard library. Published known-answer vectors exercise the primitive, and the independent CallSigner fixture additionally exercises framing and truncation. The public fixture uses `cogsec` at epoch 1. Its namespace-length byte is `06` and its epoch bytes are `00000001`. The 48-byte message produces the allowed value `c3d5394f2d6df19fe8e893a880855f6d`. The public seed, UUID, full digest, and all three envelopes are in `vectors/codec-v1.json`. [@rfc4231]

The scoped comparison in [@def:assurance-verdict] recomputes the value specified in [@def:derived-value] before examining the envelope. Both the seed and that exact frame determine the prefix. The public suffix in [@def:context-checksum] is a separate calculation and contributes no secret verification bits.

## Check the six fields of a CallSigner code `(PARSE/wua9)` {#envelope-and-parsing}

::: {.definition #def:envelope title="Canonical envelope"}
Let $R_s(V)$ be the selected payload and $Q(N,E,s,V)$ the public checksum. The canonical envelope joins six nonempty fields with ASCII colons.

~~~text
cs1:<namespace>:<epoch>:<surface>:<payload>:<checksum>
~~~

The epoch uses canonical decimal digits without leading zeros. The payload and checksum use their exact alphabets. The syntax has no trimming, case folding, normalization, or alternate separators.
:::

The strict decoder checks the envelope in [@def:envelope] in the following order.

1. Validate the string type, at most 256 code points, strict UTF-8 conversion, and at most 512 UTF-8 bytes.
2. Split into exactly six fields and validate the version, namespace, epoch, and surface.
3. Validate the six checksum symbols, invert the surface, and reject reserved or incorrectly sized values.
4. Recompute the checksum from [@def:context-checksum] and compare it to the supplied field, then re-render the payload and demand exact equality.
5. Return the context and raw value. Any failed check ends the operation.

This procedure returns one interpretation or an error. Fuzzy suggestions, if provided by another application, require a separate user decision followed by decoding of the complete selected string.

```{=latex}
\clearpage
```

## Proquints, z-base-32, and Emoji16 `(ENCODE/49hh)` {#reversible-surfaces}

[@tbl:codec-surfaces] lists the payload layouts. [@fig:surface-bits] shows how each groups the same bit stream into symbols.

| Tag | Ordered grouping of a 128-bit value | Payload length |
| --- | --- | ---: |
| `v` | Eight 16-bit words, each rendered as one proquint | 47 ASCII characters |
| `b` | Twenty-six five-bit indices including two low zero padding bits | 26 ASCII characters |
| `e` | Thirty-two high-to-low nibble indices | 32 Unicode code points |

: Canonical payload widths. Proquint length includes its seven ASCII hyphens. {#tbl:codec-surfaces}

![Three reversible layouts aligned on the same 128 data bits. The outlined proquint word groups the first 16 bits. Hyphens separate the words. Z-base-32 appends two mandatory low zero bits. Emoji16-v1 maps the high nibble of each byte first.](../output/figures/surface-bits.png){#fig:surface-bits width=95%}

For proquints, the alphabets $C$ and $A$ are `bdfghjklmnprstvz` and `aiou`, respectively. For one big-endian 16-bit word, the five fields $(c_0,a_0,c_1,a_1,c_2)$ occupy 4, 2, 4, 2, and 4 bits. They address alphabet positions in the output $C[c_0]A[a_0]C[c_1]A[a_1]C[c_2]$. The input word is reconstructed by

$$
w=2^{12}c_0+2^{10}a_0+2^6c_1+2^4a_1+c_2.
$$ {#eq:proquint-word}

The nonoverlapping fields of [@eq:proquint-word] specify the direct inverse of Wilkerson's CVCVC construction [@proquint]. Wilkerson motivates pronounceability. Measured transcription rates depend on the channel, speakers, and test conditions.

For z-base-32, append two zero bits at the low end, split into five-bit groups from most significant to least significant, and map each index through `ybndrfg8ejkmcpqxot1uwisza345h769`. CallSigner uses this human-oriented alphabet [@zbase32] and requires canonical pad bits, a concern shared by base encodings in RFC 4648 [@rfc4648]. A decoder accepts precisely 26 symbols, validates the last two bits, and removes the padding. There is no `=` padding or case folding.

For emoji16-v1, the 16 alphabet positions are bee, turtle, dolphin, fox, octopus, owl, cactus, sunflower, red apple, lemon, balloon, die, rocket, anchor, key, and light bulb. Each input byte $b_i$ contributes indices $\lfloor b_i/16\rfloor$ and $b_i\bmod16$ in that order. The normative protocol and codec fix the exact code points. Unicode's emoji specification describes presentation and multi-code-point sequences [@unicodeemoji]. The parser admits one exact scalar per position. Variation selectors, joining sequences, and lookalike substitutions fail the canonicality check. Glyph appearance and transcription usability depend on the display and reader.

::: {.proposition #prop:surface-round-trip title="Canonical round trip"}
For every admitted $N,E,s,V$, decoding the exact encoder output gives

$$
\operatorname{Decode}\bigl(\operatorname{Encode}(N,E,s,V)\bigr)=(N,E,s,V).
$$ {#eq:envelope-round-trip}

Every string the decoder admits also equals the canonical encoding of its returned tuple.
:::

**Argument.** The inverse of each surface reconstructs the original bit stream through its fixed widths and unique alphabet indices. This yields [@eq:envelope-round-trip] because the encoder emits the canonical context and checksum, passes both input bounds, and meets every exact decoder check. In the other direction, the parser enforces unique context spelling, payload re-rendering equality, and equality to the deterministic checksum. Therefore every component of an admitted string equals the corresponding encoded component. [@thm:frame-injective] establishes uniqueness of framed inputs. Finite-output collision probabilities are modeled in [@prop:collision-bound].

## How the public checksum is computed `(POLYMOD/hdrs)` {#checksum-construction}

::: {.definition #def:context-checksum title="Public context checksum"}
Let $h$ be the ASCII prefix containing the version, namespace, epoch, and surface. Let $F(h)$ concatenate the ASCII octets shifted right by five, one zero, and each octet's low five bits, in order within each group. Let $B(V)$ be the 26 five-bit groups of the raw code bytes with the two zero padding bits. Compute the 30-bit remainder

$$
r=\operatorname{polymod}\bigl(F(h)\Vert B(V)\Vert 0^6\bigr)
\oplus \mathrm{0x2bc830a3}.
$$ {#eq:checksum-remainder}

Here $0^6$ is six zero symbols. The checksum is the six five-bit groups of $r$, high to low, mapped through the Bech32 alphabet.
:::

The exact context string for [@eq:checksum-remainder] is

~~~text
cs1:<namespace>:<epoch>:<surface>
~~~

`polymod` starts at 1 and applies the BIP 350 Bech32m generator recurrence, using the Bech32 alphabet `qpzry9x8gf2tvdw0s3jn54khce6mua7l` [@bech32m]. The equation processes $V$ recovered from the payload. It therefore binds the surface tag in the context without requiring the display glyphs as polynomial input. The argument in [@prop:surface-round-trip] uses canonical payload checks and checksum equality. The checksum is public error control. Evaluating substitutions or other channel errors for this envelope requires its own error model and input bounds, since BIP 350 studies a particular address format and length regime.
