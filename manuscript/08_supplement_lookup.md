# Lookup structure, measured cost, and the decision to keep the dictionary {#supplement-lookup}

A registry answers one question: which record, if any, holds this 128-bit value in this scope? The package answers with a hash map inside each validated snapshot. A large literature replaces such maps and trees with learned models of where keys sit. This supplement asks whether any of that helps CallSigner. It defines the lookup precisely, measures each step from envelope to result, tests exact and learned alternatives against the dictionary, and records the decision. The experimental code lives in `experiments/lookup/`, outside the installed package. Every measured number below is generated from one source-bound receipt, `experiments/lookup/evidence/measurements.json`, taken at commit `4cb382420bf4` on CPython 3.15.2.

## Rank, window, and exact membership {#lookup-formalisms}

Write a code value as an unsigned integer $x$ with $0 < x < 2^{128}-1$. The two excluded values are reserved by the codec.

::: {.definition #def:key-order title="Key order and empirical rank"}
Let a validated snapshot $S$ in scope $(N_S,E_S)$ hold $n$ distinct values. Sort them as integers, $k_0 < k_1 < \cdots < k_{n-1}$. The empirical rank of any value $x$ is $r_S(x)=|\{i : k_i < x\}|$, so $r_S(k_i)=i$ and $0 \le r_S(x) \le n$.
:::

::: {.definition #def:exact-membership title="Exact scoped membership"}
A decoded envelope $c=(N_c,E_c,s_c,x_c)$ is a member of $S$ when $(N_c,E_c)=(N_S,E_S)$ and $x_c=k_i$ for some $i$, with equality on all 128 bits. The exact lookup $L_S(c)$ returns the record bound to $k_i$ in that case. It returns a scope error when the scopes differ and a miss when the scopes agree and no $k_i$ equals $x_c$. The scope test comes first.
:::

::: {.definition #def:rank-approximation title="Rank predictor and proven error"}
A rank predictor for $S$ is a function $p$ from values to integers, computed in integer arithmetic with floor rounding and clamped to $[0,n]$. Its proven error is the largest deviation over the members,
$$
\varepsilon_S(p)=\max_{0\le i<n}\,|p(k_i)-i| .
$$ {#eq:proven-error}
The maximum is evaluated over every member after the predictor is built. A declared target used during construction is a design parameter. Only the evaluated maximum is used for search.
:::

::: {.definition #def:candidate-window title="Validated candidate window"}
For a predictor $p$ with proven error $\varepsilon=\varepsilon_S(p)$, the candidate window of $x$ is the inclusive index range
$$
W_S(x)=\bigl[\max(0,\,p(x)-\varepsilon),\ \min(n-1,\,p(x)+\varepsilon)\bigr].
$$ {#eq:candidate-window}
It contains at most $2\varepsilon+1$ positions. A windowed lookup searches the sorted values at those positions for equality with $x$.
:::

::: {.proposition #prop:window-coverage title="A window search is exact for hits and misses"}
For every member, $i \in W_S(k_i)$. Consequently a windowed lookup finds every member, and a window that holds no value equal to $x$ proves that $x$ is not in $S$.
:::

**Argument.** By [@eq:proven-error], $|p(k_i)-i|\le\varepsilon$, so $i$ lies between $p(k_i)-\varepsilon$ and $p(k_i)+\varepsilon$, and $0\le i\le n-1$ keeps it inside the clamped range of [@eq:candidate-window]. If $x$ were a member $k_j$ then $j\in W_S(x)$ and the search would find it. The contrapositive is the negative claim. No assumption about the distribution of keys or queries is used: the guarantee comes from evaluating the error on the complete member set. A statistical model of the keys can predict how large $\varepsilon$ will be. It cannot replace the evaluation.

::: {.proposition #prop:fallback-equivalence title="An optional index cannot change a result"}
Let a resolver hold a validated snapshot $S$ and optionally a sidecar. If the sidecar passes admission against $S$, the resolver's answer for every decoded envelope equals $L_S(c)$. If the sidecar is absent or fails admission, the resolver calls $L_S$ directly. In both cases results and errors equal those of [@def:exact-membership].
:::

**Argument.** Admission recomputes, from $S$ itself, that the sidecar's values are strictly increasing, that its references are a permutation of the entries, that each value equals the value of the entry it references, and that the stored error is at least the evaluated error. The first three make the sidecar's table equal to the sorted values of [@def:key-order] with correct record references. The fourth gives [@prop:window-coverage]. The resolver applies the same scope test before searching. A digest over the sidecar bytes plays no part in this argument. The Seed Library replay in the preceding supplement checks the statement on a fixture, including a sidecar that admission refuses.

::: {.proposition #prop:uniform-residual title="Expected error of a single uniform line"}
Assume the $n$ values are independent and uniform on the value space, the ideal-output model for HMAC-derived values. For the predictor $p(x)=\lfloor xn/2^{128}\rfloor$, the proven error grows as $\sqrt{n}$, with expectation approaching $\sqrt{\pi/2}\,\ln 2\,\sqrt{n}\approx 0.87\sqrt{n}$.
:::

**Argument.** The error at $k_i$ is $n$ times the gap between the uniform distribution function and the empirical one at that point, up to rounding. Its maximum over members is $\sqrt{n}$ times the Kolmogorov statistic, whose limiting distribution has mean $\sqrt{\pi/2}\ln 2$ [@marsaglia2003kolmogorov]. This is a statement about a prior. Assigned values need not satisfy it, and [@tbl:lookup-geometry] shows populations for which a single line is useless. It is also not a security statement: nothing in the guarantee of [@prop:window-coverage] depends on it.

::: {.definition #def:lookup-amortization title="Break-even lookup count"}
Let $B$ be the time to build a sidecar for one snapshot, $A$ the time to admit it in one process, $e$ the exact lookup time and $a$ the lookup time through the sidecar, all in seconds, with $a$ including the window search and final equality test. If $P$ processes load the sidecar during the snapshot's lifetime, the sidecar repays its cost after
$$
M^{*}=\frac{B+P\,A}{e-a}\quad\text{lookups when } e>a,
$$ {#eq:break-even}
and never when $e\le a$.
:::

## What each step costs {#lookup-measurements}

[@tbl:lookup-phases] and [@fig:lookup-phases] separate the steps. The timings are medians from one machine. Each sub-microsecond row has 7 independent runs of 5,000 probes, each probe's result is asserted against the dictionary, and the clock resolves 42 ns, so values near that size are quantized. The full report gives p95, p99, and the spread across runs.

| Operation | Median | Samples |
| --- | ---: | --- |
| Exact lookup, decoded hit | 166 ns | 7 runs of 4,017 |
| Wrong-scope rejection | 250 ns | 7 runs of 500 |
| Exact lookup, decoded miss | 417 ns | 7 runs of 983 |
| Decode one envelope | 13.6 µs | 7 runs of 5,000 |
| Graph resolve from an envelope | 14.2 µs | 7 runs of 420 |
| CLI lookup, process reused | 1.2 ms | 7 runs of 60 |
| Export 7 by 3 with PNG | 20.4 ms | 7 exports |
| CLI lookup, new process, 7 entries | 102.2 ms | 15 processes |
| Export 24 by 8 with PNG | 110.1 ms | 7 exports |
| Validate a 10,000-entry registry | 430.6 ms | 3 loads |
| CLI lookup, new process, 10,000 entries | 635.1 ms | 15 processes |
| Validate a 37,717-entry registry | 1.63 s | 3 loads |

: Median cost of each step, measured. A new process pays interpreter start, imports, and snapshot validation before its first lookup. {#tbl:lookup-phases}

![Measured median time per operation on a logarithmic axis, from the receipt at commit 4cb382420bf4. The exact lookup of a decoded value is the red bar. Decoding one envelope and validating a snapshot are black. Sample counts per bar are in the preceding table. One machine and one interpreter; no service-level claim.](../output/figures/lookup-phases.png){#fig:lookup-phases width=92%}

Three results stand out. The exact lookup of a decoded value takes 166 ns. Decoding the envelope first takes 13.6 µs, about 82 times as long, because the checksum and canonical-form checks run in interpreted code. And a new process spends most of its time admitting the snapshot: loading a registry at the byte limit takes 1.63 s, of which JSON Schema validation is 88%.

| Label characters | Tags | Canonical bytes per entry | Entries admitted | Limit that binds | One more entry |
| ---: | ---: | ---: | ---: | --- | --- |
| 5 | 0 | 134 | 39,124 | bytes | rejected |
| 11 | 0 | 139 | 37,717 | bytes | rejected |
| 32 | 2 | 177 | 29,619 | bytes | rejected |
| 32 | 8 | 231 | 22,695 | bytes | rejected |

: Largest admitted population by entry shape, measured by loading one entry more and one entry fewer. The 5 MiB canonical-byte limit binds before the 100,000-entry ceiling in every row. {#tbl:lookup-capacity}

The entry ceiling is therefore not the working limit. With realistic labels and tags a registry holds between 22,695 and 39,124 entries. At that size one dictionary lookup is a vanishing share of the admission that precedes it.

## Where the keys sit {#lookup-geometry}

A learned index is a model of key geometry. [@tbl:lookup-geometry] measures that geometry for four populations: HMAC-derived values, a dense counter, sixteen clustered issuers, and timestamp-shaped values. The first is what CallSigner issues. The others are assigned values a registry would also accept.

| Population | Keys | Residual p50 | Residual max | Expected max, uniform model | Empty prefixes | Expected, uniform model | Largest prefix bucket |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| derived | 1,000 | 6 | 20 | 28 | 0.027 | 0.020 | 11 |
| derived | 10,000 | 18 | 68 | 87 | 0.092 | 0.087 | 12 |
| derived | 1,000,000 | 492 | 1,135 | 869 | 0.022 | 0.022 | 16 |
| assigned-dense | 1,000 | 499 | 999 | 28 | 0.996 | 0.020 | 1,000 |
| assigned-dense | 10,000 | 4,999 | 9,999 | 87 | 1.000 | 0.087 | 10,000 |
| assigned-dense | 1,000,000 | 499,994 | 999,994 | 869 | 1.000 | 0.022 | 1,000,000 |
| assigned-clustered | 1,000 | 159 | 333 | 28 | 0.938 | 0.020 | 85 |
| assigned-clustered | 10,000 | 1,649 | 3,556 | 87 | 0.996 | 0.087 | 680 |
| assigned-clustered | 1,000,000 | 164,927 | 359,702 | 869 | 1.000 | 0.022 | 62,906 |
| assigned-timestamped | 1,000 | 494 | 994 | 28 | 0.996 | 0.020 | 1,000 |
| assigned-timestamped | 10,000 | 4,940 | 9,940 | 87 | 1.000 | 0.087 | 10,000 |
| assigned-timestamped | 1,000,000 | 494,000 | 993,998 | 869 | 1.000 | 0.022 | 816,651 |

: Rank residual of the single uniform line of [@prop:uniform-residual], and occupancy of a prefix directory, measured. "Expected" columns are the uniform model's theoretical values. {#tbl:lookup-geometry}

![Largest rank error of the uniform predictor against population size, on logarithmic axes. Points are measured populations. The dashed line is the theoretical expectation $0.87\sqrt{n}$ for independent uniform values, an analytic model. The pale line $n$ marks a predictor that carries no information. Each point is one deterministic population, so there is no sampling interval to show.](../output/figures/lookup-residuals.png){#fig:lookup-residuals width=88%}

Derived values follow the uniform model: at 1,000,000 keys the measured maximum is 1,135 against an expected 869. Clustered assigned values miss by 359,702 positions at the same size. Key geometry and query popularity are separate. The traces draw popularity from a fixed shuffle, so the most requested member is unrelated to the smallest value, and a skewed trace changes cache behaviour without changing where keys sit. Human labels are a third population. They have prefixes and suffixes by design, but no lookup uses them: a label is read after a value resolves.

## Exact and learned structures against the dictionary {#lookup-structures}

Each structure below is built on the same sorted keys and checked against the dictionary on every probe, including both ends of the range and values adjacent to members. The rank models are a greedy piecewise-linear fit with exact integer slope bounds, a recursive index over those segments in the manner of the PGM-index [@ferragina2020pgm], and an error-bounded spline behind a radix table in the manner of RadixSpline [@kipf2020radixspline]. The declared error of eight positions is the setting Bourbon reports using [@dai2020bourbon]. These are pure-Python implementations compared with CPython's built-in dictionary and binary search, which run in C. The comparison is the one that matters for this package and says nothing about native implementations.

| Structure | p50 uniform | p99 uniform | p50 skewed | p50 miss | Resident | Serialized | Segments | Proven error | Build |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| dict-hex | 209 ns | 500 ns | 167 ns | 167 ns | 1.2 MiB | 1.2 MiB |  |  | 1.7 ms |
| dict-int | 84 ns | 167 ns | 83 ns | 83 ns | 991.0 KiB | 991.0 KiB |  |  | 850.0 µs |
| sorted-bisect | 208 ns | 417 ns | 167 ns | 208 ns | 507.7 KiB | 156.2 KiB |  |  | 350.0 µs |
| prefix-directory | 208 ns | 292 ns | 208 ns | 208 ns | 523.8 KiB | 172.3 KiB |  |  | 1.2 ms |
| uniform-interpolation | 291 ns | 417 ns | 250 ns | 292 ns | 507.7 KiB | 156.3 KiB |  | 68 | 1.0 ms |
| piecewise-linear, ε = 8 | 375 ns | 666 ns | 333 ns | 375 ns | 514.2 KiB | 158.4 KiB | 50 | 8 | 4.8 ms |
| recursive-linear, ε = 8 | 750 ns | 2.1 µs | 750 ns | 750 ns | 514.2 KiB | 158.4 KiB | 50 | 8 | 13.8 ms |
| radix-spline, ε = 8 | 500 ns | 750 ns | 500 ns | 500 ns | 534.3 KiB | 174.6 KiB | 118 | 8 | 6.2 ms |

: Structures on 10,000 derived keys, measured on the held-out uniform trace. "Serialized" is 16 bytes per key plus model parameters. Dictionaries have no compact form, so their resident size is repeated. {#tbl:lookup-backends}

| Structure | p50 uniform | p99 uniform | p50 skewed | p50 miss | Resident | Serialized | Segments | Proven error | Build |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| dict-int | 125 ns | 208 ns | 84 ns | 83 ns | 108.6 MiB | 108.6 MiB |  |  | 200.4 ms |
| sorted-bisect | 417 ns | 708 ns | 333 ns | 333 ns | 49.6 MiB | 15.3 MiB |  |  | 100.6 ms |
| prefix-directory | 209 ns | 458 ns | 208 ns | 208 ns | 50.6 MiB | 16.3 MiB |  |  | 242.7 ms |
| uniform-interpolation | 708 ns | 1.3 µs | 542 ns | 334 ns | 49.6 MiB | 15.3 MiB |  | 1,135 | 244.7 ms |
| piecewise-linear, ε = 8 | 542 ns | 958 ns | 417 ns | 459 ns | 50.2 MiB | 15.5 MiB | 5,187 | 8 | 711.4 ms |
| recursive-linear, ε = 8 | 917 ns | 1.3 µs | 834 ns | 792 ns | 50.2 MiB | 15.5 MiB | 5,187 | 8 | 1.52 s |
| radix-spline, ε = 8 | 792 ns | 1.3 µs | 542 ns | 542 ns | 50.6 MiB | 15.5 MiB | 11,559 | 8 | 830.8 ms |

: The same structures on an isolated array of 1,000,000 derived keys, a research corpus that no registry could hold. The hexadecimal-keyed dictionary is omitted at this size. {#tbl:lookup-research}

![Serialized bytes per key against p99 lookup time for each structure, measured in the receipt's run, at two population sizes. Dictionaries are red. Rank models use a declared error of eight positions. Points are medians of 7 runs on one machine.](../output/figures/lookup-tradeoff.png){#fig:lookup-tradeoff width=92%}

At registry size the hexadecimal dictionary answers in 209 ns and a dictionary keyed by the integer value in 84 ns. Binary search over the sorted table takes 208 ns and the piecewise-linear model 375 ns. The model needs only 50 segments, but predicting a position costs a segment search and a wide multiplication, and the search it saves is a handful of comparisons. A sorted table does shrink the index from 1.2 MiB to 156.2 KiB. That saving is small beside the rest of the snapshot: loading the same registry adds 16.5 MiB of resident memory, and the validated records stay resident either way. Keying the dictionary by the integer value instead of hexadecimal text would save 125 ns per lookup, which is 0.9% of one decode, so the shipped key stays. At 1,000,000 keys the models keep their error bound with one segment per 193 keys. In three full runs, no structure beat the integer-keyed dictionary on median or p99 latency for any registry-size population. On the research array, the ordering was not stable: in one of the runs the piecewise linear and the prefix directory beat the integer-keyed dictionary on median or tail latency, so no ordering is claimed at that size.

A filter in front of the lookup fares no better.

| Population | Negatives | Bits per key | Score AUC | Bloom target | Bloom observed | Prefix-score observed | Bloom probe | Dictionary miss | Mapped-file miss | Bloom then mapped file |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| derived | uniform | 8 | 0.51 | 2.16% | 2.08% | 57.34% | 833 ns | 83 ns | 1.2 µs | 833 ns |
| derived | uniform | 10 | 0.51 | 0.82% | 0.88% | 53.80% | 833 ns | 83 ns | 1.2 µs | 833 ns |
| derived | uniform | 16 | 0.51 | 0.05% | 0.00% | 3.18% | 792 ns | 83 ns | 1.2 µs | 833 ns |
| derived | near-member | 8 | 0.33 | 2.16% | 2.16% | 63.98% | 833 ns | 83 ns | 1.2 µs | 834 ns |
| derived | near-member | 10 | 0.33 | 0.82% | 0.90% | 61.10% | 792 ns | 83 ns | 1.2 µs | 833 ns |
| derived | near-member | 16 | 0.33 | 0.05% | 0.06% | 3.28% | 792 ns | 83 ns | 1.2 µs | 833 ns |
| assigned-clustered | uniform | 8 | 1.00 | 2.16% | 2.64% | 0.02% | 791 ns | 83 ns | 1.2 µs | 833 ns |
| assigned-clustered | uniform | 10 | 1.00 | 0.82% | 0.84% | 0.00% | 791 ns | 83 ns | 1.1 µs | 792 ns |
| assigned-clustered | uniform | 16 | 1.00 | 0.05% | 0.02% | 0.00% | 791 ns | 83 ns | 1.1 µs | 792 ns |
| assigned-clustered | near-member | 8 | 0.37 | 2.16% | 2.22% | 1.96% | 791 ns | 83 ns | 1.2 µs | 792 ns |
| assigned-clustered | near-member | 10 | 0.37 | 0.82% | 0.62% | 0.88% | 791 ns | 83 ns | 1.2 µs | 792 ns |
| assigned-clustered | near-member | 16 | 0.37 | 0.05% | 0.10% | 0.00% | 792 ns | 83 ns | 1.2 µs | 792 ns |

: Membership filters, measured on held-out negatives. "Prefix-score" is a partitioned learned filter whose model is the member density of each 12-bit value prefix. A score AUC at or below 0.5 means no signal. {#tbl:lookup-filters}

A Bloom filter [@bloom1970] probe takes 833 ns and the dictionary miss it would avoid takes 83 ns. In front of a memory-mapped sorted file the filter does save time, 833 ns against 1.2 µs, but that file is not an admitted snapshot. The learned variant follows the partitioned design [@vaidya2021plbf; @mitzenmacher2018model] with a density score that is cheap to compute exactly. For derived values the score has an AUC of 0.51: the model spends its byte budget and learns nothing, which is the expected null result for the output of a pseudorandom function. For clustered assigned values against uniform negatives the AUC is 1.00 and the false-positive rate falls to 0.00%. Against negatives adjacent to members the AUC is 0.37 and the rate is 0.88%, no better than the plain filter's 0.62%. The gain depends on the query distribution, which a registry does not control.

| Sidecar | Bytes | Segments | Proven error | Build | Admit | Lookup through sidecar | Exact lookup | Break-even lookups |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| sorted | 195.4 KiB | 0 | 0 | 4.3 ms | 3.6 ms | 500 ns | 167 ns | never |
| piecewise-linear | 197.6 KiB | 50 | 8 | 8.4 ms | 5.6 ms | 625 ns | 167 ns | never |

: Sidecars on 10,000 derived entries, measured through the resolver, with the break-even of [@eq:break-even] for one process. {#tbl:lookup-sidecar}

By [@def:lookup-amortization] the sidecar never repays its cost here, because the lookup through it is slower than the exact lookup.

## Decision {#lookup-decision}

![Authority and fallback for one lookup. This diagram describes the experimental design, not a shipped feature. The validated registry snapshot is the only authority. An optional sidecar bound to the registry digest may narrow the search. When it is stale, damaged, over budget, or absent, a reason code is recorded and the exact path answers.](../output/figures/lookup-authority.png){#fig:lookup-authority width=88%}

| Track | Outcome | Measured basis |
| --- | --- | --- |
| Compact sorted table | Closed, negative result | Never faster than the integer-keyed dictionary at registry size; median 208 ns against 209 ns for the shipped dictionary; the index bytes it saves are small beside the resident records |
| Integer-keyed dictionary | Not adopted | Saves 125 ns per lookup, 0.9% of one decode |
| Prefix directory | Closed, negative result | No faster than binary search at registry size |
| Piecewise-linear, recursive, and spline rank models | Closed, negative result | Correct under [@prop:window-coverage]; none beats the integer-keyed dictionary on median or p99 at registry size in any run |
| Verifiable sidecar and its cache | Kept as an experiment | Admission and fallback behave as [@prop:fallback-equivalence] states; break-even is never reached |
| Bloom filter before the lookup | Closed, negative result | A probe costs more than the dictionary miss it avoids |
| Learned filters | Closed, null result for derived values | No classifier signal in pseudorandom values; gains on clustered values depend on the negatives |
| Envelope decoding | Improved in the package | The checksum fold is tabulated; decoding remains the largest per-lookup cost |
| Snapshot admission | Open, the limiting phase | Schema validation is 88% of load time at capacity |
| Mutable, high-churn registry | Deferred | No workload; a full rebuild at capacity takes 1.63 s |

: Adoption decisions for the immutable offline snapshot, under the promotion rule that a candidate must match the oracle exactly, stay within its budgets, and improve a named workload end to end on a held-out trace. {#tbl:lookup-decision}

The package keeps its dictionary. The two phases worth engineering are decoding and admission, and neither is a lookup structure. Retaining the exact baseline is the outcome the promotion rule produces. The decision for a prospective mutable registry is separate and deferred until a workload exists.

## Related work on learned lookup {#lookup-related-work}

**Learned indexes over immutable sorted data.** Kraska et al. proposed replacing index structures with models of the key distribution and introduced the learned Bloom filter [@kraska2018case]. The PGM-index gives an $\varepsilon$-approximate position with an exact search inside $\pm\varepsilon$, built from an optimal streaming piecewise-linear approximation, with worst-case space and time bounds [@ferragina2020pgm]. RadixSpline builds an error-bounded spline in one pass with two parameters, evaluated on 64-bit keys [@kipf2020radixspline]. Marcus et al. benchmark learned indexes against tuned traditional baselines on real datasets and report size-against-latency sweeps [@marcus2020benchmarking]. The structures measured here follow these designs at the level of their published descriptions. They use greedy segmentation and 128-bit integer arithmetic, so their segment counts are upper bounds on what the optimal constructions would need.

**Log-structured storage.** The LSM-tree trades read cost for sequential writes [@oneil1996lsm], and WiscKey separates keys from values to keep the sorted structure small [@lu2016wisckey]. Bourbon adds a piecewise-linear model per file with an error bound of eight positions and a cost-benefit analyzer that decides whether a file will live long enough to repay training. It reports lookups 1.23 to 1.78 times faster than WiscKey on read-only in-memory workloads with 16-byte keys [@dai2020bourbon]. DobLIX [@heidari2025doblix] and Zhao et al. [@zhao2026wildturkey] revisit the integration; the latter argues for tuning the learned index and compaction together. The EDBT 2026 benchmark reports that gains shrink for small position boundaries and larger memory budgets, that rebuild cost is significant for small entries, and that some learned indexes exceed fence-pointer memory for short keys [@liu2026evaluating]. All of these measure a store of tens of millions of pairs under churn, on a native engine. A CallSigner snapshot is immutable, three orders of magnitude smaller, and read by an interpreter. The idea that transfers is Bourbon's cost-benefit rule, stated for one snapshot in [@eq:break-even].

**Two populations.** These systems learn from keys that have structure: timestamps, identifiers, coordinates. HMAC-derived values have none by construction, and [@prop:uniform-residual] with [@tbl:lookup-geometry] shows the consequence: one line already fits them as well as the square-root law allows, and more segments buy little. Human labels do have structure, but they are not lookup keys.

**Approximate membership.** Bloom filters [@bloom1970] and Cuckoo filters [@fan2014cuckoo] answer membership with one-sided error. Learned variants add a classifier in front of a backup filter [@kraska2018case; @mitzenmacher2018model; @vaidya2021plbf]. Naor and Yogev analyse Bloom filters against an adversary who chooses queries adaptively [@naor2015bloom], and Almashaqbeh et al. extend that analysis to learned filters with constructions that keep secret keys the adversary cannot read [@almashaqbeh2025resilient]. Those guarantees concern a filter's false-positive rate when someone else can query it. A registry holder runs lookups locally and holds the whole set, so there is no such oracle to defend.

**Adversarial keys.** Kornaropoulos et al. show that a party who chooses which keys enter a learned index can degrade it [@kornaropoulos2022poisoning]. CallSigner draws one design rule from that work: every model has hard limits on segments, bytes, and build time, and a build that reaches a limit gives up and the exact path answers.

**Confidential deployment.** LETIndex places part of a learned index inside a trusted execution environment in a four-page demonstration paper [@cao2025letindex]. Du et al. build a learned index from a differentially private frequency curve in a preprint [@du2024dplearned], on the standard definition of Dwork et al. [@dwork2006calibrating]. Neither applies to an offline package that releases exact snapshots to parties who are meant to read them. `docs/research/conditional-tracks.md` records the requirements each would need before it became relevant, and `docs/research/claim-ledger.md` lists every cited source with its publication status and the scope of each claim. Preprints are marked as such in the bibliography.

```{=latex}
\FloatBarrier
```
