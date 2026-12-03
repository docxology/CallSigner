# Testing, performance, and reproducible builds `(EVALUATION)` {#evaluation-and-reproducibility}

## How tests check the protocol `(CONFORM/xn4r)` {#conformance-questions}

The evaluation covers independent byte agreement, exact inversion, predictable rejection, and replay under fixed selection. [@tbl:conformance-evidence] links those questions to their test evidence and distinguishes package and edition checks. Claims about recall, visual confusion, or conversation in noise require a separate study with participants and predefined outcomes.

| Claim | Evidence | Unit observed |
|---|---|---|
| Primitive agreement | Published known-answer cases | Digest, checksum or encoded word |
| Contract agreement | Independently generated fixture | Framed bytes, full HMAC, value and envelope |
| Canonicality | Exhaustive proquint words, sampled round trips and mutation cases | Unique rendering or typed rejection |
| Registry integrity | Strict parser, schema and transition cases | Binding, digest, expiry or refusal |
| Project resolution | Harbor fixture and graph validation cases | Typed neighbors in the pinned registry and graph |
| Package interoperability | Install wheel and invoke CLI outside the checkout | Version, schema and example validation |
| Manuscript editions | Revision-bound native rendering and separate visual review | Numbered objects, navigation, figures, and page legibility |

