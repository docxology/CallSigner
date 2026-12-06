# Replay handoffs in Harbor and Yard `(SUPPLEMENT)` {#worked-portfolio-export-supplement}

A portfolio export answers what different recipients can recover from the same references. Every worked example in this collection reads without any other chapter: the Workshop, Archive, and Seed Library supplements are fully standalone sample projects with their own scopes, fixtures, citation evidence, exports, and replay commands, while this chapter's replays extend the shared Harbor case fixture.

- **Harbor and Yard handoff replays.** This chapter's three exports extend the fictional Harbor Access Survey fixture: a Field closure keeps the records a task handoff needs, a Review comparison contrasts two ways to share omitted identities, and a joint handoff separates two namespaces and epochs.
- **Workshop Calibration.** A bench-scale calibration shares one certificate between two task handoffs, with its own records, citation receipt, and replay commands.
- **Community Archive Release.** An exhibit-label custody handoff tests whether a reduced package still exposes the publication identity.
- **Seed Library Exchange.** Two protocol revisions test which records travel with each task and whether a lookup answer changes when an optional index is offered.

The collection also includes the lookup-measurement supplement, which measures alternative lookup structures against the installed dictionary, and the manuscript heading-index example, which enrolls this document's own headings as records.

The three exports contain 31 cells at one fixed instant. [@fig:supplement-audit] gives exact outcome counts with digest prefixes for each input, JSON and PNG file.

