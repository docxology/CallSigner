# Harbor Access Survey

The Harbor Access Survey is a fictional project that coordinates a landing inspection and publishes an access guide. The coordinator needs to find the work, the documents it uses, and the teams responsible. The seven records below are the roster used by the executable examples.

| Kind | Callsign | Role in this project |
| --- | --- | --- |
| Project | `HARBOR` | Harbor Access Survey, which contains the six records below. |
| Task | `INSPECT` | Inspect the landing. The Field team uses the Field checklist. |
| Task | `PUBLISH` | Publish the access guide. The Review desk uses the Access guide and the Field checklist. |
| Document | `CHECKLIST` | The Field checklist supplies the landing procedure. Its recorded author is the Field team. |
| Document | `GUIDE` | The Access guide presents the procedure to readers. Its recorded author is the Review desk. |
| Entity | `FIELD` | The Field team assigned to inspection. |
| Entity | `REVIEW` | The Review desk assigned to publication. |

Section 2 of the fictional Access guide quotes a sentence from section 1 of the Field checklist and links to that section. The `uses` links show why both document records appear in the publication task. The citation example checks the exact words, section, and document versions as separate editorial evidence. [Verify the cited passage](#verify-the-cited-passage)

`HARBOR` names the project record. Every Harbor record in this fixture has its own code within namespace `harbor` and epoch `7`. The Field and Review portfolio views use that same scope and select records starting from the inspection and publication tasks, respectively. The callsigns `FIELD` and `REVIEW` name the teams in the graph. The separate Equipment Yard example uses namespace `yard` and epoch `1`, where its own task also has the callsign `INSPECT`. [Harbor portfolios](../portfolios/README.md) · [Yard and Harbor export](../supplement/README.md)

## Fixture files

| File | Contents |
|---|---|
| [Registry](registry.json) | Maps scoped code values in namespace harbor and epoch 7 to canonical UUIDs |
| [Project graph](graph.json) | Adds four record kinds and 13 declared edges through those UUIDs |
| [Codes and pins](codes.json) | Supplies the exact canonical digests, evaluation time, public test seed, and 21 envelopes |
| [Citation evidence](citation-evidence.json) | Binds a guide citation to two identified document revisions, their sections, and the selected publication task |

## Resolve the Field checklist

From the checkout root, look up the public CHECKLIST envelope using the fixture's registry and graph pins and evaluation time.

~~~sh
callsigner project resolve cs1:harbor:7:b:u4nf9y4cfrmf83fmc6xwgekwjw:aums5e \
  --registry examples/project/registry.json \
  --sha256 7c9652fef694837b202245fd4af084580d243ed708bd104ecc0ed437f764578b \
  --graph examples/project/graph.json \
  --graph-sha256 3e9577aa550a7f2bd3651f183c59b5baf30d8c1d78e1acc8b2722341c49a2756 \
  --at 2026-11-17T12:00:00Z
~~~

The result identifies CHECKLIST as a document titled Field checklist, with canonical UUID ending in `000004`. Its `authored-by` edge targets the Field team UUID ending in `000006`. The citation check follows that document into the publication workflow and verifies the exact quotation and revisions.

~~~sh
python examples/project/citation_evidence.py --check
~~~

## Follow the project and a citation

Run this example from the checkout root after installing CallSigner. The fixture's published pins select the canonical registry and graph, regardless of the formatting of their JSON files. Obtain production pins through an independent trusted channel.

~~~sh
python - <<'PY'
import json
from pathlib import Path
import subprocess

root = Path("examples/project")
fixture = json.loads((root / "codes.json").read_text(encoding="utf-8"))
codes = fixture["codes"]
options = [
    "--registry", str(root / "registry.json"),
    "--sha256", fixture["registry_sha256"],
    "--graph", str(root / "graph.json"),
    "--graph-sha256", fixture["graph_sha256"],
    "--at", fixture["at"],
]

def run(*arguments):
    result = subprocess.run(
        ["callsigner", "project", *arguments, *options],
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
        encoding="utf-8", check=True,
    )
    return json.loads(result.stdout)

def envelope(callsign, surface="b"):
    return codes[callsign]["surfaces"][surface]

summary = run("validate")
assert summary["valid"] and (summary["records"], summary["relations"]) == (7, 13)
views = [run("resolve", envelope("HARBOR", surface)) for surface in ("v", "b", "e")]
project = views[0]["record"]
members = views[0]["members"]
assert project["callsign"] == "HARBOR" and project["kind"] == "project"
assert project["canonical_id"] == codes["HARBOR"]["canonical_id"]
assert len(members) == 6
assert all(view["record"] == project and view["members"] == members for view in views)

roster = {member["canonical_id"]: member for member in members}
roster[project["canonical_id"]] = project
expected_kinds = {
    "INSPECT": "task", "PUBLISH": "task", "CHECKLIST": "document",
    "GUIDE": "document", "FIELD": "entity", "REVIEW": "entity",
}
records = {"HARBOR": project}
for callsign, kind in expected_kinds.items():
    record = run("resolve", envelope(callsign))["record"]
    assert record["kind"] == kind and record["callsign"] == callsign
    assert record["canonical_id"] == codes[callsign]["canonical_id"]
    assert record == roster[record["canonical_id"]]
    records[callsign] = record

expected_edges = {
    "HARBOR": {("contains", callsign) for callsign in expected_kinds},
    "INSPECT": {("uses", "CHECKLIST"), ("assigned-to", "FIELD")},
    "PUBLISH": {("uses", "CHECKLIST"), ("uses", "GUIDE"), ("assigned-to", "REVIEW")},
    "CHECKLIST": {("authored-by", "FIELD")},
    "GUIDE": {("authored-by", "REVIEW")},
    "FIELD": set(),
    "REVIEW": set(),
}
for callsign, record in records.items():
    links = {
        (edge["relation"], roster[edge["target"]]["callsign"])
        for edge in record["relations"]
    }
    assert links == expected_edges[callsign]

# These example locators and purpose belong to the editorial application.
citation = {
    "citing_id": records["GUIDE"]["canonical_id"],
    "anchor": "section 2",
    "source_envelope": envelope("CHECKLIST"),
    "locator": "section 1",
    "purpose": "source for the procedure",
}
source = run("resolve", citation["source_envelope"])["record"]
assert source == records["CHECKLIST"]
used_by_publish = {
    edge["target"] for edge in records["PUBLISH"]["relations"]
    if edge["relation"] == "uses"
}
assert {citation["citing_id"], source["canonical_id"]} <= used_by_publish
citing = roster[citation["citing_id"]]
print(f'{project["title"]}: {summary["records"]} records, {summary["relations"]} edges')
print(f'{citing["title"]} {citation["anchor"]} cites '
      f'{source["title"]} {citation["locator"]} ({citation["purpose"]})')
PY
~~~

Expected output:

~~~text
Harbor Access Survey: 7 records, 13 edges
Access guide section 2 cites Field checklist section 1 (source for the procedure)
~~~

The first line describes the selected graph. The second combines resolved document identities with an editor-owned citation occurrence. The `uses` edges establish that both records belong to the publication task's dependency set. Authorship and assignment are claims in the selected graph. The receiving application makes decisions about access, document custody, and counterparty authentication.

## Verify the cited passage

Read [Access guide, section 2](documents/access-guide.md#2-landing-access) and [Field checklist, section 1](documents/field-checklist.md#1-landing-procedure). The guide quotes the checklist sentence and links to its source section. The published [evidence file](citation-evidence.json) records each exact UTF-8 document's SHA-256, its resolved UUID and heading, the quotation and its purpose, and the selected graph and registry pins.

~~~sh
python examples/project/citation_evidence.py --check
~~~

The check works from the checkout or the unpacked source distribution with CallSigner installed. It reconstructs the evidence from the pinned selection, the graph links and the two documents, then compares the resulting JSON bytes with the published evidence file. Editing a document revision makes the digest comparison fail. Moving or changing the quoted line also fails its section check even if the corresponding graph records still resolve.

This demonstration binds revisions and locations within the shipped fixture. In an application, independently trusted expected bytes or digests determine which source revision to accept. The fixture evidence is an editorial record kept alongside the four-kind graph.

## Reproduce the public fixture

The fixture seed is the public sequence of 32 bytes with values 0 through 31. These source commands use the independent generator. The recipient's lookup uses the pins, envelopes and selected files.

~~~sh
python scripts/generate_project_example.py --check
python scripts/generate_project_example.py --show codes
~~~
