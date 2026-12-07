# Why CallSigner keeps dictionary lookup `(LOOKUP)` {#supplement-lookup}

A registry answers one question: which record, if any, holds this 128-bit value in this scope? The package answers with a hash map inside each validated snapshot. A large literature replaces such maps and trees with learned models of where keys sit. This supplement asks whether any of that helps CallSigner. It defines the lookup precisely, measures each step from envelope to result, tests exact and learned alternatives against the dictionary, and records the decision. The experimental code lives in `experiments/lookup/`, outside the installed package. Every measured number below is generated from one source-bound receipt, `experiments/lookup/evidence/measurements.json`, taken at the historical pre-1.0.0 commit `873b902da29c` on macOS with CPython 3.15.2.

## Rank windows still need an exact match `(RANK/exib)` {#lookup-formalisms}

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

## Benchmark decoding, admission, and lookup `(COSTS/xsyp)` {#lookup-measurements}

The steps are separated in [@tbl:lookup-phases] and [@fig:lookup-phases]. The timings are medians from one machine. The Samples column lists the exact run and probe counts for each operation. Timed lookups are checked against the dictionary. The clock resolves 42 ns, so values near that size are quantized. The full report gives p95, p99, and the spread across runs.

| Operation | Median | Samples |
| -------------------------------------------- | --------: | --------------- |
| Exact lookup, decoded hit | 167 ns | 7 runs of 4,017 |
| Wrong-scope rejection | 291 ns | 7 runs of 500 |
| Exact lookup, decoded miss | 458 ns | 7 runs of 983 |
| Decode one envelope | 5.0 µs | 7 runs of 5,000 |
| Graph resolve from an envelope | 5.2 µs | 7 runs of 420 |
| CLI lookup, process reused | 632.0 µs | 7 runs of 60 |
| Export 7 by 3 with PNG | 19.6 ms | 7 exports |
| CLI lookup, new process, 7 entries | 98.5 ms | 15 processes |
| Export 24 by 8 with PNG | 103.1 ms | 7 exports |
| Validate a 10,000-entry registry | 56.9 ms | 3 loads |
| CLI lookup, new process, 10,000 entries | 167.7 ms | 15 processes |
| Validate a 37,717-entry registry | 223.3 ms | 3 loads |
| Full schema validation alone, 37,717 entries | 1.43 s | 3 passes |

