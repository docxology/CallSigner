# Model and design decisions

## Objects and authorities

::: {.definition #def:issuance-input title="Issuance inputs and allowed values"}
An issuance input is $(K,N,E,U)$. The seed $K$ is exactly 32 raw bytes. The namespace $N$ matches the ASCII grammar in [@tbl:context-domains]. The epoch $E$ is a positive 32-bit integer. The identity $U$ is a canonical UUIDv7. An allowed code value $V$ is a 16-byte string other than the all-zero and all-one strings. The surface tag $s$ selects a reversible representation of $V$.
:::

| Symbol | Domain | Boundary interpretation |
| --- | --- | --- |
| $K$ | Exactly 32 bytes | Secret supplied by the issuer or keyed verifier |
| $N$ | ASCII `[a-z][a-z0-9-]{0,31}` | Public context label |
| $E$ | Integer in $1,\ldots,2^{32}-1$ | Public epoch, excluding Boolean API values |
| $U$ | Lowercase hyphenated RFC-variant UUIDv7 | Identifier with 16 network-order octets |
| $V$ | 16 bytes with two reserved strings excluded | Opaque value used in a snapshot lookup |
| $s$ | One of `v`, `b`, or `e` | Public representation selector |

: Domains and roles in the CallSigner M0 reference. {#tbl:context-domains}

RFC 9562 specifies the UUIDv7 bit layout and network-order representation [@rfc9562]. M0 checks those encoding conditions and canonical text. A disclosed UUIDv7 can expose its encoded millisecond timestamp. The implementation has no evidence that this timestamp represents actual creation time or that a given identity was enrolled by a specific issuer.

The seed holder can derive a code for any accepted tuple. A registry maintainer can record an association between a code value and an identity. A registry consumer can test a binding in an explicitly selected snapshot. [@fig:assurance-paths] separates these paths by the inputs each consumes.

![Assurance paths. Seed holders compare a recomputed value with a decoded code. Registry readers instead look up that value within an independently selected snapshot.](../output/figures/assurance-paths.png){#fig:assurance-paths width=95%}

::: {.definition #def:assurance-verdict title="Scoped verification"}
Let $\operatorname{Decode}(c)=(N_c,E_c,s_c,V_c)$ for an admitted envelope $c$, and let $V_K(N,E,U)$ be the allowed derived value. For valid trusted inputs, the keyed verdict is

$$
\operatorname{Verify}_K(U,c;N,E)=
\begin{cases}
\mathrm{true}, & (N_c,E_c,V_c)=(N,E,V_K(N,E,U)),\\
\mathrm{false}, & \text{otherwise}.
\end{cases}
$$ {#eq:keyed-verdict}

A decoding failure produces false. Invalid trusted inputs or a reserved derivation result raise an error before decoding. The surface identifies how to recover $V_c$ and is not an extra input to $V_K$.
:::

The equality in [@eq:keyed-verdict] uses a constant-time byte comparison for the derived value. HMAC security analyses depend on assumptions about the keyed primitive and on the adversary model [@bellare1996; @rfc2104]. An observed static envelope can be reused by anyone who receives it. M0 has no fresh challenge, transcript binding, or speaker enrollment check to associate the verdict with a live counterparty. The public membership operation in [@def:scoped-lookup] consumes no seed and proves only a lookup result in the snapshot defined in [@def:registry-snapshot].

## Resolving the draft's six open questions

The reference resolves the initial ambiguities through the choices in [@tbl:design-choices]. Each choice has a wire rule, an executable check, or an explicit boundary for later work.

| Question | M0 decision |
| --- | --- |
| Who can verify a derivation? | A party with $K$ can recompute it. A seedless consumer can check membership in an explicit snapshot. |
| What is lossless? | The surfaces recover all 128 bits of the code value. The derivation has no defined inverse operation for UUIDs. |
| What bytes are normative? | A fixed domain string, a length-prefixed namespace, a four-byte epoch, UUID octets, ordered alphabets, strict padding, and a context-bound checksum. |
| What can a mnemonic recover? | A future mnemonic could recover seed material. Independent identities, labels, groups, and registry history need a backup design. |
| What does readback prove? | Repetition can help detect a transcription error. The static comparison contains no freshness challenge. |
| Which examples are test vectors? | Complete machine-readable fixtures provide exact input and output bytes checked by an independent oracle. |

: Decisions that resolve the draft's six open questions. {#tbl:design-choices}

## Collision model and policy

::: {.proposition #prop:collision-bound title="Collision bound in the ideal-output model"}
Assume $n$ distinct framed messages give independent uniform 128-bit values before rejection of reserved strings. The chance that at least one pair collides satisfies

$$
\Pr(\mathrm{collision})\leq \binom{n}{2}\,2^{-128}.
$$ {#eq:collision-bound}

When the right side is small it is also the first-order birthday approximation. This probability describes the stated ideal model.
:::

To obtain [@eq:collision-bound], count the $\binom{n}{2}$ unordered pairs and apply the union bound to their equality events, each of probability $2^{-128}$. The same ideal-output model used in [@prop:collision-bound] assigns probability $2^{-127}$ per output to hitting either of the two reserved values. Repeated evaluation of the same tuple under a fixed seed returns the same value, so it does not constitute a new independent draw.

The derivation rejects either reserved result without rehashing or substituting a counter. Registry construction also rejects any duplicate code value, UUID, or callsign. These checks enforce uniqueness within each accepted snapshot even though the derivation has a finite output space. If issuance encounters a collision, publication requires an explicit policy decision, such as an epoch transition. [@prop:same-epoch-preservation] gives the preservation rule for ordinary additions.
