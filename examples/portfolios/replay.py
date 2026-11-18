"""Reproduce the Harbor callsign portfolios from the public project fixture."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime
from math import log2
from pathlib import Path

from callsigner import ProjectGraphError, RegistryError
from callsigner.project import ProjectGraph
from callsigner.registry import Registry

PROJECT = Path(__file__).resolve().parents[1] / "project"
RESULTS = Path(__file__).with_name("results.json")
OWNER = "HARBOR"
REQUESTS = {
    "full": ("INSPECT", "PUBLISH", "CHECKLIST", "GUIDE", "FIELD", "REVIEW"),
    "field": ("INSPECT",),
    "review": ("PUBLISH",),
}
SURFACES = ("v", "b", "e")


def json_bytes(data: object) -> bytes:
    """Produce stable, readable demonstration JSON."""
    return (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def dependency_closure(requested, records):
    """Collect the non-owner dependencies of the requested records."""
    selected = set(requested)
    pending = list(requested)
    while pending:
        for edge in records[pending.pop()].relations:
            if edge.target not in selected:
                selected.add(edge.target)
                pending.append(edge.target)
    return selected


def project_view(full_graph, registry, owner, members):
    records = [record.to_dict() for record in full_graph.records if record.canonical_id in members]
    root = full_graph.record(owner).to_dict()
    root["relations"] = [edge for edge in root["relations"] if edge["target"] in members]
    return ProjectGraph.from_json(json_bytes({
        "format": "callsigner-project-graph",
        "schema_version": "1.0.0",
        "registry_sha256": registry.sha256,
        "records": [root, *records],
    }), registry=registry)


def selected_registry(full_registry, selected):
    view = json.loads(full_registry.to_json())
    view["entries"] = [entry for entry in view["entries"] if entry["canonical_id"] in selected]
    return Registry.from_dict(view)


def classify(code, identity, registry, graph):
    """Distinguish a missed registry key from a missing typed record."""
    try:
        binding = registry.expand(code)
    except RegistryError:
        return "absent"
    if binding.canonical_id != identity:
        raise ValueError("fixture code selected a different UUID")
    try:
        record = graph.resolve(code)
    except ProjectGraphError:
        return "registry-only"
    if record.canonical_id != identity:
        raise ValueError("graph selected a different UUID")
    return "typed"


def classify_fixture(codes, registry, graph):
    outcomes = {}
    for name, case in codes.items():
        surfaces = {
            classify(case["surfaces"][surface], case["canonical_id"], registry, graph)
            for surface in SURFACES
        }
        if len(surfaces) != 1:
            raise ValueError(f"the three deterministic surfaces disagree: {name}")
        outcomes[name] = surfaces.pop()
    return outcomes


def partition_model(views, names):
    universe = sorted(views["full"]["outcomes"])
    blocks = {}
    for name in universe:
        pattern = tuple(views[view]["outcomes"][name] == "typed" for view in names)
        blocks.setdefault(pattern, []).append(name)
    groups = [
        {"flags": ["typed" if flag else "miss" for flag in pattern], "records": records}
        for pattern, records in sorted(blocks.items(), reverse=True)
    ]
    probabilities = [len(group["records"]) / len(universe) for group in groups]
    return {
        "observed_views": list(names),
        "groups": groups,
        "mutual_information_bits": round(-sum(p * log2(p) for p in probabilities) or 0.0, 6),
    }


def build_portfolios():
    fixture = json.loads((PROJECT / "codes.json").read_bytes())
    cases = fixture["codes"]
    name_for_id = {case["canonical_id"]: name for name, case in cases.items()}
    registry = Registry.from_json(
        (PROJECT / "registry.json").read_bytes(), expected_sha256=fixture["registry_sha256"],
    )
    graph = ProjectGraph.from_json(
        (PROJECT / "graph.json").read_bytes(), registry=registry, expected_sha256=fixture["graph_sha256"],
    )
    now = datetime.fromisoformat(fixture["at"])
    registry.check_freshness(now)
    full_outcomes = classify_fixture(cases, registry, graph)
    if set(full_outcomes.values()) != {"typed"}:
        raise ValueError("full fixture must resolve all published codes")

    owner = cases[OWNER]["canonical_id"]
    member_records = {record.canonical_id: record for record in graph.members(owner)}
    summary = {
        "format": "callsigner-portfolio-replay-v1",
        "namespace": registry.namespace,
        "epoch": registry.epoch,
        "as_of": fixture["at"],
        "owner": OWNER,
        "surfaces": list(SURFACES),
        "kinds": {record.callsign: record.kind for record in graph.records},
        "portfolios": {},
    }
    files = {}
    observations = {}
    for name, requested in REQUESTS.items():
        requested_ids = {cases[callsign]["canonical_id"] for callsign in requested}
        members = dependency_closure(requested_ids, member_records)
        current = project_view(graph, registry, owner, members)
        if name == "full" and current.sha256 != graph.sha256:
            raise ValueError("project selection changed the full graph")

        row = {
            "requested": sorted(requested),
            "closure_added": sorted(name_for_id[key] for key in members - requested_ids),
            "visible_records": sorted(record.callsign for record in current.records),
            "edges": sorted(
                [record.callsign, edge.relation, name_for_id[edge.target]]
                for record in current.records for edge in record.relations
            ),
            "bundles": {},
        }
        bundles = {"full": (registry, current)} if name == "full" else {"graph-only": (registry, current)}
        if name != "full":
            subset = selected_registry(registry, members | {owner})
            subset.check_freshness(now)
            paired = project_view(graph, subset, owner, members)
            bundles["paired"] = subset, paired
        for mode, (selected, typed) in bundles.items():
            prefix = name if mode == "full" else f"{name}-{mode}"
            registry_file = f"{prefix}-registry.json" if mode == "paired" else "full-registry.json"
            graph_file = f"{prefix}-graph.json"
            files[registry_file] = selected.to_json()
            files[graph_file] = typed.to_json()
            outcomes = full_outcomes if mode == "full" else classify_fixture(cases, selected, typed)
            counts = Counter(outcomes.values())
            evidence = {
                "registry": registry_file,
                "registry_sha256": selected.sha256,
                "registry_entries": len(selected.entries),
                "registry_bytes": len(files[registry_file]),
                "graph": graph_file,
                "graph_sha256": typed.sha256,
                "graph_bytes": len(files[graph_file]),
                "outcomes": outcomes,
                "envelopes": {
                    status: counts[status] * len(SURFACES)
                    for status in ("typed", "registry-only", "absent")
                },
            }
            row["bundles"][mode] = evidence
            if mode in ("full", "paired"):
                observations[name] = evidence
        summary["portfolios"][name] = row

    summary["status_model"] = {
        label: partition_model(observations, names)
        for label, names in {
            "full": ("full",),
            "field": ("field",),
            "review": ("review",),
            "field+review": ("field", "review"),
        }.items()
    }
    return summary, files


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="compare the replay with results.json")
    mode.add_argument("--emit", type=Path, metavar="NEW_DIRECTORY", help="write the selectable JSON bundles")
    args = parser.parse_args()
    summary, files = build_portfolios()
    rendered = json_bytes(summary)
    if args.check:
        if RESULTS.read_bytes() != rendered:
            parser.exit(1, "portfolio replay differs from results.json\n")
        print("Verified all five bundles across 21 envelopes each.")
    elif args.emit is not None:
        try:
            args.emit.mkdir()
        except FileExistsError:
            parser.error("--emit requires a new output directory")
        for name, data in sorted(files.items()):
            (args.emit / name).write_bytes(data)
        (args.emit / RESULTS.name).write_bytes(rendered)
        print(args.emit)
    else:
        print(rendered.decode("utf-8"), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
