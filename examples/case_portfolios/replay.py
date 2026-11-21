"""Reproduce standalone portfolios with exact document and snapshot checks."""

from __future__ import annotations

import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re

from callsigner import ProjectGraphError, RegistryError, derive
from callsigner.codec import derive_value
from callsigner.portfolio import ExportColumn, ExportRow, build_export
from callsigner.project import ProjectGraph
from callsigner.registry import Registry


HERE = Path(__file__).resolve().parent
FIGURES = HERE.parent.parent / "manuscript" / "figures"
CASES = ("workshop", "archive")


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def snapshot(config, selected, registry_members):
    """Build the registry and graph for an explicitly selected column."""
    records = config["records"]
    scope = config["scope"]
    seed = bytes.fromhex(config["public_seed"])
    registry = Registry.from_dict({
        "format": "callsigner-registry", "schema_version": "1.0.0", "version": "1.0.0",
        **scope, "generated": config["generated"], "expires": config["expires"],
        "entries": [
            {"canonical_id": item["id"], "callsign": name,
             "code_value": derive_value(seed, item["id"], **scope).hex(), "tags": ["example"]}
            for name, item in records.items() if name in registry_members
        ],
    })
    graph = ProjectGraph.from_json(json_bytes({
        "format": "callsigner-project-graph", "schema_version": "1.0.0",
        "registry_sha256": registry.sha256,
        "records": [
            {"canonical_id": item["id"], "kind": item["kind"], "title": item["title"],
             "relations": [
                 {"relation": relation, "target": records[target]["id"]}
                 for relation, target in item["relations"]
                 if relation != "contains" or target in selected
             ]}
            for name, item in records.items() if name in selected
        ],
    }), registry=registry)
    return registry, graph


def task_closure(config, task):
    """Retain a task's dependency chain and its containing project."""
    records = config["records"]
    if records[task]["kind"] != "task":
        raise ValueError(f"{task} is not a task root")
    retained = {config["citation"]["project"]}
    pending = [task]
    while pending:
        name = pending.pop()
        if name not in retained:
            retained.add(name)
            pending.extend(target for _, target in records[name]["relations"])
    return retained


def section_text(data, locator):
    """Select one fixture heading with a portable ASCII slug."""
    text = data.decode("utf-8")
    headings = list(re.finditer(r"^## ([A-Za-z ]+)$", text, re.MULTILINE))
    sections = [
        text[heading.end():end]
        for heading, end in zip(headings, [*(item.start() for item in headings[1:]), len(text)], strict=False)
        if heading.group(1).lower().replace(" ", "-") == locator
    ]
    if len(sections) != 1:
        raise ValueError(f"expected one document heading for {locator}")
    return sections[0].splitlines()


def verify_document_bytes(citation, artifacts):
    for role in ("citing", "cited"):
        document = citation[role]
        data = artifacts[document["path"]]
        if sha256(data).hexdigest() != document["sha256"]:
            raise ValueError(f"document digest differs for {document['path']}")
    citing, cited = citation["citing"], citation["cited"]
    quote = citation["quote"]
    source = section_text(artifacts[cited["path"]], cited["locator"])
    occurrence = section_text(artifacts[citing["path"]], citing["locator"])
    link = f"]({Path(cited['path']).name}#{cited['locator']})"
    if source.count(quote) != 1 or occurrence.count(f"> {quote}") != 1:
        raise ValueError("exact quotation is missing or ambiguous at the pinned locators")
    if sum(line.startswith("[") and line.endswith(link) for line in occurrence) != 1:
        raise ValueError("citing passage lacks the exact source link")


def citation_result(citation, graph, codes):
    """Check the separate citation claim under one selected typed view."""
    expected_kinds = {
        citation["project"]: "project", citation["task"]: "task",
        **{citation[role]["record"]: "document" for role in ("citing", "cited")},
        **{citation[role]["author"]: "entity" for role in ("citing", "cited")},
        citation["assignee"]: "entity",
    }
    resolved, missing = {}, []
    for name, kind in expected_kinds.items():
        try:
            record = graph.resolve(codes[name])
        except (RegistryError, ProjectGraphError):
            missing.append(name)
            continue
        if record.callsign != name or record.kind != kind:
            raise ValueError(f"wrong identity or kind for {name}")
        resolved[name] = record
    if missing:
        return {"status": "unavailable", "missing_typed": sorted(missing)}

    def require_edge(source, relation, target):
        edges = {(edge.relation, edge.target) for edge in resolved[source].relations}
        if (relation, resolved[target].canonical_id) not in edges:
            raise ValueError(f"missing {relation} edge from {source} to {target}")

    project, task = citation["project"], citation["task"]
    for member in resolved.keys() - {project}:
        require_edge(project, "contains", member)
    require_edge(task, "assigned-to", citation["assignee"])
    for role in ("citing", "cited"):
        document = citation[role]
        require_edge(task, "uses", document["record"])
        require_edge(document["record"], "authored-by", document["author"])
    return {"status": "verified", "missing_typed": []}


