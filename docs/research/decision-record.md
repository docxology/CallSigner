# Lookup decision and adoption record

The adoption decisions use five full pre-1.0.0 runs on macOS arm64 with CPython 3.15.2. The tables use the final clean run at commit `873b902da29c77e60eeef05f27b531623c34eb81`. The current package's checks replay the frozen evidence and test conformance. The timings describe the recorded machine, interpreter, and workloads. [Lookup measurements](lookup-evidence.md) · [Measurement receipt](../../experiments/lookup/evidence/measurements.json) · [Replicate history](../../experiments/lookup/evidence/replicates.json)

## Promotion protocol

The rule is the one the project's issue backlog set before any structure was built: exact parity, bounded resources, and an end-to-end improvement in a named workload. The table below states it in the form the measurements used. The tolerance was set from the spread of repeated runs, after exploratory runs showed how large that spread is.

| Item | Rule |
| --- | --- |
| Oracle | `Registry.expand_decoded` on a validated snapshot |
| Correctness | A candidate returns the oracle's identity or error on every probe: all members, values adjacent to members, both ends of the range, uniform misses, and foreign scopes |
| Baselines | The shipped hexadecimal-keyed dictionary, an integer-keyed dictionary, binary search over the sorted values, and a prefix directory, on the same keys and record references |
| Hardware and threads | One machine, one thread, recorded in the receipt with the interpreter version |
| Query mix | Uniform and skewed popularity, each with one fifth misses, half of them adjacent to a member |
| Splits | Structures are checked on the tune split and timed on the held-out test split |
| Data residency | Structures in memory after one full pass ("warm"); a new interpreter per sample for cold figures, with the file cache left as found |
| Memory | Resident bytes of the structure's own objects, and serialized bytes at 16 per key plus model parameters. The registry's records are counted separately because they stay resident for every candidate |
| Reporting | p50, p95, p99 per run, the median across runs, and the range of per-run medians |
| Priced costs | Input preparation, build, admission checks, the final equality test, fallback, and process start |
| Tolerance | An improvement must exceed the range of per-run medians of the baseline on the test split, and the clock resolution |
| Promotion | Exact parity, every budget respected, and an end-to-end improvement in a named workload that reproduces on the held-out trace. Otherwise the baseline stays |

Three scenarios could make a different structure matter: lookup latency inside a long-lived process, memory held by the index, and start-up time of a short-lived process. Each is measured.

## Which phase limits each workload

