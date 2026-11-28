# Registry membership, digests, and update rules `(REGISTRY)` {#registry-methods}

## Snapshot structure and validation checks `(VALIDATE/ms8n)` {#structure-and-validation-layers}

::: {.definition #def:registry-snapshot title="Validated snapshot and bindings"}
A validated snapshot $S$ has namespace $N_S$, epoch $E_S$, stable version $v_S$, generation time $g_S$, expiry time $x_S$, and records $R_S$. Each record $r=(U,L,V,T)$ contains a canonical UUID, a callsign label, a code value, and a sorted tuple of tags. The projections from $R_S$ to $U$, $L$, and $V$ are each injective. The timestamps are canonical whole-second UTC with $g_S<x_S$. The registry constructor stores records and lookup indexes with immutable values.
:::

The wire object has format identifier `callsigner-registry` and schema version `1.0.0`. Callsigns are constrained uppercase ASCII, and code values are exactly 32 lowercase hex digits for the allowed bytes in [@def:issuance-input]. Additional properties are rejected at the document and entry boundaries. [@tbl:registry-validation] maps each invariant to the stage that can enforce it.

| Layer | Check at that boundary | Failure prevented |
| --- | --- | --- |
| Byte input | Bounded strict UTF-8 with no BOM | Alternate input encodings and nonconforming byte streams |
| Parsing | Unique object keys, finite JSON values, bounded copied nesting | Ambiguity before structural validation |
| Schema | JSON Schema 2020-12 types, lengths, grammars, and closed shapes | Unknown fields and structurally invalid bindings |
| Runtime | Exact epoch representation, timestamp ordering, independent uniqueness of UUIDs, callsigns, and values | Host-language ambiguities and conflicting records |
| Normalization | Stable canonical bytes and optional digest pin | Drift in selected snapshot content |

: Registry validation stages. Each stage consumes validated input from the adjacent stage. {#tbl:registry-validation}

RFC 8259 recommends unique object member names and notes divergent receiver behavior when they are duplicated [@rfc8259]. The parser checks uniqueness during object construction. JSON Schema 2020-12 can then enforce the structural vocabulary [@jsonschema2020]. Admission first applies a check compiled from the same schema that can only confirm clearly valid data, and it runs the full validator for everything else, so the validator still issues every rejection [@prop:fast-acceptance]. Lookup uniqueness across specific record fields and temporal ordering are application invariants, so the runtime checks them explicitly. The program also validates the whole-second timestamps and the host-language representation of an epoch.

The constructor limits incoming encoded bytes and canonical bytes to 5 MiB independently. It also admits at most 100,000 entries and enforces a depth limit of 16 while isolating JSON values from the caller. A snapshot must satisfy both the entry-count and byte limits. The parser rejects non-finite numeric extensions and duplicate keys, and construction rejects invalid Unicode, including surrogate code points.

## Canonical bytes and digest-pinned lookup `(CANON/o6aw)` {#canonical-content-identity}

::: {.definition #def:canonical-snapshot title="Canonical bytes and snapshot identity"}
For an admitted registry object $X$, let $A(X)$ normalize its entries by ascending canonical UUID, sort each tag list, and materialize missing tags as an empty list. Let $J$ serialize that normalized object to compact UTF-8 JSON with recursively sorted object keys, separators containing no extra whitespace, and no trailing newline. Define

$$
\begin{aligned}
B(X)&=J(A(X)),\\
H(X)&=\operatorname{SHA256}\bigl(B(X)\bigr).
\end{aligned}
$$ {#eq:snapshot-identity}

The displayed snapshot identifier is lowercase hexadecimal $H(X)$.
:::

The profile in [@eq:snapshot-identity] is defined over the closed CallSigner data model. RFC 8785 specifies a general JSON canonicalization scheme with its own property sorting and number serialization rules [@rfc8785]. CallSigner also sorts application records and tag lists. Its normalization gives an equivalence relation on admitted inputs.

::: {.proposition #prop:canonical-equivalence title="Normalization preserves the selection pin"}
For two admitted inputs $X,X'$ with the same normalized data $A(X)=A(X')$, their canonical bytes, pin, scope, freshness predicate, and lookup functions agree.
:::

**Argument.** The deterministic serializer in [@def:canonical-snapshot] produces equal bytes for equal normalized inputs, and SHA-256 processes those same bytes. The scope, timestamps, and lookup records are fields of the normalized data. Consequently whitespace, object-key order, entry order, and tag order are immaterial once syntax and schema admission succeeds. [@prop:canonical-equivalence] establishes this direction of the result from normalized data equality.

The digest serves as a content reference in the sense discussed for hash names in RFC 6920 [@rfc6920]. The reader loads bytes, normalizes them, and compares the computed digest with a pin supplied through its selected channel. The channel gives the reference its authority. Different inputs with the same stable version can describe different canonical contents.

::: {.definition #def:scoped-lookup title="Exact lookup in one snapshot"}
Let $I_S(V)$ index the unique record having code value $V$ in the validated snapshot $S$. The operation applies when decoding succeeds and $(N_c,E_c)=(N_S,E_S)$. In that case it returns $I_S(V_c)$ if the value occurs in the index. A decode failure, context mismatch, or missing entry is an explicit lookup error.
:::

The tag $s_c$ affects decoding and its checksum. The index consumes only the recovered value in the admitted scope. [@prop:surface-round-trip] implies that all three canonical surfaces for the same valid scope and value select one record. The lookup consumes an immutable snapshot and can be reproduced using the same inputs. [@tbl:design-choices] states the distinct inputs needed for keyed comparison and application decisions.

## Expiry and admissible snapshot updates `(FRESH/g9zk)` {#time-and-transitions}

::: {.definition #def:registry-freshness title="Freshness at an explicit instant"}
For an explicitly timezone-aware UTC instant $t$, the validity interval is left-closed and right-open.

$$
\operatorname{Fresh}(S,t)\iff g_S\leq t<x_S.
$$ {#eq:registry-validity}

The CLI requires both the selected digest and a time satisfying [@eq:registry-validity] before expansion. The library exposes the time check separately from the lookup in [@def:scoped-lookup].
:::

::: {.definition #def:registry-transition title="Local update admissibility"}
Compare two validated snapshots $S_0$ and $S_1$ from the same namespace. Equality of their canonical bytes is an admitted no-op. Otherwise, write $v_i$ for the stable version's numeric triple and let $M_i$ map an identity to its complete record. Use $\operatorname{graph}(M_i)$ for the set of identity-record pairs in that map. Admit the candidate exactly when

$$
\begin{aligned}
v_1&>_{\mathrm{lex}}v_0,\qquad E_1\geq E_0,\qquad g_1\geq g_0,\\
E_1=E_0&\implies \operatorname{graph}(M_0)\subseteq\operatorname{graph}(M_1).
\end{aligned}
$$ {#eq:registry-transition}

The inclusion is non-strict. Metadata-only changes are allowed at the same epoch under the stated constraints. The candidate's expiry must satisfy its own snapshot interval. This predicate imposes no monotonicity on expiry. Use [@def:registry-freshness] to check the candidate at a particular time.
:::

[@fig:registry-transitions] illustrates the decisions in [@eq:registry-transition] and the separate no-op case.

![Local registry update decision. Same-epoch updates retain all existing bindings. Higher epochs can replace the active record set under the same namespace and monotone version, epoch, and generation constraints.](../output/figures/registry-transitions.png){#fig:registry-transitions width=95%}

::: {.proposition #prop:same-epoch-preservation title="Preservation of existing bindings"}
Every record in an accepted snapshot remains the same in each later snapshot reached by a chain of admitted updates within one epoch.
:::

**Argument.** A no-op retains the same map. Every nonidentical same-epoch update includes the base map's identity-record pairs in the candidate map, by [@def:registry-transition]. Each map has a unique record for each identity by [@def:registry-snapshot]. Inclusion therefore preserves the whole record, including callsign, value, and tags. Transitivity gives the result for a chain. An epoch increase removes the inclusion condition, and [@def:scoped-lookup] requires an envelope with the selected snapshot's epoch.

The stated transition relation is relative to the pair the caller supplies. The consumer chooses a trusted base when it uses that predicate to evaluate a candidate. The Update Framework's signed roles, version and expiry metadata, and length and hash checks illustrate the additional decisions made by a distribution authority [@tuf]. CallSigner consumes the selected pair for a local comparison and consumes the selected pin for a local content check.

```{=latex}
\FloatBarrier
```
