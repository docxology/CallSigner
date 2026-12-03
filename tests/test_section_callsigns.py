"""Check the authored heading inventory, exact envelopes, and edition links."""

import runpy
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import pytest
from callsigner import RegistryError, decode

ROOT = Path(__file__).resolve().parents[1]
TOOLS = runpy.run_path(str(ROOT / "scripts/section_callsigns.py"))
FIXTURE = ROOT / "examples/heading-index"
FORMS = json.loads((FIXTURE / "heading-forms.json").read_bytes())["headings"]
REPLAY = runpy.run_path(str(FIXTURE / "replay.py"))


def test_all_authored_headings_and_exact_envelopes_match():
    built = REPLAY["build_fixture"]()
    assert built == {name: (FIXTURE / name).read_bytes() for name in built}
    manifest, graph = REPLAY["load_selected_fixture"]()
    headings = manifest["headings"]
    forms = json.loads(built[REPLAY["FORMS"]])
    assert forms["heading_index_sha256"] == sha256(built[REPLAY["MANIFEST"]]).hexdigest()
    assert forms["headings"].keys() == headings.keys()
    assert sorted(form["number"] for form in forms["headings"].values()) == list(TOOLS["heading_numbers"]().values())
    assert len({form["emoji_prefix"] for form in forms["headings"].values()}) == 59
    assert forms["headings"]["ABSTRACT"]["emoji_prefix"] == forms["headings"]["CITING"]["emoji_prefix"] == "⚓🔑"
    assert Counter(heading["level"] for heading in headings.values()) == {1: 18, 2: 50}
    assert {record["source"] for record in headings.values()} == {
        f"manuscript/{item.name}" for item in TOOLS["HEADINGS"]
    }
    for callsign, entry in headings.items():
        form = forms["headings"][callsign]
        assert form["envelopes"]["b"] == entry["envelope"]
        assert form["emoji_prefix"] == form["envelopes"]["e"].split(":")[4][:2]
        assert TOOLS["base32_preview"](form) == entry["envelope"].split(":")[4][:4]
        reference = decode(entry["envelope"])
        for surface, envelope in form["envelopes"].items():
            decoded = decode(envelope)
            assert decoded.surface == surface
            assert (decoded.namespace, decoded.epoch, decoded.value) == (
                reference.namespace, reference.epoch, reference.value,
            )
            assert REPLAY["resolve_in_fixture"](envelope, manifest, graph) == {
                "callsign": callsign, "kind": "document", **entry,
            }
        if entry["level"] == 2:
            chapter = headings[entry["parent"]]
            assert chapter["level"] == 1 and chapter["source"] == entry["source"]
            assert entry["canonical_id"] == REPLAY["fixture_identity"](
                f'{entry["source"]}#{entry["anchor"]}'
            )
        else:
            assert entry["parent"] is None
            assert entry["canonical_id"] == REPLAY["fixture_identity"](entry["source"])
    project = REPLAY["resolve"](manifest["project"]["envelope"])
    assert project["kind"] == "project" and set(project["members"]) == set(headings)
    assert len(graph.records) == 69
    info = headings["INFO"]
    assert info["envelope"] == "cs1:manuscript:1:b:c345a4qhxihgikggc9nug91gre:6tg0ra"
    assert info["canonical_id"] == "01a1f640-bc00-75a8-be4c-de2a61e25792"
    leak = headings["LEAK"]
    assert leak["envelope"] == "cs1:manuscript:1:b:whytob9idbxp7fewzh57hohmay:zchqv7"
    assert leak["canonical_id"] == "01a1f640-bc00-7950-8b2e-c2e7c1dcd9c8" and leak["parent"] == "INFO"
    with pytest.raises(RegistryError):
        REPLAY["resolve"]("LEAK")


def test_heading_catalog_order_matches_the_rendered_sections():
    renderer = runpy.run_path(str(ROOT / "scripts/render_manuscript.py"))
    standalone = {
        "08_supplement_workshop.md", "08_supplement_archive.md", "08_supplement_seedbank.md",
    }
    assert [spec.name for spec in TOOLS["HEADINGS"]] == [
        name for name in renderer["SECTIONS"] if name not in standalone
    ]
    assert TOOLS["CATALOG"][-1].callsign == "REFERENCES"


