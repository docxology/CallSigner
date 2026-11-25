# Lookup decision and adoption record

This record states what was measured, what was decided, and what ships. Numbers are in [the lookup measurements](lookup-evidence.md), which are generated from the receipt `experiments/lookup/evidence/measurements.json`. The manuscript presents the same evidence in its lookup supplement.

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
| Portfolio export | PNG generation; lookups are a rounding error | [Phases](lookup-evidence.md#phases) |
| Memory | The validated records, not the index | [Registry construction](lookup-evidence.md#registry-construction) and [structures](lookup-evidence.md#structures-on-10000-keys) |
| Capacity | The canonical-byte limit, which binds well before the entry ceiling | [Capacity](lookup-evidence.md#capacity) |

In no workload is the dictionary lookup the limiting phase.

## Decisions for immutable offline snapshots

| Track | Decision | Basis |
| --- | --- | --- |
| Compact exact sorted table | Close with a negative result | Never faster than the integer-keyed dictionary at registry size. Its byte saving is small beside the resident records |
| Prefix directory | Close with a negative result | No faster than plain binary search at registry size. It beat the dictionary in one of three runs on the one-million-key research array, a size outside the registry limits |
| Bounded piecewise-linear rank model | Close with a negative result | Exact under the proven-error window, at every declared error. Slower than both dictionaries at registry sizes |
| Recursive (PGM-style) and spline (RadixSpline-style) models | Close with a negative result | Routing overhead exceeds the comparisons saved at registry size. At one million keys, which no registry can hold, the ordering among structures varied between repeated runs and nothing is claimed |
| Integer or raw-byte dictionary key | Not adopted | The measured saving per lookup is a small fraction of one decode. The hexadecimal key matches the wire format and the canonical JSON |
| Verifiable sidecar, admission, and cache lifecycle | Keep as an experiment | The format and its checks work and are tested. The break-even count is never reached |
| Bloom filter ahead of the lookup | Close with a negative result | A probe costs more than the dictionary miss it avoids |
| Learned, partitioned, cascaded, and counting-assisted filters | Close with a null result | No classifier signal in derived values. The partitioned filter, a two-stage cascade, and a counting filter were each measured against a plain Bloom filter at the same bit budget, and none beat it for derived values. On clustered values the learned variants win only against negatives drawn far from the members. The counting filter's counters do rank positives by certainty, at four times the bits per cell. [Filter variants](lookup-extensions.md#filter-variants-on-10000-keys) |
| File-resident store, value separation, embedded SQLite baseline | Measured; not adopted | A locally built store lets a new process skip admission. With the fast acceptance check in place that saves only a modest part of a cold lookup, and it is a cache of an already admitted snapshot, with the trust limits of a cache. Value separation matters only for key scans over large records, which the package does not do. [File-resident store](lookup-extensions.md#file-resident-store-on-10000-entries) |
| Envelope decoding | Improved and shipped | The checksum's generator fold is tabulated. Vectors and the independent oracle are unchanged |
| Repeated decoding and snapshot loads in an export | Improved and shipped | Each row is decoded once. Identical bytes under identical pins are validated once per export. The measured share of export time is small and is reported |
| Envelope decoding cost | Improved and shipped | After admission it was the largest cost of a lookup. `callsigner/codec.py` parses each surface through tables built from the public alphabets and advances the checksum two symbols at a step. `experiments/lookup/reference_codec.py` states the same decoding one symbol at a time; `tests/test_codec_tables.py` requires the same result or the same error from both on edited envelopes, and the receipt times both ([Phases](lookup-evidence.md#phases)) |
| Snapshot admission cost | Improved and shipped | It was the limiting phase. `callsigner/_fastschema.py` compiles each bundled schema into a check that can only confirm clearly valid data; the full validator runs for everything else and issues every rejection. `tests/test_fast_admission.py` searches several thousand mutations of valid documents for an input the check accepts and the validator rejects, and finds none. The [construction table](lookup-evidence.md#registry-construction) times both on the same data |

**Indexed lookup is not adopted.** The exact dictionary meets the promotion criteria better than every candidate. Package outputs are byte-identical to the previous release for all version 1 inputs: the vectors, canonical registry and graph bytes, portfolio JSON, and PNG bytes are checked by the replays and by `tests/test_conformance.py`. Recovery to exact lookup is the default path, since nothing else is installed.

## Decision for a prospective high-churn registry

Deferred. No workload exists. The contract makes a registry an immutable snapshot, and rebuilding one at capacity is fast enough for any write rate this project has. [Conditional tracks](conditional-tracks.md) lists what a service proposal would have to state and measure.

## What ships and what is experimental

| Component | Status | Where |
| --- | --- | --- |
| Single decoded-value lookup `Registry.expand_decoded` and `ProjectGraph.resolve_decoded` | Shipped | `src/callsigner/registry.py`, `project.py` |
| One definition per resource limit | Shipped | `src/callsigner/limits.py` |
| Shared bounded file admission and per-export snapshot reuse | Shipped | `src/callsigner/_files.py`, `_loading.py` |
| Tabulated checksum fold | Shipped | `src/callsigner/codec.py` |
| Fast acceptance check compiled from the bundled schemas | Shipped | `src/callsigner/_fastschema.py`, used by `registry.py` and `project.py` |
| Shared projection and citation helpers for the examples | Shipped with the source distribution | `examples/_common/` |
| Seed Library Exchange example with the four-path lookup comparison | Shipped with the source distribution | `examples/case_portfolios/seedbank/` |
| Corpora, baselines, rank models, filters, sidecar, cache, label discovery, measurement runner | Experimental; in the source distribution, absent from the wheel | `experiments/lookup/` |
| Evidence manifest schema and verifier | Shipped with the source distribution, example level | `examples/_common/manifest.py`, `evidence-manifest-v1.schema.json` |
| Signed distribution statements and their vectors | Experimental; test keys only | `experiments/signing/` |
| Filter variants, file-resident store, fixture disclosure arithmetic | Experimental | `experiments/lookup/extra.py`, [follow-up measurements](lookup-extensions.md) |

## Reproduce

```sh
python -m pip install '.[dev]'
python -m pytest
python scripts/generate_lookup_evidence.py --check
python examples/case_portfolios/replay.py seedbank --check
python -m experiments.signing.vectors --check
python -m experiments.lookup.run --profile full --output build/experiments/lookup
python -m experiments.lookup.extra --output build/experiments/extensions
```

The last two commands need a clean committed tree. The first writes a new `measurements.json` bound to that commit and the second writes `extensions.json`. Copy each over its tracked receipt and run `python scripts/generate_lookup_evidence.py` to regenerate the tables, figures, and manuscript section. A different machine or interpreter will give different timings. The generator refuses to render the manuscript text if a comparison the text states no longer holds in the receipt.

## Claims and their sources

| Claim | Source |
| --- | --- |
| Every measured number in the manuscript's lookup supplement and in `lookup-evidence.md` | The tracked receipt, through the generator's `--check` |
| Exactness of every structure and of the sidecar resolver | `tests/test_lookup_experiments.py`, `tests/test_conformance.py` |
| Rejection order, single lookup, limits, snapshot reuse, one decode per row | `tests/test_lookup_core.py` |
| Projection and citation rules of the examples | `tests/test_example_projection.py`, `tests/test_example_citations.py`, and each replay's `--check` |
| Statements about published systems | [The claim ledger](claim-ledger.md), with publication status and scope per claim |
| Cross-version behaviour and installed-package checks | [Validation and packaging](../testing.md) |
