# Validation and reproducibility

Install the project and development dependencies, then run:

```sh
python scripts/generate_vectors.py --check
python scripts/generate_project_example.py --check
python examples/portfolios/replay.py --check
python scripts/generate_portfolio_figures.py --check
python -m ruff check src tests scripts examples
python -m pytest --cov --cov-branch --cov-report=term-missing --cov-report=json:build/coverage.json --junitxml=build/junit.xml
python scripts/render_manuscript.py --check
python -m build
```

The coverage gate is at least 90% of the combined statement and branch opportunities reported by coverage.py for the Python package. Coverage's supported subprocess patch measures the real CLI child processes as well as in-process calls; pytest-cov 7 no longer supplies that instrumentation itself. Coverage is an execution measure, not evidence of security completeness. CI runs the same functional gates on Python 3.12–3.15, builds distributions, and exercises the installed console entry point and bundled schema from outside the source directory. It does not claim to render PDFs on hosted runners.

The [public codec vectors](../vectors/codec-v1.json) are checked against a standalone oracle. The oracle is independent of package imports and emits message bytes, full HMAC-SHA-256 values, truncations, and complete envelopes. Its `--check` mode detects fixture drift. Codec tests additionally use external primitive examples, exhaustive proquint word coverage, deterministic multi-surface round trips, noncanonical padding, malformed Unicode/metadata, and checksum mutations. Registry tests distinguish JSON Schema assertions from cross-entry and cross-snapshot semantic invariants, including duplicate JSON keys, digest pins, timestamp ordering, resource bounds, immutable indexes, ambiguity, and prohibited reassignment. CLI tests exercise real process arguments, errors, exit statuses, pinned expansion, and bounded seed reads without secret echo.

```sh
python scripts/benchmark_reference.py --entries 10000 --samples 1000 --output build/benchmark
```

This optional unprofiled benchmark records actual source hashes, Python/platform details, workload size, warmup policy, and nearest-rank latency quantiles. It validates each lookup result while measuring. It is a finite local observation with no hard timing assertion, comparison baseline, or 100,000-entry SLA. Registry construction and validation are measured separately from in-memory lookup. Machine-readable output is an input to the methods discussion, not a production capacity certificate.

The manuscript build binds its sources, template commit, runtime/tools, validation evidence, and PDF/HTML hashes in a receipt. See [the rendering workflow](manuscript-build.md). Generated outputs belong in ignored `build/`; do not check in cache trees, logs, private seeds, or machine-specific environments.

The Harbor fixture has complete matching registry and graph pins. Its deterministic generator derives all 21 fixture envelopes independently of the package. Graph tests exercise kind constraints, missing and duplicate identities, dangling relations, project closure, digest pins, and CLI projection. The hosted matrix installs the wheel and resolves the Harbor project outside the checkout using the fixture's explicit as-of time. The [portfolio replay](../examples/portfolios/README.md) checks every published envelope against five selected bundles and confirms that the three representations agree. Its frozen results also drive both editable portfolio diagrams.

For GitVault-managed checkouts, use its intent-governed repository runner for edits and its bounded offline test classification for tests, builds, and rendering. Native Git integration uses repository leases. Ordinary commands here describe reproducible project entry points, not an exception to the host's execution policy.
