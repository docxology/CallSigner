# Resolve codes with pinned registries and graphs `(REGISTRY)` {#registry-methods}

## What makes a registry snapshot valid? `(VALIDATE/ms8n)` {#structure-and-validation-layers}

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

The parser checks for unique member names during JSON object construction, before later stages can interpret duplicate keys differently. Structural admission uses the current schema. In [@prop:fast-acceptance], a fast check compiled from that same schema can certify a valid structure and sends any other case to the full validator, which supplies the rejection. The runtime separately checks timestamp order, exact epoch representation, and uniqueness across record fields. [@rfc8259; @jsonschema2020]

The constructor limits incoming encoded bytes and canonical bytes to 5 MiB independently. It also admits at most 100,000 entries and enforces a depth limit of 16 while isolating JSON values from the caller. A snapshot must satisfy both the entry-count and byte limits. The parser rejects non-finite numeric extensions and duplicate keys, and construction rejects invalid Unicode, including surrogate code points.

## How a SHA-256 digest identifies a snapshot `(CANON/o6aw)` {#canonical-content-identity}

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

The reader admits and normalizes the input, then compares the computed digest with the expected pin. Hash naming supplies the content reference. The channel supplying the pin establishes which content the caller meant to select. A version is useful for ordering candidate updates. Two snapshots at the same version can still represent different canonical content. [@rfc6920]

