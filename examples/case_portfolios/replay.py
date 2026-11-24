"""Reproduce standalone portfolios with exact document and snapshot checks."""

from __future__ import annotations

import argparse
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # examples/, so the shared helpers import from any directory

from _common import citations  # noqa: E402
from _common.projection import dependency_closure, graph_from_records, json_bytes, restrict_project  # noqa: E402
from callsigner import derive  # noqa: E402
from callsigner.codec import derive_value  # noqa: E402
from callsigner.portfolio import ExportColumn, ExportRow, build_export  # noqa: E402
from callsigner.registry import Registry  # noqa: E402

FIGURES = HERE.parent.parent / "manuscript" / "figures"
CASES = ("workshop", "archive", "seedbank")
COMPARISON = "lookup-comparison.json"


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
    project = records[config["citation"]["project"]]["id"]
    graph = graph_from_records(registry, restrict_project(
        [
            {"canonical_id": item["id"], "kind": item["kind"], "title": item["title"],
             "relations": [{"relation": relation, "target": records[target]["id"]}
                           for relation, target in item["relations"]]}
            for item in records.values()
        ],
        project, {item["id"] for name, item in records.items() if name in selected},
    ))
    return registry, graph


def task_closure(config, task):
    """Retain a task's dependency chain and its containing project."""
    records = config["records"]
    if records[task]["kind"] != "task":
        raise ValueError(f"{task} is not a task root")
    project = config["citation"]["project"]  # the project's own edges are narrowed, not followed
    return dependency_closure({task}, lambda name: () if name == project else [
        target for _, target in records[name]["relations"]
    ]) | {project}


def verify_document_bytes(citation, artifacts):
    """Case conventions: ASCII-slug `##` locators, a unique quotation, and one link-only line."""
    for role in ("citing", "cited"):
        document = citation[role]
        citations.bind_document(artifacts[document["path"]], document["path"], document["sha256"])
    citing, cited = citation["citing"], citation["cited"]
    sections = {
        role: citations.section_lines(
            artifacts[document["path"]], document["locator"], heading=r"## ([A-Za-z ]+)",
            matches=lambda text, locator: text.lower().replace(" ", "-") == locator,
        )
        for role, document in (("citing", citing), ("cited", cited))
    }
    citations.check_quotation(sections["cited"], sections["citing"], citation["quote"], unique=True)
    citations.check_link(
        sections["citing"], f"]({Path(cited['path']).name}#{cited['locator']})",
        lambda line, link: line.startswith("[") and line.endswith(link), unique=True,
    )


def citation_result(citation, registry, graph, codes, view):
    """Check the separate citation claim under one named, pinned typed view."""
    kinds = {
        citation["project"]: "project", citation["task"]: "task",
        **{citation[role]["record"]: "document" for role in ("citing", "cited")},
        **{citation[role]["author"]: "entity" for role in ("citing", "cited")},
        citation["assignee"]: "entity",
    }
    project, task = citation["project"], citation["task"]
    edges = [(project, "contains", member) for member in kinds.keys() - {project}]
    edges.append((task, "assigned-to", citation["assignee"]))
    for role in ("citing", "cited"):
        document = citation[role]
        edges += [(task, "uses", document["record"]), (document["record"], "authored-by", document["author"])]
    try:
        citations.check_endpoints(
            citations.Selection(view, registry.sha256, graph.sha256), registry, graph,
            {name: (kind, codes[name]) for name, kind in kinds.items()}, edges,
        )
    except citations.TypedEvidenceMissing as absent:
        if not absent.missing_records:  # an absent edge between present records is a fixture error
            raise
        return {"status": "unavailable", "missing_typed": absent.missing_records}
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
            "bindings": len(registry.entries), "citation": citation_result(citation, registry, graph, codes, label),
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
    if config.get("lookup_comparison"):
        artifacts[COMPARISON] = lookup_comparison(columns, rows)
    artifacts["portfolio.png"] = result.png
    receipt = {
        "format": "callsigner-standalone-example-v1", "title": config["title"],
        "scope": config["scope"], "at": config["at"], "project_label": project_label,
        "columns": checks, "citation": citation,
        "sha256": {path: sha256(data).hexdigest() for path, data in artifacts.items()},
    }
    artifacts["receipt.json"] = json_bytes(receipt)
    return artifacts


def lookup_comparison(columns, rows):
    """Resolve every row through the exact path and through optional sidecars.

    The experimental sidecars live outside the installed package. Each column's
    pinned registry is resolved four ways: the exact lookup, a sorted-table
    sidecar, a piecewise-linear sidecar, and a sidecar that is deliberately
    unusable for that registry. All four must give the same result or error.
    """
    from callsigner.codec import decode
    from callsigner.errors import RegistryError

    sys.path.insert(0, str(HERE.parent.parent))  # repository root, for experiments/
    from experiments.lookup import sidecar

    def outcome(resolver, parsed):
        try:
            return {"status": "member", "canonical_id": resolver.expand_decoded(parsed).canonical_id}
        except RegistryError as error:
            return {"status": "scope" if "does not match" in str(error) else "absent"}

    parsed = [(row.label, decode(row.code)) for row in rows]
    report = []
    for index, column in enumerate(columns):
        registry = column.registry
        other = columns[(index + 1) % len(columns)].registry
        offered = {
            "sorted-table": sidecar.build(registry, algorithm=sidecar.ALGORITHM_SORTED),
            "piecewise-linear": sidecar.build(registry, algorithm=sidecar.ALGORITHM_PIECEWISE),
            # Built for a different pinned snapshot, or cut short when the
            # neighbouring column pins the same registry bytes.
            "unavailable": sidecar.build(other) if other.sha256 != registry.sha256
            else sidecar.build(registry)[:-9],
        }
        exact = [outcome(registry, item) for _, item in parsed]
        paths = {}
        for name, payload in offered.items():
            resolver = sidecar.Resolver(registry, payload, audit=True)
            if [outcome(resolver, item) for _, item in parsed] != exact:
                raise ValueError(f"{column.label}: {name} lookup differs from the exact lookup")
            if resolver.counts["mismatch"]:
                raise ValueError(f"{column.label}: {name} audit found a mismatch")
            paths[name] = {"admitted": resolver.sidecar is not None,
                           "diagnostic": resolver.unavailable,
                           "accelerated_lookups": resolver.counts["accelerated"],
                           "exact_fallback_lookups": resolver.counts["fallback"]}
        if paths["unavailable"]["admitted"] or not paths["sorted-table"]["admitted"]:
            raise ValueError(f"{column.label}: sidecar admission is not as designed")
        report.append({"label": column.label, "registry_sha256": registry.sha256,
                       "bindings": len(registry.entries), "paths": paths,
                       "results": [{"row": label, **result}
                                   for (label, _), result in zip(parsed, exact, strict=True)]})
    return json_bytes({"format": "callsigner-lookup-comparison-v1",
                       "oracle": "Registry.expand_decoded", "columns": report})


def compare_files(expected, destination):
    for path, data in expected.items():
        candidate = destination / path
        if not candidate.is_file() or candidate.read_bytes() != data:
            raise ValueError(f"artifact differs: {candidate}")


def check_published(case, artifacts):
    published = ("receipt.json", "portfolio.json", COMPARISON)
    compare_files({name: artifacts[name] for name in published if name in artifacts}, HERE / case)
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
