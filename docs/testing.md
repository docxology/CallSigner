# Validation, packaging, and reproducibility

Use a Python 3.12 or later virtual environment. From the source root, install the package and test tools, then run the source gates.

```sh
python -m pip install -c constraints.txt '.[dev]'
python scripts/check_source.py
```

[`constraints.txt`](../constraints.txt) pins the exact versions that qualified the release gates on CPython 3.12 through 3.15, each inside the ranges `pyproject.toml` declares. Omit `-c constraints.txt` to test the newest versions those ranges allow.

The runner prints each command, uses the current checkout's `src/` and the selected interpreter, and stops at the first failed check with that command's exit status. It checks the generated fixtures and research evidence, runs the manuscript source preflight, checks the publication metadata, and runs Ruff and the test suite. Each run gets its own `build/checks/py<major>.<minor>-*/` directory containing `coverage.json` and `junit.xml`. The [runner](../scripts/check_source.py) lists the individual commands. The same gate runs in GitHub Actions on every pull request and push to `main` through [the source-gate workflow](../.github/workflows/source-gate.yml), which installs [`constraints.txt`](../constraints.txt) on CPython 3.12 through 3.15. `main` requires the four `Source gate (Python ...)` checks: direct pushes and pull request merges are refused until every one of them passes, and a maintainer can run the workflow by hand with `workflow_dispatch`.

The coverage gate is at least 90% of the combined statement and branch opportunities reported by coverage.py for the Python package. Coverage's supported subprocess patch measures the real CLI child processes as well as in-process calls. For release qualification, run the source gates in separate Python 3.12, 3.13, 3.14, and 3.15 environments and retain the reports for the selected source commit and interpreter versions. Once dependencies are provisioned, the source checks and distribution smoke check run offline.

