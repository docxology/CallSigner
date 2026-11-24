"""Dependency-closed project selection shared by the Harbor and standalone examples.

The project rules (docs/project-graph.md): every non-project record belongs to a
project, and a dependency may not leave the projects that contain its source. A
selection therefore starts from task roots, follows every outbound relation, and
keeps the owning project as the root record with its `contains` edges narrowed to
the retained members.
"""

from __future__ import annotations

import json

from callsigner.project import ProjectGraph
from callsigner.registry import Registry


def json_bytes(data: object) -> bytes:
    """Stable, readable JSON used for the example graph documents."""
    return (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def dependency_closure(roots, targets_of) -> set:
    """Return `roots` plus everything reachable through `targets_of(key)` (iterable of keys).

    Keys are opaque, so a caller may use canonical IDs or fixture names. A key whose
    `targets_of` is empty (for example the project itself) is retained, not expanded.
    """
    selected = set(roots)
    pending = list(selected)
    while pending:
        for target in targets_of(pending.pop()):
            if target not in selected:
                selected.add(target)
                pending.append(target)
    return selected


def closure_in_project(graph: ProjectGraph, project_id: str, roots) -> set[str]:
    """Closure of `roots` inside one project; a root or dependency outside it is an error."""
    members = {record.canonical_id: record for record in graph.members(project_id)}

    def targets(key):
        if key not in members:
            raise ValueError(f"{key} is outside project {project_id}")
        return [edge.target for edge in members[key].relations]

    return dependency_closure(roots, targets)


def restrict_project(records, project_id: str, members) -> list[dict]:
    """Project record first (`contains` edges narrowed to `members`), then member records in input order.

    `records` are graph record dictionaries; an empty `members` is a legitimate
    selection (a project with nothing selected yet).
    """
    records = list(records)
    root = next(record for record in records if record["canonical_id"] == project_id)
    root = {**root, "relations": [e for e in root["relations"] if e["target"] in members]}
    return [root, *(r for r in records if r["canonical_id"] in members and r["canonical_id"] != project_id)]


def graph_from_records(registry: Registry, records) -> ProjectGraph:
    """Admit record dictionaries as a graph bound to `registry`."""
    return ProjectGraph.from_json(json_bytes({
        "format": "callsigner-project-graph", "schema_version": "1.0.0",
        "registry_sha256": registry.sha256, "records": list(records),
    }), registry=registry)


def registry_subset(registry: Registry, keep) -> Registry:
    """Registry limited to the canonical IDs in `keep` (same epoch, dates and bindings)."""
    view = json.loads(registry.to_json())
    view["entries"] = [entry for entry in view["entries"] if entry["canonical_id"] in keep]
    return Registry.from_dict(view)


def project_view(graph: ProjectGraph, registry: Registry, project_id: str, members) -> ProjectGraph:
    """The graph narrowed to `members` and bound to `registry` (the full one, or a paired subset)."""
    records = [record.to_dict() for record in graph.records]
    return graph_from_records(registry, restrict_project(records, project_id, members))
