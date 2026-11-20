"""Check the exact authored-section fixture and its edition links."""

import json
import runpy
from pathlib import Path

import pytest
from callsigner import RegistryError

ROOT = Path(__file__).resolve().parents[1]
TOOLS = runpy.run_path(str(ROOT / "scripts/section_callsigns.py"))
FIXTURE = ROOT / "examples/heading-index"
REPLAY = runpy.run_path(str(FIXTURE / "replay.py"))


def test_all_authored_sections_and_exact_envelopes_match():
    built = REPLAY["build_fixture"]()
    assert built == {name: (FIXTURE / name).read_bytes() for name in built}
    manifest = json.loads(built["heading-index.json"])
    headings = manifest["headings"]
    assert len(headings) == 16
    assert {record["source"] for record in headings.values()} == {
        f"manuscript/{item.name}" for item in TOOLS["HEADINGS"]
    }
    for callsign, entry in headings.items():
        assert REPLAY["resolve"](entry["envelope"]) == {
            "callsign": callsign, "kind": "document", **entry,
        }
    project = REPLAY["resolve"](manifest["project"]["envelope"])
    assert project["kind"] == "project" and set(project["members"]) == set(headings)
    info = headings["INFO"]
    assert info["envelope"] == "cs1:manuscript:1:b:c345a4qhxihgikggc9nug91gre:6tg0ra"
    assert info["canonical_id"] == "01a1f640-bc00-75a8-be4c-de2a61e25792"
    with pytest.raises(RegistryError):
        REPLAY["resolve"]("INFO")


def test_apply_keeps_special_headings_and_rest_of_each_file(tmp_path):
    manuscript = tmp_path / "manuscript"
    manuscript.mkdir()
    tail = b"\n\nBody keeps its bytes.\n"
    for spec in TOOLS["HEADINGS"]:
        (manuscript / spec.name).write_bytes(f"# {spec.previous}".encode() + tail)
    TOOLS["reconcile_headings"](tmp_path, apply=True)
    TOOLS["reconcile_headings"](tmp_path)
    for spec in TOOLS["HEADINGS"]:
        heading = TOOLS["display_heading"](spec).encode("utf-8")
        assert (manuscript / spec.name).read_bytes() == heading + tail
    assert (manuscript / "99_references.md").read_bytes() == b"# References" + tail
    assert (manuscript / "00_graphical_abstract.md").read_bytes() == b"# Graphical abstract" + tail


def test_portable_crosswalk_keeps_anchors_and_exact_downloads(tmp_path):
    (tmp_path / "assets").mkdir()
    edition = tmp_path / "index.html"
    start = '<html><body><nav id="TOC"></nav><main>'
    headings = [f'<h1 id="{item.anchor}">{item.previous}</h1>' for item in TOOLS["HEADINGS"]]
    end = "</main></body></html>"
    edition.write_text(start + "\n".join(headings[1:]) + end)
    with pytest.raises(ValueError, match="lost heading index targets"):
        TOOLS["publish_web_index"](ROOT, tmp_path)
    edition.write_text(start + "\n".join([headings[0], *headings]) + end)
    with pytest.raises(ValueError, match="emitted duplicates"):
        TOOLS["publish_web_index"](ROOT, tmp_path)
    edition.write_text(start + "\n".join(headings) + end)
    summary = TOOLS["publish_web_index"](ROOT, tmp_path)
    assert summary["sections"] == 16 and summary["index"] == "heading-index.html"
    assert 'href="heading-index.html"' in edition.read_text()
    index = (tmp_path / "heading-index.html").read_text()
    assert 'href="index.html#information-representation-and-side-information"' in index
    assert "cs1:manuscript:1:b:c345a4qhxihgikggc9nug91gre:6tg0ra" in index
    for name, output in TOOLS["DOWNLOADS"].items():
        assert (tmp_path / "assets" / output).read_bytes() == (FIXTURE / name).read_bytes()
