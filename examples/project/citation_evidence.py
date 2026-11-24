"""Check the packaged Harbor citation evidence against the exact fixture inputs."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # examples/, so the shared helpers import from any directory

from _common import citations  # noqa: E402
from callsigner.project import ProjectGraph, ProjectRecord  # noqa: E402
from callsigner.registry import Registry  # noqa: E402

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


def read_document(root: Path, relative: str, heading: str) -> tuple[dict, list[str]]:
    """Bind exact file bytes and read the named level-two section in this fixture."""
    data = (root / relative).read_bytes()
    section = citations.section_lines(data, heading)  # exact "## <heading>" convention
    return {"path": relative, "heading": heading, "sha256": citations.bind_document(data, relative)}, section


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
    harbor = citations.Selection("harbor-full", fixture["registry_sha256"], fixture["graph_sha256"])
    kinds = {
        "HARBOR": "project", "PUBLISH": "task", "GUIDE": "document", "CHECKLIST": "document",
        "REVIEW": "entity", "FIELD": "entity",
    }
    roles = {
        name: (kind, codes[name]["surfaces"]["b"], codes[name]["canonical_id"])
        for name, kind in kinds.items()
    }
    found = citations.check_endpoints(harbor, registry, graph, roles, (
        ("HARBOR", "contains", "PUBLISH"),
        ("PUBLISH", "uses", "GUIDE"), ("PUBLISH", "uses", "CHECKLIST"),
        ("PUBLISH", "assigned-to", "REVIEW"),
        ("GUIDE", "authored-by", "REVIEW"), ("CHECKLIST", "authored-by", "FIELD"),
    ))
    owner, task, citing, source = (found[n] for n in ("HARBOR", "PUBLISH", "GUIDE", "CHECKLIST"))
    reviewer, field_team = found["REVIEW"], found["FIELD"]

    citing_revision, citing_section = read_document(root, CITING_PATH, CITING_HEADING)
    source_revision, source_section = read_document(root, SOURCE_PATH, SOURCE_HEADING)
    citations.check_quotation(source_section, citing_section, QUOTE)
    citations.check_link(citing_section, f"]({SOURCE_LINK})", lambda line, link: link in line)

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