def reproduce(case_dir):
    config_bytes = (case_dir / "case.json").read_bytes()
    config = json.loads(config_bytes)
    citation = config["citation"]
    artifacts = {"case.json": config_bytes}
    for role in ("citing", "cited"):
        path = citation[role]["path"]
        artifacts[path] = (case_dir / path).read_bytes()
    verify_document_bytes(citation, artifacts)
    seed = bytes.fromhex(config["public_seed"])
    codes = {
        name: derive(seed, item["id"], **config["scope"], surface=item["surface"])
        for name, item in config["records"].items()
    }
    project_name = citation["project"]
    project_label = f"{project_name}/{codes[project_name].split(':')[4][:4]}"
    columns, specs, checks = [], [], []
    all_names = set(codes)
    for index, view in enumerate(config["views"], start=1):
        mode, label = view["mode"], view["label"]
        selected = all_names if mode == "full" else task_closure(config, view["task"])
        registry_members = selected if mode == "paired" else all_names
        registry, graph = snapshot(config, selected, registry_members)
        registry_path, graph_path = f"snapshots/{index}-registry.json", f"snapshots/{index}-graph.json"
        artifacts[registry_path] = registry.to_json()
        artifacts[graph_path] = graph.to_json()
        columns.append(ExportColumn(label, registry, graph))
        specs.append({
            "label": label, "registry": registry_path, "graph": graph_path,
            "registry_sha256": registry.sha256, "graph_sha256": graph.sha256,
        })
        checks.append({
            **specs[-1], "mode": mode, "retained": sorted(selected),
            "bindings": len(registry.entries), "citation": citation_result(citation, graph, codes),
        })
    rows = [ExportRow(name, codes[name]) for name in config["row_order"]]
    result = build_export(
        title=config["title"], at=datetime.fromisoformat(config["at"]),
        columns=columns, rows=rows,
    )
    artifacts["portfolio.input.json"] = json_bytes({
        "format": "callsigner-portfolio-export-input-v1", "title": config["title"],
        "at": config["at"], "columns": specs,
        "rows": [{"label": row.label, "code": row.code} for row in rows],
    })
    artifacts["portfolio.json"] = result.metadata
    artifacts["portfolio.png"] = result.png
    receipt = {
        "format": "callsigner-standalone-example-v1", "title": config["title"],
        "scope": config["scope"], "at": config["at"], "project_label": project_label,
        "columns": checks, "citation": citation,
        "sha256": {path: sha256(data).hexdigest() for path, data in artifacts.items()},
    }
    artifacts["receipt.json"] = json_bytes(receipt)
    return artifacts


def compare_files(expected, destination):
    for path, data in expected.items():
        candidate = destination / path
        if not candidate.is_file() or candidate.read_bytes() != data:
            raise ValueError(f"artifact differs: {candidate}")


def check_published(case, artifacts):
    compare_files({name: artifacts[name] for name in ("receipt.json", "portfolio.json")}, HERE / case)
    compare_files({f"supplement-{case}.png": artifacts["portfolio.png"]}, FIGURES)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true", help="verify the checked-in example")
    action.add_argument("--emit", type=Path, metavar="NEW_DIR", help="write a fresh replay directory")
    action.add_argument("--verify", type=Path, metavar="DIR", help="check an emitted directory byte for byte")
    args = parser.parse_args()
    try:
        artifacts = reproduce(HERE / args.case)
        check_published(args.case, artifacts)
        if args.verify:
            compare_files(artifacts, args.verify)
        if args.emit:
            args.emit.mkdir(parents=True)
            for path, data in artifacts.items():
                destination = args.emit / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(data)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print(f"{args.case}: verified JSON, PNG, snapshot pins, and citation evidence")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
