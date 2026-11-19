# Supplemental portfolio exports

These three worked examples compare pinned CallSigner portfolios. Every case supplies an ordered query list, a registry and graph pin for each column, a fixed evaluation time, and an exact structured export and PNG. All dataset labels, UUIDs, and seeds are public synthetic fixtures.

| Case | Ordered columns | Grid | What to read |
| --- | --- | ---: | --- |
| Field closure | Full, Field paired | 5 × 2 | Both views resolve the inspection task, checklist, and Field team. Field omits the publication task from its paired registry. |
| Review packaging | Full, Review graph only, Review paired | 3 × 3 | The same INSPECT envelope is typed, registry-only, and absent, in that order. PUBLISH and FIELD are typed in every column. |
| Joint handoff | Field paired, Review paired, Yard full | 4 × 3 | CHECKLIST is typed in both Harbor selections. The two INSPECT envelopes resolve within their own scopes. |

The [Harbor project fixture](../project/README.md) supplies the original graph and its 21 envelopes. The [portfolio replay](../portfolios/README.md) constructs the Field and Review projections. This supplement also creates a three-record Yard registry with its own scope. The Yard project contains an INSPECT task and a CREW entity, with an assignment link from the task to the crew. The fixture code defines the public seed and fixed UUIDs. Each generated specification includes the expected canonical registry and graph hashes.

## Generate and compare

Install CallSigner, then run these commands from the checkout or source archive root.

~~~sh
python examples/supplement/replay.py --check
mkdir -p build
python examples/supplement/replay.py --emit build/supplement
~~~

The check regenerates and verifies all 31 cells, the exact JSON and PNG bytes, and each case's SHA-256 receipt. The emit command requires a new directory. Its `inputs/` directory holds the selected snapshots, each `*.input.json` supplies an exporter specification, and each case subdirectory has `portfolio.json` and `portfolio.png`. Keep the specification and inputs together because relative paths resolve from the specification's directory.

Rerun one case directly and compare both files.

~~~sh
callsigner portfolio export build/supplement/packaging.input.json --output-dir build/review-repeat
cmp build/supplement/packaging/portfolio.json build/review-repeat/portfolio.json
cmp build/supplement/packaging/portfolio.png build/review-repeat/portfolio.png
~~~

Use `closure.input.json` or `composition.input.json` and a fresh output directory to replay another case.

## Verify the files against the published receipt

Use the [published fixture receipt](receipt.json) as the expected-hash source for the three generated examples. This check hashes the original specification and both outputs, then compares the PNG digest and dimensions with the JSON. For a received handoff, obtain the expected hashes through an independently trusted channel. [Verification contract](../../docs/portfolio-export.md#verify-a-handoff)

~~~sh
python - <<'PY'
import json
from hashlib import sha256
from pathlib import Path

root = Path("build/supplement")
published = json.loads(Path("examples/supplement/receipt.json").read_bytes())
for expected in published["cases"]:
    name = expected["case"]
    spec = (root / f"{name}.input.json").read_bytes()
    metadata = (root / name / "portfolio.json").read_bytes()
    png = (root / name / "portfolio.png").read_bytes()
    assert sha256(spec).hexdigest() == expected["input_sha256"]
    assert sha256(metadata).hexdigest() == expected["portfolio_sha256"]
    assert sha256(png).hexdigest() == expected["png_sha256"]
    report = json.loads(metadata)
    assert report["at"] == published["at"]
    assert report["png"] == {
        "sha256": expected["png_sha256"],
        "width": expected["width"], "height": expected["height"],
        "profile": "callsigner-indexed-png-v1",
    }
    print(f"{name} {expected['rows']} × {expected['columns']} | {expected['png_sha256']}")
PY
~~~

## Read the outputs

| Case | Structured JSON | PNG | Pixels |
| --- | --- | --- | ---: |
| Field closure | [Closure](closure.json) | [Closure matrix](../../manuscript/figures/supplement-closure.png) | 832 × 562 |
| Review packaging | [Packaging](packaging.json) | [Packaging matrix](../../manuscript/figures/supplement-packaging.png) | 932 × 448 |
| Joint handoff | [Composition](composition.json) | [Joint matrix](../../manuscript/figures/supplement-composition.png) | 932 × 505 |

**Typed** means both lookups succeeded. **Registry only** means the registry supplies a callsign and UUID while the graph has no matching record. **Absent** means the selected registry has no in-scope binding. **Out of scope** means the namespace or epoch differs. A row label identifies the displayed probe. The envelope determines its scope and lookup key. In the joint case, the same INSPECT callsign refers to two independently scoped identities.

For an end-to-end project audit, use the [seven-record publication portfolio](../../docs/portfolio-export.md#export-and-audit-a-publication-portfolio). Its JSON has the UUIDs needed to follow the task's document dependencies and both document credits. The separate [Harbor citation example](../project/README.md#follow-the-project-and-a-citation) checks document bytes, selected sections, and the exact quotation against its [published evidence](../project/citation-evidence.json).
