# Portfolio closure and comparisons across views `(PORTFOLIO)` {#callsign-portfolios}

The Harbor coordinator prepares two handoffs from the Full roster in [@tbl:project-catalog]. For Field, the immediate job is inspecting the landing. The handoff needs INSPECT, the CHECKLIST procedure, and the FIELD team record. For Review, the immediate job is publishing GUIDE. The handoff needs PUBLISH, both document records, and the REVIEW and FIELD entities referenced by their relationships.

Both recipients can use the same `HARBOR` project envelope in `harbor/7`. Each recipient opens the selected roster by providing the relevant files and pins. Field and Review are the handoff names. FIELD and REVIEW are callsigns for entity records inside the roster.

## Smallest roster preserving dependencies `(CLOSURE/yuyt)` {#construct-a-complete-handoff-from-requested-members}

::: {.definition #def:callsign-portfolio title="Callsign portfolio"}
Fix an admitted registry and graph pair $S,G$ at evaluation time $t$ as in [@def:bound-snapshot-pair]. Choose a focal project $p$ and a set $A\subseteq C_G(p)$ of requested direct members. A callsign portfolio for $p$ supplies a separately selected snapshot pair carrying $p$, the requested members, and every target reached by following their non-containment edges. Its project edges name exactly that retained roster. The pair, its two expected digests, and the selected evaluation time identify the resolution context. An envelope still has the scope and meaning given in [@def:envelope].
:::

For a direct member $u$, let $D_G(u)$ be its set of outgoing targets by uses, assigned-to, and authored-by. Every such target lies in the same roster by [@prop:closed-project-roster]. Compute the retained member set $L_G(A)$ by ascending iteration inside $C_G(p)$.

$$
X_0=A,\qquad
X_{k+1}=X_k\cup\bigcup_{u\in X_k}D_G(u),\qquad
L_G(A)=\bigcup_{k\geq 0}X_k.
$$ {#eq:portfolio-closure}

::: {.theorem #thm:portfolio-least-closure title="Least roster preserving every outgoing member relation"}
The iteration in [@eq:portfolio-closure] stabilizes after at most $\min(2,\lvert C_G(p)\rvert-\lvert A\rvert)$ strict growth steps. Its result is the unique least roster that contains $A$ and preserves every outgoing relation from each retained member. Each admitted portfolio with only the focal project and those preservation rules must include every member of $L_G(A)$.
:::

Each strict step adds at least one roster member. The types in [@tbl:project-relations] bound dependency paths separately. Assign ranks two, one, and zero to tasks, documents, and entities. Each non-containment edge lowers rank, so a path of two edges reaches the end of any dependency chain. Stabilization gives closure under $D_G$. If a set $B$ contains $A$ and every outgoing target of each of its members, induction gives $X_k\subseteq B$ for every $k$, so $L_G(A)\subseteq B$. [@thm:portfolio-least-closure] is a finite instance of monotone fixed-point reasoning [@tarski1955]. Its scope is the policy of retaining all outgoing member relations.

::: {.proposition #prop:portfolio-composition title="Composition of requests in a fixed project"}
For requests $A,B\subseteq C_G(p)$ evaluated against the same graph,

$$
\begin{aligned}
L_G(A\cup B)&=L_G(A)\cup L_G(B),\\
A\subseteq B&\implies L_G(A)\subseteq L_G(B),\\
L_G(L_G(A))&=L_G(A).
\end{aligned}
$$ {#eq:portfolio-union}
:::

The union of two target-closed sets is target-closed, so it contains the least closure for the combined request. Conversely, that least closure is closed and contains both requests separately, so it contains both individual closures. The union identity implies monotonicity, and closure applied to an already closed roster gives the same roster. [@prop:portfolio-composition] governs the retained member sets. Each packaged pair still needs its own validated bytes and selected pins.

## Graph-only and paired registry selection `(SELECT/u3gu)` {#select-context-or-select-membership}

Keep $p$ as a Project record and replace its contains edges with exactly $L_G(A)$. Copy the retained members with all their outgoing edges. Their original types and titles remain, and the focal project contains every surviving dependency target. Here are two ways to pair that reduced graph with a registry.

- **Graph-only.** Keep the full registry $S$ and its pin. Deliver the reduced graph with its own pin and with the same bound registry digest.
- **Paired.** Select a registry containing just $p$ and the retained members. Keep their original records, namespace, and epoch. Bind the reduced graph to that registry's canonical digest and select both pins. A strict subset at the same epoch fails the inclusion condition in [@eq:registry-transition]. This separately provisioned inventory is an explicit selection under [@def:bound-snapshot-pair].

::: {.proposition #prop:portfolio-resolution title="Preservation and stage of absence"}
Consider an envelope $c$ for an identity $u$ in the original registry with the admitted scope. Keep the selected time and admission conditions fixed. In either portfolio mode, if $u\in L_G(A)$, then project resolution returns the same member and outgoing relations as the full pair. If $u=p$, it returns that project with the selected direct roster. For any omitted $u$, graph-only resolution finds a registry binding and lacks a graph record. Paired resolution lacks a registry binding. Write $\operatorname{Dom}_U$ for the successful UUIDs under probes of the original enrolled values at the selected time. Both modes have the same successful project domain.

$$
\operatorname{Dom}_U(\mathrm{graph\ only})
=\operatorname{Dom}_U(\mathrm{paired})
=\{p\}\cup L_G(A).
$$ {#eq:portfolio-domain}
:::

The registry entries for shared identities retain their original values, callsigns, and UUIDs. The resolver uses their unchanged lookup keys. In the graph-only case, graph lookup restricts the original registry's resolution domain. In the paired case, registry lookup already restricts that domain. [@prop:portfolio-resolution] follows by applying the partial join in [@eq:project-resolution] to the selected files. Pin and freshness checks precede the outcomes in [@eq:portfolio-domain].

## Compare Field and Review handoffs `(HANDOFF/ochd)` {#field-and-review-handoffs}

Start the Field request with INSPECT. Its task links add CHECKLIST and FIELD. CHECKLIST credits the same team, so every one of those links has a target in the resulting handoff. Start Review with PUBLISH. That task uses both CHECKLIST and GUIDE and points to REVIEW for assignment. The GUIDE authorship link also points to REVIEW. Following CHECKLIST's authorship link adds FIELD to Review. Both portfolios retain HARBOR as the focal project and preserve those outgoing relations.

[@fig:portfolio-views] compares the Full baseline with both packaged variants of Field and Review. The rosters intersect at CHECKLIST and FIELD. Including HARBOR, the two reduced graphs share three UUIDs and three directed edges. The union of their rosters is the full six-member roster, as in [@eq:portfolio-union].

![Resolution of seven Harbor callsigns under five selected file pairs. Full has seven graph records and thirteen edges. Field retains four records and six edges, and Review retains six records and ten edges, including contains links in each count. Both modes of a view resolve its included UUIDs. The full registry in each graph-only view still maps omitted values to UUIDs. The paired subset inventory misses those values at the registry lookup. All outcomes preserve the original envelopes at the fixture instant, 2026-11-17T12:00:00Z.](../output/figures/portfolio-views.png){#fig:portfolio-views width=98%}

| Probe | Full resolution | Field resolution | Review resolution |
|---|---|---|---|
| HARBOR | Six direct members | INSPECT, CHECKLIST, FIELD | PUBLISH, CHECKLIST, GUIDE, FIELD, REVIEW |
| INSPECT | Checklist and field assignment | Same as Full | Miss |
| PUBLISH | Two documents and review assignment | Miss | Same as Full |
| CHECKLIST | Author link to FIELD | Same as Full | Same as Full |

: Sample results across views. Graph-only and paired modes agree on successful records and returned rosters. For each miss, the mode determines whether failure occurs at registry lookup or graph lookup. Work relationships are assertions in the selected records. {#tbl:portfolio-probes}

The replay probes all 21 envelopes against each of the five file pairs. It returns 21 typed results for Full, 12 for each Field pair, and 18 for each Review pair. Those totals count distinct envelope inputs across the three surfaces. [@tbl:portfolio-file-lengths] gives the canonical byte lengths of the selected files.

| Selected pair | Registry bytes | Graph bytes | Sum |
|---|---:|---:|---:|
| Full | 1,190 | 1,888 | 3,078 |
| Field, graph-only | 1,190 | 1,047 | 2,237 |
| Field, paired | 761 | 1,047 | 1,808 |
| Review, graph-only | 1,190 | 1,559 | 2,749 |
| Review, paired | 1,046 | 1,559 | 2,605 |

: Canonically serialized data for each selected pair. The graph copies for a given roster use different registry digests of the same width, yielding equal byte lengths. The sum covers the two data files. Transport and envelope widths follow separate accounting. {#tbl:portfolio-file-lengths}

Replay the example using the project checkout and the CallSigner Python environment. The frozen summary is in `examples/portfolios/results.json`.

~~~sh
python examples/portfolios/replay.py --check
~~~

## Information revealed by status flags `(FLAGS/mih7)` {#information-in-the-reported-outcome}

A count of retained records measures file scope. A probability model and an observation rule determine information revealed by a lookup. Fix the public universe of the seven Harbor UUIDs and draw a UUID $U$ uniformly from it. Use its canonical envelope at the fixture instant. Hold the selected file pairs fixed. The observer knows the universe, outcome rule, and selected views, and sees only the reported outcome $O$. The observer in this experiment does not receive the envelope or its raw value.

::: {.proposition #prop:portfolio-observation title="Information of a deterministic report on a uniform catalogue"}
Partition the $m$ candidates into nonempty classes whose members give the same report $O$. If $n_o$ is the size of the class for report $o$, then

$$
\begin{aligned}
I(U;O)&=\log_2 m-\frac{1}{m}\sum_o n_o\log_2 n_o,\\
P_{\max}(U\mid O)&=\frac{\lvert\operatorname{im}(O)\rvert}{m}.
\end{aligned}
$$ {#eq:portfolio-observation}

Here $P_{\max}(U\mid O)$ is the mean success probability of an optimal single guess after observing the report.
:::

The posterior is uniform within each class, which occurs with probability $n_o/m$. Its conditional entropy is $\log_2 n_o$ and its optimal one-guess probability is $1/n_o$. Averaging yields [@eq:portfolio-observation]. Shannon entropy measures mean information, and the success probability addresses a separate guessing objective [@shannon1948; @smith2009].

If the report is only a status flag, group all failures into one miss. For a view resolving $s$ of the $m$ candidates, the two nonempty class sizes come from $s$ and $m-s$, with any empty class omitted. In [@fig:portfolio-information], Full gives constant success. Field splits the catalogue into four hits and three misses, and Review splits it into six hits and one miss. Observing both flags for the same identity gives three classes of sizes three, one, and three, corresponding to success in both views, Field only, and Review only. The joint report yields 1.449 bits under this model.

![Status-only observation classes on the known seven-UUID Harbor catalogue under a uniform draw. Full gives one class of seven and 0 bits. Field gives classes of four and three and 0.985 bits. Review gives classes of six and one and 0.592 bits. The pair of flags for the same UUID gives classes of three, one, and three and 1.449 bits. All failure stages map to one miss. These values are evaluations of the specified model.](../output/figures/portfolio-information.png){#fig:portfolio-information width=98%}

::: {.proposition #prop:portfolio-joint-observation title="Marginal information from a second view"}
For two reports $O_F$ and $O_R$ computed on the same draw $U$,

$$
I(U;O_F,O_R)=I(U;O_F)+I(U;O_R\mid O_F).
$$ {#eq:portfolio-joint-observation}
:::

The mutual-information chain rule gives [@eq:portfolio-joint-observation]. In the seven-UUID binary-status example, Review adds 0.464 bits after Field. Field adds 0.857 bits after Review. The sum of the two separate reports' information exceeds the joint result by 0.128 bits. These differences concern two observations of the same UUID under the uniform catalogue model. Report order changes the marginal contribution and leaves the final information unchanged.

If the report instead reveals a UUID on success and a common marker on failure, each hit forms its own singleton. The misses remain one class. [@tbl:portfolio-identity-information] shows the result. With the assumed complete catalogue, a single possible miss identifies its UUID. Review therefore gives as much identity information as Full for this richer report, even though its file has one fewer record.

| Report source | Class sizes | Mutual information (bits) | Best success in one guess |
|---|---|---:|---:|
| Full | Seven singletons | 2.807 | $7/7$ |
| Field | Four singletons and one triple | 2.128 | $5/7$ |
| Review | Seven singletons | 2.807 | $7/7$ |

: Identity-on-success reports and one common failure marker under the uniform seven-UUID experiment. Best success averages over reports. The Review miss is a singleton because INSPECT is the only candidate outside that view. {#tbl:portfolio-identity-information}

The calculations apply to the declared report alone. A recipient who has the full registry can resolve every original binding, including the three outside Field. Recipients comparing portfolios can join shared UUIDs and code values in their common scope. Snapshot delivery limits which rows that handoff directly provides. Authority over delivery, document access, and any further use belongs to the application, as in [@saltzer1975; @saltzer1984].

## Reproducible exports across views `(EXPORT/56b5)` {#export-the-selected-columns}

One export evaluates an ordered set of labelled envelopes against an ordered set of selected snapshot pairs, all at the same UTC instant. The CLI checks the two pins for each pair before passing the admitted snapshots to the builder. The builder checks graph-to-registry binding, registry freshness, and canonical query envelopes. Each admitted cell then records a typed result, a registry-only result, a registry miss, or a scope mismatch [@tbl:portfolio-export-status]. The title and row and column labels describe the operator's selection. The scoped envelope and selected pair determine each lookup.

::: {.definition #def:portfolio-export title="Structured portfolio export"}
Let $x=(Q,C,t,a,\rho)$ comprise the ordered queries $Q$, the ordered admitted pairs $C$, the evaluation instant $t$, the presentation annotations $a$, and the renderer profile $\rho$. The export evaluates the ordered cell matrix $M_t(Q,C)$ and emits canonical JSON bytes $J$ and portable image bytes $P$. The JSON carries the full envelopes and cells, the selected registry and graph digests, the evaluation instant, and the image profile, dimensions, and digest.
:::

Use $H$ for SHA-256 and $J_{\mathrm{png}}$ for the digest in the parsed JSON's `png.sha256` field. The exporter records

$$
J_{\mathrm{png}}=H(P).
$$ {#eq:portfolio-image-digest}

::: {.definition #def:portfolio-visual-projection title="Visible fields of a portfolio plate"}
For admitted JSON $J$, define $\pi(J)$ to retain the output title and UTC instant, the ordered row and column labels and scopes, row surface tags, and each cell's status and available callsign and kind. The profile determines how those fields become a grid. Full query envelopes, graph titles, relation targets, UUIDs, and snapshot digests remain in the structured evidence.
:::

The rendered bytes obey $P=\rho(\pi(J))$. The profile fixes bitmap glyphs, palette, tiling, scanline encoding, and the PNG chunk sequence. Stored DEFLATE blocks fix the compression representation [@png2025; @rfc1951].

::: {.proposition #prop:portfolio-export-replay title="Byte-level replay under fixed inputs"}
For fixed $x$ as defined in [@def:portfolio-export], the exporter returns the same ordered cells and pair $(J,P)$ on repeat evaluation. A replay can select file paths or input JSON whitespace that differ from the original as long as they lead to the same admitted selection.
:::

To establish [@prop:portfolio-export-replay], apply the deterministic partial join in [@eq:project-resolution] to each admitted column, in input order. The renderer receives [@def:portfolio-visual-projection]. Canonical serialization then records the full result and the digest in [@eq:portfolio-image-digest]. File paths locate the selected inputs and are absent from the output JSON. Repeating the digest computation over an image re-encoded by another program can yield a different value even when its pixels are equal.

## Information retained in the PNG `(IMAGE/6s71)` {#what-the-image-reveals}

::: {.proposition #prop:portfolio-image-noninvertibility title="One image can summarize different valid reports"}
For the fixed v1 renderer, there exist admitted inputs $x_0,x_1$ with distinct structured outputs $J_0\ne J_1$ and byte-identical images $P_0=P_1$. Image byte equality therefore leaves some differences in the selected graph and the resolved records undetermined.
:::

Consider a one-row export at the Harbor fixture instant with title `FIELD CHECKLIST EVIDENCE`, column label `FULL`, and the Base32 CHECKLIST envelope in a row labelled `CHECKLIST`. Select the full Harbor registry and graph. Change just the graph record title from `Field checklist` to `Field checklist (revision two)`, validate the graph, and select its new digest. The displayed callsign, kind, status, scope, and annotations are identical. The title and graph pin differ in the canonical JSON. The equal $\pi(J)$ values render identical PNG bytes. [@tbl:portfolio-visual-witness] records digest prefixes from these two exports.

| Selected graph title | Graph digest prefix | Export JSON digest prefix | PNG digest prefix |
| --- | --- | --- | --- |
| Field checklist | `3e9577aa550a` | `47a301bc3ed0` | `44a0f6257da3` |
| Field checklist (revision two) | `2cce1fab0c46` | `b22f2b7e28df` | `44a0f6257da3` |

: A concrete non-invertibility witness at 2026-11-17T12:00:00Z. Both PNGs have dimensions 832 × 334 pixels. The comparison checks equality of complete bytes. Digest prefixes serve as short labels. The graph title is snapshot metadata about a Document record. Verification of a corresponding document revision consumes its own evidence, as in [@prop:document-revision-evidence]. {#tbl:portfolio-visual-witness}

::: {.theorem #thm:portfolio-information-order title="Information retained by the image projection"}
Let $X$ be a fact about the selected inputs, and let $W$ be background information available to the same observer with either artifact. For a finite experiment of admitted exports at the fixed profile, let $P_{\mathrm{guess}}$ denote optimal mean success on one guess given the stated observations. Then

$$
\begin{aligned}
I(X;J\mid W)-I(X;P\mid W)&=I(X;J\mid P,W)\\
&\geq 0,\\
P_{\mathrm{guess}}(X\mid P,W)&\leq P_{\mathrm{guess}}(X\mid J,W).
\end{aligned}
$$ {#eq:portfolio-information-order}
:::

Because $P$ is determined by $J$, the chain rule gives $I(X;J,P\mid W)=I(X;J\mid W)$. Expanding that same joint quantity in the reverse order gives [@eq:portfolio-information-order]. An observer with $J$ can compute $P$ and apply any decision rule available to an image reader. This is a deterministic case of comparison by postprocessing, as in Blackwell's comparison of experiments [@blackwell1953]. For a fair draw between the two graph titles in [@tbl:portfolio-visual-witness], with identical background in both cases, the structured report identifies the title and carries one bit about it. The PNG is the same in either case and carries zero bits about that draw. The conclusion depends on the property and the shared background. Holding a registry, graph, or trusted selection manifest can change what the reader already knows.

## Artifact digests and replay agreement `(DIGEST/dyc3)` {#what-the-digests-verify}

::: {.definition #def:portfolio-evidence-verdict title="Artifact identity and replay agreement"}
Let $d_J,d_P$ be expected SHA-256 digests from an authority trusted by the application for this handoff. After admitting the received JSON to the output model, retrieve its recorded image digest $J_{\mathrm{png}}$. A two-file byte check and a deterministic replay comparison are

$$
\begin{aligned}
\operatorname{BytesOK}(J,P;d_J,d_P)
&\iff H(J)=d_J\ \land\ H(P)=d_P\\
&\quad\land\ J_{\mathrm{png}}=d_P,\\
\operatorname{ReplayOK}(x;J,P)
&\iff (\widehat J(x),\widehat P(x))=(J,P).
\end{aligned}
$$ {#eq:portfolio-evidence-verdict}

Here $(\widehat J(x),\widehat P(x))$ is a local re-evaluation under the chosen profile and independently admitted inputs.
:::

The two-file check in [@eq:portfolio-evidence-verdict] identifies exact artifacts relative to trusted expected digests, using the fixed-reference interpretation in [@def:pin-authority]. A trusted JSON digest also commits transitively to the PNG through the embedded image digest. An independently supplied PNG digest makes an additional consistency check available to the recipient. If the same source chooses the files and the expected digests, checking their agreement establishes internal consistency. Replay adds agreement with the selected local inputs and implementation. For a claim about who produced the bytes, which process actually ran, or when it ran, the application supplies separately authenticated evidence.

The provenance data model distinguishes entities used or generated by an activity from agents responsible for it [@prov2013]. Signed materials-and-products records in in-toto illustrate how a separately trusted policy can authenticate claims about software build steps [@torresarias2019]. A deployment can adopt its own authority model for the report and snapshots. The local portfolio output supplies the data and digest inputs to that policy, while [@def:external-attestation] describes how a trusted publisher can authenticate the selected statement.
