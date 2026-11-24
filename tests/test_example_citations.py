"""Shared citation checks: typed-evidence failures differ from document failures."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import sys

import pytest

from callsigner import derive
from callsigner.codec import derive_value
from callsigner.registry import Registry

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))

from _common import citations, projection  # noqa: E402

CONTEXT = {"namespace": "cite", "epoch": 2}
SEED = bytes(range(1, 33))
KINDS = {"PROJ": "project", "TASK": "task", "MEMO": "document", "REPORT": "document",
         "AUTHOR": "entity", "LAB": "entity"}
IDS = {name: f"01a1e6cd-a800-7000-8000-{n:012x}" for n, name in enumerate(KINDS, 1)}
EDGES = {
    "PROJ": ["TASK", "MEMO", "REPORT", "AUTHOR", "LAB"],
    "TASK": [("uses", "MEMO"), ("uses", "REPORT"), ("assigned-to", "AUTHOR")],
    "MEMO": [("authored-by", "AUTHOR")],
    "REPORT": [("authored-by", "LAB")],
}
REQUIRED = (
    ("PROJ", "contains", "TASK"), ("TASK", "uses", "MEMO"), ("TASK", "uses", "REPORT"),
    ("TASK", "assigned-to", "AUTHOR"), ("MEMO", "authored-by", "AUTHOR"), ("REPORT", "authored-by", "LAB"),
)
QUOTE = "The reference mass is 2.000 kg."
MEMO = f"# Memo\n\n## Basis\n\n> {QUOTE}\n\n[the report](report.md#mass)\n\n## Other\n\ntext\n".encode()
REPORT = f"# Report\n\n## Mass\n\n{QUOTE}\n\n## Notes\n\nnone\n".encode()


def build(drop=(), drop_edges=()):
    names = [name for name in KINDS if name not in drop]
    registry = Registry.from_dict({
        "format": "callsigner-registry", "schema_version": "1.0.0", "version": "1.0.0", **CONTEXT,
        "generated": "2026-11-17T00:00:00Z", "expires": "2027-11-17T00:00:00Z",
        "entries": [
            {"canonical_id": IDS[n], "callsign": n, "tags": ["example"],
             "code_value": derive_value(SEED, IDS[n], **CONTEXT).hex()}
            for n in names
        ],
    })

    def relations(name):
        edges = [("contains", t) for t in EDGES[name]] if name == "PROJ" else EDGES.get(name, ())
        return [{"relation": r, "target": IDS[t]} for r, t in edges
                if t not in drop and (name, r, t) not in drop_edges]

    graph = projection.graph_from_records(registry, [
        {"canonical_id": IDS[n], "kind": KINDS[n], "title": n.title(), "relations": relations(n)}
        for n in names
    ])
    return registry, graph


def roles():
    return {n: (KINDS[n], derive(SEED, IDS[n], **CONTEXT, surface="b"), IDS[n]) for n in KINDS}


def pin(registry, graph, name="full"):
    return citations.Selection(name, registry.sha256, graph.sha256)


def test_both_endpoints_resolve_under_a_pinned_selection():
    registry, graph = build()
    found = citations.check_endpoints(pin(registry, graph), registry, graph, roles(), REQUIRED)
    assert found["MEMO"].canonical_id == IDS["MEMO"] and found["REPORT"].kind == "document"


def test_wrong_pin_or_wrong_identity_is_neither_failure_class():
    registry, graph = build()
    other_registry, other_graph = build(drop=("LAB",), drop_edges=())
    with pytest.raises(citations.CitationError, match="pinned") as pinned:
        citations.check_endpoints(pin(other_registry, other_graph), registry, graph, roles(), REQUIRED)
    swapped = {**roles(), "MEMO": ("entity", roles()["MEMO"][1], IDS["MEMO"])}
    with pytest.raises(citations.CitationError, match="wrong identity or kind") as wrong:
        citations.check_endpoints(pin(registry, graph), registry, graph, swapped, REQUIRED)
    for caught in (pinned.value, wrong.value):
        assert not isinstance(caught, (citations.TypedEvidenceMissing, citations.DocumentEvidenceFailure))


def test_absent_record_is_reported_as_missing_typed_evidence():
    registry, graph = build(drop=("REPORT", "LAB"))
    with pytest.raises(citations.TypedEvidenceMissing) as caught:
        citations.check_endpoints(pin(registry, graph, "narrow"), registry, graph, roles(), REQUIRED)
    assert caught.value.missing_records == ["LAB", "REPORT"] and caught.value.missing_edges == []
    assert not isinstance(caught.value, citations.DocumentEvidenceFailure)


def test_absent_edge_is_reported_as_missing_typed_evidence():
    registry, graph = build(drop_edges={("TASK", "uses", "REPORT")})
    with pytest.raises(citations.TypedEvidenceMissing) as caught:
        citations.check_endpoints(pin(registry, graph), registry, graph, roles(), REQUIRED)
    assert caught.value.missing_edges == ["TASK uses REPORT"] and caught.value.missing_records == []


def test_exact_document_bytes_are_bound_by_digest():
    digest = sha256(MEMO).hexdigest()
    assert citations.bind_document(MEMO, "memo.md", digest) == digest
    assert citations.bind_document(MEMO, "memo.md") == digest
    with pytest.raises(citations.DocumentEvidenceFailure, match="memo.md"):
        citations.bind_document(MEMO + b" ", "memo.md", digest)


def test_locators_select_exactly_one_section_under_the_stated_convention():
    assert citations.section_lines(MEMO, "Basis")[1:] == [f"> {QUOTE}", "", "[the report](report.md#mass)", ""]
    slug = {"heading": r"## ([A-Za-z ]+)", "matches": lambda text, wanted: text.lower() == wanted}
    assert QUOTE in citations.section_lines(REPORT, "mass", **slug)
    for locator in ("Missing", "Basi"):
        with pytest.raises(citations.DocumentEvidenceFailure):
            citations.section_lines(MEMO, locator)
    with pytest.raises(citations.DocumentEvidenceFailure):
        citations.section_lines(MEMO + b"\n## Basis\n\nagain\n", "Basis")


def test_quotation_must_match_in_both_documents():
    source, citing = citations.section_lines(REPORT, "Mass"), citations.section_lines(MEMO, "Basis")
    citations.check_quotation(source, citing, QUOTE, unique=True)
    for bad_source, bad_citing in ((["changed"], citing), (source, [QUOTE]), (source + source, citing)):
        with pytest.raises(citations.DocumentEvidenceFailure, match="quotation"):
            citations.check_quotation(bad_source, bad_citing, QUOTE, unique=True)
    citations.check_quotation(source + source, citing, QUOTE)  # presence-only convention


def test_link_rule_is_a_stated_per_fixture_convention():
    citing = citations.section_lines(MEMO, "Basis")
    link = "](report.md#mass)"
    contains = lambda line, marker: marker in line  # noqa: E731
    citations.check_link(citing, link, contains)
    citations.check_link(citing, link, lambda line, m: line.startswith("[") and line.endswith(m), unique=True)
    with pytest.raises(citations.DocumentEvidenceFailure, match="link"):
        citations.check_link(citing, "](report.md#other)", contains)
    with pytest.raises(citations.DocumentEvidenceFailure, match="link"):
        citations.check_link([*citing, *citing], link, contains, unique=True)


def test_the_two_failure_classes_are_distinct_but_share_a_catchable_base():
    assert not issubclass(citations.TypedEvidenceMissing, citations.DocumentEvidenceFailure)
    assert not issubclass(citations.DocumentEvidenceFailure, citations.TypedEvidenceMissing)
    assert issubclass(citations.TypedEvidenceMissing, ValueError)
    assert issubclass(citations.DocumentEvidenceFailure, citations.CitationError)
