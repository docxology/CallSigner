"""Dependency-closed projection helpers shared by the worked examples."""

from __future__ import annotations

import json
from pathlib import Path
import sys

import pytest

from callsigner import ProjectGraphError
from callsigner.codec import derive_value
from callsigner.registry import Registry

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))

from _common import projection  # noqa: E402

CONTEXT = {"namespace": "demo", "epoch": 1}
IDS = {
    name: f"01a1e6cd-a800-7000-8000-{n:012x}"
    for n, name in enumerate(("P", "Q", "T1", "T2", "T3", "T4", "T5", "D1", "D2", "E1", "E2"), 1)
}
KINDS = {"P": "project", "Q": "project", "T1": "task", "T2": "task", "T3": "task", "T4": "task",
         "T5": "task", "D1": "document", "D2": "document", "E1": "entity", "E2": "entity"}
EDGES = {
    "P": [("contains", n) for n in ("T1", "T2", "T3", "T5", "D1", "D2", "E1", "E2")],
    "Q": [("contains", n) for n in ("T4", "D1", "E1")],
    "T1": [("uses", "D1")],
    "T2": [("uses", "D1"), ("uses", "D2"), ("assigned-to", "E1")],
    "T3": [("assigned-to", "E2")],
    "T4": [("uses", "D1")],
    "D1": [("authored-by", "E1")],
    "D2": [("authored-by", "E2")],
}
SEED = bytes(range(32))


def build():
    registry = Registry.from_dict({
        "format": "callsigner-registry", "schema_version": "1.0.0", "version": "1.0.0", **CONTEXT,
        "generated": "2026-11-17T00:00:00Z", "expires": "2027-11-17T00:00:00Z",
        "entries": [
            {"canonical_id": identity, "callsign": name, "tags": ["example"],
             "code_value": derive_value(SEED, identity, **CONTEXT).hex()}
            for name, identity in IDS.items()
        ],
    })
    graph = projection.graph_from_records(registry, [
        {"canonical_id": IDS[name], "kind": KINDS[name], "title": f"Record {name}",
         "relations": [{"relation": r, "target": IDS[t]} for r, t in EDGES.get(name, ())]}
        for name in IDS
    ])
    return registry, graph


def ids(*names):
    return {IDS[name] for name in names}


def test_closure_follows_transitive_relations_inside_the_project():
    _, graph = build()
    assert projection.closure_in_project(graph, IDS["P"], ids("T1")) == ids("T1", "D1", "E1")
    assert projection.closure_in_project(graph, IDS["P"], ids("T2")) == ids("T2", "D1", "D2", "E1", "E2")


def test_multiple_task_roots_are_the_union_of_their_closures():
    _, graph = build()
    both = projection.closure_in_project(graph, IDS["P"], ids("T1", "T3"))
    assert both == ids("T1", "D1", "E1", "T3", "E2")
    assert both == projection.closure_in_project(graph, IDS["P"], ids("T3", "T1"))


def test_closure_rejects_roots_and_dependencies_outside_the_project():
    _, graph = build()
    with pytest.raises(ValueError, match="outside project"):
        projection.closure_in_project(graph, IDS["P"], ids("T4"))
    assert projection.closure_in_project(graph, IDS["Q"], ids("T4")) == ids("T4", "D1", "E1")


def test_generic_closure_accepts_fixture_names():
    targets = {"a": ["b"], "b": ["c", "a"], "c": [], "p": ["a"]}
    assert projection.dependency_closure(["a"], targets.__getitem__) == {"a", "b", "c"}
    assert projection.dependency_closure(["p"], lambda key: () if key == "p" else targets[key]) == {"p"}


def test_view_narrows_contains_edges_and_keeps_graph_valid():
    registry, graph = build()
    members = projection.closure_in_project(graph, IDS["P"], ids("T1"))
    view = projection.project_view(graph, registry, IDS["P"], members)
    assert [record.callsign for record in view.records] == sorted(
        [record.callsign for record in view.records], key=lambda name: IDS[name])
    assert {record.callsign for record in view.records} == {"P", "T1", "D1", "E1"}
    assert {edge.target for edge in view.record(IDS["P"]).relations} == members
    assert view.registry_sha256 == registry.sha256


def test_paired_selection_narrows_registry_and_graph_together():
    registry, graph = build()
    members = projection.closure_in_project(graph, IDS["P"], ids("T3"))
    subset = projection.registry_subset(registry, members | {IDS["P"]})
    paired = projection.project_view(graph, subset, IDS["P"], members)
    assert {entry.callsign for entry in subset.entries} == {"P", "T3", "E2"}
    assert paired.registry_sha256 == subset.sha256 != registry.sha256
    with pytest.raises(ProjectGraphError):  # the narrow registry cannot back a wider view
        projection.project_view(graph, subset, IDS["P"], members | ids("T1"))


def test_legitimate_empty_selection_leaves_a_project_without_members():
    registry, graph = build()
    members = projection.closure_in_project(graph, IDS["P"], set())
    assert members == set()
    view = projection.project_view(graph, registry, IDS["P"], members)
    assert [record.callsign for record in view.records] == ["P"]
    assert view.record(IDS["P"]).relations == ()
    subset = projection.registry_subset(registry, {IDS["P"]})
    assert projection.project_view(graph, subset, IDS["P"], members).members(IDS["P"]) == ()


def test_task_without_dependencies_is_its_own_closure():
    registry, graph = build()
    assert projection.closure_in_project(graph, IDS["P"], ids("T5")) == ids("T5")
    view = projection.project_view(graph, registry, IDS["P"], ids("T5"))
    assert {r.callsign for r in view.records} == {"P", "T5"}


def test_selection_order_is_deterministic():
    registry, graph = build()
    first = projection.project_view(graph, registry, IDS["P"], ids("T2", "D1", "D2", "E1", "E2"))
    second = projection.project_view(graph, registry, IDS["P"], ids("E2", "E1", "D2", "D1", "T2"))
    assert first.to_json() == second.to_json()
    records = [record.to_dict() for record in graph.records]
    rows = projection.restrict_project(records, IDS["P"], ids("T3", "E2"))
    assert rows[0]["canonical_id"] == IDS["P"]
    assert [row["canonical_id"] for row in rows[1:]] == [
        row["canonical_id"] for row in records if row["canonical_id"] in ids("T3", "E2")
    ]


def test_view_drops_other_projects_and_keeps_the_registry_pin():
    registry, graph = build()
    everything = projection.closure_in_project(graph, IDS["P"], ids("T1", "T2", "T3", "T5"))
    view = projection.project_view(graph, registry, IDS["P"], everything)
    assert {r.callsign for r in view.records} == {"P", "T1", "T2", "T3", "T5", "D1", "D2", "E1", "E2"}
    assert json.loads(view.to_json())["registry_sha256"] == registry.sha256
