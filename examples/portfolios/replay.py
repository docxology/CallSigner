"""Reproduce the Harbor callsign portfolios from the public project fixture."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from datetime import datetime
from math import log2
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # examples/, so the shared helpers import from any directory

from _common.projection import closure_in_project, json_bytes, project_view, registry_subset  # noqa: E402
from callsigner import ProjectGraphError, RegistryError  # noqa: E402
from callsigner.project import ProjectGraph  # noqa: E402
from callsigner.registry import Registry  # noqa: E402

PROJECT = HERE.parent / "project"
RESULTS = HERE / "results.json"
OWNER = "HARBOR"
REQUESTS = {
    "full": ("INSPECT", "PUBLISH", "CHECKLIST", "GUIDE", "FIELD", "REVIEW"),
    "field": ("INSPECT",),
    "review": ("PUBLISH",),
}
SURFACES = ("v", "b", "e")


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
        members = closure_in_project(graph, owner, requested_ids)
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
            subset = registry_subset(registry, members | {owner})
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
