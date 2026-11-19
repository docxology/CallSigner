# Harbor Access Survey

The fixture models one fictional project with two tasks, two documents, and two named entities. Both tasks use the same Field checklist. The Field team authored it and is assigned the inspection. The Review desk authored the Access guide and is assigned publication.

| File | Contents |
|---|---|
| [Registry](registry.json) | Maps scoped code values in namespace harbor and epoch 7 to canonical UUIDs |
| [Project graph](graph.json) | Adds four record kinds and 13 declared edges through those UUIDs |
| [Codes and pins](codes.json) | Supplies the exact canonical digests, evaluation time, public test seed, and 21 envelopes |
| [Citation evidence](citation-evidence.json) | Binds a guide citation to two identified document revisions, their sections, and the selected publication task |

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
