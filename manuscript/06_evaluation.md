# Testing, performance, and reproducible builds `(EVALUATION)` {#evaluation-and-reproducibility}

## Conformance claims and test evidence `(CONFORM/xn4r)` {#conformance-questions}

The evaluation compares independent byte computations, tests exact inversion, checks predictable rejection, and repeats reads under fixed selection. [@tbl:conformance-evidence] links each claim to an observable unit. Human recall, visual confusion, and communication in noise require participants and predefined outcomes.

| Claim | Evidence | Unit observed |
|---|---|---|
| Primitive agreement | Published known-answer cases | Digest, checksum or encoded word |
| Contract agreement | Independently generated fixture | Framed bytes, full HMAC, value and envelope |
| Canonicality | Exhaustive proquint words, sampled round trips and mutation cases | Unique rendering or typed rejection |
| Registry integrity | Strict parser, schema and transition cases | Binding, digest, expiry or refusal |
| Project resolution | Harbor fixture and graph validation cases | Typed neighbors in the pinned registry and graph |
| Package interoperability | Install wheel and invoke CLI outside the checkout | Version, schema and example validation |
| Manuscript reproducibility | Revision-bound native render and visual inspection | Numbered objects, references and editions |

: Conformance claims and the evidence that bears on each. {#tbl:conformance-evidence}

The test hierarchy starts with primitives. Published HMAC vectors exercise the selected digest construction. Published proquint examples and checksum reference vectors exercise known external behavior where applicable. Application fixtures then bind complete public seed bytes, namespace, epoch, UUID bytes, message bytes, derived value, payload, and envelope. The reference codec and the fixture oracle compute those values using separate implementations.

Property checks use a bounded deterministic corpus. They test each surface's round-trip law and canonical encoding, including low padding bits in the last base-32 symbol. They vary namespace, epoch, identity, and code bytes to exercise context binding and boundary values. The property suite samples the $2^{128}$-word space and enumerates each of the $2^{16}$ proquint words individually.

Boundary parser cases include wrong UUID versions and variants, Boolean epochs, leading zeros, whitespace, alternate case, extra or missing fields, unsupported alphabets, invalid checksum lengths, corrupted checksums, and reserved values. Registry tests add duplicate keys, malformed UTF-8, non-finite JSON extensions, unknown properties, duplicate bindings, unsorted or duplicate tags, invalid timestamp relationships, oversized inputs, count limits, absent lookups, and incompatible transitions. Each case specifies an invariant and its corresponding admitted or rejected outcome.

## Timing costs by operation and scale `(TIMING/wobx)` {#performance-method}

The local benchmark constructs 10,000 entries with consecutive UUIDv7 integers and a public seed. It times one construction from a Python mapping, including schema checks, canonicalization and index creation. JSON file reads and decoding are outside that interval. For each surface it precomputes envelopes, warms 200 checked lookups, and takes 1,000 unprofiled samples each of lookup, decode, encode and derive. The timed lookup includes envelope decoding and an assertion of the resolved identity. Each operation has its own ordered sample sequence and recorded timer units.

Let $x_{(1)} \le \cdots \le x_{(m)}$ be one operation's sorted elapsed times in nanoseconds. The reported tail statistic in microseconds uses the nearest rank.

$$
Q(p)=x_{(\lceil pm\rceil)}/1000,\qquad p\in\{0.95,0.99\}.
$$ {#eq:sample-quantile}

The median uses the middle order statistic, averaging the middle pair for an even sample count. [@eq:sample-quantile] summarizes one finite batch. The separate Python monitoring pass records function starts on a smaller workload and discards its timings, so its instrumentation cannot contribute samples to these summaries.

Scheduling, caches, runtime versions, and measurement overhead can change the observed distribution. Repetitions within one process capture within-process variation. A comparative estimate can account for variation between independent process runs as well [@kalibera2013]. The resulting empirical quantiles characterize this 10,000-entry fixture on the recorded runtime.

The lookup supplement extends this benchmark with held-out query traces, misses, and four key populations. [@tbl:lookup-phases] separates decoding, exact lookup, graph resolution, command-line invocation, export, and snapshot admission. [@tbl:lookup-backends] compares the dictionary with exact sorted tables and bounded rank models on the same keys. [@tbl:lookup-decision] records what those measurements decided.

## Pinned builds and edition checks `(BUILDS/zire)` {#manuscript-production}

The manuscript build requires a clean CallSigner source tree and a clean, exact `docxology/template` commit. Its preflight checks the section roster, citation keys, metadata, and unresolved tokens without importing the template. The rendering command supplies the template path and expected commit explicitly. It uses the template's supported combined PDF and HTML APIs and local web assets, with slides and online review features disabled.

The producer prepares bounded manuscript copies in the template's isolated working lane. That lane supplies the manuscript/output layout and source-composition controls. The HTML edition uses local, versioned MathJax assets. The exporter writes each final edition and its consumed manuscript inputs to a new output directory.

The producer captures original and staged source hashes, source and template commits, runtime and native tool versions, the optional supplied test-report digest, copied asset identity, derivative hashes, PDF text/geometry checks, and raster hashes. Final checks compare the admitted source, staging, and template state with their initial fingerprints. The receipt records one build and runtime. Cross-platform checks can compare numbered objects, captions, and links even when native tooling emits different PDF metadata or layout.

The governed offline runner enforces the network policy. The render process consumes local assets. Manuscript, template, and native toolchain are trusted build inputs under the recorded runtime.

## Bind measured results to exact inputs `(MEASURE/1x7o)` {#evidence-reporting-rule}

::: {.definition #def:evidence-binding title="Measured evidence binding"}
The renderer admits a supplied report when its declared source commit matches the rendered source. The appendix records the report's SHA-256 digest and selected fields. The receipt also binds the source inputs and derivative inventory.
:::

[@def:evidence-binding] couples measured claims to the admitted report. A render without a report labels the measurement status as absent. The test runner and the renderer produce distinct observations, and each retains its own source and runtime context.
