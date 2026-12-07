# Conditional research tracks: decisions

Each track below was scoped against a workload or threat model that would justify it. Where none exists in this repository, the decision is to defer or to close with a literature result. Published figures are quoted from the [claim ledger](claim-ledger.md) and stay in the context their papers measured. None is CallSigner evidence.

| Track | Decision | Reopen when |
| --- | --- | --- |
| Keyed resilient membership filters | Close: not relevant to the offline package | A service exposes membership answers to parties who do not hold the registry |
| Human-label discovery | Scoped and prototyped; not adopted | A workflow needs prefix search over labels |
| Disk-resident snapshots and value separation | Measured; defer adoption | A workload of many short-lived processes over one large registry, or key scans over large records |
| Mutable registry service and LSM tree | Defer | A workload with concurrent writers and published snapshots exists |
| File-level learning and compaction | Close as literature | The mutable service proceeds and shows read-path cost in index lookup |
| Fixed, cost-based, and learned tuning policy | Close as literature | The same |
| Database integration | Defer; the adapter is the chosen shape | A downstream application already runs the database |
| Hardware acceleration | Close as literature | A measured batch workload of millions of lookups per call |
| Trusted execution environment | Defer | A named untrusted-host deployment |
| Differentially private model release | Close: no release surface | A model or statistic is published about a private registry |
| Encrypted outsourced queries | Defer | A product requirement for outsourced lookup |

## Keyed resilient membership filters

Almashaqbeh, Bishop, and Tirmazi (ASIACRYPT 2025) define adaptive adversaries for learned Bloom filters: the adversary chooses the set and the queries within a query budget, sees the filter's internal state except for secret keys, and tries to produce a false positive it has not seen. They give two constructions. PRP-LBF passes elements through keyed pseudorandom permutations before the backup filters and is analyzed in the fully and partially adaptive games. Cuckoo-LBF uses a keyed Cuckoo filter and is analyzed in the bet-or-pass game. Both assume one-way functions and keep key material that the adversary must not see. Naor and Yogev (CRYPTO 2015) is the corresponding treatment for classical Bloom filters.

| Requirement of the guarantee | Present in CallSigner today |
| --- | --- |
| A query oracle the adversary uses but does not hold | No. A registry holder runs lookups locally and holds the whole set. |
| A secret key held by a component the adversary cannot read | No such component. Derivation seeds are a different secret with a different purpose and must not be reused. |
| A cost to false positives worth defending | No. A false positive proceeds to the exact lookup, which is one dictionary probe. |
| Key separation, availability, revocation | Would be new operational duties |

The guarantee concerns a filter's false-positive rate under adaptive probing. It says nothing about membership, which the exact registry alone decides. With no exposed oracle and no expensive operation behind the filter, neither construction applies. A hosted lookup service would change the first two rows, and this track would reopen with that service's threat model.

## Human-label discovery

`experiments/lookup/discovery.py` is a sorted directory of label, namespace, epoch, and UUID rows with prefix search. It demonstrates the properties a real feature would need.

- **Scope is explicit.** The same label can exist in two namespaces. A caller may scope the search, and each candidate includes its namespace, epoch, label, and UUID. Use exact lookup to check an envelope's binding in a selected snapshot.
- **Bounded results.** A page holds at most fifty candidates. A prefix shorter than three characters is refused, because it would enumerate the directory.
- **Deterministic pagination.** The cursor is the last label, namespace, and epoch returned. Choose one registry per scope and reuse the same directory and search parameters between pages.
- **No normalization.** Matching is byte-for-byte. A lower-case prefix finds nothing among upper-case labels.
- **Disclosure.** Results can reveal labels and UUIDs across all included scopes. Give a discovery consumer access only to the registries they may already read.

