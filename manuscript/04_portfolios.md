# Portfolio closure and comparisons across views `(PORTFOLIO)` {#callsign-portfolios}

The Field team needs the landing inspection. Start with the INSPECT task and follow its links to the checklist and the assigned team. The Field copy keeps those records and the Harbor project record. The other three records stay in the full copy. [@fig:graphical-field-copy] shows how the four retained records fit together.

![Starting with Inspect the landing keeps two records it links to, the Field checklist and Field team. The Harbor project record lists the retained members. The guide, its publication task, and the Review desk stay in the full copy. The Field paired files carry four graph records and four registry entries, compared with seven of each in the full files.](../output/figures/graphical-field-copy.png){#fig:graphical-field-copy width=96%}

A smaller graph can go with either the full registry or a registry restricted to the same records. With the full registry, readers can still get a UUID and callsign for a task outside the smaller graph. [@fig:graphical-verification] compares that result with the Field paired files. Use the expected digests for each pair and one evaluation time when you compare the same code across file sets.

## Which dependencies must a handoff keep? `(CLOSURE/yuyt)` {#construct-a-complete-handoff-from-requested-members}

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

## Share a smaller graph with a full or smaller registry `(SELECT/u3gu)` {#select-context-or-select-membership}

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

The registry entries for shared identities retain their original values, callsigns, and UUIDs, so the same envelopes keep resolving. In the graph-only case, the registry can also return the UUID for an omitted graph record. In the paired case, the delivered registry already restricts which values have bindings. Both cases follow from the partial join in [@eq:project-resolution]. Pin and freshness checks precede those cell outcomes. A recipient who already holds the full registry can still consult its earlier copy. [@prop:portfolio-resolution]

To construct the selection in Python, admit the source files with `Registry.from_json` and `ProjectGraph.from_json` using their expected canonical digests. Get the direct roster from `graph.members(project_id)` and follow the outgoing `relations` from the requested UUIDs to compute the closure. Use `ProjectRecord.to_dict()` to build the reduced graph and narrow the project record's `contains` links. For a paired view, parse the source registry's `to_json()` into a mapping, filter `entries` to the project and retained member UUIDs, and pass that mapping to `Registry.from_dict`. Admit the reduced graph with `ProjectGraph.from_dict`, using the chosen registry and placing its `sha256` in the graph mapping's `registry_sha256` field. Each admitted object's `to_json()` and `sha256` give the canonical snapshot bytes and pin for distribution.

The application chooses the requested UUIDs and assembles the selected mappings. The installed package validates and resolves admitted snapshots. The source repository includes `examples/_common/projection.py` to demonstrate closure and packaging for its worked examples.

## What lookup status flags reveal `(FLAGS/mih7)` {#information-in-the-reported-outcome}

A retained-record count describes the file. A disclosure estimate also needs the candidate catalogue, the prior, and the fields a recipient actually sees. Here a public catalogue has $m$ UUIDs and $U$ is drawn uniformly. The experiment holds the selected pairs and instant fixed and tests the canonical envelope for $U$. The observer knows the catalogue, views, and report rule. The observed data consists of the outcome $O$ alone.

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

For a binary report, record a hit for typed resolution and group all failure stages under a common miss. If a view resolves $s$ of $m$ candidates, the possible classes have sizes $s$ and $m-s$. Omit empty classes. Multiple views give a report vector for the same draw, with one class for each observed vector.

::: {.proposition #prop:portfolio-joint-observation title="Marginal information from a second view"}
For two reports $O_1$ and $O_2$ computed on the same draw $U$,

$$
I(U;O_1,O_2)=I(U;O_1)+I(U;O_2\mid O_1).
$$ {#eq:portfolio-joint-observation}
:::

The mutual-information chain rule gives [@eq:portfolio-joint-observation]. Report order changes the marginal contribution and leaves the joint information unchanged.

A report that includes the UUID on typed success produces a singleton per hit. With one common marker for all failures, the misses form one class. When the observer knows the complete catalogue and exactly one UUID can miss, even that marker identifies the UUID. A registry-only result that includes a UUID is a different observation and belongs in the report rule if the observer sees it.

The calculation describes the chosen observation. A recipient who also holds a full registry can resolve the bindings retained there. Comparing portfolios can link shared UUIDs and code values in their common scope. Application policy governs delivery and any further access [@saltzer1975; @saltzer1984].

## Export the same lookups across several views `(EXPORT/56b5)` {#export-the-selected-columns}

One export evaluates ordered, labelled envelopes across ordered registry and graph pairs at the same UTC instant. The title and labels describe the operator's selection. The envelope and selected pair determine each lookup. Scope is checked before registry membership, and a registry hit supplies the UUID for graph lookup. The cell reports a typed result, a registry-only result, a registry miss, or a scope mismatch [@tbl:portfolio-export-status]. Inspect typed cells for relations and join them by UUID.

Write `selection.json` with `format` set to `callsigner-portfolio-export-input-v1`, a display `title`, and an `at` value in whole-second UTC. Put the ordered queries in `rows` with `label` and `code`. Give each ordered entry in `columns` a `label`, the `registry` and `graph` file paths, and their expected canonical `registry_sha256` and `graph_sha256` pins. The export admits each pair against its pins and registry binding, checks freshness at `at`, and validates the query envelopes before writing the JSON and PNG. Use a new output directory.

~~~sh
callsigner portfolio export selection.json \
  --output-dir comparison > comparison-receipt.json
~~~

The Python entry point is `callsigner.portfolio.build_export`. Pass the admitted snapshots as `ExportColumn` objects, the labelled envelopes as `ExportRow` objects, and the title and explicit UTC time. The builder returns the JSON and PNG bytes and their digests. See `docs/portfolio-export.md` in the source repository for the complete input syntax and display limits.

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

## Details the PNG leaves out `(IMAGE/6s71)` {#what-the-image-reveals}

::: {.proposition #prop:portfolio-image-noninvertibility title="One image can summarize different valid reports"}
For the fixed v1 renderer, there exist admitted inputs $x_0,x_1$ with distinct structured outputs $J_0\ne J_1$ and byte-identical images $P_0=P_1$. Image byte equality therefore leaves some differences in the selected graph and the resolved records undetermined.
:::

For a typed probe, make a second valid graph by changing the returned record's title and selecting the new graph digest. Keep the selected registry, query, evaluation instant, and presentation annotations fixed. The structured result records the title and graph pin. The fields in [@def:portfolio-visual-projection] stay equal, so the image bytes agree. The worked example gives a concrete pair.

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

Because $P$ is determined by $J$, the chain rule gives $I(X;J,P\mid W)=I(X;J\mid W)$. Expanding that same joint quantity in the reverse order gives [@eq:portfolio-information-order]. An observer with $J$ can compute $P$ and apply any decision rule available to an image reader. This is a deterministic case of comparison by postprocessing, as in Blackwell's comparison of experiments [@blackwell1953]. The conclusion depends on the property and the shared background. Holding a registry, graph, or trusted selection manifest can change what the reader already knows.

## Verify file digests and replay the lookups `(DIGEST/dyc3)` {#what-the-digests-verify}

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

Use the export receipt's `metadata_sha256` and `png_sha256` for distribution through a trusted channel. To verify a received directory with the two expected digests, run the following command. The Python equivalent is `callsigner.portfolio.verify_export`, which takes both artifacts as bytes and both expected digests.

~~~sh
callsigner portfolio verify received \
  --metadata-sha256 "$EXPECTED_METADATA_SHA256" \
  --png-sha256 "$EXPECTED_PNG_SHA256"
~~~

The verification checks the exact bytes and JSON-to-PNG binding and reports both digests and layout counts. To replay lookups, run the export into a fresh directory using the approved specification, canonical snapshots, pins, and evaluation instant. Compare the complete JSON and PNG bytes with the received pair. Use the structured JSON to inspect the results and the inputs they identify.

The provenance data model distinguishes entities used or generated by an activity from agents responsible for it [@prov2013]. Signed materials-and-products records in in-toto illustrate how a separately trusted policy can authenticate claims about software build steps [@torresarias2019]. A deployment can adopt its own authority model for the report and snapshots. The local portfolio output supplies the data and digest inputs to that policy, while [@def:external-attestation] describes how a trusted publisher can authenticate the selected statement.

## Compare the Field and Review files `(HANDOFF/ochd)` {#field-and-review-handoffs}

**Worked example.** The Harbor coordinator starts from the Full roster in [@tbl:project-catalog]. Both recipients can use the same `HARBOR` project envelope in `harbor/7`. Field and Review are the handoff names. FIELD and REVIEW are callsigns for entity records inside the roster.

Start the Field request with INSPECT. Its task links add CHECKLIST and FIELD. CHECKLIST credits the same team, so every one of those links has a target in the resulting handoff. Start Review with PUBLISH. That task uses both CHECKLIST and GUIDE and points to REVIEW for assignment. The GUIDE authorship link also points to REVIEW. Following CHECKLIST's authorship link adds FIELD to Review. Both portfolios retain HARBOR as the focal project and preserve those outgoing relations.

[@fig:portfolio-views] compares the Full baseline with both packaged variants of Field and Review. The rosters intersect at CHECKLIST and FIELD. Including HARBOR, the two reduced graphs share three UUIDs and three directed edges. The union of their rosters is the full six-member roster, as in [@eq:portfolio-union].

![The matrix probes seven Harbor callsigns against five pinned pairs at 2026-11-17T12:00:00Z. Field and Review retain the same typed roster in both packaging modes. In each graph-only column, omitted records still yield UUID bindings. In each paired column, those probes miss the registry. Full has seven records and thirteen edges, Field has four and six, and Review has six and ten. Edge counts include containment. All three surfaces agree.](../output/figures/portfolio-views.png){#fig:portfolio-views width=98%}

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

Replay the example from the source checkout with CallSigner installed. The frozen summary is in `examples/portfolios/results.json`. The replay script uses the source repository's projection helper to assemble the selected views. Its optional `--emit` writes the snapshot pairs and pins to a new directory for use with the installed commands.

~~~sh
python examples/portfolios/replay.py --check
~~~

**Disclosure in the reported outcomes.** Apply [@eq:portfolio-observation] to a uniform draw over the seven Harbor UUIDs at the fixture instant. The observer sees a typed hit or a common miss and knows the complete seven-UUID catalogue. Full gives constant success. Field splits the catalogue into four hits and three misses, and Review splits it into six hits and one miss. Observing both flags for the same identity gives three classes of sizes three, one, and three, corresponding to success in both views, Field only, and Review only. The joint report yields 1.449 bits under this model.

![Blocks group equally likely Harbor identities that give the same report. Full gives one class of seven and 0 bits. Field gives classes of four and three and 0.985 bits. Review gives classes of six and one and 0.592 bits. The two flags for the same UUID give classes of three, one, and three and 1.449 bits. Each failure stage maps to the same miss. The one-guess column gives the mean success probability.](../output/figures/portfolio-information.png){#fig:portfolio-information width=98%}

By [@eq:portfolio-joint-observation], Review adds 0.464 bits after Field, and Field adds 0.857 bits after Review. The sum of the separate reports' information exceeds the joint result by 0.128 bits.

If the report instead reveals a UUID on success and a common marker on failure, each hit forms its own singleton. The misses remain one class. [@tbl:portfolio-identity-information] shows the result. With the assumed complete catalogue, a single possible miss identifies its UUID. Review therefore gives as much identity information as Full for this richer report, even though its file has one fewer record.

| Report source | Class sizes | Mutual information (bits) | Best success in one guess |
|---|---|---:|---:|
| Full | Seven singletons | 2.807 | $7/7$ |
| Field | Four singletons and one triple | 2.128 | $5/7$ |
| Review | Seven singletons | 2.807 | $7/7$ |

: Identity-on-success reports and one common failure marker under the uniform seven-UUID experiment. Best success averages over reports. The Review miss is a singleton because INSPECT is the only candidate outside that view. {#tbl:portfolio-identity-information}

A recipient who has the full registry can resolve all seven original bindings, including the three outside Field.

**Equal images with different structured results.** Consider a one-row export at the Harbor fixture instant with title `FIELD CHECKLIST EVIDENCE`, column label `FULL`, and the Base32 CHECKLIST envelope in a row labelled `CHECKLIST`. Select the full Harbor registry and graph. Change just the graph record title from `Field checklist` to `Field checklist (revision two)`, validate the graph, and select its new digest. The displayed callsign, kind, status, scope, and annotations are identical. The title and graph pin differ in the canonical JSON. The equal $\pi(J)$ values render identical PNG bytes. [@tbl:portfolio-visual-witness] records digest prefixes from these two exports.

| Selected graph title | Graph digest prefix | Export JSON digest prefix | PNG digest prefix |
| --- | --- | --- | --- |
| Field checklist | `3e9577aa550a` | `47a301bc3ed0` | `44a0f6257da3` |
| Field checklist (revision two) | `2cce1fab0c46` | `b22f2b7e28df` | `44a0f6257da3` |

: A concrete non-invertibility witness at 2026-11-17T12:00:00Z. Both PNGs have dimensions 832 × 334 pixels. The comparison checks equality of complete bytes. Digest prefixes serve as short labels. The graph title is snapshot metadata about a Document record. Verification of a corresponding document revision consumes its own evidence, as in [@prop:document-revision-evidence]. {#tbl:portfolio-visual-witness}

For a fair draw between the two graph titles in [@tbl:portfolio-visual-witness], with identical background in both cases, the structured report identifies the title and carries one bit about it. The PNG is the same in either case and carries zero bits about that draw.

**The same reports under different priors.** The same portfolio files can disclose different amounts under different priors. Use the seven Harbor candidates and binary hit/miss reports in [@fig:portfolio-information]. As a hypothetical inspection-heavy prior, assign INSPECT probability $13/20$, CHECKLIST $2/20$, and each of the five other identities $1/20$. Field then reports hit with probability $17/20$, Review reports hit with probability $7/20$, and their joint report classes have masses $4/20,13/20,3/20$. Within each class the best guess depends on its heaviest member. [@fig:prior-disclosure] shows both disclosure measures under the two priors.

| Binary report | Uniform information (bits) | Uniform best guess | Inspection-heavy information (bits) | Inspection-heavy best guess |
| --- | ---: | ---: | ---: | ---: |
| Full | 0.000 | $1/7$ | 0.000 | $13/20$ |
| Field | 0.985 | $2/7$ | 0.610 | $14/20$ |
| Review | 0.592 | $2/7$ | 0.934 | $15/20$ |
| Field and Review | 1.449 | $3/7$ | 1.279 | $16/20$ |

: Exact one-guess success and rounded Shannon information for the same Harbor binary outcome classes under two declared priors. Full returns a constant hit. Under a uniform prior Field carries more Shannon information than Review. Under the inspection-heavy prior Review carries more. The observer receives outcome flags only, as in [@fig:portfolio-information]. {#tbl:prior-sensitive-disclosure}

![Field and Review switch order in Shannon information under the two declared priors. Field yields more bits under a uniform draw. Review yields more under the inspection-heavy prior. The right panel gives optimal one-guess success probabilities. Both panels use the same Harbor lookup flags.](../output/figures/prior-disclosure.png){#fig:prior-disclosure width=96%}
