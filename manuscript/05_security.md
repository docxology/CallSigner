# Cryptographic evidence for derivation, selection, and authentication `(TRUST)` {#cryptographic-evidence-and-trust-boundaries}

A reader may establish that an envelope decodes, a seed reproduces its value, or selected data contains the value. These decisions have distinct inputs and authorities. Digital signatures and fresh proof of key possession address two further questions: who approved selected bytes, and who is participating in this exchange. CallSigner provides the first three decisions. The other two are application-layer choices. This placement follows the separation of privilege and end-to-end arguments in [@saltzer1975; @saltzer1984].

| Evidence | Checked material | Claim supported on success |
| --- | --- | --- |
| Bech32m-derived checksum | Scoped envelope and recovered value | The spelling, value, and public suffix agree |
| Truncated HMAC-SHA-256 | Seed and exact namespace, epoch, and UUID frame | This seed reproduces the decoded value for the stated tuple |
| Selected snapshot lookup | Registry pin, scope, value, and as-of time | The selected registry admits this binding at the specified instant |
| Bound graph lookup | Both selected pins, registry cross-pin, and UUID | The binding has this record and these declared relations in the selected graph |
| Exact PNG digest | Complete PNG byte stream and a trusted digest | The selected portable image bytes match |
| External publisher signature | Canonical signed bytes, signature, and authorized verification key | The key authenticated the selected statement |
| External fresh response | Outstanding challenge, context, response, and authorized key | The responding party demonstrates possession for the bound exchange |