: Median cost of each step, measured. A new process pays interpreter start, imports, and snapshot validation before its first lookup. {#tbl:lookup-phases}

![Measured median time per operation on a logarithmic axis, from the receipt at commit 873b902da29c. The first row marks the exact lookup of an already-decoded value. The last row measures full schema validation in isolation. The preceding table reports sample counts. These timings describe one machine and interpreter.](../output/figures/lookup-phases.png){#fig:lookup-phases width=95%}

```{=latex}
\FloatBarrier
```

Three results stand out. The exact lookup of a decoded value takes 167 ns. Decoding the envelope first takes 5.0 µs, about 30 times as long, because the checksum and canonical-form checks run in interpreted code. And admitting a snapshot costs far more than any lookup in it: full JSON Schema validation of a registry at the byte limit takes 1.43 s.

That last cost was the limiting phase, so the package now avoids most of it. At import it compiles each bundled schema into a plain check that answers one question: is this data clearly valid? The check handles only the unambiguous case of every keyword the schemas use, on plain strings, integers, lists, and objects, and it refuses to compile a schema that uses any other keyword. When it says yes, the full validator is skipped. When it does not, the full validator runs and alone decides, so every rejection and every diagnostic is the one the validator has always produced.

::: {.proposition #prop:fast-acceptance title="A fast acceptance check cannot change admission"}
Let $V(d)$ be the full validator's verdict on data $d$ and $F(d)$ the compiled check's. Admission accepts $d$ when $F(d)\lor V(d)$. If $F(d)\Rightarrow V(d)$ for every $d$, admission accepts exactly the data that $V$ accepts, and every rejection is issued by $V$.
:::

**Argument.** Under the implication, $F\lor V$ is equivalent to $V$. A rejection occurs only when $F(d)$ is false, and then $V$ runs and rejects. The implication itself is argued keyword by keyword, since each compiled check is the validator's own rule restricted to inputs where that rule has one reading: a pattern is searched with the same regular-expression call, a format is judged by the same checker object, and an integer must be a plain integer, so an integral float is left to the validator. The test suite then looks for a counterexample. It replaces every position of a valid registry and a valid graph with each of 66 hostile values, applies structural edits, and adds 4,000 compound mutations of each document, and it requires that no mutant accepted by $F$ is rejected by $V$. That search is evidence for the implication. It is not a proof of it.

On the registry at the byte limit the compiled check takes 76.3 ms, about one part in 19 of the full validation, and the whole load now takes 223.3 ms.

Decoding was the next cost in line, and it is lighter as well. The package parses each surface through tables built once from the public alphabets, keeps the checksum state of an envelope prefix it has already seen, and advances the checksum two symbols at a step. The same decoding stated one symbol at a time, with the checksum recomputed from the prefix, takes 13.9 µs on the same envelopes, 2.8 times the 5.0 µs of the shipped decoder. Every measured envelope shares one scope, so the prefix state is always the kept one, as it is for a resolver bound to a single registry. The two decoders return the same result, or the same error, on every envelope and every edited envelope the tests compare.

::: {.proposition #prop:pair-fold title="The checksum may advance two symbols at a step"}
Let $T(s)=2^{5}(s \bmod 2^{25})\oplus G(\lfloor s/2^{25}\rfloor)$ be one checksum step on a 30-bit state with a zero symbol, where $G$ combines the generators selected by its five-bit argument, and let a step with symbol $a<2^{5}$ be $T(s)\oplus a$. Write $s=2^{20}h+l$ with $l<2^{20}$. After symbols $a$ and then $b$ the state is $2^{10}l\oplus(2^{5}a\oplus b)\oplus T(T(2^{20}h))$.
:::

**Argument.** A shift, a mask, and an exclusive-or of generators chosen bit by bit are each linear over the two-element field, so $T$ is linear and $T(T(s)\oplus a)\oplus b=T(T(2^{20}h))\oplus T(T(l))\oplus T(a)\oplus b$. Both $a$ and $2^{5}l$ are below $2^{25}$, so no generator is selected for them: $T(a)=2^{5}a$ and $T(T(l))=2^{10}l$. The remaining term depends on the ten bits of $h$ alone, so the package tabulates it, and the tests compare all 1,024 entries with two single steps.

| Label length | Tags | Bytes per entry | Entries admitted | Binding limit | One more entry |
| ------------: | ----: | ---------------: | ----------------: | ------------- | -------------- |
| 5 | 0 | 134 | 39,124 | bytes | rejected |
| 11 | 0 | 139 | 37,717 | bytes | rejected |
| 32 | 2 | 177 | 29,619 | bytes | rejected |
| 32 | 8 | 231 | 22,695 | bytes | rejected |

: Largest admitted population by entry shape, with label length in characters and canonical bytes per entry, measured by loading one entry more and one entry fewer. The 5 MiB canonical-byte limit binds before the 100,000-entry ceiling in every row. {#tbl:lookup-capacity}

The entry ceiling is therefore not the working limit. With realistic labels and tags a registry holds between 22,695 and 39,124 entries. At that size one dictionary lookup is a vanishing share of the admission that precedes it.

## How derived and structured keys differ `(GEOMETRY/p9h4)` {#lookup-geometry}

A learned index is a model of key geometry, which [@tbl:lookup-geometry] measures for four populations: HMAC-derived values, a dense counter, sixteen clustered issuers, and timestamp-shaped values. The first is what CallSigner issues. The others are assigned values a registry would also accept. Every population is synthetic. The workload generator `experiments/lookup/corpus.py` builds each one deterministically: the derived values with the CallSigner derivation under a published fixture seed, the clustered and timestamp-shaped values from SHA-256 in counter mode under the same seed, and the dense counter from a fixed start. The seed protects nothing, so anyone can regenerate the keys and compare them with the key digests that the measurement receipt records.

| Population | Keys | Residual max | Expected max | Empty prefixes | Expected empty |
| -------------------- | ---------: | ------------: | ------------: | --------------: | --------------: |
| derived | 1,000 | 20 | 28 | 0.027 | 0.020 |
| derived | 10,000 | 68 | 87 | 0.092 | 0.087 |
| derived | 1,000,000 | 1,135 | 869 | 0.022 | 0.022 |
| assigned-dense | 1,000 | 999 | 28 | 0.996 | 0.020 |
| assigned-dense | 10,000 | 9,999 | 87 | 1.000 | 0.087 |
| assigned-dense | 1,000,000 | 999,994 | 869 | 1.000 | 0.022 |
| assigned-clustered | 1,000 | 333 | 28 | 0.938 | 0.020 |
| assigned-clustered | 10,000 | 3,556 | 87 | 0.996 | 0.087 |
| assigned-clustered | 1,000,000 | 359,702 | 869 | 1.000 | 0.022 |
| assigned-timestamped | 1,000 | 994 | 28 | 0.996 | 0.020 |
| assigned-timestamped | 10,000 | 9,940 | 87 | 1.000 | 0.087 |
| assigned-timestamped | 1,000,000 | 993,998 | 869 | 1.000 | 0.022 |

: Largest rank residual of the single uniform line of [@prop:uniform-residual], and the fraction of empty buckets in a prefix directory, measured. "Expected" columns are the uniform model's theoretical values. {#tbl:lookup-geometry}

![Largest rank error of the uniform predictor against population size. Four panels share logarithmic axes. The dashed line is the theoretical expectation $0.87\sqrt{n}$ for independent uniform values. The solid line $n$ marks the no-information scale. Each point is one deterministic population.](../output/figures/lookup-residuals.png){#fig:lookup-residuals width=95%}

```{=latex}
\FloatBarrier
```

Derived values follow the uniform model: at 1,000,000 keys the measured maximum is 1,135 against an expected 869. Clustered assigned values miss by 359,702 positions at the same size. Key geometry and query popularity are separate. The traces draw popularity from a fixed shuffle, so the most requested member is unrelated to the smallest value, and a skewed trace changes cache behavior without changing where keys sit. Human labels are a third population. They have prefixes and suffixes by design, but no lookup uses them: a label is read after a value resolves.

## Compare exact and learned indexes at registry scale `(BACKENDS/druq)` {#lookup-structures}

Each structure below is built on the same sorted keys and checked against the dictionary on every probe, including both ends of the range and values adjacent to members. The rank models are a greedy piecewise-linear fit with exact integer slope bounds, a recursive index over those segments in the manner of the PGM-index [@ferragina2020pgm], and an error-bounded spline behind a radix table in the manner of RadixSpline [@kipf2020radixspline]. The declared error of eight positions is the setting Bourbon reports using [@dai2020bourbon]. These are pure-Python implementations compared with CPython's built-in dictionary and binary search, which run in C. The comparison is the one that matters for this package and says nothing about native implementations.

| Structure | p50 | p99 | p50 miss | Index size | Segments | Proven error |
| ----------------------- | ------: | ------: | --------: | ----------: | --------: | ------------: |
| dict hex | 208 ns | 292 ns | 167 ns | 1.2 MiB |  |  |
| dict int | 83 ns | 166 ns | 83 ns | 991.0 KiB |  |  |
| sorted bisect | 167 ns | 250 ns | 167 ns | 156.2 KiB |  |  |
| prefix directory | 167 ns | 250 ns | 208 ns | 172.3 KiB |  |  |
| uniform interpolation | 250 ns | 334 ns | 291 ns | 156.3 KiB |  | 68 |
| piecewise linear, ε = 8 | 333 ns | 500 ns | 333 ns | 158.4 KiB | 50 | 8 |
| recursive linear, ε = 8 | 708 ns | 917 ns | 708 ns | 158.4 KiB | 50 | 8 |
| radix spline, ε = 8 | 458 ns | 584 ns | 500 ns | 174.6 KiB | 118 | 8 |

: Structures on 10,000 derived keys, measured on the held-out uniform trace. Index size is 16 serialized bytes per key plus model parameters for compact structures. The dictionaries have no compact serialized form, so the table gives their resident sizes. Skewed-trace latency, resident size, and build time are in `docs/research/lookup-evidence.md`. {#tbl:lookup-backends}

| Structure | p50 | p99 | p50 miss | Index size | Segments | Proven error |
| ----------------------- | ------: | ------: | --------: | ----------: | --------: | ------------: |
| dict int | 125 ns | 375 ns | 83 ns | 108.6 MiB |  |  |
| sorted bisect | 375 ns | 708 ns | 334 ns | 15.3 MiB |  |  |
| prefix directory | 208 ns | 292 ns | 208 ns | 16.3 MiB |  |  |
| uniform interpolation | 667 ns | 1.2 µs | 375 ns | 15.3 MiB |  | 1,135 |
| piecewise linear, ε = 8 | 583 ns | 958 ns | 417 ns | 15.5 MiB | 5,187 | 8 |
| recursive linear, ε = 8 | 958 ns | 1.4 µs | 833 ns | 15.5 MiB | 5,187 | 8 |
| radix spline, ε = 8 | 667 ns | 959 ns | 542 ns | 15.5 MiB | 11,559 | 8 |

: The same structures on an isolated array of 1,000,000 derived keys, a research corpus that no registry could hold. The hexadecimal-keyed dictionary is omitted at this size. {#tbl:lookup-research}

![Bytes per key and p99 lookup latency for each exact structure at two derived population sizes, drawn on shared scales. The dict-hex and dict-int sizes are resident bytes per key. The other sizes are serialized bytes per key. The shaded row marks the shipped hex dictionary. The research-size trace omits that dictionary. Rank models use a declared error of eight positions. Latencies are the medians of per-run p99 values from 7 runs on one machine.](../output/figures/lookup-tradeoff.png){#fig:lookup-tradeoff width=95%}

```{=latex}
\FloatBarrier
```

At registry size the hexadecimal dictionary answers in 208 ns and a dictionary keyed by the integer value in 83 ns. Binary search over the sorted table takes 167 ns and the piecewise-linear model 333 ns. The model needs only 50 segments, but predicting a position costs a segment search and a wide multiplication, and the search it saves is a handful of comparisons. A sorted table does shrink the index from 1.2 MiB to 156.2 KiB. That saving is small beside the rest of the snapshot: loading the same registry adds 16.0 MiB of resident memory, and the validated records stay resident either way. Keying the dictionary by the integer value instead of hexadecimal text would save 125 ns per lookup, which is 2.5% of one decode, so the shipped key stays. At 1,000,000 keys the models keep their error bound with one segment per 193 keys. The five full runs in `experiments/lookup/evidence/replicates.json` span the historical commits `5bf7eef1`, `df91e78d`, `4cb38242`, `54636b9d`, `873b902d` on macOS with CPython 3.15.2. The last run supplies this supplement's pre-1.0.0 measurements. Across those runs, no structure beat the integer-keyed dictionary on median or p99 latency for any registry-size population. On the research array, the ordering was not stable: in one of the runs the piecewise linear and the prefix directory beat the integer-keyed dictionary on median or tail latency, so no ordering is claimed at that size.

A filter in front of the lookup fares no better.

| Population | Negatives | Train AUC | Bloom rate | Prefix-score rate | Bloom probe | Dictionary miss |
| ------------------ | ----------- | ---------: | ----------: | -----------------: | -----------: | ---------------: |
| derived | uniform | 0.51 | 0.88% | 53.80% | 792 ns | 83 ns |
| derived | near-member | 0.33 | 0.90% | 61.10% | 791 ns | 83 ns |
| assigned-clustered | uniform | 1.00 | 0.84% | 0.00% | 750 ns | 83 ns |
| assigned-clustered | near-member | 0.37 | 0.62% | 0.88% | 750 ns | 83 ns |

: Membership filters at ten bits per key. AUC uses the training-negative split. Observed false-positive rates, probe latency, and miss latency use held-out negatives. The prefix-score filter models the member density of each 12-bit value prefix. An AUC at or below 0.5 indicates no useful discrimination in the intended score direction. {#tbl:lookup-filters}

A Bloom filter [@bloom1970] probe takes 792 ns and the dictionary miss it would avoid takes 83 ns. In front of a memory-mapped sorted file the filter does save time, 833 ns against 1.2 µs, but that file is not an admitted snapshot. The learned variant follows the partitioned design [@vaidya2021plbf; @mitzenmacher2018model] with a density score that is cheap to compute exactly. For derived values the score has an AUC of 0.51, consistent with the expected null result for the output of a pseudorandom function. For clustered assigned values against uniform negatives the AUC is 1.00 and the false-positive rate falls to 0.00%. Against negatives adjacent to members the AUC is 0.37 and the rate is 0.88%, no better than the plain filter's 0.62%. The gain depends on the query distribution, which a registry does not control.

| Sidecar | Bytes | Build | Admit | Via sidecar | Exact | Break-even |
| ---------------- | ---------: | ------: | ------: | -----------: | ------: | ----------: |
| sorted | 195.4 KiB | 4.3 ms | 3.8 ms | 458 ns | 167 ns | never |
| piecewise-linear | 197.6 KiB | 8.4 ms | 5.3 ms | 625 ns | 167 ns | never |

: Sidecars on 10,000 derived entries. "Via sidecar" and "Exact" are median lookup times measured through the resolver. "Break-even" is the lookup count of [@eq:break-even] for one process. {#tbl:lookup-sidecar}

By [@def:lookup-amortization] the sidecar never repays its cost here, because the lookup through it is slower than the exact lookup.

## Why exact lookup stays a dictionary `(DECISION/z6w6)` {#lookup-decision}

| Track | Outcome | Measured basis |
| --- | --- | --- |
| Compact sorted table | Closed, negative result | Never faster than the integer-keyed dictionary at registry size; median 167 ns against 208 ns for the shipped dictionary; the index bytes it saves are small beside the resident records |
| Integer-keyed dictionary | Not adopted | Saves 125 ns per lookup, 2.5% of one decode |
| Prefix directory | Closed, negative result | No faster than binary search at registry size |
| Piecewise-linear, recursive, and spline rank models | Closed, negative result | Correct under [@prop:window-coverage]; none beats the integer-keyed dictionary on median or p99 at registry size in any run |
| Verifiable sidecar and its cache | Kept as an experiment | Admission and fallback behave as [@prop:fallback-equivalence] states; break-even is never reached |
| Bloom filter before the lookup | Closed, negative result | A probe costs more than the dictionary miss it avoids |
| Learned filters | Closed, null result for derived values | No classifier signal in pseudorandom values; gains on clustered values depend on the negatives |
| Envelope decoding | Improved in the package | Table lookups and a two-symbol checksum step decode in 5.0 µs, against 13.9 µs one symbol at a time, with the same results and errors |
| Snapshot admission | Improved in the package | A check compiled from the bundled schema confirms clearly valid input in 76.3 ms at capacity, against 1.43 s for the full validator, which still decides everything else |
| Mutable, high-churn registry | Deferred | No workload; a full rebuild at capacity takes 223.3 ms |

: Adoption decisions for the immutable offline snapshot, under the promotion rule that a candidate must match the oracle exactly, stay within its budgets, and improve a named workload end to end on a held-out trace. {#tbl:lookup-decision}

The package keeps its dictionary. The two phases worth engineering are decoding and admission, and neither is a lookup structure. Retaining the exact baseline is the outcome the promotion rule produces. The decision for a prospective mutable registry is separate and deferred until a workload exists.

![Authority and fallback for one lookup. The package uses the validated registry's exact dictionary. An experimental sidecar can narrow the search after scope matches and must compare the complete value. When the sidecar is stale, damaged, over budget, or absent, the experimental resolver records the reason and uses the dictionary.](../output/figures/lookup-authority.png){#fig:lookup-authority width=95%}

```{=latex}
\FloatBarrier
```

## Prior work on learned lookup and filters `(RELATED/6zdr)` {#lookup-related-work}

**Learned indexes over immutable sorted data.** Kraska et al. proposed replacing index structures with models of the key distribution and introduced the learned Bloom filter [@kraska2018case]. The PGM-index gives an $\varepsilon$-approximate position with an exact search inside $\pm\varepsilon$, built from an optimal streaming piecewise-linear approximation, with worst-case space and time bounds [@ferragina2020pgm]. RadixSpline builds an error-bounded spline in one pass, with the spline error and the radix table size as its only parameters, evaluated on 64-bit keys [@kipf2020radixspline]. Marcus et al. benchmark learned indexes against tuned traditional baselines on real datasets and report size-against-latency sweeps [@marcus2020benchmarking]. The structures measured here follow these designs at the level of their published descriptions. They use greedy segmentation and 128-bit integer arithmetic, so their segment counts are upper bounds on what the optimal constructions would need.

**Log-structured storage.** The LSM-tree trades read cost for sequential writes [@oneil1996lsm], and WiscKey separates keys from values to keep the sorted structure small [@lu2016wisckey]. Bourbon adds a piecewise-linear model per file with an error bound of eight positions and a cost-benefit analyzer that decides whether a file will live long enough to repay training. It reports lookups 1.23 to 1.78 times faster than WiscKey on read-only in-memory workloads with 16-byte keys [@dai2020bourbon]. DobLIX [@heidari2025doblix] and Zhao et al. [@zhao2026wildturkey] revisit the integration; the latter argues for tuning the learned index and compaction together. The EDBT 2026 benchmark reports that gains shrink for small position boundaries and larger memory budgets, that rebuild cost is significant for small entries, and that some learned indexes exceed fence-pointer memory for short keys [@liu2026evaluating]. All of these serve a store under churn on a native engine, and the learned-index evaluations among them use datasets of 21.9 million to 800 million keys. A CallSigner snapshot is immutable, holds at most 39,124 entries for the entry shapes in [@tbl:lookup-capacity], and is read by an interpreter. The idea that transfers is Bourbon's cost-benefit rule, stated for one snapshot in [@eq:break-even].

**Two populations.** These systems learn from keys that have structure: timestamps, identifiers, coordinates. HMAC-derived values have none by construction, and [@prop:uniform-residual] with [@tbl:lookup-geometry] shows the consequence: one line already fits them as well as the square-root law allows, and more segments buy little. Human labels do have structure, but they are not lookup keys.

**Approximate membership.** Bloom filters [@bloom1970] and Cuckoo filters [@fan2014cuckoo] answer membership with one-sided error. Learned variants add a classifier in front of a backup filter [@kraska2018case; @mitzenmacher2018model; @vaidya2021plbf]. Naor and Yogev analyze Bloom filters against an adversary who chooses queries adaptively [@naor2015bloom], and Almashaqbeh et al. extend that analysis to learned filters with constructions that keep secret keys the adversary cannot read [@almashaqbeh2025resilient]. Those guarantees concern a filter's false-positive rate when someone else can query it. A registry holder runs lookups locally and holds the whole set, so there is no such oracle to defend.

**Adversarial keys.** Kornaropoulos et al. show that a party who chooses which keys enter a learned index can degrade it [@kornaropoulos2022poisoning]. CallSigner draws one design rule from that work: every model has hard limits on segments, bytes, and build time, and a build that reaches a limit gives up and the exact path answers.

**Confidential deployment.** LETIndex places part of a learned index inside a trusted execution environment in a four-page demonstration paper [@cao2025letindex]. Du et al. build a learned index from a differentially private frequency curve in a preprint [@du2024dplearned], on the standard definition of Dwork et al. [@dwork2006calibrating]. Neither applies to an offline package that releases exact snapshots to parties who are meant to read them. `docs/research/conditional-tracks.md` records the requirements each would need before it became relevant, and `docs/research/claim-ledger.md` lists every cited source with its publication status and the scope of each claim. Preprints are marked as such in the bibliography.

```{=latex}
\FloatBarrier
```
