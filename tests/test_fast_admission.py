"""The fast acceptance check may skip the full validator but may never disagree with it.

Soundness is one implication: whenever the fast check says "clearly valid",
the full JSON Schema validator also says valid. These tests look for a
counterexample over every checked fixture and over systematic and random
mutations of valid documents.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest

from callsigner import _fastschema, project, registry
from callsigner._fastschema import UnsupportedSchema, compile_acceptor
from callsigner.errors import ProjectGraphError, RegistryError
from callsigner.project import ProjectGraph
from callsigner.registry import Registry

ROOT = Path(__file__).resolve().parents[1]
HARBOR = ROOT / "examples/project"

# Values chosen to sit on the edges where a careless fast path and the full
# validator could part ways: booleans against integers, integral floats,
# trailing newlines against "$", wrong containers, and near-miss strings.
HOSTILE = [
    None, True, False, 0, 1, -1, 7, 2**32, 2**64, 1.0, 7.0, 7.5, float(10**20),
    "", " ", "x", "X", "0", "1.0.0", "1.0.0\n", "harbor\n", "harbor ", "Harbor", "a" * 33,
    "A" * 65, "callsigner-registry", "callsigner-registry\n", "callsigner-project-graph",
    "2026-11-17T00:00:00Z", "2026-11-17T00:00:00Z\n", "2026-02-30T00:00:00Z",
    "2026-11-17T00:00:60Z", "2026-11-17t00:00:00z", "0" * 32, "f" * 32, "g" * 32, "0" * 31,
    "00" * 15 + "0A", "00" * 15 + "0a", "0" * 64, "A" * 64,
    "01a1e6cd-a800-7000-8000-000000000001", "01a1e6cd-a800-4000-8000-000000000001",
    "01A1E6CD-A800-7000-8000-000000000001", "01a1e6cd-a800-7000-8000-000000000001\n",
    "contains", "uses", "owns", "project", "task", "Task", "٣", "\U0001f41d", "a\x00b",
    [], [None], ["x"], ["tag", "tag"], ["tag", "Tag"], ["a", 1], [1, True], [[]], {}, {"x": 1},
    {"canonical_id": 1}, [{"relation": "uses"}],
]
COMPOUND_MUTATIONS = 4000
"""Random compound mutants drawn for each document; the lookup supplement reports this count."""


def registry_document() -> dict:
    document = json.loads((HARBOR / "registry.json").read_text(encoding="utf-8"))
    document["entries"][0]["tags"] = ["alpha", "beta-2"]
    return document


def graph_document() -> dict:
    return json.loads((HARBOR / "graph.json").read_text(encoding="utf-8"))


def paths(value, prefix=()):
    """Every position in a JSON value, including containers themselves."""
    yield prefix
    if isinstance(value, dict):
        for key, item in value.items():
            yield from paths(item, (*prefix, key))
    elif isinstance(value, list):
        for index, item in enumerate(value[:3]):  # the first few items stand for the rest
            yield from paths(item, (*prefix, index))


def replace(document, path, value):
    result = copy.deepcopy(document)
    if not path:
        return copy.deepcopy(value)
    target = result
    for step in path[:-1]:
        target = target[step]
    target[path[-1]] = copy.deepcopy(value)
    return result


def structural(document, path):
    """Mutations that change shape: drop, add, duplicate, and reorder."""
    target = document
    for step in path:
        target = target[step]
    if isinstance(target, dict):
        for key in target:
            trimmed = copy.deepcopy(target)
            del trimmed[key]
            yield replace(document, path, trimmed)
        yield replace(document, path, {**target, "extra": "x"})
        yield replace(document, path, {**target, "": None})
    elif isinstance(target, list):
        yield replace(document, path, [])
        if target:
            yield replace(document, path, target + [target[0]])
            yield replace(document, path, target + [None])
            yield replace(document, path, target[::-1])
            yield replace(document, path, target[1:])
        yield replace(document, path, [*target, *([target[0]] * 20)] if target else [None] * 20)
    elif isinstance(target, str):
        for suffix in ("\n", " ", "\x00", "a", "A", "0"):
            yield replace(document, path, target + suffix)
        yield replace(document, path, target[:-1])
        yield replace(document, path, target.upper())
        yield replace(document, path, target.lower())
    elif isinstance(target, int):
        for other in (target + 1, target - 1, float(target), -target, str(target), bool(target)):
            yield replace(document, path, other)


def mutants(document):
    for path in paths(document):
        for value in HOSTILE:
            yield replace(document, path, value)
        yield from structural(document, path)


def random_mutants(document, count, label):
    """Deterministic compound mutations: several positions changed at once."""
    positions = [path for path in paths(document) if path]
    for number in range(count):
        digest = hashlib.sha256(f"{label}/{number}".encode()).digest()
        result = document
        for step in range(1 + digest[0] % 3):
            path = positions[int.from_bytes(digest[1 + 4 * step:5 + 4 * step], "big") % len(positions)]
            value = HOSTILE[digest[20 + step] % len(HOSTILE)]
            try:
                result = replace(result, path, value)
            except (KeyError, IndexError, TypeError):
                continue  # an earlier change removed this position
        yield result


# The last field is whether the schema has a case the fast path must defer: the
# registry has an integer, where an integral float is valid; the graph has none.
CASES = [
    ("registry", registry_document, registry._acceptor, registry._validator, True),
    ("graph", graph_document, project._acceptor, project._validator, False),
]


@pytest.mark.parametrize("name,document,acceptor,validator,defers", CASES,
                         ids=[c[0] for c in CASES])
def test_fast_acceptance_implies_full_validity(name, document, acceptor, validator, defers):
    accept, full = acceptor(), validator()
    assert accept is not None, "the bundled schema must compile"
    base = document()
    assert accept(base) and full.is_valid(base)
    counts = {"accepted": 0, "deferred_valid": 0, "invalid": 0}
    candidates = list(mutants(base)) + list(random_mutants(base, COMPOUND_MUTATIONS, name))
    for candidate in candidates:
        fast, valid = accept(candidate), full.is_valid(candidate)
        # The one property that matters: no false accept.
        assert not fast or valid, json.dumps(candidate, default=str)[:300]
        counts["accepted" if fast else ("deferred_valid" if valid else "invalid")] += 1
    # The search has to reach all three outcomes to mean anything.
    assert counts["invalid"] > 1000 and counts["accepted"] > 20, counts
    assert (counts["deferred_valid"] >= 1) == defers, counts


def test_deferred_cases_are_decided_by_the_full_validator():
    """An integral float is valid JSON Schema ``integer``; the fast check declines to judge it."""
    document = registry_document()
    document["epoch"] = float(document["epoch"])
    assert registry._validator().is_valid(document) and not registry._acceptor()(document)
    # The runtime's own integer rule then rejects it, exactly as before this fast path existed.
    with pytest.raises(RegistryError, match="invalid canonical data|epoch"):
        Registry.from_dict(document)
    # A subclass of a plain type is also left to the full validator.
    class Text(str):
        pass

    document = registry_document()
    document["namespace"] = Text(document["namespace"])
    assert not registry._acceptor()(document)


def test_every_checked_fixture_is_accepted_without_the_full_validator():
    replay_documents = [HARBOR / "registry.json", ROOT / "examples/heading-index/registry.json",
                        ROOT / "examples/registry-v1.json"]
    for path in replay_documents:
        document = json.loads(path.read_text(encoding="utf-8"))
        assert registry._acceptor()(document) and registry._validator().is_valid(document), path
    for path in (HARBOR / "graph.json", ROOT / "examples/heading-index/graph.json"):
        document = json.loads(path.read_text(encoding="utf-8"))
        assert project._acceptor()(document) and project._validator().is_valid(document), path


def test_rejections_keep_their_class_message_and_order():
    document = registry_document()
    for change, message in (
        ({"format": "other"}, "does not conform to registry-v1 schema"),
        ({"namespace": "Harbor"}, "does not conform to registry-v1 schema"),
        ({"epoch": True}, "does not conform to registry-v1 schema"),
        ({"generated": "2026-02-30T00:00:00Z"}, "does not conform to registry-v1 schema"),
        ({"surprise": 1}, "does not conform to registry-v1 schema"),
        ({"generated": document["expires"]}, "generated time must precede expires"),
    ):
        with pytest.raises(RegistryError, match=message):
            Registry.from_dict({**document, **change})
    duplicate = registry_document()
    duplicate["entries"].append(dict(duplicate["entries"][0]))
    with pytest.raises(RegistryError, match="duplicate canonical identity"):
        Registry.from_dict(duplicate)
    snapshot = Registry.from_dict(registry_document())
    graph = graph_document()
    graph["registry_sha256"] = snapshot.sha256
    for change in ({"format": "x"}, {"records": []}, {"extra": "y"}):
        with pytest.raises(ProjectGraphError, match="does not conform to its schema"):
            ProjectGraph.from_json(json.dumps({**graph, **change}), registry=snapshot)


def _keywords(node, found=None):
    found = set() if found is None else found
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "properties" or key == "$defs":
                for child in value.values():
                    _keywords(child, found)
                found.add(key)
            else:
                found.add(key)
                _keywords(value, found)
    elif isinstance(node, list):
        for value in node:
            _keywords(value, found)
    return found


def test_bundled_schemas_use_only_keywords_the_fast_path_handles():
    for schema in (registry.registry_schema(), project.project_graph_schema()):
        used = _keywords(schema)
        assert used <= _fastschema.KEYWORDS | _fastschema.ANNOTATIONS, used
    assert registry._format_names(registry.registry_schema()) == {"date-time", "uuid"}
    assert registry._format_names(project.project_graph_schema()) == set()


@pytest.mark.parametrize("schema", [
    True,
    {},
    {"type": "object"},
    {"type": "object", "additionalProperties": True},
    {"type": "object", "additionalProperties": False, "patternProperties": {"x": {"type": "string"}}},
    {"type": "object", "additionalProperties": False, "required": ["a"]},
    {"$schema": "http://json-schema.org/draft-07/schema#", "type": "string"},
    {"type": "array", "items": {"$schema": "http://json-schema.org/draft-07/schema#",
                                "type": "string"}},
    {"type": ["string", "null"]},
    {"type": "number"},
    {"type": "string", "minimum": 1},
    {"pattern": "^a$"},
    {"oneOf": [{"type": "string"}]},
    {"const": 1},
    {"enum": ["a", 1]},
    {"enum": []},
    {"type": "integer", "minimum": 1.5},
    {"type": "string", "format": "email"},
    {"type": "string", "not": {"minLength": 1}},
    {"type": "string", "not": {"pattern": "a", "enum": ["b"]}},
    {"type": "array", "uniqueItems": 1},
    {"$ref": "#/$defs/missing"},
    {"$ref": "https://example.invalid/schema"},
    {"$ref": "#/$defs/loop", "$defs": {"loop": {"$ref": "#/$defs/loop"}}},
    {"$defs": 5, "type": "string"},
    {"type": "object", "additionalProperties": False, "properties": {"x": True}},
    {"type": "string", "minLength": "3"},
    {"type": "array", "items": {"type": "string"}, "maxItems": 1.5},
])
def test_unsupported_schemas_refuse_to_compile(schema):
    with pytest.raises(UnsupportedSchema):
        compile_acceptor(schema)


def test_fast_compiler_defers_local_refs_in_nested_schema_resources():
    from jsonschema import Draft202012Validator

    schema = {
        "$id": "https://example.invalid/root",
        "type": "object",
        "additionalProperties": False,
        "properties": {"choice": {
            "$id": "nested",
            "$ref": "#/$defs/word",
            "$defs": {"word": {"const": "nested"}},
        }},
        "$defs": {"word": {"const": "root"}},
    }
    full = Draft202012Validator(schema)
    assert full.is_valid({"choice": "nested"})
    assert not full.is_valid({"choice": "root"})
    with pytest.raises(UnsupportedSchema, match="nested schema resources"):
        compile_acceptor(schema)


def test_compiled_checks_follow_the_library_on_its_edge_cases():
    from jsonschema import Draft202012Validator

    schema = {"type": "object", "additionalProperties": False, "required": ["n", "s"],
              "properties": {
                  "n": {"type": "integer", "minimum": 1, "maximum": 9},
                  "s": {"type": "string", "minLength": 1, "maxLength": 4, "pattern": "^[a-z]+$",
                        "not": {"pattern": "[^a-z]"}},
                  "k": {"enum": ["red", "blue"]},
                  "t": {"type": "array", "minItems": 1, "maxItems": 3, "uniqueItems": True,
                        "items": {"$ref": "#/$defs/word"}}},
              "$defs": {"word": {"type": "string", "pattern": "^[a-z]$"}}}
    accept, full = compile_acceptor(schema), Draft202012Validator(schema)
    values = [None, True, 0, 1, 9, 10, 1.0, "a", "ab", "abcd", "abcde", "a\n", "A", "red", "blue",
              ["a"], ["a", "a"], ["a", "b", "c", "d"], [], ["a", 1], [True, 1], {}]
    seen = set()
    for n in values:
        for s in values:
            for extra in ({}, {"k": "red"}, {"k": 1}, {"t": ["a", "b"]}, {"t": ["a", "a"]},
                          {"t": []}, {"t": [1, True]}, {"z": 1}):
                candidate = {"n": n, "s": s, **extra}
                fast, valid = accept(candidate), full.is_valid(candidate)
                assert not fast or valid, candidate
                seen.add((fast, valid))
    assert seen == {(True, True), (False, True), (False, False)}
    # The trailing-newline case that "$" alone would let through.
    assert not accept({"n": 1, "s": "a\n"}) and not full.is_valid({"n": 1, "s": "a\n"})
