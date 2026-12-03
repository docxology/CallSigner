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

Published poisoning results show that untrusted updates can increase model size or error in learned indexes. The sidecar prototype limits segment count and serialized size, checks elapsed construction time before publication, and falls back to the exact dictionary when its optional accelerator is unavailable. Exactness follows from checking the admitted snapshot and proving the window over every member. Who may publish a registry is a separate trust decision. [Claim ledger](claim-ledger.md) · [Sidecar budgets](sidecar-format.md#budgets)

## Resource budgets

| Resource | Limit | Where enforced | Result on breach |
| --- | --- | --- | --- |
| Registry raw bytes | 5 MiB | `limits.MAX_REGISTRY_BYTES` in `Registry.from_json` and the CLI reader | `RegistryError` |
| Registry canonical bytes | 5 MiB | `Registry.from_dict` | `RegistryError` |
| Registry entries | 100,000 | `Registry.from_dict`, before copying | `RegistryError` |
| Registry and graph mapping nesting | 16 | `_plain_json` | `RegistryError` or `ProjectGraphError` |
| Graph raw and canonical bytes | 2 MiB | `ProjectGraph.from_json` and `ProjectGraph.from_dict` | `ProjectGraphError` |
| Portfolio specification | 64 KiB | CLI reader | `CallSignerError` |
| Portfolio grid | 24 rows, 8 columns | `build_export` | `CallSignerError` |
| Portfolio verification inputs | 4 MiB JSON, 2 MiB PNG | `verify_export` and the CLI readers | `CallSignerError` |
| Envelope | 256 code points, 512 UTF-8 bytes | `decode` | `CodeFormatError` |
| Sidecar bytes, segments, epsilon, build time, cache files | See [the sidecar budgets](sidecar-format.md#budgets) | `experiments/lookup/sidecar.py` | `SidecarUnavailable` with a reason code |

The package's snapshot and portfolio budgets live in `src/callsigner/limits.py`. The envelope limit is enforced in the codec. File loaders bound each read, including reads repeated for separate export columns. These ceilings bound admitted inputs and do not promise a wall-clock deadline for validation or file access. The recorded registry shapes reached their canonical-byte ceiling before the entry ceiling. [Capacity table](lookup-evidence.md#capacity)

## Recovery paths

| Failure | Owner | Recovery |
| --- | --- | --- |
| Invalid, oversized, stale, or mis-pinned registry or graph | The caller who selected it | Supply a valid snapshot and pin. Nothing is cached, so there is no state to repair. |
| Sidecar missing, stale, damaged, or over budget | The local cache | The resolver uses the exact dictionary. The next `Cache.load` attempts a rebuild under the cache limits. |
| Interrupted sidecar build | The local cache | The `.pending` file is ignored and removed by `Cache.clean`. |
| Portfolio export interrupted before completion | The exporter | `portfolio.json` is the completion marker. If it is absent, use a new output directory. Verify the exact JSON and PNG against their pins before accepting a completed export. |

## Leakage matrix

The table lists what each artifact reveals to someone who holds it. "Membership" means whether a given 128-bit value is in the snapshot.

| Artifact held | UUIDs | Labels and tags | Values | Membership of a probed value | Typed records and relations | Population size | Key geometry |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Full registry | All | All | All | Exact, offline, unlimited probes | None | Exact | Exact |
| Graph only | Those in the graph | Titles and kinds | None | None | All in the graph | Lower bound | None |
| Paired registry and graph | All in the pair | All in the pair | All in the pair | Exact for the pair | All in the pair | Exact for the pair | Exact for the pair |
| Sorted sidecar | None | None | All | Exact | None | Exact | Exact |
| Rank model without keys | None | None | Segment start keys | Exact for the disclosed start keys. Other probes have no membership verdict. | None | Exact when the entry count is included | Bounds on predictions for admitted members |
| Bloom filter | None | None | None | Approximate, with a stated false-positive rate and no false negatives | None | Approximate, from fill | None for derived values |
| Portfolio JSON | Those that resolved | Those that resolved | The row envelopes | For the rows, per column | For typed cells | No | No |
| Portfolio PNG | None | Row and column labels, callsigns | None | The status pattern | Kinds, as glyphs | No | No |
| Diagnostics and counters | None | None | None | None | None | No | No |
| Lookup timing | None directly | None directly | None directly | The local benchmark reports separate hit and miss timings. It does not establish what a remote observer could infer. | None directly | Unmeasured | Unmeasured |
| Stored query trace | None | None | The probed values | What was asked, and when | None | No | Query popularity |

Three observations follow.

**Exact membership.** A holder of a registry, paired view, or sorted sidecar can test membership locally without a service-imposed query limit. HMAC's ideal-output model concerns fresh derivations under its stated assumptions. A registry still exposes its issued values and bindings, and repeated envelopes can be linked within their scope. Assigned populations may have correlations of their own. [Manuscript security model](../../manuscript/05_security.md)

**Repeated release.** Two versions of a registry reveal their difference exactly. `diff_registries` computes it. Releasing a reduced view after a full one withholds nothing from a recipient who kept the full one.

**Access patterns.** A resolver that runs on someone else's machine shows that machine which values are probed. The offline design avoids this by construction. It returns as soon as lookup is outsourced.

### Fixture measurements

The portfolio fixtures give exact status classes under stated priors. In
Harbor, the manuscript defines the observation and gives the separately
computed information figures. `python examples/portfolios/replay.py --check`
checks the export data behind that analysis. The follow-up evidence generator
recomputes disclosure for the Workshop, Archive, and Seed Library status
patterns, using a uniform prior and one proportional to reciprocal row rank.
It also reports registry membership alone under the uniform prior. Combining
columns can refine the classes. In Archive, the two reduced columns produce
the same partition, so combining them leaves the disclosure unchanged. The
reported values depend on both the chosen observation and the prior.
[Harbor analysis](../../manuscript/04_portfolios.md) · [Fixture disclosure](lookup-extensions.md#disclosure-from-the-status-pattern-of-each-fixture)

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