| Workload | Limiting phase | Evidence |
| --- | --- | --- |
| One lookup in a new process | Interpreter start, imports, then snapshot admission | [Phases](lookup-evidence.md#phases) |
| Snapshot admission | Full JSON Schema validation, by a wide margin, which the package now skips for clearly valid input | [Registry construction](lookup-evidence.md#registry-construction) |
| Repeated lookups in one process | Envelope decoding | [Phases](lookup-evidence.md#phases) |
| Portfolio export | PNG generation dominates the measured exports | [Phases](lookup-evidence.md#phases) |
| Memory | The validated records, not the index | [Registry construction](lookup-evidence.md#registry-construction) and [structures](lookup-evidence.md#structures-on-10000-keys) |
| Capacity | The canonical-byte limit, which binds well before the entry ceiling | [Capacity](lookup-evidence.md#capacity) |

Dictionary lookup was a minor cost in the measured end-to-end workloads.

## Decisions for immutable offline snapshots

| Track | Decision | Basis |
| --- | --- | --- |
| Compact exact sorted table | Close with a negative result | Never faster than the integer-keyed dictionary at registry size. Its byte saving is small beside the resident records |
| Prefix directory | Close with a negative result | The final run's uniform derived-key median at 10,000 keys did not improve on plain binary search. The directory sometimes beat the integer-keyed dictionary at one million keys, outside the registry limits, where the ordering varied. |
| Bounded piecewise-linear rank model | Close with a negative result | Exact under the proven-error window, at every declared error. Slower than both dictionaries at registry sizes |
| Recursive (PGM-style) and spline (RadixSpline-style) models | Close with a negative result | Routing overhead exceeds the comparisons saved at registry size. At one million keys, which no registry can hold, the ordering among structures varied between repeated runs and nothing is claimed |
| Integer or raw-byte dictionary key | Not adopted | The measured saving per lookup is a small fraction of one decode. The hexadecimal key matches the wire format and the canonical JSON |
| Verifiable sidecar, admission, and cache lifecycle | Keep as an experiment | The format and its checks work and are tested. The break-even count is never reached |
| Bloom filter ahead of the lookup | Close with a negative result | A probe costs more than the dictionary miss it avoids |
| Learned, partitioned, cascaded, and counting-assisted filters | Close with a null result on derived values | At the tested bit settings none improved on the plain Bloom filter for derived values. Compare the measured byte counts as well as the target settings. The 10-bit cascade used additional space. The clustered-key advantage depended on how negatives were sampled. The counting filter's four-bit counters ranked positives by certainty on the test mix. [Filter variants](lookup-extensions.md#filter-variants-on-10000-keys) |
| File-resident store, value separation, embedded SQLite baseline | Measured; not adopted | A locally built store lets a new process skip admission. With the fast acceptance check in place that saves only a modest part of a cold lookup, and it is a cache of an already admitted snapshot, with the trust limits of a cache. Value separation matters only for key scans over large records, which the package does not do. [File-resident store](lookup-extensions.md#file-resident-store-on-10000-entries) |
| Repeated decoding and snapshot loads in an export | Improved and shipped | Each row is decoded once. Identical bytes under identical pins are validated once per export. The measured share of export time is small and is reported |
| Envelope decoding cost | Improved and shipped | After admission it was the largest cost of a lookup. `callsigner/codec.py` parses each surface through tables built from the public alphabets and advances the checksum two symbols at a step. `experiments/lookup/reference_codec.py` states the same decoding one symbol at a time; `tests/test_codec_tables.py` requires the same result or the same error from both on edited envelopes, the published vectors and the independent oracle are unchanged, and the receipt times both ([Phases](lookup-evidence.md#phases)) |
| Snapshot admission cost | Improved and shipped | It was the limiting phase. `callsigner/_fastschema.py` compiles each bundled schema into a check that can only confirm clearly valid data; the full validator runs for everything else and issues every rejection. `tests/test_fast_admission.py` searches several thousand mutations of valid documents for an input the check accepts and the validator rejects, and finds none. The [construction table](lookup-evidence.md#registry-construction) times both on the same data |

**The exact dictionary remains the shipped resolver.** The measured candidates did not establish an end-to-end improvement at registry sizes. The replays and conformance tests check the version 1 vectors, canonical registry and graph bytes, and exact portfolio JSON and PNG for the checked fixtures. [Conformance tests](../../tests/test_conformance.py)

## Decision for a prospective high-churn registry

Deferred. The project has no measured high-churn workload. The immutable snapshot remains the supported contract. A future service can measure rebuild and publication costs at its actual write rate. [Conditional tracks](conditional-tracks.md)

## What ships and what is experimental

| Component | Status | Where |
| --- | --- | --- |
| Single decoded-value lookup `Registry.expand_decoded` and `ProjectGraph.resolve_decoded` | Shipped | `src/callsigner/registry.py`, `project.py` |
| One definition per resource limit | Shipped | `src/callsigner/limits.py` |
| Shared bounded file admission and per-export snapshot reuse | Shipped | `src/callsigner/_files.py`, `_loading.py` |
| Table-driven envelope parsing and a two-symbol checksum step | Shipped | `src/callsigner/codec.py` |
| Fast acceptance check compiled from the bundled schemas | Shipped | `src/callsigner/_fastschema.py`, used by `registry.py` and `project.py` |
| Shared projection and citation helpers for the examples | Shipped with the source distribution | `examples/_common/` |
| Seed Library Exchange example with the four-path lookup comparison | Shipped with the source distribution | `examples/case_portfolios/seedbank/` |
| Corpora, baselines, rank models, filters, sidecar, cache, label discovery, measurement runner | Experimental; in the source distribution, absent from the wheel | `experiments/lookup/` |
| Evidence manifest schema and verifier | Shipped with the source distribution, example level | [Helper](../../examples/_common/manifest.py) · [Schema](../../examples/_common/evidence-manifest-v1.schema.json) |
| Signed distribution statements and their vectors | Experimental; test keys only | `experiments/signing/` |
| Filter variants, file-resident store, fixture disclosure arithmetic | Experimental | `experiments/lookup/extra.py`, [follow-up measurements](lookup-extensions.md) |

<a name="reproduce"></a>

## Check frozen evidence or run new measurements

```sh
python -m pip install '.[dev]'
python scripts/check_source.py
```

The offline source gate checks the generated lookup tables and recomputes
fixture disclosure from the checked examples. It also replays the portfolio
and signing fixtures. It does not perform new timing runs. [Source gate](../testing.md)

To collect new timings, use a clean committed checkout and retain its
receipts under ignored `build/` for review.

```sh
python -m experiments.lookup.run --profile full --output build/experiments/lookup
python -m experiments.lookup.extra --output build/experiments/extensions
```

The runners write `measurements.json` and `extensions.json` respectively,
with the source commit and environment recorded in each. Timing from
another machine or interpreter belongs to a new measurement. To update
the historical comparison deliberately, review both receipts, update the
replicate summary with the new main receipt as its final run, and run
`python scripts/generate_lookup_evidence.py` to regenerate the tables,
figures, and manuscript section. The generator checks whether the receipts
still support the comparisons stated in the prose. [Evidence generator](../../scripts/generate_lookup_evidence.py)

## Claims and their sources

| Claim | Source |
| --- | --- |
| Every measured number in the manuscript's lookup supplement and in `lookup-evidence.md` | The tracked receipt, through the generator's `--check` |
| Exactness of every structure and of the sidecar resolver | `tests/test_lookup_experiments.py`, `tests/test_conformance.py` |
| Rejection order, single lookup, limits, snapshot reuse, one decode per row | `tests/test_lookup_core.py` |
| Projection and citation rules of the examples | `tests/test_example_projection.py`, `tests/test_example_citations.py`, and each replay's `--check` |
| Statements about published systems | [The claim ledger](claim-ledger.md), with publication status and scope per claim |
| Cross-version behaviour and installed-package checks | [Validation and packaging](../testing.md) |
