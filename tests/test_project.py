"""Conformance and command-line coverage for the optional project graph."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback
from types import MappingProxyType

import pytest
from jsonschema import Draft202012Validator

from callsigner import ProjectGraphError
from callsigner.project import MAX_PROJECT_GRAPH_BYTES, ProjectGraph, project_graph_schema
from callsigner.registry import Registry

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/project"


@pytest.fixture
def bundle():
    manifest = json.loads((EXAMPLE / "codes.json").read_bytes())
    registry = Registry.from_json(
        (EXAMPLE / "registry.json").read_bytes(), expected_sha256=manifest["registry_sha256"],
    )
    document = json.loads((EXAMPLE / "graph.json").read_bytes())
    return manifest, registry, document


def load(document, registry, pin=None):
    return ProjectGraph.from_json(json.dumps(document), registry=registry, expected_sha256=pin)


def named_id(manifest, callsign):
    return manifest["codes"][callsign]["canonical_id"]


def row(document, manifest, callsign):
    identity = named_id(manifest, callsign)
    return next(record for record in document["records"] if record["canonical_id"] == identity)


def test_public_bundle_joins_all_surfaces_to_one_graph(bundle):
    manifest, registry, document = bundle
    graph = load(document, registry, manifest["graph_sha256"])
    assert graph.registry_sha256 == registry.sha256
    assert len(graph.records) == 7
    assert sum(len(record.relations) for record in graph.records) == 13
    assert [record.callsign for record in graph.members(named_id(manifest, "HARBOR"))] == [
        "INSPECT", "PUBLISH", "CHECKLIST", "GUIDE", "FIELD", "REVIEW",
    ]
    for name, entry in manifest["codes"].items():
        assert set(entry["surfaces"]) == {"v", "b", "e"}
        results = [graph.resolve(code) for code in entry["surfaces"].values()]
        assert results == [graph.record(entry["canonical_id"])] * 3
        assert results[0].callsign == name
    inspection = graph.record(named_id(manifest, "INSPECT"))
    edges = {rel.relation: graph.record(rel.target).callsign for rel in inspection.relations}
    assert edges == {"assigned-to": "FIELD", "uses": "CHECKLIST"}
    with pytest.raises(FrozenInstanceError):
        inspection.title = "Unexpected"
    with pytest.raises(ProjectGraphError, match="requires a project"):
        graph.members(inspection.canonical_id)


def test_canonical_digest_ignores_order_not_title_spelling(bundle):
    manifest, registry, document = bundle
    title = row(document, manifest, "HARBOR")
    title["title"] = "Caf\u00e9 Harbor"
    original = load(document, registry)
    document["records"].reverse()
    for record in document["records"]:
        record["relations"].reverse()
    compact = ProjectGraph.from_json(original.to_json(), registry=registry)
    utf8_text = ProjectGraph.from_json(original.to_json().decode("utf-8"), registry=registry)
    reloaded = load(document, registry, original.sha256)
    from_mapping = ProjectGraph.from_dict(document, registry=registry, expected_sha256=original.sha256)
    assert b"\\u00e9" not in original.to_json()
    assert not original.to_json().endswith(b"\n")
    assert reloaded.to_json() == original.to_json() == compact.to_json() == utf8_text.to_json()
    assert from_mapping.to_json() == original.to_json()
    title["title"] = "Cafe\u0301 Harbor"
    assert load(document, registry).sha256 != original.sha256
    assert original.record(title["canonical_id"]).title == "Caf\u00e9 Harbor"


@pytest.mark.parametrize(
    "character", ["\u00e9", "\U0002ebf0", "\U0001fae9", "\U0001faea", "\u200d"]
)
def test_title_admission_follows_the_runtime_printable_table(bundle, character):
    manifest, registry, document = bundle
    project = row(document, manifest, "HARBOR")
    project["title"] = f"Harbor {character} survey"
    if character.isprintable():
        graph = load(document, registry)
        assert graph.record(project["canonical_id"]).title == project["title"]
        assert ProjectGraph.from_dict(document, registry=registry).sha256 == graph.sha256
    else:
        with pytest.raises(ProjectGraphError, match="printable"):
            load(document, registry)
        with pytest.raises(ProjectGraphError, match="printable"):
            ProjectGraph.from_dict(document, registry=registry)


def test_graph_from_dict_matches_json_and_isolates_the_mapping(bundle):
    manifest, registry, document = bundle
    from_json = load(document, registry, manifest["graph_sha256"])
    graph = ProjectGraph.from_dict(
        MappingProxyType(document), registry=registry, expected_sha256=manifest["graph_sha256"],
    )
    project = row(document, manifest, "HARBOR")
    project["title"] = "Revised title"
    project["relations"].clear()
    document["records"].clear()
    assert graph == from_json
    assert graph.to_json() == from_json.to_json()
    assert len(graph.members(project["canonical_id"])) == 6


@pytest.mark.parametrize("replacement,diagnostic", [
    ({"records": []}, "does not conform to its schema"),
    ({"records": [123]}, "does not use numeric fields"),
    ({"registry_sha256": "0" * 64}, "does not identify the supplied registry"),
])
def test_graph_from_dict_shares_json_rejections(bundle, replacement, diagnostic):
    _, registry, document = bundle
    document.update(replacement)
    with pytest.raises(ProjectGraphError, match=diagnostic):
        load(document, registry)
    with pytest.raises(ProjectGraphError, match=diagnostic):
        ProjectGraph.from_dict(document, registry=registry)


def test_graph_from_dict_bounds_the_copied_input(bundle):
    _, registry, document = bundle
    record = document["records"][0]
    record["title"] = "a" * MAX_PROJECT_GRAPH_BYTES
    with pytest.raises(ProjectGraphError, match="2 MiB canonical-data limit"):
        ProjectGraph.from_dict(document, registry=registry)
    record["title"] = document
    with pytest.raises(ProjectGraphError, match="JSON nesting limit"):
        ProjectGraph.from_dict(document, registry=registry)


def test_project_schema_checked_and_independently_returned(bundle):
    _, _, document = bundle
    schema = project_graph_schema()
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(document)
    schema["additionalProperties"] = True
    assert project_graph_schema()["additionalProperties"] is False


@pytest.mark.parametrize("payload", [
    b"\xff",
    b"\xef\xbb\xbf{}",
    '\ud800',
    '{"unknown": NaN}',
    '{"unknown": 1e999}',
    "[" * 3000 + "]" * 3000,
    " " * (MAX_PROJECT_GRAPH_BYTES + 1),
    b" " * (MAX_PROJECT_GRAPH_BYTES + 1),
    None,
])
def test_malformed_graph_inputs_refused_at_byte_boundary(bundle, payload):
    _, registry, _ = bundle
    with pytest.raises(ProjectGraphError):
        ProjectGraph.from_json(payload, registry=registry)


def test_graph_text_limit_counts_utf8_bytes(bundle):
    _, registry, document = bundle
    document["records"][0]["title"] = "\u00e9" * 160
    payload = json.dumps(document, ensure_ascii=False)
    at_limit = payload + " " * (MAX_PROJECT_GRAPH_BYTES - len(payload.encode("utf-8")))
    graph = ProjectGraph.from_json(at_limit, registry=registry)
    assert graph.sha256 == load(document, registry).sha256
    with pytest.raises(ProjectGraphError, match="input limit"):
        ProjectGraph.from_json(at_limit + " ", registry=registry)


@pytest.mark.parametrize("payload", [
    '{"records": [], "records": []}',
    '{"records": [{"title": "a", "title": "b"}]}',
])
def test_duplicate_graph_keys_get_a_graph_diagnostic(bundle, payload):
    _, registry, _ = bundle
    with pytest.raises(ProjectGraphError, match="duplicate JSON object key"):
        ProjectGraph.from_json(payload, registry=registry)


def test_graph_schema_error_traceback_omits_input(bundle):
    _, registry, document = bundle
    document["records"][0]["title"] = ["SENTINEL-INPUT-RECORD"]
    with pytest.raises(ProjectGraphError, match="does not conform to its schema") as failure:
        load(document, registry)
    assert "SENTINEL-INPUT-RECORD" not in "".join(traceback.format_exception(failure.value))


@pytest.mark.parametrize("title", ["", "SENTINEL-TITLE ", "two\nlines", "bad\u202eorder", "\ud800", "A" * 161])
def test_noncanonical_or_unprintable_title_refused(bundle, title):
    manifest, registry, document = bundle
    row(document, manifest, "HARBOR")["title"] = title
    with pytest.raises(ProjectGraphError) as failure:
        load(document, registry)
    # Error messages should describe the rule without echoing display text.
    if title:
        assert title not in str(failure.value)


@pytest.mark.parametrize("failure", ["root-field", "record-field", "uppercase-id", "unknown-kind", "edge-field", "relation-cap"])
def test_structural_schema_is_closed(bundle, failure):
    manifest, registry, document = bundle
    project = row(document, manifest, "HARBOR")
    if failure == "root-field":
        document["signature"] = "unauthenticated"
    elif failure == "record-field":
        project["callsign"] = "MISLEADING"
    elif failure == "uppercase-id":
        project["canonical_id"] = project["canonical_id"].upper()
    elif failure == "unknown-kind":
        project["kind"] = "folder"
    elif failure == "edge-field":
        project["relations"][0]["target_title"] = "untrusted"
    else:
        project["relations"] = [project["relations"][0]] * 257
    with pytest.raises(ProjectGraphError, match="schema"):
        load(document, registry)


def test_pins_and_registry_binding_are_distinct(bundle):
    manifest, registry, document = bundle
    with pytest.raises(ProjectGraphError, match="trusted pin"):
        load(document, registry, "a" * 64)
    with pytest.raises(ProjectGraphError, match="lowercase hexadecimal"):
        load(document, registry, "A" * 64)
    with pytest.raises(ProjectGraphError, match="validated registry"):
        load(document, None)
    document["registry_sha256"] = "a" * 64
    with pytest.raises(ProjectGraphError, match="supplied registry snapshot"):
        load(document, registry, manifest["graph_sha256"])


@pytest.mark.parametrize(
    "failure,diagnostic",
    [
        ("duplicated-id", "duplicate canonical identity"),
        ("not-registered", "missing from the supplied registry"),
        ("duplicated-edge", "duplicate relation"),
        ("dangling-edge", "target is missing from the graph"),
        ("wrong-endpoints", "incompatible endpoint kinds"),
        ("uncontained", "must belong to at least one project"),
    ],
)
def test_graph_denies_bad_identity_or_relation_semantics(bundle, failure, diagnostic):
    manifest, registry, document = bundle
    project = row(document, manifest, "HARBOR")
    inspection = row(document, manifest, "INSPECT")
    if failure == "duplicated-id":
        document["records"].append(project.copy())
    elif failure == "not-registered":
        inspection["canonical_id"] = "01a1e6cd-a800-7000-8000-000000000099"
    elif failure == "duplicated-edge":
        inspection["relations"].append(inspection["relations"][0].copy())
    elif failure == "dangling-edge":
        inspection["relations"][0]["target"] = "01a1e6cd-a800-7000-8000-000000000099"
    elif failure == "wrong-endpoints":
        inspection["relations"][0]["target"] = project["canonical_id"]
    else:
        project["relations"] = [
            edge for edge in project["relations"] if edge["target"] != inspection["canonical_id"]
        ]
    with pytest.raises(ProjectGraphError, match=diagnostic):
        load(document, registry)


def test_shared_record_dependencies_stay_in_each_project(bundle):
    manifest, registry, document = bundle
    second_project_id = "01a1e6cd-a800-7000-8000-000000000099"
    data = json.loads(registry.to_json())
    data["entries"].append({
        "canonical_id": second_project_id,
        "callsign": "COAST",
        "code_value": "12" * 16,
    })
    registry = Registry.from_dict(data)
    document["registry_sha256"] = registry.sha256
    second_project = {
        "canonical_id": second_project_id,
        "kind": "project",
        "title": "Coast",
        "relations": [{"relation": "contains", "target": named_id(manifest, "INSPECT")}],
    }
    document["records"].append(second_project)
    with pytest.raises(ProjectGraphError, match="leaves one of its source"):
        load(document, registry)
    second_project["relations"].extend(
        {"relation": "contains", "target": named_id(manifest, name)}
        for name in ("CHECKLIST", "FIELD")
    )
    graph = load(document, registry)
    assert [item.callsign for item in graph.members(second_project_id)] == [
        "INSPECT", "CHECKLIST", "FIELD",
    ]


def test_registry_record_may_be_outside_a_valid_graph(bundle):
    manifest, registry, document = bundle
    project = row(document, manifest, "HARBOR")
    project["relations"] = []
    document["records"] = [project]
    graph = load(document, registry)
    assert graph.members(project["canonical_id"]) == ()
    code = manifest["codes"]["FIELD"]["surfaces"]["v"]
    assert registry.expand(code).callsign == "FIELD"
    with pytest.raises(ProjectGraphError, match="not present"):
        graph.resolve(code)
    with pytest.raises(ProjectGraphError, match="not present"):
        graph.record([])


def cli(*arguments, cwd):
    return subprocess.run(
        [sys.executable, "-m", "callsigner", *map(str, arguments)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        env=dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONDONTWRITEBYTECODE="1"),
        timeout=15,
        cwd=cwd,
        check=False,
    )


def graph_arguments(manifest):
    return (
        "--registry", EXAMPLE / "registry.json", "--sha256", manifest["registry_sha256"],
        "--graph", EXAMPLE / "graph.json", "--graph-sha256", manifest["graph_sha256"],
        "--at", manifest["at"],
    )


def test_project_cli_operator_path(bundle, tmp_path):
    manifest, _, _ = bundle
    args = graph_arguments(manifest)
    schema = cli("project", "schema", cwd=tmp_path)
    assert schema.returncode == 0
    assert json.loads(schema.stdout) == project_graph_schema()
    validated = cli("project", "validate", *args, cwd=tmp_path)
    assert validated.returncode == 0, validated.stderr
    validation = json.loads(validated.stdout)
    assert (validation["records"], validation["relations"], validation["freshness"]) == (7, 13, "checked")
    for callsign in ("HARBOR", "INSPECT"):
        code = manifest["codes"][callsign]["surfaces"]["b"]
        resolved = cli("project", "resolve", code, *args, cwd=tmp_path)
        assert resolved.returncode == 0, resolved.stderr
        value = json.loads(resolved.stdout)
        assert value["record"]["callsign"] == callsign
        assert value["graph_sha256"] == manifest["graph_sha256"]
        assert value["registry_sha256"] == manifest["registry_sha256"]
        assert value["assurance"] == "local-registry-and-project-membership"
        assert value["counterparty_authenticated"] is False
        if callsign == "HARBOR":
            assert len(value["members"]) == 6
        else:
            assert "members" not in value


def test_project_cli_refuses_wrong_pin_expired_registry_and_missing_pin(bundle, tmp_path):
    manifest, _, _ = bundle
    args = list(graph_arguments(manifest))
    pin_index = args.index("--graph-sha256")
    for untrusted in (
        [*args[:pin_index], "--graph-sha256", "0" * 64, *args[pin_index + 2:]],
        [*args[:-1], "2027-11-17T00:00:00Z"],
        [*args[:pin_index], *args[pin_index + 2:]],
    ):
        result = cli("project", "validate", *untrusted, cwd=tmp_path)
        assert result.returncode == 2
        assert not result.stdout
        assert "Traceback" not in result.stderr


@pytest.mark.parametrize("payload", [[], "text", 42])
def test_graph_from_dict_requires_an_object_root(bundle, payload):
    _, registry, _ = bundle
    with pytest.raises(ProjectGraphError, match="root must be an object"):
        ProjectGraph.from_dict(payload, registry=registry)


@pytest.mark.parametrize("count,accepted", [(10_000, True), (10_001, False)])
def test_graph_record_cap_is_enforced_at_ten_thousand(count, accepted):
    entries = []
    records = []
    for index in range(1, count + 1):
        canonical_id = f"01a1e6cd-a800-7000-8000-{index:012x}"
        entries.append({"canonical_id": canonical_id, "callsign": f"REC{index:06d}",
                        "code_value": f"{index:032x}"})
        records.append({"canonical_id": canonical_id, "kind": "project",
                        "title": f"R{index}", "relations": []})
    registry = Registry.from_dict({
        "format": "callsigner-registry", "schema_version": "1.0.0", "namespace": "caps",
        "version": "1.0.0", "epoch": 1, "generated": "2026-01-01T00:00:00Z",
        "expires": "2027-01-01T00:00:00Z", "entries": entries,
    })
    document = {"format": "callsigner-project-graph", "schema_version": "1.0.0",
                "registry_sha256": registry.sha256, "records": records}
    if accepted:
        graph = ProjectGraph.from_json(json.dumps(document), registry=registry)
        assert len(graph.records) == count
    else:
        with pytest.raises(ProjectGraphError, match="does not conform to its schema"):
            ProjectGraph.from_json(json.dumps(document), registry=registry)