: Conformance claims and the evidence that bears on each. {#tbl:conformance-evidence}

The test hierarchy starts with primitives. Published HMAC vectors exercise the selected digest construction. Published proquint examples and checksum reference vectors exercise known external behavior where applicable. Application fixtures then bind complete public seed bytes, namespace, epoch, UUID bytes, message bytes, derived value, payload, and envelope. The reference codec and the fixture oracle compute those values using separate implementations.

Property checks use a bounded deterministic corpus. They test each surface's round-trip law and canonical encoding, including low padding bits in the last base-32 symbol. They vary namespace, epoch, identity, and code bytes to exercise context binding and boundary values. The property suite samples the $2^{128}$-word space and enumerates each of the $2^{16}$ proquint words individually.

Boundary parser cases include wrong UUID versions and variants, Boolean epochs, leading zeros, whitespace, alternate case, extra or missing fields, unsupported alphabets, invalid checksum lengths, corrupted checksums, and reserved values. Registry tests add duplicate keys, malformed UTF-8, non-finite JSON extensions, unknown properties, duplicate bindings, unsorted or duplicate tags, invalid timestamp relationships, oversized inputs, count limits, absent lookups, and incompatible transitions. Each case specifies an invariant and its corresponding admitted or rejected outcome.

## How lookup and export costs were measured `(TIMING/wobx)` {#performance-method}

The optional local reference benchmark uses a default fixture of 10,000 entries with consecutive UUIDv7 integers and a public seed. It times construction from an in-memory mapping, including schema checks, canonicalization, and index creation. JSON file I/O and parsing are outside that interval. For each surface the benchmark precomputes envelopes, warms 200 checked lookups, and records 1,000 unprofiled samples per operation. The end-to-end lookup includes decoding and checks the returned identity. Separate samples measure decoding, encoding, and derivation.

Let $x_{(1)} \le \cdots \le x_{(m)}$ be one operation's sorted elapsed times in nanoseconds. The reported tail statistic in microseconds uses the nearest rank.

$$
Q(p)=x_{(\lceil pm\rceil)}/1000,\qquad p\in\{0.95,0.99\}.
$$ {#eq:sample-quantile}

The median uses the middle order statistic, averaging the middle pair for an even sample count. [@eq:sample-quantile] summarizes one finite batch. The separate Python monitoring pass records function starts on a smaller workload and discards its timings, so its instrumentation cannot contribute samples to these summaries.

Scheduling, caches, runtime versions, and measurement overhead can change the observed distribution. Repetitions within one process capture within-process variation. A comparative estimate can account for variation between independent process runs as well [@kalibera2013]. The resulting empirical quantiles characterize this 10,000-entry fixture on the recorded runtime.

The lookup supplement describes a separate recorded study with held-out query traces, misses, and four key populations. [@tbl:lookup-phases] separates decoding, exact lookup, graph resolution, command-line invocation, export, and snapshot admission. [@tbl:lookup-backends] compares the dictionary with exact sorted tables and bounded rank models on the same keys. [@tbl:lookup-decision] records the resulting implementation choice. Use the cited receipt to identify the measured source and runtime.

**Phase costs for a portfolio.** Consider a successful export of $r$ ordered envelopes across $c$ selected pairs. Let $\mathcal I$ contain the cells whose envelope is in scope, and let $\mathcal H\subseteq\mathcal I$ contain those with a registry hit. A serial accounting of one CLI export is

$$
\begin{aligned}
T_{\mathrm{export}}
&=S+R+A+\sum_{j=1}^{c}F_j+\sum_{i=1}^{r}D_i+\sum_{i,j}C_{ij}\\
&\quad+\sum_{(i,j)\in\mathcal I}L_{ij}
     +\sum_{(i,j)\in\mathcal H}J_{ij}+E.
\end{aligned}
$$ {#eq:export-phase-cost}

Here $S$ covers process startup and imports, $R$ covers the specification and snapshot file reads and raw-byte hashes, and $A$ covers snapshot admission. Each $F_j$ checks the selected pair and freshness for its column. Each $D_i$ decodes one row. Each $C_{ij}$ checks cell scope, each $L_{ij}$ probes the admitted registry, and each $J_{ij}$ probes the graph for the returned UUID. $E$ covers materializing, rendering, hashing, and writing the outputs.

The builder decodes a row once for all columns. It performs $rc$ cell scope checks and at most $rc$ probes of each index, with $|\mathcal H|\leq|\mathcal I|\leq rc$. For the $24\times8$ shape in [@tbl:lookup-phases], that means 24 decodes and at most 192 probes of each index. Those counts follow from the shape. The measured export timing starts with admitted snapshots and includes PNG generation. The output records a result for every cell. The work in $E$ also depends on the typed records and their outgoing relations, as well as the image and resulting file sizes.

The CLI rereads and hashes both snapshot files for every column. If $b_j^{\mathrm R}$ and $b_j^{\mathrm G}$ are their raw byte lengths, the snapshot data read totals $\sum_j(b_j^{\mathrm R}+b_j^{\mathrm G})$, bounded by $c(\beta_{\mathrm R}+\beta_{\mathrm G})$ for the respective raw byte caps $\beta_{\mathrm R}$ and $\beta_{\mathrm G}$. This counts application reads, which can be served from the operating system's cache. Within one command the loader reuses registry admission by raw-byte digest and expected pin, and graph admission by those inputs plus the bound registry digest. Columns sharing a registry can reduce $A$ while still paying $R$ and the per-column checks.

A Python caller can retain admitted objects across calls. For $q$ lookups with one admitted pair in a retained process, startup and admission contribute $(S+A)/q$ per lookup. File work and repeated freshness checks are charged separately. Each independent CLI export pays its own startup and admission for the selected files. A comparison across these paths should identify the process lifetime, pin reuse, and work done before the first lookup.

**When an accelerator repays setup.** Take an alternative with exact agreement on the same probes and hold the other phases in [@eq:export-phase-cost] fixed. Let $\Delta_{\mathrm{setup}}\geq0$ be its additional construction and admission time across the snapshot lifetimes and workers that use it. If the baseline and alternative spend $\ell_k$ and $\tilde\ell_k$ on in-scope probe $k$, the alternative reduces elapsed work exactly when

$$
\sum_{k=1}^{m}(\ell_k-\tilde\ell_k)>\Delta_{\mathrm{setup}},
\qquad m=|\mathcal I|.
$$ {#eq:workflow-break-even}

The alternative term includes verification of the candidate value and any fallback to the exact path. Under a model with fixed positive mean saving $\delta$ per in-scope probe, the smallest predicted count that strictly pays back setup is $\lfloor\Delta_{\mathrm{setup}}/\delta\rfloor+1$. This extends the single-snapshot threshold in [@eq:break-even] to mixtures of hits, misses, and fallback. A nonpositive mean saving yields no break-even with nonnegative setup. Snapshot turnover and additional admissions increase setup cost. The tested sidecars had higher median lookup times under the recorded workload, which supported retaining the exact dictionary. [@tbl:lookup-sidecar; @tbl:lookup-decision]

Let $f$ be the share of one workflow spent on the registry probes in [@eq:export-phase-cost]. Holding the other phases fixed, a perfect lookup shortcut would save at most fraction $f$ of the total time. Independent stage medians in [@tbl:lookup-phases] diagnose which work to investigate. To estimate end-to-end savings or tail latency, time the whole selected workload repeatedly under the same inputs, process policy, and output requirements.

## Reproduce a manuscript edition `(BUILDS/zire)` {#manuscript-production}

The manuscript build requires a clean CallSigner source tree and a clean, exact `docxology/template` commit. Its preflight checks the section roster, citation keys, metadata, and unresolved tokens without importing the template. The rendering command supplies the template path and expected commit explicitly. It uses the template's supported combined PDF and HTML APIs and local web assets, with slides and online review features disabled.

The producer prepares bounded manuscript copies in the template's isolated working lane. That lane supplies the manuscript/output layout and source-composition controls. The HTML edition uses local, versioned MathJax assets. The exporter writes each final edition and its consumed manuscript inputs to a new output directory.

The producer records the original and staged source hashes, source and template commits, tool versions, admitted report digest when supplied, and the exported file inventory. Automated checks verify PDF page and text geometry, edition links, and numbered objects. Final checks compare the admitted source, staging, and template against their initial fingerprints. These observations support comparison across builds with different native tooling. A separate review of rendered pages and offline navigation addresses reading quality.

The governed offline runner enforces the network policy. The render process consumes local assets. Manuscript, template, and native toolchain are trusted build inputs under the recorded runtime.

## Tie a measurement report to its source commit `(MEASURE/1x7o)` {#evidence-reporting-rule}

::: {.definition #def:evidence-binding title="Measured evidence binding"}
The renderer admits a bounded, strict JSON report whose declared source commit matches the rendered source. It includes the submitted content in the execution appendix and records the report's SHA-256 digest. The receipt also binds the staged sources and exported files. The observations in the report derive their authority from the run and review that produced them.
:::

[@def:evidence-binding] ties the exact supplied report bytes to the edition. An edition without a supplied report records that absence. To evaluate a reported measurement, inspect its underlying gate or benchmark evidence, including its workload, exact source, and runtime. The rendering receipt supplies a separate record of the edition build.
