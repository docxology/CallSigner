# Validation, packaging, and reproducibility

Use a Python 3.12 or later virtual environment. Install from the source root with `python -m pip install '.[dev]'`, then run the source gates.

```sh
python scripts/generate_vectors.py --check
python scripts/generate_project_example.py --check
python examples/project/citation_evidence.py --check
python examples/portfolios/replay.py --check
python examples/supplement/replay.py --check
python scripts/generate_portfolio_figures.py --check
python examples/case_portfolios/replay.py workshop --check
python examples/case_portfolios/replay.py archive --check
python examples/case_portfolios/replay.py seedbank --check
python examples/heading-index/replay.py check
python scripts/generate_lookup_evidence.py --check
python -m experiments.signing.vectors --check
python -m ruff check src tests scripts examples experiments
python -m pytest --cov --cov-branch --cov-report=term-missing --cov-report=json:build/coverage.json --junitxml=build/junit.xml
python scripts/render_manuscript.py --check
python -m build
```

The coverage gate is at least 90% of the combined statement and branch opportunities reported by coverage.py for the Python package. Coverage's supported subprocess patch measures the real CLI child processes as well as in-process calls; pytest-cov 7 no longer supplies that instrumentation itself. Coverage is an execution measure, not evidence of security completeness. Run the same gates locally on each supported interpreter, Python 3.12 through 3.15, then build the distributions and exercise the installed console entry point and bundled schema from outside the source directory. Every gate is offline and needs no hosted service.

The [public codec vectors](../vectors/codec-v1.json) are checked against a standalone oracle. The oracle is independent of package imports and emits message bytes, full HMAC-SHA-256 values, truncations, and complete envelopes. Its `--check` mode detects fixture drift. Codec tests additionally use external primitive examples, exhaustive proquint word coverage, deterministic multi-surface round trips, noncanonical padding, malformed Unicode/metadata, and checksum mutations. Registry tests distinguish JSON Schema assertions from cross-entry and cross-snapshot semantic invariants, including duplicate JSON keys, digest pins, timestamp ordering, resource bounds, immutable indexes, ambiguity, and prohibited reassignment. CLI tests exercise real process arguments, errors, exit statuses, pinned expansion, and bounded seed reads without secret echo.

```sh
python scripts/benchmark_reference.py --entries 10000 --samples 1000 --output build/benchmark
```

This optional unprofiled benchmark records actual source hashes, Python/platform details, workload size, warmup policy, and nearest-rank latency quantiles. It validates each lookup result while measuring. It is a finite local observation with no hard timing assertion, comparison baseline, or 100,000-entry SLA. Registry construction and validation are measured separately from in-memory lookup. Machine-readable output is an input to the methods discussion, not a production capacity certificate.

The manuscript build binds its sources, template commit, runtime/tools, validation evidence, and PDF/HTML hashes in a receipt. See [the rendering workflow](manuscript-build.md). Generated outputs belong in ignored `build/`; do not check in cache trees, logs, private seeds, or machine-specific environments.

The Harbor fixture has complete matching registry and graph pins. Its deterministic generator derives all 21 fixture envelopes independently of the package. Graph tests exercise kind constraints, missing and duplicate identities, dangling relations, project closure, digest pins, and CLI projection. The distribution smoke check installs the wheel and resolves the Harbor project outside the checkout using the fixture's explicit as-of time. The [portfolio replay](../examples/portfolios/README.md) checks every published envelope against five selected bundles and confirms that the three representations agree. Its frozen results drive the portfolio comparison and information diagrams. The [Harbor example](../examples/project/README.md) also checks the editor-owned citation sidecar against the pinned graph, the exact source revisions, and the quoted sentence. Both evidence diagrams derive their labels and short digest values from tracked receipts. The [supplement replay](../examples/supplement/README.md) checks the selected pins, structured output, and exact PNG bytes of three worked exports. Run the same replay and the Harbor citation check from an unpacked source distribution to verify that their scripts, fixtures, and document revisions are present.

## Lookup conformance and measurements

One exact lookup decides every result, and [the lookup invariants](lookup-invariants.md) give its decision table. Three test modules hold alternatives to it.