[The measurement](lookup-evidence.md#label-discovery) compares the sorted search with a linear scan on fictional labels. A corpus of external identifiers would need its own provenance and use review before entering any experiment. Decision: not adopted. Labels are for people to read after a lookup. No workflow in this repository searches by label.

## Disk-resident snapshots and value separation

WiscKey (FAST 2016) separates keys from values so that the sorted structure stays small when values are large. LeaderKV (ICDE 2024) and TridentKV (TPDS 2022) are later read-optimized designs. Their setting is a store of millions of pairs on flash, with values much larger than keys.

A CallSigner entry is a UUID, a short label, a value, and a few tags. [The capacity table](lookup-evidence.md#capacity) gives the canonical bytes per entry. Records that small leave nothing for value separation to save. The measured cost of opening a snapshot is validation, and [the construction table](lookup-evidence.md#registry-construction) shows which phase dominates it. `experiments/lookup/diskstore.py` builds a compact immutable file for one admitted snapshot in two layouts, with values inline after each key or separated behind an offset, and an SQLite table as the conventional embedded baseline. [The measurements](lookup-extensions.md#file-resident-store-on-10000-entries) report each layout's file size, bytes and pages read per lookup, pages touched by a scan over keys, warm lookup time, and the time of one lookup in a new process. Every lookup is checked against the registry. A truncated file, a damaged file, and a file built for another snapshot are each refused by name, and an interrupted write leaves the published file intact.

Two results matter. A new process that opens the local store instead of admitting the registry JSON skips admission. Before admission gained its fast acceptance check that was most of a cold lookup on a large registry; it is now a modest saving, as the table shows. And value separation changes little for a point lookup but a great deal for a scan over keys when records are large, which is the WiscKey observation at small scale. The package does no key scans.

The store relies on local construction from a previously admitted snapshot. Its reader compares the parent digest in the header and checks the file trailer by default. It does not recheck all stored values against the registry on open. A received file needs to be rebuilt from the caller's trusted snapshot. The [sidecar](sidecar-format.md) performs a separate semantic check against a live validated registry.

Decision: defer adoption. Cheaper package admission removed much of the measured gain. The prototype stages, syncs, and renames a completed file so readers see a complete image. Its interrupted-write fixture covers a leftover pending file.

## Mutable registry service and LSM tree

A log-structured merge tree (O'Neil et al., 1996) trades read cost for sequential writes. It suits a store with a sustained write rate. The registry contract is the opposite case: an immutable snapshot, published as a whole, where a same-epoch update only appends and a change of binding requires a new epoch.

A service proposal would have to state: who may write and how that is authorized; durability of an accepted write; whether an update is admitted entry by entry or as a validated batch; that readers see only published snapshots; recovery after a crash between staging and publication; and how epochs map to store versions. It would then measure write rate, read mixes, space and write amplification, and stall time against the alternative of rebuilding the immutable snapshot on each change.

That alternative is cheap at the supported sizes: [the construction table](lookup-evidence.md#registry-construction) gives the full validation time at capacity. No workload in this repository writes faster than a snapshot can be rebuilt. Decision: defer. If a service is ever built, a conventional transactional store for staging plus the existing snapshot publication is the first design to measure. Zhao et al. (PVLDB 2026) is relevant then: it argues that learned indexes and compaction must be tuned together.

## File-level learning, compaction, and tuning policy

Bourbon (OSDI 2020) learns a piecewise-linear model per file and uses a cost-benefit analyzer to decide whether a file will live long enough to repay training. Its error bound of eight positions is one of the settings measured here. DobLIX (PVLDB 2025) and Zhao et al. (PVLDB 2026) revisit the integration, and the EDBT 2026 benchmark reports where learned indexes help in such systems and where their benefit shrinks. All of these measure an LSM engine under churn. CallSigner has no files that are created and compacted, so there is no candidate-file lifetime to model.

The one idea that transfers is the cost-benefit rule itself: build a model only when the expected lookups repay the build. [The sidecar break-even](sidecar-format.md#break-even) states it for one immutable snapshot. A fixed threshold is enough there. Adaptive or reinforcement-learning policies answer workload shifts that an immutable snapshot does not have. Decision: close both tracks as literature results.

## Database integration

| Choice | Operations | Transactions and concurrency | Cold start | Lifecycle | Burden |
| --- | --- | --- | --- | --- | --- |
| Adapter: the application loads a pinned snapshot with the package | Exact lookup, typed join, export | None needed: snapshots are immutable | One validation per process | Replace the file and the pin | None beyond the package |
| Table in an existing relational database | Exact lookup by a unique index on the value | The database's own | The database's own | Import a validated snapshot as one transaction | Schema and import job |
| Native learned index inside the engine | As the engine provides | Engine-specific | Engine-specific | Engine upgrade cycle | A patched or extended engine |

PostLearn (CHEOPS 2026 workshop) and the RocksDB preprint (arXiv 2605.23815) explore the third row. Both are early-stage reports. Decision: the adapter. An application that already keeps its records in a database imports a validated snapshot into an ordinary indexed table, and uses the package to validate and to pin. Native integration is deferred with no planned trigger.

## Hardware acceleration and the firmware analogy

G-Learned Index (TPDS 2024) reports large speedups for batched lookups on a GPU, with batch sizes in the thousands and a query set in the millions. The gain comes from batching. A GPU dispatch has a fixed cost that one lookup cannot repay. CallSigner's workloads are single lookups and exports of at most 192 cells, where [the phase table](lookup-evidence.md#phases) shows the lookup itself is the smallest cost. There is no batch to accelerate. Decision: close as a literature result.

LeaFTL (ASPLOS 2023) and later learned flash translation layers use learned segments to shrink a mapping table that must fit in device memory, and verify each prediction against stored metadata. That is the same discipline as the sidecar: a model proposes, an exact check decides, and the motivation is memory pressure. Their performance figures belong to SSD firmware and are not compared with anything here.

## Trusted execution environment

LETIndex (PVLDB 2025, a four-page demonstration paper) places the internal nodes of a learned index inside an SGX enclave and keeps encrypted leaves outside. It is a performance design for that setting and gives no leakage analysis.

A CallSigner enclave deployment would need, before any cost estimate: a named host that is untrusted and a reason the registry must be there; attestation of the exact package build; a decision on what enters the enclave (the whole registry fits within typical enclave memory at the supported sizes); the observable access and timing pattern, since an enclave hides memory contents but not page access or timing; custody of the registry decryption key; and recovery when attestation fails. The comparison baseline is the plain dictionary inside the same enclave, since at these sizes there is nothing to gain from keeping part of the index outside. Decision: defer. No untrusted-host scenario exists, and a confidentiality claim would need its own threat model first.

## Differentially private model release

Du et al. (arXiv 2410.21164, preprint) build a learned index from a noisy cumulative frequency curve, giving tuple-level differential privacy for the index. Key values themselves are outside that guarantee.

CallSigner releases three things: registries, graphs, and exports. All are exact. None is a statistic or a model about a hidden population, so there is no release surface to privatize. If a rank model were ever published without its keys, [the leakage matrix](trust-and-disclosure.md#leakage-matrix) shows it would reveal segment start keys, which are members, and approximate geometry. Making that private would need: an adjacency notion (registries differing in one entry), a sensitivity bound for each released parameter, a privacy budget with composition across releases, and a utility target. A simple baseline is to release only the population size, rounded. Smoothing a model or coarsening its segments is not differential privacy and is not described as such anywhere in this project. Anyone who also holds the registry sees exact membership, and no model-side mechanism changes that. Decision: close. Nothing is released that this would protect.

## Encrypted outsourced queries

The secure learned spatial index (Wang et al., arXiv 2512.03669) and the conjunctive geometric range query scheme (Li et al., IEEE Transactions on Computers, 2025) answer range queries over encrypted spatial data. The first states its leakage: the build reveals the data size, dimension, and sorted order, and a query reveals scan bounds and result size. CallSigner lookups are equality tests on a 128-bit value. Range structure is absent, and a scheme that leaks order would leak more than an equality lookup needs to.

If a product required outsourced lookup, the memo would specify the data owner, the authorized clients, what the server learns per query (at minimum, that a query happened, and for most practical schemes whether two queries are equal), setup and update cost, and bandwidth and latency. The first candidates are conventional: an authenticated service inside the owner's trust boundary, or a keyed deterministic token per value, which is what the HMAC derivation already produces. Learned techniques come after those. Decision: defer until a requirement exists. No protocol or backend is introduced.