![Counts are individual query and view cells. Field closure has nine typed and one absent. Review packaging has seven typed, one registry-only, and one absent. Harbor and Yard has five typed, two absent, and five out of scope. The published receipt contains the complete SHA-256 digests of each input specification and both output files.](../output/figures/supplement-audit.png){#fig:supplement-audit width=96%}

## Read the result grid and verify the PNG `(CELLS/bx5z)` {#read-one-cell-and-bind-one-image}

::: {.definition #def:portfolio-matrix-export title="Ordered portfolio export"}
Let $q_i=(a_i,c_i)$ denote a row with a display label and an envelope, and let $B_j=(S_j,G_j)$ denote a column with an admitted registry and graph at the fixed evaluation instant $t$. Decode $c_i$ and check its scope against column $j$ before looking up its value. The cell $M_{ij}$ records the first applicable outcome in [@tbl:portfolio-export-status]. The supplied row labels and column labels remain in input order and serve as display text.
:::

| Check against column $j$ | Display outcome | Meaning |
| --- | --- | --- |
| Namespace or epoch differs | Out of scope | This column cannot interpret that envelope's context. |
| Scope agrees and registry lookup misses | Absent | The selected registry lacks a binding for the value. |
| Registry lookup succeeds and the graph lacks a record | Registry only | The selected registry supplies a UUID without a typed record in this graph. |
| Registry and graph lookups succeed | Typed | This pair supplies a record for the same UUID. |

: The export reports one stage per row and column. The format, digest, freshness, and graph-binding checks run before the matrix is emitted. A malformed envelope or inadmissible snapshot prevents the export. {#tbl:portfolio-export-status}

The renderer maps the labels and categorical outcomes to indexed pixels and writes a specified PNG encoding. Let $P$ denote those exact file bytes. The output metadata records the dimensions, profile and digest

$$
h_{\mathrm{PNG}}=\operatorname{SHA256}(P).
$$ {#eq:portfolio-png-digest}

Compute [@eq:portfolio-png-digest] as specified in [@fips1804]. Compare the complete SHA-256 digest against the caller's independently selected value. For a fixed intended artifact, substitution of different bytes invokes the second-preimage assumption described in [@def:pin-authority]. The PNG encodes the displayed labels, scope, selected time and summaries. The constructive example in [@prop:portfolio-image-noninvertibility] yields identical image bytes from two distinct selected graphs and JSON files. The structured JSON provides the evaluation time, query envelopes and selected snapshot pins alongside the image digest. These data support a reproducible handoff. A recipient still obtains expected digests and authority for the data through the application.

```{=latex}
\FloatBarrier
```

## Build a Field copy from the inspection task `(FIELDSET/1joq)` {#field-dependency-closure}

A task handoff needs enough context for the recipient to follow its declared links. Start from the requested records, then include their outgoing targets and continue until no new record is needed. Keep the project record and its links to the retained members.

**Request.** Give a Field recipient the `INSPECT` task in Harbor epoch 7 at the fixture evaluation instant. The task uses `CHECKLIST` and is assigned to `FIELD`. The checklist credits the same Field entity. Starting with $X_0=\{\text{INSPECT}\}$ in [@eq:portfolio-closure], the first expansion adds `CHECKLIST` and `FIELD`. The next inspection finds no further target. Including the `HARBOR` project gives four records. The three containment links, two task links and one document link give six edges.

**Export.** Select Full and Field paired as columns. Probe the project, task, document and entity using their Base32 envelopes. Use PUBLISH as the check for a record outside this handoff. Full returns all five typed records. Field paired returns the first four and misses at the registry for PUBLISH, as shown in [@fig:supplement-closure]. Both columns select the same HARBOR project UUID. Full returns six direct members and Field paired returns three.

![Field dependency closure across Full and Field paired. HARBOR, INSPECT, CHECKLIST and FIELD return typed records in both columns. PUBLISH returns a typed task in Full and is absent from the Field paired registry. The selected Field roster has three direct members and six edges including containment. The figure presents the checked JSON outcomes.](../output/figures/supplement-closure-presentation.png){#fig:supplement-closure width=96%}

```{=latex}
\FloatBarrier
```

## Compare two ways to share the Review records `(PACKAGES/krqo)` {#review-packaging-boundary}

An omitted graph record can still have a binding in the selected registry. Use the graph-only package when the recipient can receive the full set of enrolled identities. Use a paired registry and graph to select which bindings travel with the view. The export exposes the stage where each lookup stops.

**Request.** Give Review the task of publishing GUIDE. PUBLISH uses GUIDE and its cited source, CHECKLIST, and is assigned to REVIEW. GUIDE credits REVIEW. CHECKLIST credits FIELD, which enters the roster in the next expansion. The six-record graph has HARBOR and five direct members. Five containment links, three task links and two document links give ten edges.

**Export.** Compare Full, Review graph-only and Review paired. Probe the voice envelopes for `INSPECT`, `PUBLISH` and `FIELD` in that order. [@fig:supplement-packaging] shows that PUBLISH and FIELD survive both Review packages. For INSPECT, Full returns a task, Review graph-only returns a binding without a typed record, and Review paired misses at the registry. The two Review columns contain the same graph records and relations. Their different registry pins account for the distinct miss stages in [@prop:portfolio-resolution].

![Review packaging across Full, Review graph-only and Review paired. INSPECT produces a typed task, registry-only binding and absence respectively. PUBLISH and FIELD stay typed in all three columns. The graph-only column retains every Full registry binding while selecting the reduced Review graph. The figure presents the checked JSON outcomes.](../output/figures/supplement-packaging-presentation.png){#fig:supplement-packaging width=96%}

```{=latex}
\FloatBarrier
```

## Distinguish the Harbor and Yard inspection codes `(CROSSES/4nun)` {#joint-handoff-and-a-second-scope}

When separate projects reuse a task label, group the probes by their actual namespace and epoch. The envelope carries that scope. The display label can help a person read the comparison.

**Request.** Compare the Field and Review handoffs in `harbor/7` with a separate Equipment Yard project in namespace `yard` at epoch `1`. Its `YARD` project contains an `INSPECT` task and the `CREW` entity assigned to it. Yard's inspection task has its own UUID and envelope. The same display callsign appears in the two project inventories.

**Export.** Select Field paired, Review paired and Yard Full. Probe Harbor's `INSPECT`, `PUBLISH` and `CHECKLIST` emoji envelopes and the Yard task's Base32 envelope. Give the duplicate task names scope-specific row labels. Within the three Harbor probes, a typed result in either Harbor column covers all three callsigns. A typed result in both covers only CHECKLIST. All three Harbor probes report out of scope in Yard, and the Yard probe reports out of scope in both Harbor columns. [@fig:supplement-composition] thereby distinguishes two in-scope misses from five scope exclusions. Each lookup follows the namespace, epoch and decoded value carried by its envelope. The display names distinguish the probes.

![Joint portfolio handoff across Field paired, Review paired and Yard Full. Harbor INSPECT is typed only in Field, Harbor PUBLISH only in Review, and Harbor CHECKLIST in both. Yard INSPECT is typed in Yard, and all five cross-scope cells report out of scope. Harbor's two in-scope misses are shown as absent. The figure presents the checked JSON outcomes.](../output/figures/supplement-composition-presentation.png){#fig:supplement-composition width=96%}

```{=latex}
\FloatBarrier
```

## Reproduce all three exports `(REPLAY/nhqf)` {#replay-and-verify-the-three-exports}

From a checkout with the package installed, replay the generated artifacts using the public examples. The first command checks their source pins, all 31 outcomes, image dimensions and byte digests.

~~~sh
python examples/supplement/replay.py --check
mkdir -p build
python examples/supplement/replay.py --emit build/supplement
callsigner portfolio export build/supplement/packaging.input.json --output-dir build/review-repeat
cmp build/supplement/packaging/portfolio.png build/review-repeat/portfolio.png
cmp build/supplement/packaging/portfolio.json build/review-repeat/portfolio.json
~~~

Each case writes its ordered input specification, structured JSON and PNG. Input paths select locally generated snapshots. The PNG digest covers the exact exported file. The manuscript figures present the checked JSON outcomes for reading. The JSON digest independently covers the complete exported rows, relations, context, and image digest. [@def:portfolio-evidence-verdict] separates byte agreement from an exact replay on supplied inputs. [@tbl:supplement-export-receipts] gives short image digest prefixes for review. The emitted `receipt.json` supplies all 64 hexadecimal characters for each input, JSON, and PNG digest.

| Example | Rows | Columns | PNG pixels | PNG SHA-256 prefix |
| --- | ---: | ---: | ---: | --- |
| Field closure | 5 | 2 | 832 × 562 | `ebb2f5e1c45c` |
| Review packaging | 3 | 3 | 932 × 448 | `6304b5110b61` |
| Harbor and Yard | 4 | 3 | 932 × 505 | `9c40d4440e2c` |

: Digests cover the exact PNG byte sequences checked into the manuscript. Dimensions are parsed from the files and verified against the structured export. The published replay fixtures use the same evaluation instant, 2026-11-17T12:00:00Z. {#tbl:supplement-export-receipts}
