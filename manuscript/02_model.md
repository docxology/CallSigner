# Objects, authorities, and contracts for local resolution `(MODEL)` {#model-and-assurance}

## Issuance inputs and authority boundaries `(INPUTS/5ucx)` {#objects-and-authorities}

::: {.definition #def:issuance-input title="Issuance inputs and allowed values"}
An issuance input is $(K,N,E,U)$. The seed $K$ is exactly 32 bytes. The namespace $N$ is an ASCII string matching [@tbl:context-domains]. The epoch $E$ is a positive 32-bit integer. The identity $U$ is a canonical UUIDv7. An allowed code value $V$ is a 16-byte string excluding the all-zero and all-one 128-bit patterns. The surface tag $s$ selects a reversible representation of $V$.
:::

| Symbol | Domain | Role |
| --- | --- | --- |
| $K$ | Exactly 32 bytes | Issuer or keyed verifier input |
| $N$ | ASCII `[a-z][a-z0-9-]{0,31}` | Public namespace |
| $E$ | Integer in $1,\ldots,2^{32}-1$ | Public epoch with exact integer type |
| $U$ | Lowercase hyphenated RFC-variant UUIDv7 | Identity with 16 network-order octets |
| $V$ | 16 bytes with two reserved strings excluded | Lookup value |
| $s$ | One of `v`, `b`, or `e` | Public representation selector |

: Issuance domains and their roles at the codec boundary. {#tbl:context-domains}

RFC 9562 specifies the UUIDv7 encoding and its network bit order [@rfc9562]. CallSigner validates that encoding. Disclosure can reveal the UUID's encoded millisecond timestamp. Its provenance and correspondence to an actual event are application assertions.

The seed holder can derive a value for an admitted tuple. The registry maintainer supplies a scoped mapping from a value to an identity. The reader selects a snapshot and uses its bindings under the application's policy. One person or service can assume several roles. Each role supplies different evidence to the verification paths in [@fig:assurance-paths].

![A seed holder recomputes the expected value from issuance inputs and compares it with a decoded code. A registry reader uses the decoded value to look up a binding in a separately selected snapshot. Both paths consume the same canonical decoding and answer different application questions.](../output/figures/assurance-paths.png){#fig:assurance-paths width=95%}

## What each verification step establishes `(VERDICT/eucf)` {#operation-contracts}

::: {.definition #def:assurance-verdict title="Scoped keyed comparison"}
Let $\operatorname{Decode}(c)=(N_c,E_c,s_c,V_c)$ for an admitted envelope $c$, and let $V_K(N,E,U)$ be the derived value for valid trusted inputs. The keyed verdict is

$$
\operatorname{Verify}_K(U,c;N,E)=
\begin{cases}
\text{true}, & (N_c,E_c,V_c)=(N,E,V_K(N,E,U)),\\
\text{false}, & \text{otherwise}.
\end{cases}
$$ {#eq:keyed-verdict}

A decoding failure produces false. Invalid trusted inputs or a reserved derivation result raise an error before decoding. The surface identifies how to recover $V_c$. Derivation consumes the context and UUID bytes.
:::

The implementation uses constant-time comparison for the 16-byte value in [@eq:keyed-verdict]. Parsing, scope checks, and error handling have their own execution paths. The cryptographic interpretation depends on key generation and the keyed-function assumptions. A copied code can verify again under the same inputs. Evidence about a live counterparty requires a fresh exchange bound to that party. [@bellare1996; @bellare2006; @rfc2104]

| Decision | Additional input | Meaning of success |
| --- | --- | --- |
| Decode envelope | Codec parameters | Canonical scope, surface, and value |
| Verify derivation | Seed, UUID, namespace, epoch | Equality with the recomputed value |
| Resolve registry | Selected snapshot | A scoped binding in that snapshot |
| Resolve project context | Registry and selected bound graph | One enrolled typed record and its declared relationships |
| Authorize an application action | Application policy and its evidence | Permission under that application's policy |

: Operation contracts. The explicit inputs determine the scope of each result. The application authorization row identifies the decision that consumes codec and registry evidence. {#tbl:design-choices}

::: {.proposition #prop:composed-identity-agreement title="Agreement of keyed and registry identity"}
Assume keyed verification accepts a claim for UUID $U$ and the same envelope resolves in a validated snapshot $S$. The two paths agree on $U$ exactly when the selected binding for $V_K(N,E,U)$ in $S$ carries $U$.
:::

**Argument.** The keyed verdict fixes the scope and value by [@eq:keyed-verdict]. Successful snapshot lookup consumes that scope and value and selects one binding by [@def:scoped-lookup]. Comparing the returned identity with the claimed UUID establishes the condition in [@prop:composed-identity-agreement]. A snapshot can contain opaque externally assigned values, so an application requiring this agreement checks both outcomes and equality of their identities. A seedless application uses the membership result alone under its selected data policy.

## Collision bounds for ideal output `(IDEAL/jxdx)` {#collision-model}

::: {.proposition #prop:collision-bound title="Collision bound in the ideal-output model"}
Assume $n$ distinct framed messages under a fixed key are modeled by independent uniform 128-bit outputs before reserve rejection. The chance that at least one pair collides satisfies

$$
\Pr(\text{collision})\leq \binom{n}{2}\,2^{-128}.
$$ {#eq:collision-bound}

The bound is first-order tight in the sparse regime where its right side is small. Its scope is the stated ideal model.
:::

Each of the $\binom{n}{2}$ unordered pairs has equality probability $2^{-128}$. Summing those probabilities gives [@eq:collision-bound]. One ideal raw output hits either reserved value with probability $2^{-127}$. The exact product appears in [@eq:collision-product], the effect of a nonuniform distribution in [@prop:collision-order-two], and the scoped enrollment budget in [@prop:scope-collision-budget]. Repeated evaluation of one tuple under a fixed key has the same value.

Derivation rejects reserved outputs. Registry construction rejects duplicate code values, UUIDs, and callsigns. These checks enforce per-snapshot uniqueness on admitted data. An issuance collision requires an explicit enrollment decision. The same-epoch update rule in [@prop:same-epoch-preservation] determines which bindings must be preserved when applying that decision.
