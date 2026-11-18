# Callsign portfolios

A project envelope can keep the same bytes while operators provision different work views. A field handoff can include the inspection task, checklist, and field team. A review handoff can include the publication task and its dependency chain. Each recipient selects the appropriate files and pins before lookup.

## Construct a complete handoff from requested members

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

## Select context or select membership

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

## Field and review handoffs

The Field recipient requests INSPECT. Following its uses and assigned-to edges retains CHECKLIST and FIELD. CHECKLIST credits FIELD, so the roster already contains that dependency. The Review recipient requests PUBLISH. PUBLISH uses CHECKLIST and GUIDE and is assigned to REVIEW. CHECKLIST also credits FIELD, so the Review closure includes FIELD even though PUBLISH has no direct edge to it. Both portfolios retain HARBOR as the focal project.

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

## Information in the reported outcome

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

If the report is only a status flag, group all failures into one miss. For a view resolving $s$ of the $m$ candidates, the two nonempty class sizes come from $s$ and $m-s$, with any empty class omitted. In [@fig:portfolio-information], Full gives constant success. Field splits the catalogue into four hits and three misses, and Review splits it into six hits and one miss. Observing both flags for the same identity gives three classes of sizes three, one, and three, corresponding to success in both views, Field only, and Review only. The joint report yields 1.449 bits under this model. The two flags partition the same draw, so adding their individual information values would count some information twice.

![Status-only observation classes on the known seven-UUID Harbor catalogue under a uniform draw. Full gives one class of seven and 0 bits. Field gives classes of four and three and 0.985 bits. Review gives classes of six and one and 0.592 bits. The pair of flags for the same UUID gives classes of three, one, and three and 1.449 bits. All failure stages map to one miss. These values are evaluations of the specified model.](../output/figures/portfolio-information.png){#fig:portfolio-information width=98%}

If the report instead reveals a UUID on success and a common marker on failure, each hit forms its own singleton. The misses remain one class. [@tbl:portfolio-identity-information] shows the result. With the assumed complete catalogue, a single possible miss identifies its UUID. Review therefore gives as much identity information as Full for this richer report, even though its file has one fewer record.

| Report source | Class sizes | Mutual information (bits) | Best success in one guess |
|---|---|---:|---:|
| Full | Seven singletons | 2.807 | $7/7$ |
| Field | Four singletons and one triple | 2.128 | $5/7$ |
| Review | Seven singletons | 2.807 | $7/7$ |

: Identity-on-success reports and one common failure marker under the uniform seven-UUID experiment. Best success averages over reports. The Review miss is a singleton because INSPECT is the only candidate outside that view. {#tbl:portfolio-identity-information}

The calculations apply to the declared report alone. A recipient who has the full registry can resolve every original binding, including the three outside Field. Recipients comparing portfolios can join shared UUIDs and code values in their common scope. Snapshot delivery limits which rows that handoff directly provides. Authority over delivery, document access, and any further use belongs to the application, as in [@saltzer1975; @saltzer1984].

## Export the selected columns

A portfolio can travel as an ordered comparison. Fix a list of labeled query envelopes, a list of labeled snapshot pairs, and a UTC instant. Each column specifies its registry and graph pins. Decode each envelope canonically, verify the selected pair and registry freshness, and classify each cell as typed, registry-only, absent from the registry, or outside the column scope. Query labels supply display context. The scoped envelope and selected data determine each outcome.

::: {.definition #def:portfolio-export title="Structured portfolio export"}
Let $Q$ be the ordered queries, $C$ the ordered accepted snapshot pairs, $t$ the as-of instant, and $\rho$ the renderer profile. The export evaluates the ordered result matrix $M_t(Q,C)$ and emits canonical metadata $J$ and a PNG byte sequence $B_\rho$. The metadata records the selected digests, the resolved cells, and the dimensions, profile, and SHA-256 of the exact image. The image displays the comparison as a compact plate. The machine-readable records remain in $J$.
:::

$$
J[\text{PNG hash}]=\operatorname{SHA256}(B_\rho).
$$ {#eq:portfolio-image-digest}

::: {.proposition #prop:portfolio-export-replay title="Byte equality of a fixed-profile replay"}
Fix $t$, the presentation labels and order, the same canonical query envelopes, the same validated snapshot bytes per column, and the same renderer profile. Re-evaluating the export yields the same ordered cells and the same two output byte strings.
:::

Resolution in each admitted column is a deterministic partial join by [@eq:project-resolution]. The image profile fixes the glyphs, grid layout, palette, scanline encoding, and PNG chunk sequence. Stored DEFLATE blocks remove choices about compression level and block heuristics [@png2025; @rfc1951]. Canonical serialization fixes the metadata representation and records the deterministic image digest in [@eq:portfolio-image-digest]. These steps establish [@prop:portfolio-export-replay] for [@def:portfolio-export]. A receiver checking the image digest obtains equality to the bytes described by the selected metadata. Trust in the expected metadata or its digest comes from the application. Different reports can display the same summary cells, so the image digest should travel with the structured report.