: Evidence and its source of authority. The first five rows describe checks on codec, snapshot, or export artifacts. The last two describe independent application-layer evidence. {#tbl:security-boundaries}

## Keyed derivation and observable linkage `(LINKAGE/3tmc)` {#keyed-derivation-public-error-control-and-linkability}

The fixed domain bytes name the derivation operation. The namespace length, fixed-width epoch, and fixed-width UUID make the input boundaries unambiguous [@thm:frame-injective]. Separation between uses of a shared seed requires each protocol to reserve a disjoint message domain. A namespace and epoch partition inputs; the seed's holder can evaluate the whole keyed function. The 32-byte seed format specifies width. Entropy depends on how those bytes were generated [@rfc4086]. Public fixture seeds are suitable for reproduction. Deployment seeds require protected generation, storage, and recovery.

HMAC is a symmetric message authentication primitive [@rfc2104; @bellare1996]. CallSigner uses a truncated output as a deterministic identifier. The computational interpretation in [@prop:prf-issuance-bound] separates uniform ideal prefixes from the PRF assumption for real HMAC. Verifying the identifier requires the seed. By comparison, a verifiable random function supplies a proof checkable with a public key [@rfc9381]. A registry reader has a different capability: it can check an enrolled binding in explicitly selected content without the seed.

The CallSigner suffix uses Bech32m polymod on the context and recovered value [@def:context-checksum]. PNG export also uses public error-control redundancy at a separate layer: a PNG chunk CRC covers its type and data [@png2025]. A SHA-256 digest of the complete PNG addresses byte identity. The checksum and the CRC provide public consistency checks at their respective boundaries. Authenticity comes from how the verifier acquired a digest or signature.

A consumer can compare scope and value across all three canonical surfaces using [@prop:surface-round-trip]. Reused keys within a namespace and epoch support joins across notes and handoffs. They also permit correlation by any observer able to decode them [@rfc6973]. The UUIDv7 time field becomes available to a reader who recovers the UUID [@rfc9562]. The graph can expose further relationships. [@thm:report-refinement] describes how exposing a finer observation changes the information available to a recipient.

::: {.proposition #prop:scoped-surface-linkage title="Surface-independent linkage under one registry"}
Let two admitted envelopes decode to scopes and values $(N_1,E_1,V_1)$ and $(N_2,E_2,V_2)$. They denote the same lookup key exactly when the triples are equal. If both resolve in the same validated registry, they return the same canonical UUID exactly when their lookup keys are equal.
:::

Canonical decoding recovers both triples independently of their surface tags. Within the same selected registry, value and UUID uniqueness give the equivalence for successful lookups. The selection matters. [@prop:resolution-dependence] gives the case where independent registries bind the same value to different records. This linkage test reveals equality of keys without requiring either registry data or a seed.

::: {.proposition #prop:cross-scope-value-experiment title="Value-only comparison across public scopes"}
Choose distinct public scopes $c_1,c_2$ and two distinct UUIDs $u,u'$. Compare two experiments that use frames $(c_1,u),(c_2,u)$ or $(c_1,u),(c_2,u')$, respectively. The candidate frames have never been queried in the shared prior transcript. The observer receives the two raw prefixes or their reserve-rejection markers. A random function induces equal observation laws in the two experiments. For uniform secret $K$ and the PRF bound in [@prop:prf-issuance-bound], a fixed computational test can differ in acceptance probability by at most $2\epsilon_F$ between the two real experiments.
:::

In either ideal experiment, the two frames are distinct and their fresh outputs are independent uniforms. Truncation and reserve handling yield the same law in both cases. In each experiment, switching from HMAC to the random function changes the acceptance probability by at most the individual PRF term. The triangle inequality gives the two-term bound. The model fixes the public scopes and excludes a registry, shared UUIDs, titles, timing and any contextual evidence that differs between the experiments. Sharing registry and graph records across scopes can reveal a common UUID directly. Scope choice changes framed input and receiver lookup. Application data determines which cross-scope joins a recipient can actually make.

::: {.proposition #prop:static-replay title="Static evidence remains replayable"}
For a deterministic decision $A(c;\theta)$ on envelope $c$ with fixed inputs $\theta$, if $A(c;\theta)$ succeeds once, the same $c$ succeeds again with those inputs. The inputs can include a seed, claimed UUID, selected snapshots, and explicit evaluation time.
:::

This is a determinism argument on identical inputs. A freshness interval can change the decision as time advances, while copies within an admitted interval may all resolve successfully. No observation in [@prop:static-replay] distinguishes a first presentation from a replay. The prediction bound in [@eq:fresh-frame-guessing] has a different target, namely a frame whose output remains unobserved.

## Snapshot integrity and pin authority `(PINNING/j1bg)` {#snapshot-identity-selection-authority-and-distribution}

::: {.definition #def:pin-authority title="Content evidence under a trusted pin"}
Let $b$ be admitted canonical bytes and $h$ an expected digest selected by the caller. Digest verification checks $H(b)=h$ for $H=\operatorname{SHA256}$. A verifier interprets this equality through a trusted association between $h$ and the intended artifact.
:::

Hash names give content a stable reference [@rfc6920].

The security experiments have distinct goals [@rogaway2004]. In a second-preimage experiment, the intended bytes are fixed and the search is for a distinct candidate with the same digest. In a collision experiment, both candidates can be chosen. A source that supplies both content and the expected digest can compute a consistent pair for its own content.

::: {.proposition #prop:trusted-pair-commitment title="Selected pair consistency"}
Let $B_R$ and $B_G$ be the canonical bytes of the admitted registry and graph. Let $h_R$ and $h_G$ be the two caller-selected pins. Write $\operatorname{regpin}(G)$ for the graph's declared registry digest. The pin part of successful paired resolution establishes

$$
\begin{aligned}
H(B_R)&=h_R, &
H(B_G)&=h_G,\\
\operatorname{regpin}(G)&=h_R.
\end{aligned}
$$ {#eq:trusted-pair-pins}

At the caller's instant $t$, CLI success additionally requires registry freshness and a graph record for the resolved registry UUID.
:::

In [@eq:trusted-pair-pins], the digest of the graph covers its registry cross-pin together with its titles and edges. A trusted registry pin by itself leaves the choice of a compatible graph open. Both trusted pins, plus $t$, select the evidence for a reproducible result. The graph's record for a document commits to the graph fields describing the document. A claim about its external file bytes needs a separate digest selected for that file. Read an authored graph relation as a recorded assertion. A record naming an entity or a source citation alone does not establish its truth.

The validity predicate in [@eq:registry-validity] tests signed or unsigned metadata at a caller-selected time. The update predicate in [@eq:registry-transition] compares two supplied candidates. A distribution authority needs a persisted trusted baseline to reject a rollback. Split views need additional observation or consistency mechanisms. For example, The Update Framework defines trusted signing roles, delegated authority, version checks, expiry, and file length and digest checks [@tuf]. Certificate Transparency illustrates consistency proofs relative to previously observed tree heads [@rfc9162]. These mechanisms address distribution histories beyond a local pair of snapshots.

## Publisher attestation and live proof `(ATTEST/tsd9)` {#external-attestation-and-live-exchanges}

::: {.definition #def:external-attestation title="Publication attestation and live proof"}
A publication attestation authenticates one selected statement $A$ under a key authorized for the statement's role and scope. A live proof binds an outstanding challenge $r$ to an application context $L$ under a key authorized for that exchange. The predicates below are abstract application boundaries. $\operatorname{SigOK}_{pk}$ verifies a signature under a trusted public key, and $\operatorname{Frame}$ denotes unambiguous, purpose-tagged serialization.

$$
\begin{aligned}
\operatorname{PublishOK}(A,\sigma)
&=\operatorname{SigOK}_{pk}(A,\sigma)
\land\operatorname{PolicyOK}(A,pk),\\
\operatorname{LiveOK}(r,L,\tau)
&=\operatorname{Outstanding}(r,L)
\land\operatorname{SigOK}_{pk}(\operatorname{Frame}(r,L),\tau).
\end{aligned}
$$ {#eq:external-evidence}
:::

For paired distribution, $A$ can bind the schema and namespace, epoch, expected registry and graph digests, a publication sequence or version, and the validity interval. The policy determines role authority, accepted keys, and rollback and expiry state. Signature unforgeability concerns creating a valid signature on a new message under the respective model [@goldwasser1988]. Trust in an approved key and the truth of an assertion are application decisions.

For a live exchange, $L$ identifies the action and its verifier or audience, gives the key its intended role, and identifies any relevant selected artifacts. A successful verifier accepts the challenge once under its session policy. A timestamp can limit a proof's validity window. Replay resistance also needs verifiable freshness, such as a nonce bound to the exchange and tracked by the verifier [@nist80063b4; @rfc9421]. Successful CallSigner decoding, derivation, and lookup may supply inputs to that exchange. The caller still supplies the fresh proof and authorization policy.
