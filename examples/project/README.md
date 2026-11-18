# Harbor Access Survey

This fictional workload uses one project, two tasks, two documents, and two groups. Every record has a synthetic UUIDv7, an M0 registry binding, and all three CallSigner surfaces. The field checklist is shared by both tasks. The review desk can receive the project code and recover the roster, or receive the PUBLISH code and recover just its task with assignment and document links.

| File | Use |
|---|---|
| [Registry](registry.json) | Maps code values in namespace harbor and epoch 7 to UUIDs |
| [Project graph](graph.json) | Adds record kinds, titles and typed relations via those UUIDs |
| [Public codes and pins](codes.json) | Gives the exact digest pair, clock instant, test seed and 21 envelopes |

Run this example from the checkout root after installing CallSigner. The two constants select the canonical digests of the public fixture, rather than digests of the displayed indentation. A production reader obtains both pins from a separate trusted source.

~~~sh
python - <<'PY'
import json
from pathlib import Path
import subprocess

root = Path("examples/project")
fixture = json.loads((root / "codes.json").read_text(encoding="utf-8"))
options = [
    "--registry", str(root / "registry.json"),
    "--sha256", "7c9652fef694837b202245fd4af084580d243ed708bd104ecc0ed437f764578b",
    "--graph", str(root / "graph.json"),
    "--graph-sha256", "3e9577aa550a7f2bd3651f183c59b5baf30d8c1d78e1acc8b2722341c49a2756",
    "--at", "2026-11-17T12:00:00Z",
]

def run(*arguments):
    result = subprocess.run(
        ["callsigner", "project", *arguments, *options],
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
        encoding="utf-8", check=True,
    )
    return json.loads(result.stdout)

print(run("validate"))
codes = fixture["codes"]
views = [run("resolve", codes["HARBOR"]["surfaces"][tag]) for tag in ("v", "b", "e")]
assert views[0]["record"]["callsign"] == "HARBOR"
assert all(view["record"] == views[0]["record"] and view["members"] == views[0]["members"]
           for view in views)
members = {member["canonical_id"]: member for member in views[0]["members"]}
task = run("resolve", codes["PUBLISH"]["surfaces"]["b"])["record"]
links = {(edge["relation"], members[edge["target"]]["callsign"]) for edge in task["relations"]}
assert links == {("uses", "CHECKLIST"), ("uses", "GUIDE"), ("assigned-to", "REVIEW")}
print(task["title"], sorted(links))
PY
~~~

The title and assignment in the result are assertions of the selected graph. The command reads only the two JSON data files and resolves keys. Opening documents, proving authorship, and authenticating the person who supplied a code require separate application decisions.

The fixture seed is the public byte sequence with values 0 through 31. Use the source oracle to reproduce the three JSON files or check their committed bytes.

~~~sh
python scripts/generate_project_example.py --check
python scripts/generate_project_example.py --show codes
~~~