- `tests/test_lookup_core.py` checks the shared decoded lookup on all three surfaces, the rejection order (envelope, then scope, then membership), that each resource limit has one definition, that raw and canonical byte limits apply independently, that equivalent JSON has one canonical identity, that an export decodes each row once, and that snapshot reuse within an export requires identical bytes and an identical pin.
- `tests/test_codec_tables.py` holds the table-driven codec to the symbol-by-symbol statement in `experiments/lookup/reference_codec.py`. Rendering, parsing, and the checksum must agree on sampled and edge values in several scopes; every single-position edit of an envelope must give the same result or the same error class and message from both decoders; each table must be a bijection over its symbol groups; and the two-symbol checksum table must equal two single steps.
- `tests/test_fast_admission.py` holds the fast acceptance check to one rule: it may skip the full JSON Schema validator but may never accept what the validator rejects. It mutates valid registries and graphs position by position and in random compounds, compares the two verdicts on every mutant, checks that both bundled schemas use only keywords the check handles, and checks that unsupported schemas refuse to compile.
- `tests/test_conformance.py` is the backend conformance and byte-parity suite. For every checked fixture view (Harbor, the manuscript heading index, and each column of the three standalone cases) it compares each candidate with the oracle on every member, on values adjacent to members, at both ends of the sorted range, and in foreign scopes. It compares the Python API, the CLI's output and exit status, and the export cells, and checks that the CLI export bytes equal the library's. It also covers a same-epoch addition and an epoch transition.
- `tests/test_lookup_experiments.py` checks the experimental structures in `experiments/lookup/`: deterministic corpora and traces, every structure against the dictionary on four key populations and several sizes including empty and single-entry tables, the sidecar's failure vectors with their reason codes, build budgets, the cache lifecycle, filters, and label discovery.

- `tests/test_extensions.py` checks the filter variants, the file-resident store and its refusals, the exact disclosure arithmetic, the evidence manifest verifier with its failure vectors, the vector-only Ed25519 against RFC 8032, and the signed-statement vectors.

`experiments/` is research code. It ships in the source distribution and is absent from the wheel. Nothing in `callsigner` imports it.

```sh
python -m experiments.lookup.run --profile full --output build/experiments/lookup
python scripts/generate_lookup_evidence.py
```

The first command needs a clean committed tree. It writes `measurements.json`, bound to the commit, interpreter, and platform, with every probe asserted against the dictionary while it is timed. Copy that file to `experiments/lookup/evidence/measurements.json` and run the second command to regenerate [the measurement tables](research/lookup-evidence.md), [the claim ledger](research/claim-ledger.md), the four lookup figures, and the manuscript's lookup supplement. Regenerate the figure PNGs with librsvg as described in [the figure guide](figures/README.md). The generator's `--check` mode is a source gate: a table, figure, or manuscript number that differs from the receipt fails. A timing cannot be re-measured by a check, so the receipt records where it came from. [The decision record](research/decision-record.md) states what the measurements decided.

## Distribution contents and smoke check

`python -m build` writes a wheel and source archive under `dist/`. The wheel provides the installed console command, Python modules, and bundled schemas. The source archive additionally carries the documentation, examples, experiments, source gates, and manuscript source assets. Install the wheel's runtime dependencies before an offline smoke check. Select one exact built wheel when several builds share the directory.

~~~sh
python -m pip install --force-reinstall --no-deps dist/callsigner-0.1.0-py3-none-any.whl
callsigner --version
callsigner schema
callsigner project schema
callsigner portfolio export --help
~~~

Run the [pinned Harbor lookup](cli.md#try-a-pinned-graph-lookup) outside the source tree with absolute fixture paths to check the installed runtime. The commands below run the whole check from an empty directory, with `SOURCE` set to the absolute path of the checkout or unpacked source distribution.

~~~sh
callsigner project resolve cs1:harbor:7:b:trbp43qh6amskji5s6nqb6zwph:a55hh2 \
  --registry "$SOURCE/examples/project/registry.json" \
  --sha256 7c9652fef694837b202245fd4af084580d243ed708bd104ecc0ed437f764578b \
  --graph "$SOURCE/examples/project/graph.json" \
  --graph-sha256 3e9577aa550a7f2bd3651f183c59b5baf30d8c1d78e1acc8b2722341c49a2756 \
  --at 2026-11-17T12:00:00Z
python "$SOURCE/examples/project/citation_evidence.py" --check
python "$SOURCE/examples/supplement/replay.py" --check
python "$SOURCE/examples/case_portfolios/replay.py" seedbank --check
~~~
 Run the [worked exports](../examples/supplement/README.md) from their fixture tree with the installed package on the same interpreter. The package and its supplementary PNG exporter run offline once dependencies are installed. Native PDF and HTML builds use the separate [manuscript toolchain](manuscript-build.md).

For GitVault-managed checkouts, use its intent-governed repository runner for edits and its bounded offline test classification for tests, builds, and rendering. Native Git integration uses repository leases. Ordinary commands here describe reproducible project entry points, not an exception to the host's execution policy.
