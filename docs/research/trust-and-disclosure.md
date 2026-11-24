# Trust boundaries, resource budgets, and disclosure

This extends the [security model](../../manuscript/05_security.md) to index construction, sidecar loading, lookup, registry ingestion, diagnostics, and a prospective shared service. The codec and registry guarantees are unchanged.

## Who is trusted for what

| Input or actor | Trusted for | Not trusted for | Admission rule |
| --- | --- | --- | --- |
| Caller-selected digest pin | Naming the snapshot the caller means | The truth of the snapshot's contents; who published it | Obtained out of band; compared in constant time with the canonical SHA-256 |
| Registry bytes | Nothing until validated | Size, shape, uniqueness | Raw and canonical byte limits, entry limit, closed schema, cross-entry rules |
| Graph bytes | Nothing until validated | Binding, relation shape | Byte limits, closed schema, relation rules, equality with the registry digest |
| Locally built sidecar | Shortening a search in the snapshot it was built from | Any lookup result | Full semantic re-check against the validated registry |
| Sidecar from another party | Nothing | Everything | Rebuilt locally; a received file is not loaded |
| Model parameters | Nothing beyond the proven error stored with them | Predicting inside the window | The error is recomputed over every member at admission |
| Lookup observer (same process) | Sees the result | | The caller's own access control |
| Lookup observer (timing, logs) | | Learning which values were probed | Diagnostics carry counts and reason codes only |
| Writer to a registry | Whatever the publisher's process grants | Changing an existing binding inside an epoch | `validate_update`: same-epoch updates only append |

## Ordinary variation versus untrusted writes

A skewed key population is not an attack. Assigned values can be dense or clustered, and a rank model simply needs more or fewer segments for them. The model's cost changes with the population. Its correctness does not, because the window is proven over all members.

Untrusted writes are different. Published poisoning results show that a party who chooses which keys enter a learned index can inflate its error or its size (Kornaropoulos et al., SIGMOD 2022, and the 2026 preprints on the PGM-index and ALEX listed in the [claim ledger](claim-ledger.md)). CallSigner takes two things from that work. Every model has hard limits on segments, bytes, and build time. And a build that hits a limit gives up and the exact path answers. No defense depends on the key distribution staying benign. A registry whose writers are untrusted needs publisher authorization, which is a separate problem and is out of scope for the index.

## Resource budgets

