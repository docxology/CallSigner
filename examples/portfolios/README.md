# Harbor callsign portfolios

A portfolio selects one project, a requested roster, and the dependencies needed to interpret its tasks and documents. Each portfolio gives a reader a reproducible set of typed records under selected local snapshots. The example uses one namespace and epoch, and reuses the same published envelopes throughout.

| Portfolio | Requested | Included by dependency closure | Typed records | Edges |
| --- | --- | --- | ---: | ---: |
| Full | All six Harbor members | None | 7 | 13 |
| Field | INSPECT | CHECKLIST, FIELD | 4 | 6 |
| Review | PUBLISH | CHECKLIST, FIELD, GUIDE, REVIEW | 6 | 10 |

Each row includes HARBOR and the owner's containment links. Review needs FIELD because its shared CHECKLIST credits FIELD. Field and Review overlap in HARBOR, CHECKLIST, and FIELD. A reduced graph keeps every outgoing dependency of a selected member.

Two packaging choices expose different data. **Graph only** uses the full registry with a projected graph. **Paired** selects a smaller registry and binds a graph with the same projected records to that registry's digest. Every bundle carries its own digest selection. Provision these as independent views, outside a registry update sequence. The graph-only bundle exposes all seven registry bindings even though its graph has fewer records.

## Replay all selection outcomes

Install CallSigner and run the following from the checkout root.

~~~sh
python examples/portfolios/replay.py --check
mkdir -p build
python examples/portfolios/replay.py --emit build/harbor-portfolios
~~~

The emit command requires a new directory. It writes canonical JSON snapshots and their pins. The [checked results](results.json) capture all five bundles, 21 envelopes per bundle, with outcomes for three encodings of every record. The [Harbor source fixture](../project/README.md) supplies the cases and the explicit evaluation instant.

| Same query | Full | Field graph only | Field paired | Review |
| --- | --- | --- | --- | --- |
| PUBLISH | Typed record | Registry binding only | Absent from registry | Typed record |
| CHECKLIST | Typed record | Typed record | Typed record | Typed record |
| INSPECT | Typed record | Typed record | Typed record | Registry binding only with the full registry, absent with the paired registry |

The result labels distinguish where each lookup stops. A typed record requires both a registry hit and a graph hit. The registry-only case still discloses the binding. A miss describes the selected files and evaluation instant. Other sources may expose the same records.

## Resolve a full portfolio and a selected view

This sequence runs the installed CLI with the same two trusted pins and the as-of time emitted by the example. It first resolves HARBOR to its Field member roster, then compares the same PUBLISH envelope across both selected snapshot pairs.

~~~sh
python - <<'PY'
import json
from pathlib import Path
import subprocess

root = Path("build/harbor-portfolios")
replay = json.loads((root / "results.json").read_text(encoding="utf-8"))
codes = json.loads(Path("examples/project/codes.json").read_text(encoding="utf-8"))["codes"]

def call(arguments):
    return subprocess.run(
        ["callsigner", *arguments],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
    )

def select(view, mode):
    bundle = replay["portfolios"][view]["bundles"][mode]
    registry_args = [
        "--registry", str(root / bundle["registry"]),
        "--sha256", bundle["registry_sha256"],
        "--at", replay["as_of"],
    ]
    graph = ["--graph", str(root / bundle["graph"]), "--graph-sha256", bundle["graph_sha256"]]
    return registry_args, graph

registry, graph = select("field", "paired")
field = call(["project", "resolve", codes["HARBOR"]["surfaces"]["b"], *registry, *graph])
field.check_returncode()
assert {row["callsign"] for row in json.loads(field.stdout)["members"]} == {
    "INSPECT", "CHECKLIST", "FIELD",
}

code = codes["PUBLISH"]["surfaces"]["b"]
for mode in ("graph-only", "paired"):
    registry, graph = select("field", mode)
    key = call(["expand", code, *registry])
    typed = call(["project", "resolve", code, *registry, *graph])
    assert (key.returncode == 0) == (mode == "graph-only")
    assert typed.returncode == 2
    print(mode, "registry hit" if key.returncode == 0 else "registry miss", "typed miss")

registry, graph = select("review", "paired")
review = call(["project", "resolve", code, *registry, *graph])
review.check_returncode()
assert json.loads(review.stdout)["record"]["callsign"] == "PUBLISH"
PY
~~~

Use a deployment-specific trusted source to select the bundle digests, and decide who can receive each snapshot outside the lookup. The fixture code can be replayed. The graph provides authored metadata about records and dependencies.