def test_apply_changes_only_authored_heading_lines(tmp_path):
    manuscript = tmp_path / "manuscript"
    manuscript.mkdir()
    tail = b"\n\nBody keeps its bytes.\n\n~~~md\n## A literal example\n~~~\n\n"
    previous = {}
    for chapter in TOOLS["HEADINGS"]:
        path = manuscript / chapter.name
        specs = [spec for spec in TOOLS["CATALOG"] if spec.name == chapter.name]
        data = tail.join(f"{'#' * spec.level} {spec.previous}".encode() for spec in specs)
        previous[path] = data + tail
        path.write_bytes(previous[path])
    unwanted = manuscript / "03_information.md"
    unwanted.write_bytes(previous[unwanted] + b"## An undeclared authored subsection\n")
    with pytest.raises(ValueError, match="different authored heading inventory"):
        TOOLS["reconcile_headings"](tmp_path, apply=True, forms=FORMS)
    for path, text in previous.items():
        if path != unwanted:
            assert path.read_bytes() == text
    unwanted.write_bytes(previous[unwanted])
    TOOLS["reconcile_headings"](tmp_path, apply=True, forms=FORMS)
    TOOLS["reconcile_headings"](tmp_path, forms=FORMS)
    for chapter in TOOLS["HEADINGS"]:
        path = manuscript / chapter.name
        specs = [spec for spec in TOOLS["CATALOG"] if spec.name == chapter.name]
        expected = tail.join(
            TOOLS["display_heading"](spec, TOOLS["heading_label"](spec, FORMS[spec.callsign])).encode("utf-8")
            for spec in specs
        )
        assert path.read_bytes() == expected + tail


def test_portable_crosswalk_keeps_anchors_hierarchy_and_exact_downloads(tmp_path):
    (tmp_path / "assets").mkdir()
    edition = tmp_path / "index.html"
    start = '<html><body><nav id="TOC"></nav><main>'
    headings = [
        f'<h{item.level} id="{item.anchor}">{item.previous} '
        f'<code>({TOOLS["heading_label"](item, FORMS[item.callsign])})</code></h{item.level}>'
        for item in TOOLS["CATALOG"]
    ]
    end = "</main></body></html>"
    edition.write_text(start + "\n".join(headings[1:]) + end)
    with pytest.raises(ValueError, match="lost heading index targets"):
        TOOLS["publish_web_index"](ROOT, tmp_path)
    edition.write_text(start + "\n".join([headings[0], *headings]) + end)
    with pytest.raises(ValueError, match="emitted duplicates"):
        TOOLS["publish_web_index"](ROOT, tmp_path)
    edition.write_text(start + "\n".join([headings[1], headings[0], *headings[2:]]) + end)
    with pytest.raises(ValueError, match="heading order differs"):
        TOOLS["publish_web_index"](ROOT, tmp_path)
    edition.write_text(start + "\n".join(headings) + end)
    summary = TOOLS["publish_web_index"](ROOT, tmp_path)
    assert summary["sections"] == 68 and summary["index"] == "heading-index.html"
    assert (summary["major_sections"], summary["subsections"]) == (18, 50)
    assert 'href="heading-index.html"' in edition.read_text()
    assert 'href="heading-index.html#heading-leak"' in edition.read_text()
    assert edition.read_text().count('class="heading-form"') == 68
    assert "<code>(LEAK/whyt)</code>" in edition.read_text()
    assert 'class="heading-reading-number">07.04</span>' in edition.read_text()
    assert 'class="heading-emoji" aria-hidden="true">🎈🌻</span>' in edition.read_text()
    assert summary["forms_sha256"] == sha256((FIXTURE / "heading-forms.json").read_bytes()).hexdigest()
    assert '<tr id="heading-leak"' in (tmp_path / "heading-index.html").read_text()
    assert summary["reading_demo"]["page"] == "reading-demo.html"
    assert 'id="query-envelope"' in (tmp_path / "reading-demo.html").read_text()
    for asset in ("reading-portfolio.json", "reading-portfolio.png"):
        assert (tmp_path / "assets" / asset).read_bytes() == (FIXTURE / asset).read_bytes()
    index = (tmp_path / "heading-index.html").read_text()
    assert 'href="index.html#information-representation-and-side-information"' in index
    assert 'href="index.html#measuring-the-disclosure-of-a-lookup-report"' in index
    assert 'data-callsign="LEAK" data-level="2" data-parent="INFO"' in index
    assert '<small class="heading-parent">In <a href="index.html#information-' in index
    assert "cs1:manuscript:1:b:whytob9idbxp7fewzh57hohmay:zchqv7" in index
    assert index.count('<summary>Voice and emoji</summary>') == 68
    assert 'data-surface="e">cs1:manuscript:1:e:🎈🌻' in index
    for name, output in TOOLS["DOWNLOADS"].items():
        assert (tmp_path / "assets" / output).read_bytes() == (FIXTURE / name).read_bytes()



def test_reading_comparison_replays_all_three_surfaces_and_binds_png():
    lesson = runpy.run_path(str(FIXTURE / "reading_demo.py"))
    exact = lesson["artifacts"]()
    assert exact == {name: (FIXTURE / name).read_bytes() for name in exact}
    report = json.loads(exact["reading-portfolio.json"])
    assert sha256(exact["reading-portfolio.png"]).hexdigest() == report["png"]["sha256"]
    learned = json.loads(exact["reading-surfaces.json"])
    statuses = [
        ["typed", "typed", "typed"],
        ["typed", "registry-only", "absent"],
        ["out-of-scope"] * 3,
    ]
    for row, expected in zip(report["rows"], statuses, strict=True):
        assert [cell["status"] for cell in row["cells"]] == expected
        for envelope in learned[row["label"]]["envelopes"].values():
            replay = json.loads(lesson["compare"](envelope).metadata)
            assert replay["rows"][0]["cells"] == row["cells"]