| Resource | Limit | Where enforced | Result on breach |
| --- | --- | --- | --- |
| Registry raw bytes | 5 MiB | `limits.MAX_REGISTRY_BYTES` in `Registry.from_json` and the CLI reader | `RegistryError` |
| Registry canonical bytes | 5 MiB | `Registry.from_dict` | `RegistryError` |
| Registry entries | 100,000 | `Registry.from_dict`, before copying | `RegistryError` |
| JSON nesting | 16 | `_plain_json` | `RegistryError` |
| Graph raw and canonical bytes | 2 MiB | `ProjectGraph.from_json` | `ProjectGraphError` |
| Portfolio specification | 64 KiB | CLI reader | `CallSignerError` |
| Portfolio grid | 24 rows, 8 columns | `build_export` | `CallSignerError` |
| Envelope | 256 characters, 512 UTF-8 bytes | `decode` | `CodeFormatError` |
| Sidecar bytes, segments, epsilon, build time, cache files | See [the sidecar budgets](sidecar-format.md#budgets) | `experiments/lookup/sidecar.py` | `SidecarUnavailable` with a reason code |

Each package limit has one definition, in `callsigner/limits.py`. CPU is bounded through input size: every validation and lookup step is linear or near-linear in bounded input, and no step retries or waits. I/O is one bounded read per file. The byte budget, not the entry ceiling, is the limit that binds for realistic labels: [the capacity table](lookup-evidence.md#capacity) gives the admitted populations.

## Recovery paths

| Failure | Owner | Recovery |
| --- | --- | --- |
| Invalid, oversized, stale, or mis-pinned registry or graph | The caller who selected it | Supply a valid snapshot and pin. Nothing is cached, so there is no state to repair. |
| Sidecar missing, stale, damaged, or over budget | The local cache | The exact path answers at once. The next `Cache.load` rebuilds the file from the registry. |
| Interrupted sidecar build | The local cache | The `.pending` file is ignored and removed by `Cache.clean`. |
| Interrupted portfolio export | The exporter | The output directory holds no `portfolio.json`, so it is not a valid export. Choose a new directory. |

## Leakage matrix

The table lists what each artifact reveals to someone who holds it. "Membership" means whether a given 128-bit value is in the snapshot.

| Artifact held | UUIDs | Labels and tags | Values | Membership of a probed value | Typed records and relations | Population size | Key geometry |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Full registry | All | All | All | Exact, offline, unlimited probes | None | Exact | Exact |
| Graph only | Those in the graph | Titles and kinds | None | None | All in the graph | Lower bound | None |
| Paired registry and graph | All in the pair | All in the pair | All in the pair | Exact for the pair | All in the pair | Exact for the pair | Exact for the pair |
| Sorted sidecar | None | None | All | Exact | None | Exact | Exact |
| Rank model without keys | None | None | None beyond segment start keys | Approximate: a value far from every segment's line is likely absent | None | Exact | Approximate, to within the stored error |
| Bloom filter | None | None | None | Approximate, with a stated false-positive rate and no false negatives | None | Approximate, from fill | None for derived values |
| Portfolio JSON | Those that resolved | Those that resolved | The row envelopes | For the rows, per column | For typed cells | No | No |
| Portfolio PNG | None | Row and column labels, callsigns | None | The status pattern | Kinds, as glyphs | No | No |
| Diagnostics and counters | None | None | None | None | None | No | No |
| Lookup timing | None | None | None | A hit and a miss differ measurably in process, because a miss raises an error; see [the phase table](lookup-evidence.md#phases) | None | Weakly | No |
| Stored query trace | None | None | The probed values | What was asked, and when | None | No | Query popularity |

Three observations follow.

**Exact membership.** Anyone holding a registry, a paired view, or a sorted sidecar can test any value offline, without limit. For HMAC-derived values this reveals nothing about the seed or about other identities, by the PRF argument in the manuscript. For assigned values with structure, membership of one value can make neighbouring values likelier.

**Repeated release.** Two versions of a registry reveal their difference exactly. `diff_registries` computes it. Releasing a reduced view after a full one withholds nothing from a recipient who kept the full one.

**Access patterns.** A resolver that runs on someone else's machine shows that machine which values are probed. The offline design avoids this by construction. It returns as soon as lookup is outsourced.

### Fixture measurements

The portfolio fixtures give exact numbers under a stated prior. For Harbor, [the information table in the manuscript](../../manuscript/04_portfolios.md) reports the mutual information between the identity and its status pattern across five views under a uniform seven-candidate prior. `examples/portfolios/replay.py --check` regenerates it. The same computation applies to any set of views: the status pattern partitions the candidates, and the information is the entropy of that partition. [The follow-up measurements](lookup-extensions.md#disclosure-from-the-status-pattern-of-each-fixture) give the same quantities for each column of the Workshop, Archive, and Seed Library cases, for all their columns together, for registry membership alone, and under a second, skewed prior. They show the pattern the matrix above predicts: a full view separates nothing, each reduced view separates its retained rows from the rest, several views together separate more than any one, and membership alone tells a recipient as much as the typed status whenever a view pairs its registry with its graph. These are properties of small fixtures under stated priors. They do not transfer to another prior or population.

## Data-minimization policy for models and metrics

1. A sidecar stores values and positions. It stores no UUID, label, tag, or title.
2. A model-only file stores segment start keys, positions, and slopes. Segment start keys are members, so a model-only file still reveals that many members.
3. Diagnostics are reason codes from a fixed list.
4. Counters are integers: accelerated lookups, fallbacks, mismatches.
5. Measurement reports name workloads by digest and use the public fixture seed. They contain no private registry content.
6. Query traces are not written by any package or experiment code path.

`tests/test_lookup_experiments.py` checks items 3 and 4 by asserting that no entry value appears in any diagnostic and that the counters hold the expected integers. Item 1 follows from the byte layout in [the sidecar format](sidecar-format.md), which has no field for a UUID, label, tag, or title.

## A prospective shared service

Nothing here builds one. A service that answers lookups for other parties would add: authentication of callers, an access-pattern observer (the service), rate limits against enumeration, and a decision about whether misses are distinguishable from refusals. Those are requirements for [the conditional tracks](conditional-tracks.md), not properties of the current package.