For manuscript edits, the source runner checks the opening cover and plates, the Field-copy illustration, the heading fixture, and the three-view reading replay. It also regenerates every templated section from its sources and refuses a number typed into a template or a value module; `tests/test_manuscript_values.py` requires each value to follow a change to its source. [Generated manuscript sections](manuscript-build.md#generated-manuscript-sections) Run the [heading regeneration procedure](manuscript-build.md#heading-callsigns) when an enrolled heading changes. The [native PDF and HTML build](manuscript-build.md#outputs-and-review) provides separate layout and navigation evidence, followed by visual review.

The [public codec vectors](../vectors/codec-v1.json) are checked against a standalone oracle. The oracle is independent of package imports and emits message bytes, full HMAC-SHA-256 values, truncations, and complete envelopes. Its `--check` mode detects fixture drift. Codec tests additionally use external primitive examples, exhaustive proquint word coverage, deterministic multi-surface round trips, noncanonical padding, malformed Unicode/metadata, and checksum mutations. Registry tests distinguish JSON Schema assertions from cross-entry and cross-snapshot semantic invariants, including duplicate JSON keys, digest pins, timestamp ordering, resource bounds, immutable indexes, ambiguity, and prohibited reassignment. CLI tests exercise real process arguments, errors, exit statuses, pinned expansion, and bounded seed reads without secret echo.

```sh
python scripts/benchmark_reference.py --entries 10000 --samples 1000 --output build/benchmark
```

This optional unprofiled benchmark records actual source hashes, Python/platform details, workload size, warmup policy, and nearest-rank latency quantiles. It validates each lookup result while measuring. It is a finite local observation with no hard timing assertion, comparison baseline, or 100,000-entry SLA. Registry construction and validation are measured separately from in-memory lookup. Machine-readable output is an input to the methods discussion, not a production capacity certificate.

The manuscript build binds its sources, template commit, runtime and tools, supplied validation evidence, and PDF and HTML hashes in a receipt. To include test results in the appendix, prepare a separate JSON object with the exact `source_commit`, selected results, and their provenance. Keep the coverage and JUnit reports as supporting records. Generated outputs belong in ignored `build/`. Keep cache trees, logs, private seeds, and machine-specific environments out of tracked source. [Rendering and evidence binding](manuscript-build.md#binding-test-and-benchmark-evidence)

The Harbor fixture has complete matching registry and graph pins. Its deterministic generator derives all 21 fixture envelopes independently of the package. Graph tests exercise kind constraints, missing and duplicate identities, dangling relations, project closure, digest pins, and CLI projection. The distribution smoke check installs the wheel and resolves the Harbor project outside the checkout using the fixture's explicit as-of time. The [portfolio replay](../examples/portfolios/README.md) checks every published envelope against five selected bundles and confirms that the three representations agree. Its frozen results drive the portfolio comparison and information diagrams. The [Harbor example](../examples/project/README.md) also checks the editor-owned citation sidecar against the pinned graph, the exact source revisions, and the quoted sentence. Both evidence diagrams derive their labels and short digest values from tracked receipts. The [supplement replay](../examples/supplement/README.md) checks the selected pins, structured output, and exact PNG bytes of three worked exports. Run the same replay and the Harbor citation check from an unpacked source distribution to verify that their scripts, fixtures, and document revisions are present.

## Lookup conformance and measurements

One exact lookup decides every result. The following tests cover its behavior, byte parity, and the experimental alternatives. [Lookup invariants](lookup-invariants.md)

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

The first command needs a clean committed tree. It writes `measurements.json`, bound to the commit, interpreter, and platform. Lookup results are checked against the dictionary oracle before timing. The Harbor graph workload checks the resolved record kinds, and the reused CLI workload checks the exit status during each timed invocation. Copy that file to `experiments/lookup/evidence/measurements.json` and run the second command to regenerate [the measurement tables](research/lookup-evidence.md), [the claim ledger](research/claim-ledger.md), the four lookup figures, and the manuscript's lookup supplement. Regenerate the figure PNGs with librsvg as described in [the figure guide](figures/README.md). The generator's `--check` mode is a source gate: a table, figure, or manuscript number that differs from the receipt fails. A timing cannot be re-measured by a check, so the receipt records where it came from. [The decision record](research/decision-record.md) states what the measurements decided.

## Distribution contents and smoke check

`python -m build` writes a wheel and source archive under `dist/`. The wheel provides the installed console command, Python modules, bundled schemas, and license files. Use a source checkout or the source archive for the documentation, examples, experiments, source gates, manuscript assets, and citation metadata. The console version and distribution metadata both come from `callsigner.__version__`.

For an offline build, provision the build frontend and the backend requirements from `[build-system]` in [`pyproject.toml`](../pyproject.toml), then use `python -m build --no-isolation`.

Use an interpreter with `venv` and bundled `ensurepip` available. Select one exact wheel and its matching source archive. If you still need compatible runtime dependency wheels, run the download while provisioning for the Python version and platform that will run the smoke check. The filenames use the normalized Python package version. For example, source and CLI version `2027.01.05` produces `2027.1.5` in filenames and distribution metadata.

```sh
version=$(python -c '
from pathlib import Path
import tomllib
from packaging.version import Version

print(Version(tomllib.loads(Path("pyproject.toml").read_text())["project"]["version"]))
')
wheel="dist/callsigner-$version-py3-none-any.whl"
sdist="dist/callsigner-$version.tar.gz"
python -m pip download --only-binary=:all: --dest build/wheelhouse "$wheel"
python scripts/check_distribution.py "$wheel" "$sdist" --wheelhouse build/wheelhouse
```

The smoke check compares package and license file bytes across the wheel and source archive, installs the built wheel using the local wheel directory with package indexes disabled, then checks the console and artifact versions, both bundled schemas, and the pinned Harbor lookup from outside the source tree. It runs the publication metadata check from the unpacked archive. It uses the installed wheel to replay Harbor citation evidence, the supplement and all three standalone portfolios, and the heading index and reading comparison from that archive. It also checks the packaged supplement presentation assets. Native PDF and HTML builds use the separate [manuscript toolchain](manuscript-build.md). [Smoke check implementation](../scripts/check_distribution.py)

## Reproducible distributions

Build the selected release commit in two independent clean checkouts, one with umask `022` and one with `077`. Use the same Python, setuptools, wheel, and zlib versions and locally provisioned build requirements for both. Set `SOURCE_DATE_EPOCH` to the commit timestamp in each build environment.

```sh
SOURCE_DATE_EPOCH="$(git log -1 --format=%ct)" python -m build --no-isolation
```

The source builder normalizes gzip and tar timestamps, ownership, and file modes while retaining executability. It uses sorted traversal and fixed gzip compression. The wheel command normalizes its staged file modes before setuptools writes the ZIP, and the backend uses `SOURCE_DATE_EPOCH` for ZIP timestamps. Compare each artifact's SHA-256 digest across the two builds. Run the offline smoke check and `python -m twine check --strict "$wheel" "$sdist"` on the selected pair with Twine provisioned separately. [Source builder](../src/_callsigner_sdist.py) · [Wheel builder](../src/_callsigner_wheel.py) · [Release checklist](publication/README.md)

Use an isolated Git worktree. Run tests, builds, and rendering offline with bounded resources. Verify ownership before Git integration. Ordinary commands here describe reproducible project entry points, not an exception to the host's execution policy.
