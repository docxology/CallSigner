"""Check the packaged Harbor citation evidence against the exact fixture inputs."""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from hashlib import sha256
from pathlib import Path

from callsigner.project import ProjectGraph, ProjectRecord
from callsigner.registry import Registry

HERE = Path(__file__).resolve().parent
RECEIPT = "citation-evidence.json"
QUOTE = "Record the tide stage before inspecting the landing."
CITING_PATH = "documents/access-guide.md"
CITING_HEADING = "2. Landing access"
SOURCE_PATH = "documents/field-checklist.md"
SOURCE_HEADING = "1. Landing procedure"
SOURCE_LINK = "field-checklist.md#1-landing-procedure"


def identify(record: ProjectRecord) -> dict:
    """Describe the record selected by the local graph."""
    return {"canonical_id": record.canonical_id, "callsign": record.callsign, "kind": record.kind}


def lookup(graph: ProjectGraph, codes: dict, callsign: str, kind: str) -> ProjectRecord:
    fixture = codes[callsign]
    record = graph.resolve(fixture["surfaces"]["b"])
    if identify(record) != {
        "canonical_id": fixture["canonical_id"], "callsign": callsign, "kind": kind,
    }:
        raise ValueError(f"{callsign} does not select the expected Harbor record")
    return record


def read_document(root: Path, relative: str, heading: str) -> tuple[dict, list[str]]:
    """Bind exact file bytes and read the named level-two section in this fixture."""
    data = (root / relative).read_bytes()
    lines = data.decode("utf-8").splitlines()
    starts = [index for index, line in enumerate(lines) if line == f"## {heading}"]
    if len(starts) != 1:
        raise ValueError(f"{relative} needs exactly one section headed {heading}")
    start = starts[0] + 1
    end = next(
        (index for index in range(start, len(lines)) if lines[index].startswith("## ")),
        len(lines),
    )
    return {"path": relative, "heading": heading, "sha256": sha256(data).hexdigest()}, lines[start:end]


def build_evidence(root: Path = HERE) -> bytes:
    fixture = json.loads((root / "codes.json").read_bytes())
    registry = Registry.from_json(
        (root / "registry.json").read_bytes(), expected_sha256=fixture["registry_sha256"],
    )
    registry.check_freshness(datetime.fromisoformat(fixture["at"]))
    graph = ProjectGraph.from_json(
        (root / "graph.json").read_bytes(), registry=registry, expected_sha256=fixture["graph_sha256"],
    )
    codes = fixture["codes"]
    owner = lookup(graph, codes, "HARBOR", "project")
    task = lookup(graph, codes, "PUBLISH", "task")
    citing = lookup(graph, codes, "GUIDE", "document")
    source = lookup(graph, codes, "CHECKLIST", "document")
    reviewer = lookup(graph, codes, "REVIEW", "entity")
    field_team = lookup(graph, codes, "FIELD", "entity")

    if task not in graph.members(owner.canonical_id):
        raise ValueError("HARBOR does not contain the PUBLISH task")
    links = {(edge.relation, edge.target) for edge in task.relations}
    if not {
        ("uses", citing.canonical_id), ("uses", source.canonical_id),
        ("assigned-to", reviewer.canonical_id),
    }.issubset(links):
        raise ValueError("PUBLISH is missing an expected document dependency or assignee")
    for doc, author in ((citing, reviewer), (source, field_team)):
        if not any(
            edge.relation == "authored-by" and edge.target == author.canonical_id
            for edge in doc.relations
        ):
            raise ValueError(f"{doc.callsign} is missing its expected recorded author")

    citing_revision, citing_section = read_document(root, CITING_PATH, CITING_HEADING)
    source_revision, source_section = read_document(root, SOURCE_PATH, SOURCE_HEADING)
    if QUOTE not in source_section or f"> {QUOTE}" not in citing_section:
        raise ValueError("exact quotation differs at the selected checklist or guide section")
    if not any(f"]({SOURCE_LINK})" in line for line in citing_section):
        raise ValueError("the guide section does not link to the selected checklist locator")

    evidence = {
        "format": "callsigner-harbor-citation-evidence",
        "selection": {
            "at": fixture["at"], "namespace": registry.namespace, "epoch": registry.epoch,
            "registry_sha256": registry.sha256, "graph_sha256": graph.sha256,
        },
        "project": identify(owner),
        "publication_task": {
            **identify(task), "assigned_to": identify(reviewer),
            "uses": [source.canonical_id, citing.canonical_id],
        },
        "citation": {
            "purpose": "source for the procedure",
            "quotation": QUOTE,
            "citing": {
                **identify(citing), **citing_revision, "recorded_author": identify(reviewer),
            },
            "source": {
                **identify(source), **source_revision, "recorded_author": identify(field_team),
                "envelope": codes["CHECKLIST"]["surfaces"]["b"],
            },
        },
        "checks": {
            "publication_dependencies_present": True,
            "recorded_entities_match": True,
            "quotation_at_selected_sections_matches": True,
            "citation_link_targets_source_section": True,
        },
    }
    return (json.dumps(evidence, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", required=True,
                        help="Check the published evidence")
    parser.parse_args()
    try:
        if build_evidence() != (HERE / RECEIPT).read_bytes():
            raise ValueError(f"{RECEIPT} differs from computed evidence")
    except (KeyError, OSError, ValueError) as error:
        parser.exit(1, f"Harbor citation evidence: {error}\n")
    print("Harbor citation evidence matches the pinned graph, document bytes, and exact quotation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