::: {.definition #def:scoped-lookup title="Exact lookup in one snapshot"}
Let $I_S(V)$ index the unique record having code value $V$ in the validated snapshot $S$. The operation applies when decoding succeeds and $(N_c,E_c)=(N_S,E_S)$. In that case it returns $I_S(V_c)$ if the value occurs in the index. A decode failure, context mismatch, or missing entry is an explicit lookup error.
:::

The tag $s_c$ affects decoding and its checksum. The index consumes only the recovered value in the admitted scope. [@prop:surface-round-trip] implies that all three canonical surfaces for the same valid scope and value select one record. The lookup consumes an immutable snapshot and can be reproduced using the same inputs. [@tbl:design-choices] states the distinct inputs needed for keyed comparison and application decisions.

## Resolve the UUID to a record and its links `(RESOLVE/q5mt)` {#typed-graph-resolution}

A registry supplies the UUID bound to a scoped value. A separate project graph gives an enrolled UUID a record kind, display title, and outgoing relations. The four kinds are Project, Task, Document, and Entity. Entity records can represent people, teams, or other named actors. A graph can cover a subset of the registry and stores the canonical digest of the registry it uses.

The v1 `callsigner-project-graph` object has a closed JSON schema. It admits 1 to 10,000 unique record UUIDs, at most 256 outgoing relations per record, and at most 2 MiB of raw UTF-8 and canonical JSON independently. A title is a printable display string of 1 to 160 Unicode code points without surrounding whitespace. Printability follows the admitting Python interpreter's Unicode data, so admission can differ for newly assigned characters. Admission checks that each UUID is enrolled in the registry, that each relation target has a graph record, and that no relation is repeated within a record. Canonical graph serialization uses the compact UTF-8 profile in [@def:canonical-snapshot], sorts records by UUID and each relation list by relation and target, and preserves titles exactly. Interpreters that admit the same graph produce the same canonical bytes and SHA-256 digest.

::: {.definition #def:project-context title="Project membership and in-scope edges"}
Let $G(u)$ denote the typed record keyed by UUID $u$ in graph $G$, and let $E_G$ be its set of directed relation triples. A project $p$ has a set of direct members given by its outgoing containment edges.

$$
C_G(p)=\{u:(p,\mathrm{contains},u)\in E_G\}.
$$ {#eq:project-members}

Let $P_G(u)=\{p:u\in C_G(p)\}$ be the projects that contain $u$. Every non-project record satisfies $P_G(u)\ne\varnothing$. For every admitted non-containment edge $(u,r,w)$,

$$
P_G(u)\subseteq P_G(w).
$$ {#eq:project-edge-scope}

Each edge also obeys the endpoint kinds in [@tbl:project-relations].
:::

| Relation | Admitted source | Admitted target |
|---|---|---|
| `contains` | Project | Task, Document, or Entity |
| `uses` | Task | Document |
| `assigned-to` | Task | Entity |
| `authored-by` | Document | Entity |

: Admitted relation and endpoint kinds. Both endpoints occur in the graph, and the selected registry enrolls every graph UUID. {#tbl:project-relations}

The directed triples follow the source, relation, and target structure used in Web Linking [@rfc8288]. An `authored-by` relation records an attribution claim, comparable to the role of attribution in PROV-DM [@prov2013].

::: {.proposition #prop:closed-project-roster title="Closure of a project's direct roster"}
If $u\in C_G(p)$ and $u$ has an outgoing relation to $w$, then $w\in C_G(p)$.
:::

**Argument.** A member of a direct roster is a task, document, or entity, so its outgoing edges are non-containment edges by [@tbl:project-relations]. Apply [@eq:project-edge-scope] to $p\in P_G(u)$ to conclude $p\in P_G(w)$. When projects share a record, each containing project includes the targets of that record's outgoing relations.

**Pinned lookup of typed records.** Choose a registry $S$ and graph $G$ by their separate canonical SHA-256 digests. Validate their binding and select the instant $t$ for registry freshness. Let $\operatorname{id}$ extract the UUID from a registry binding and $\operatorname{expand}_{S}$ perform the exact lookup in [@def:scoped-lookup]. Under the admitted pair, resolve an envelope $c$ by joining on the returned UUID.

$$
\operatorname{resolve}_{S,G,t}(c)
  = G\!\left(\operatorname{id}(\operatorname{expand}_{S}(c))\right).
$$ {#eq:project-resolution}

::: {.definition #def:bound-snapshot-pair title="Admission of a selected registry and graph"}
Write $h_S,h_G$ for the caller-selected digests and $H_S,H_G$ for the digests calculated over the admitted canonical data. Let $\operatorname{registry}(G)$ denote the stored registry digest in the graph. The CLI requires

$$
H_S=h_S,\quad H_G=h_G,\quad
\operatorname{registry}(G)=H_S,\quad
\operatorname{Fresh}(S,t).
$$ {#eq:bound-snapshot-admission}

Graph validation also requires unique UUID keys enrolled in $S$ and the endpoint and membership rules in [@def:project-context].
:::

The composition in [@eq:project-resolution] is defined only when both lookups succeed. The CLI reports an error for an undefined lookup. A project lookup returns the project and its direct member records with their outgoing relations. A task, document, or entity lookup returns that record and its outgoing relations. The library checks freshness separately from its deterministic lookup. Applications can evaluate it at the instant selected for their workflow.

::: {.proposition #prop:project-surface-invariance title="Surface-invariant project resolution"}
For fixed admitted $S$, $G$, and $t$, two valid envelopes with the same namespace, epoch, and raw value both fail resolution or select the same typed record. For a project record, they also select the same typed member roster.
:::

**Argument.** By [@prop:surface-round-trip], both decoders recover the same raw value. The scoped registry key is the same, so the lookups have the same outcome. If both lookups succeed, the unique graph record and its containment edges determine the result.

## Bind a citation to an exact document revision `(CITATION/g9qb)` {#citation-evidence-method}

A Document UUID can identify a work or an edition according to the application's enrollment policy. The application associates bibliographic metadata, such as a DOI or edition, with that UUID and records individual citation occurrences. CiTO distinguishes a reference made in a citing work from the cited bibliographic resource and gives a vocabulary for citation purposes [@shotton2010cito].

::: {.definition #def:editorial-citation title="Document identity and citation occurrence"}
For an application that tracks references, let $O=(d,a,u,\ell,r)$ record a citing document UUID $d$, local citing anchor $a$, cited document UUID $u$, cited locator $\ell$, and purpose $r$. The source projection sends the occurrence to its target identity.

$$
\pi_{\mathrm{source}}(d,a,u,\ell,r)=u.
$$ {#eq:citation-source-projection}

An application can bind each locator to a document revision when it requires edition-specific references.
:::

Several occurrences can refer to the same Document UUID and reuse its envelope in the same scope. A publication workflow can require both cited and citing documents to be known inputs of a selected task $q$. Define that task's document dependencies by its outgoing `uses` relations.

$$
U_G(q)=\{u:(q,\mathrm{uses},u)\in E_G\}.
$$ {#eq:task-document-dependencies}

For this policy, resolve the task and both documents under the same selected pair and check $q\in C_G(p)$ and $\{d,u\}\subseteq U_G(q)$ for the focal project $p$. The graph and registry pins select the identity and relation assertions. To verify a quotation in specified revisions, the application compares the digest of each document's bytes with its expected revision digest, locates the specified passages, and compares the quoted text. These checks establish separate evidence about the selected document bytes and the occurrence in those bytes.

## When a registry expires or can be replaced `(FRESH/g9zk)` {#time-and-transitions}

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
