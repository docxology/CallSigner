"""Independent source preflight tests; native rendering is a separate build gate."""

from __future__ import annotations

from datetime import date
import importlib.util
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

import pytest


ROOT = Path(__file__).resolve().parents[1]
SVG_NS = "{http://www.w3.org/2000/svg}"
SPEC = importlib.util.spec_from_file_location("callsigner_manuscript_build", ROOT / "scripts/render_manuscript.py")
assert SPEC is not None and SPEC.loader is not None
RENDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RENDER)


def manuscript_copy(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    shutil.copytree(ROOT / "manuscript", project / "manuscript")
    return project


def test_committed_manuscript_preflight_is_complete() -> None:
    result = RENDER.check_sources(ROOT)
    assert result["sections"] == len(RENDER.SECTIONS)
    assert result["bibliography_entries"] >= 8
    metadata = json.loads((ROOT / "manuscript/config.yaml").read_bytes())
    publication = metadata["publication"]
    if "doi" in publication:
        doi = publication["doi"]
        assert result["cover_doi"] == {"name": doi, "label": doi, "url": "https://doi.org/" + doi}
    else:
        assert result["cover_doi"] == {"name": None, "label": publication.get("doi_status", "Not assigned"), "url": None}
    assert metadata["paper"]["title"] == "Portable Record References with CallSigner"
    assert metadata["paper"]["subtitle"] == "Offline lookup and comparison across pinned project snapshots"
    assert metadata["authors"][0]["name"] == "Daniel Ari Friedman"
    figure_sources = {path.stem for path in (ROOT / "docs/figures").glob("*.svg")}
    assert figure_sources == {Path(name).stem for name in result["numbering"]["assets"]} | {"cover"}
    assert result["numbering"]["labels"]
    assert set(result["source_hashes"]) == {
        "manuscript/" + name for name in (*RENDER.SECTIONS, "config.yaml", "preamble.md", "references.bib")
    } | set(result["numbering"]["assets"]) | {RENDER.COVER_ASSET} | RENDER.CANONICAL_PORTFOLIO_IMAGES
    assert RENDER.COVER_ASSET not in result["numbering"]["assets"]
    assert RENDER.CANONICAL_PORTFOLIO_IMAGES.isdisjoint(result["numbering"]["assets"])
    for source in RENDER.CANONICAL_PORTFOLIO_IMAGES:
        label = f"fig:{Path(source).stem}"
        assert result["numbering"]["labels"][label]["asset"] == source.removesuffix(".png") + "-presentation.png"
    assert result["numbering"]["labels"][RENDER.GRAPHICAL_ABSTRACT_LABEL]["number"] == "1"
    assert [(plate["label"], plate["number"]) for plate in result["frontmatter"]] == [
        ("fig:graphical-abstract", "1"),
        ("fig:graphical-handoff", "2"),
        ("fig:graphical-verification", "3"),
    ]
    start = RENDER.SECTIONS.index("07_discussion.md")
    assert RENDER.SECTIONS[start:start + 4] == (
        "07_discussion.md", "00_graphical_case.md", "04_project_case.md", "08_supplement.md",
    )
    assert result["numbering"]["labels"]["fig:graphical-field-copy"]["section"] == "04_portfolios.md"
    assert int(result["numbering"]["labels"]["fig:graphical-case"]["number"]) > 3
    assert RENDER.WEB_OPENING_IDS == ("paper-cover", "paper-frontmatter-1", "paper-frontmatter-2", "paper-frontmatter-3", "TOC")


def test_manuscript_artwork_uses_shared_ink_and_labeled_svg_sources() -> None:
    for path in sorted((ROOT / "docs/figures").glob("*.svg")):
        assert "#172639" in path.read_text().lower(), path.name
        svg = ET.parse(path).getroot()
        assert svg.attrib["role"] == "img"
        title, description = (svg.find(SVG_NS + tag) for tag in ("title", "desc"))
        assert title is not None and (title.text or "").strip()
        assert description is not None and (description.text or "").strip()
        assert svg.attrib["aria-labelledby"].split() == [title.attrib["id"], description.attrib["id"]]
        ids = [element.attrib["id"] for element in svg.iter() if "id" in element.attrib]
        assert len(ids) == len(set(ids)), path.name
        for element in svg.iter():
            for attr in ("href", "{http://www.w3.org/1999/xlink}href"):
                if attr in element.attrib:
                    assert element.attrib[attr].startswith("#") and element.attrib[attr][1:] in ids, path.name


def artwork_labels(name: str) -> dict[str, str | None]:
    figure = ET.parse(ROOT / "docs/figures" / f"{name}.svg")
    return {node.attrib["id"]: node.text for node in figure.iter(SVG_NS + "text") if "id" in node.attrib}


def baseline_vector() -> dict:
    vectors = json.loads((ROOT / "vectors/codec-v1.json").read_bytes())
    return next(case for case in vectors["cases"] if case["name"] == "baseline")


def test_handoff_plate_shows_the_generic_lookup_recipe() -> None:
    labels = artwork_labels("graphical-handoff")
    assert labels["handoff-command-resolve"] == "callsigner project resolve \\"
    assert labels["handoff-command-envelope"] == "<complete envelope> \\"
    assert labels["handoff-command-registry"] == "--registry <registry.json> --sha256 <expected canonical digest> \\"
    assert labels["handoff-command-graph"] == "--graph <graph.json> --graph-sha256 <expected canonical digest> \\"
    assert labels["handoff-command-at"] == "--at <YYYY-MM-DDTHH:MM:SSZ>"
    assert labels["handoff-registry-title"] == "REGISTRY SNAPSHOT"
    assert labels["handoff-registry-scope"] == "Scope: namespace + epoch."
    assert labels["handoff-graph-title"] == "PROJECT GRAPH"
    assert labels["handoff-graph-binding"] == "Binds exactly one registry digest."
    assert labels["handoff-trust-channel"] == "1. Obtain both expected digests through a trusted channel independent of the files."
    assert labels["handoff-trust-hashes"] == "2. Raw-file hashes can differ from canonical pins."
    assert labels["handoff-trust-time"] == "3. The stated UTC instant reproduces freshness."
    assert labels["handoff-trust-seed"] == "4. The secret seed stays with the issuer."
    assert labels["handoff-trust-sender"] == "5. The application checks senders separately."
    assert labels["handoff-result-title"] == "RESULT SHAPES"
    assert labels["handoff-result-hit"] == "Registry hit → UUID + callsign. Typed hit → kind, title, relations"
    assert labels["handoff-result-miss"] == "(plus direct members for a project). Misses and wrong scopes are ordinary outcomes."
    figure = ET.parse(ROOT / "docs/figures/graphical-handoff.svg")
    description = figure.findtext(SVG_NS + "desc") or ""
    assert "harbor" not in description.lower()


def test_field_copy_plate_agrees_with_checked_harbor_rosters() -> None:
    fixture = json.loads((ROOT / "examples/project/codes.json").read_bytes())
    graph = json.loads((ROOT / "examples/project/graph.json").read_bytes())
    titles = {record["canonical_id"]: record["title"] for record in graph["records"]}
    replay = json.loads((ROOT / "examples/portfolios/results.json").read_bytes())["portfolios"]
    labels = artwork_labels("graphical-field-copy")
    assert labels["field-copy-variant"] == "Field paired copy"
    for view, bundle in (("full", "full"), ("field", "paired")):
        count = replay[view]["bundles"][bundle]["registry_entries"]
        assert labels[f"{view}-record-count"] == f'{len(replay[view]["visible_records"])} records'
        assert labels[f"{view}-binding-count"] == f"{count} registry entries"
    retained = set(replay["field"]["visible_records"])
    omitted = set(replay["full"]["visible_records"]) - retained
    for prefix, callsigns in (("node", retained), ("excluded", omitted)):
        for callsign in callsigns:
            identity = fixture["codes"][callsign]["canonical_id"]
            assert labels[f"{prefix}-{callsign.lower()}"] == titles[identity]
    figure = ET.parse(ROOT / "docs/figures/graphical-field-copy.svg")
    edges = {
        (node.attrib["data-from"], node.attrib["data-relation"], node.attrib["data-to"])
        for node in figure.iter(SVG_NS + "g") if "data-relation" in node.attrib
    }
    assert edges == {tuple(edge) for edge in replay["field"]["edges"] if edge[1] != "contains"}


def test_schematic_verification_grid_and_checked_harbor_citation_plate() -> None:
    fixture = json.loads((ROOT / "examples/project/codes.json").read_bytes())
    comparison = artwork_labels("graphical-verification")
    assert comparison["matrix-schematic-marker"] == "ILLUSTRATIVE GRID — NOT MEASURED DATA"
    assert comparison["matrix-constant-note"] == "Same envelopes and one UTC instant across every column."
    assert comparison["matrix-export-note"] == "Export metadata records counts, pins, and the exact PNG digest."
    assert comparison["matrix-legend-out-of-scope"] == "out-of-scope: namespace/epoch differs"
    assert comparison["matrix-legend-absent"] == "absent: no binding in this registry"
    assert comparison["matrix-legend-registry-only"] == "registry-only: graph lacks the record"
    assert comparison["matrix-legend-typed"] == "typed: registry and graph resolve"
    assert [comparison[f"matrix-column-{column}"] for column in range(1, 6)] == [f"PAIR {column}" for column in range(1, 6)]
    assert [comparison[f"matrix-row-{row}"] for row in range(1, 5)] == ["CODE ONE", "CODE TWO", "CODE THREE", "CODE FOUR"]
    statuses = {comparison[f"matrix-cell-{row}-{column}"] for row in range(1, 5) for column in range(1, 6)}
    assert statuses == {"typed", "registry-only", "absent", "out-of-scope"}
    assert comparison["matrix-cell-1-1"] == "typed"
    assert comparison["matrix-cell-4-1"] == "out-of-scope"

    citation = json.loads((ROOT / "examples/project/citation-evidence.json").read_bytes())["citation"]
    harbor = artwork_labels("graphical-case")
    assert f'{harbor["citation-quotation-start"]} {harbor["citation-quotation-end"]}' == citation["quotation"]
    assert harbor["citing-envelope"] == fixture["codes"][citation["citing"]["callsign"]]["surfaces"]["b"]
    assert harbor["cited-envelope"] == citation["source"]["envelope"]
    assert harbor["citing-revision"] == "SHA-256  " + citation["citing"]["sha256"]
    assert harbor["source-revision"] == "SHA-256  " + citation["source"]["sha256"]


def test_cover_overview_and_opening_links_identify_worked_examples() -> None:
    data = json.loads((ROOT / "examples/heading-index/heading-index.json").read_bytes())
    leak = data["headings"]["LEAK"]
    example = {"callsign": "LEAK", "anchor": leak["anchor"], "envelope": leak["envelope"], "parent": "INFO"}
    assert RENDER.cover_example(data) == example
    links = RENDER.cover_example_html(example)
    assert re.findall(r'href="([^"]+)"', links) == [
        "#graphical-abstract", "#what-to-send-for-offline-lookup", "#portfolio-comparison-and-export", "#TOC", "assets/paper-cover.png",
        "#worked-example-harbor-access-survey", "#supplement-workshop", "#supplement-archive",
        "#supplement-seedbank", "reading-demo.html", "heading-index.html", "#" + leak["anchor"],
    ]
    assert "Harbor Access Survey" in links and "Try a heading lookup" in links


def test_cover_and_abstract_present_the_public_conformance_specimen() -> None:
    baseline = baseline_vector()
    namespace, epoch = baseline["namespace"], baseline["epoch"]
    payloads = baseline["payloads"]
    envelope = baseline["codes"]["b"]
    cover = artwork_labels("cover")
    expected_cover = {
        "cover-package-purpose": "Python library and CLI for offline record lookup",
        "cover-derive": "derive", "cover-derive-inputs": "32-byte secret seed · UUIDv7 · namespace · epoch",
        "cover-derive-method": "HMAC-SHA-256 → first 128 bits → encode with a public checksum",
        "cover-envelope-format": "cs1:<namespace>:<epoch>:<surface>:<payload>:<checksum>",
        "cover-decode": "decode", "cover-expand": "expand", "cover-project-resolve": "project resolve",
        "cover-portfolio-export": "portfolio export", "cover-portfolio-verify": "portfolio verify", "cover-verify": "verify",
        "cover-specimen-eyebrow": f"PUBLIC CONFORMANCE SPECIMEN · NAMESPACE {namespace} · EPOCH {epoch}",
        "cover-surface-value": baseline["value_hex"],
        "cover-surface-proquint": f"v · proquint · {len(payloads['v'])}-character payload",
        "cover-surface-zbase32": f"b · z-base-32 · {len(payloads['b'])}-character payload",
        "cover-surface-emoji16": f"e · emoji16-v1 · {len(payloads['e'])}-code-point payload",
        "cover-surfaces-footnote": "One 128-bit value, three reversible surfaces. The public checksum detects transcription damage; it is not a MAC.",
    }
    assert {label: cover[label] for label in expected_cover} == expected_cover
    abstract = artwork_labels("graphical-abstract")
    assert abstract == {
        "abstract-envelope": envelope,
        "abstract-issue-inputs": f"32-byte seed · UUIDv7 {baseline['canonical_id']} · namespace {namespace} · epoch {epoch}",
        "abstract-issue-method": "HMAC-SHA-256 · first 128 bits · reserved values rejected",
        "abstract-code-scope": f"{namespace} / epoch {epoch}",
        "abstract-code-surface": "b · z-base-32",
        "abstract-code-checksum": envelope.rsplit(":", 1)[1],
        "abstract-code-value": payloads["b"],
        "abstract-code-hex": baseline["value_hex"],
        "abstract-expand-inputs": "Inputs: code + registry file + expected canonical SHA-256 + UTC instant",
        "abstract-expand-output": "Output shape: UUID + callsign + tags",
        "abstract-expand-miss": "A miss stops at the code.",
        "abstract-resolve-inputs": "Inputs: add the graph + its expected digest",
        "abstract-resolve-output": "Output shape: record kind + title + typed relations (project members for projects)",
        "abstract-resolve-miss": "A graph miss still leaves the registry binding.",
        "abstract-assurance-one": "Decode proves syntax and checksum. Membership proves local snapshot facts.",
        "abstract-assurance-two": "Neither proves publisher identity or authenticates a speaker.",
    }


def test_draft_edition_date_defaults_to_utc_day_and_can_be_replayed() -> None:
    today = date(2026, 12, 3)
    assert RENDER.resolve_edition_date("auto", None, today) == {
        "value": "2026-12-03", "source": "utc-render-day",
    }
    assert RENDER.resolve_edition_date("auto", None, date(2026, 12, 4))["value"] == "2026-12-04"
    assert RENDER.resolve_edition_date("auto", "2026-12-02", today) == {
        "value": "2026-12-02", "source": "override",
    }
    assert RENDER.resolve_edition_date("2026-11-29", None, today) == {
        "value": "2026-11-29", "source": "configuration",
    }
    with pytest.raises(RENDER.BuildError, match="only when paper.date is auto"):
        RENDER.resolve_edition_date("2026-11-29", "2026-12-02", today)
    with pytest.raises(RENDER.BuildError, match="calendar date"):
        RENDER.resolve_edition_date("auto", "2026-02-29", today)


def test_published_edition_requires_a_fixed_calendar_date(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    path = project / "manuscript/config.yaml"
    config = json.loads(path.read_text())
    config["publication"]["release_status"] = "published"
    config["paper"]["date"] = "auto"
    path.write_text(json.dumps(config))
    with pytest.raises(RENDER.BuildError, match="published edition must pin paper.date"):
        RENDER.check_sources(project)
    config["paper"]["date"] = "2026-12-03"
    path.write_text(json.dumps(config))
    assert RENDER.check_sources(project)["edition_date_setting"] == "2026-12-03"


def test_supplement_names_match_replay_receipts() -> None:
    for case in ("workshop", "archive"):
        case_dir = ROOT / "examples/case_portfolios" / case
        receipt = json.loads((case_dir / "receipt.json").read_bytes())
        assert f'`({receipt["project_label"]})`' in (
            ROOT / "manuscript" / f"08_supplement_{case}.md"
        ).read_text(encoding="utf-8")


@pytest.mark.parametrize(("patch", "diagnostic"), [
    ({"frontmatter": []}, "paper.frontmatter"),
    ({"cover": {"image": "../cover.png", "alt": "An illustration."}}, "paper.cover.image"),
    ({"cover": {"image": "figures/cover.png", "alt": "\t"}}, "paper.cover.alt"),
])
def test_opening_metadata_requires_the_local_cover_and_graphical_abstract(tmp_path, patch, diagnostic) -> None:
    project = manuscript_copy(tmp_path)
    path = project / "manuscript/config.yaml"
    config = json.loads(path.read_text())
    config["paper"].update(patch)
    path.write_text(json.dumps(config))
    with pytest.raises(RENDER.BuildError, match=diagnostic):
        RENDER.check_sources(project)


def test_graphical_abstract_refuses_body_content_on_the_opening_plate(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    path = project / "manuscript" / RENDER.GRAPHICAL_ABSTRACT
    path.write_text(path.read_text() + "\nAdditional text outside the caption.\n")
    with pytest.raises(RENDER.BuildError, match="graphical abstract must contain"):
        RENDER.check_sources(project)


def test_frontmatter_rejects_reordered_plates(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    path = project / "manuscript/config.yaml"
    config = json.loads(path.read_text())
    config["paper"]["frontmatter"].reverse()
    path.write_text(json.dumps(config))
    with pytest.raises(RENDER.BuildError, match="paper.frontmatter.*in order"):
        RENDER.check_sources(project)


def test_cover_art_requires_a_bounded_png_input(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    path = project / RENDER.COVER_ASSET
    path.write_bytes(b"\x89PNG\r\n\x1a\n")
    with pytest.raises(RENDER.BuildError, match="invalid PNG header: cover"):
        RENDER.check_sources(project)


@pytest.mark.parametrize(("addition", "diagnostic"), [
    ("See [@def:missing-contract].", "unknown numbered manuscript reference"),
    ("::: {.remark #def:witness}\nMismatch.\n:::", "invalid numbered formalism"),
    ("$$x=1$$ {#eq:witness}\n\n$$x=2$$ {#eq:witness}", "duplicate numbered manuscript label"),
    ("![Untracked image.](../output/figures/missing.png){#fig:witness}", "figure inventory differs"),
])
def test_numbered_inputs_fail_when_their_structure_is_invalid(tmp_path, addition, diagnostic) -> None:
    section = f"# Numbering\n\n{addition}\n"
    with pytest.raises(RENDER.BuildError, match=diagnostic):
        RENDER.numbering_inventory({"01_numbering.md": section}, tmp_path)


def test_literal_examples_are_not_counted_as_numbering(tmp_path) -> None:
    section = '''# Numbering

```markdown
$$x=2$$ {#eq:literal}
[@eq:absent]
```

The syntax `[@def:example]` is literal.
'''
    numbered, cited = RENDER.numbering_inventory({"01_numbering.md": section}, tmp_path)
    assert not numbered["labels"]
    assert not cited


def test_numbered_figure_uses_caption_and_image_within_the_target(tmp_path) -> None:
    section = RENDER.SECTIONS[0]
    label = "fig:witness"
    numbering = {
        "labels": {label: {"section": section, "number": "1", "asset": "manuscript/figures/witness.png"}},
        "references": {name: [label] if name == section else [] for name in RENDER.SECTIONS},
    }
    html = '''<a href="#fig:witness">1</a>
<figure id="fig:witness">
<a href="../figures/witness.png"><img src="../figures/witness.png" alt="Description">
<span>Open full-size figure</span></a>
<figcaption>Figure 1: Witness.</figcaption>
</figure>'''
    (tmp_path / "index.html").write_text(html)
    for name in RENDER.SECTIONS:
        (tmp_path / f"manuscript__{Path(name).stem}.html").write_text(html if name == section else "<p>Other section</p>")
    assert RENDER.html_numbering(tmp_path, numbering) == {label: "1"}
    (tmp_path / "index.html").write_text(html.replace("Figure 1:", "Figure 2:"))
    with pytest.raises(RENDER.BuildError, match="target renders the wrong number"):
        RENDER.html_numbering(tmp_path, numbering)


@pytest.mark.parametrize("opening,closing", [
    ('<table id="tbl:witness">', '</table>'),
    ('<div id="tbl:witness"><div class="table-scroll"><table>', '</table></div></div>'),
])
def test_numbered_table_uses_its_rendered_caption(tmp_path: Path, opening: str, closing: str) -> None:
    section = RENDER.SECTIONS[0]
    label = "tbl:witness"
    numbering = {
        "labels": {label: {"section": section, "number": "1"}},
        "references": {name: [] for name in RENDER.SECTIONS},
    }
    html = f'{opening}<caption>Table 1: Witness.</caption>{closing}'
    for name in RENDER.SECTIONS:
        path = tmp_path / f"manuscript__{Path(name).stem}.html"
        path.write_text(html if name == section else "<p>Other section</p>")
    combined = tmp_path / "index.html"
    combined.write_text(html)
    assert RENDER.html_numbering(tmp_path, numbering) == {label: "1"}
    combined.write_text(html.replace("Table 1:", "Table 2:"))
    with pytest.raises(RENDER.BuildError, match="target renders the wrong number"):
        RENDER.html_numbering(tmp_path, numbering)


def test_missing_section_is_a_hard_error(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    (project / "manuscript" / RENDER.SECTIONS[0]).unlink()
    with pytest.raises(RENDER.BuildError, match="missing or unsafe"):
        RENDER.check_sources(project)


@pytest.mark.parametrize("token", ["{{UNRESOLVED}}", "<<case.value|word>>", "[[FIG:missing]]", "TODO"])
def test_unresolved_content_is_a_hard_error(tmp_path: Path, token: str) -> None:
    project = manuscript_copy(tmp_path)
    path = project / "manuscript" / RENDER.SECTIONS[0]
    path.write_text(path.read_text() + "\n" + token + "\n")
    with pytest.raises(RENDER.BuildError, match="unresolved"):
        RENDER.check_sources(project)


def test_missing_citation_is_not_silently_rendered(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    path = project / "manuscript" / RENDER.SECTIONS[0]
    path.write_text(path.read_text() + "\nSee [@invented-reference].\n")
    with pytest.raises(RENDER.BuildError, match="unknown manuscript citation"):
        RENDER.check_sources(project)


def test_remote_figure_is_not_an_offline_build_input(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    path = project / "manuscript" / RENDER.SECTIONS[0]
    path.write_text(path.read_text() + "\n![figure](https://example.invalid/image.png)\n")
    with pytest.raises(RENDER.BuildError, match="remote manuscript image"):
        RENDER.check_sources(project)


def test_format_truthiness_does_not_enable_unrequested_derivatives(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    path = project / "manuscript/config.yaml"
    config = json.loads(path.read_text())
    config["render"]["formats"]["slides"] = "false"
    path.write_text(json.dumps(config))
    with pytest.raises(RENDER.BuildError, match="formats"):
        RENDER.check_sources(project)


@pytest.mark.parametrize("feature", ["steganography", "transmission_bookends"])
@pytest.mark.parametrize("value", [True, "false", 0])
def test_unrequested_workflows_are_explicitly_disabled(tmp_path: Path, feature: str, value: object) -> None:
    project = manuscript_copy(tmp_path)
    path = project / "manuscript/config.yaml"
    config = json.loads(path.read_text())
    target = config["steganography"] if feature == "steganography" else config["publication"][feature]
    target["enabled"] = value
    path.write_text(json.dumps(config))
    with pytest.raises(RENDER.BuildError, match="workflow features"):
        RENDER.check_sources(project)


def test_duplicate_bibliography_keys_are_refused(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    path = project / "manuscript/references.bib"
    path.write_text(path.read_text() + "\n@misc{rfc2104, title={Duplicate}}\n")
    with pytest.raises(RENDER.BuildError, match="nonduplicate"):
        RENDER.check_sources(project)


def test_source_symlink_is_not_followed(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    path = project / "manuscript" / RENDER.SECTIONS[0]
    original = tmp_path / "elsewhere.md"
    path.rename(original)
    path.symlink_to(original)
    with pytest.raises(RENDER.BuildError, match="missing or unsafe"):
        RENDER.check_sources(project)


def test_source_validation_parses_the_bytes_it_hashes(tmp_path: Path, monkeypatch) -> None:
    project = manuscript_copy(tmp_path)
    source = project / "manuscript/01_scope.md"
    data = source.read_bytes()
    read = RENDER.read_input_bytes

    def read_then_edit(path, limit):
        payload = read(path, limit)
        if path == source:
            source.write_bytes(b"different bytes")
        return payload

    monkeypatch.setattr(RENDER, "read_input_bytes", read_then_edit)
    preflight = RENDER.check_sources(project)
    assert preflight["source_hashes"]["manuscript/01_scope.md"] == hashlib.sha256(data).hexdigest()


@pytest.mark.skipif(shutil.which("git") is None, reason="git builds the fixture checkout")
def test_clean_commit_requires_the_selected_checkout_root(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True)
    nested = tmp_path / "template"
    nested.mkdir()
    with pytest.raises(RENDER.BuildError, match="root of its own Git worktree"):
        RENDER.clean_commit(nested, None, "template")


@pytest.mark.parametrize("payload", [
    b'{"source_commit":"' + b"a" * 40 + b'","tests":NaN}',
    b'{"source_commit":"' + b"a" * 40 + b'","tests":1e999}',
    b'{"source_commit":' + b"1" * 40 + b'}',
    b'{"source_commit":"a","source_commit":"b"}',
    b"\xff",
])
def test_invalid_evidence_is_not_imported(tmp_path: Path, payload: bytes) -> None:
    path = tmp_path / "evidence.json"
    path.write_bytes(payload)
    with pytest.raises(RENDER.BuildError):
        RENDER.validate_report(path)


def test_stale_report_source_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "evidence.json"
    path.write_text(json.dumps({"source_commit": "a" * 40, "tests": {"status": "passed"}}))
    with pytest.raises(RENDER.BuildError, match="source_commit differs"):
        RENDER.validate_report(path, "b" * 40)


def test_oversized_report_is_rejected_before_parse(tmp_path: Path) -> None:
    path = tmp_path / "evidence.json"
    path.write_bytes(b" " * (RENDER.MAX_REPORT_BYTES + 1))
    with pytest.raises(RENDER.BuildError, match="bounded ordinary"):
        RENDER.validate_report(path)


def test_absent_report_is_explicit_in_evidence_appendix(tmp_path: Path) -> None:
    path = tmp_path / "appendix.md"
    assert RENDER.evidence_appendix(path, None) is None
    assert "No measured execution report was supplied" in path.read_text()


def test_report_import_is_bound_to_exact_bytes_and_source(tmp_path: Path) -> None:
    report = tmp_path / "report.json"
    original = json.dumps({"source_commit": "a" * 40, "tests": {"passed": 17}}).encode()
    report.write_bytes(original)
    snapshot = RENDER.validate_report(report, "a" * 40)
    report.write_text(json.dumps({"source_commit": "a" * 40, "tests": {"passed": 23}}))
    appendix = tmp_path / "appendix.md"
    result = RENDER.evidence_appendix(appendix, snapshot)
    assert result == {"sha256": hashlib.sha256(original).hexdigest(), "source_commit": "a" * 40}
    content = appendix.read_text()
    assert "caller-supplied" in content and '"passed": 17' in content


def test_html_asset_check_distinguishes_assets_from_citations() -> None:
    parser = RENDER._ResourceParser()
    parser.feed('<a href="https://www.rfc-editor.org/">source</a><script src="assets/math.js"></script>')
    assert parser.remote == []
    parser.feed('<script src="https://example.invalid/math.js"></script>')
    assert parser.remote == ["script"]


def test_web_presentation_preserves_links_on_combined_and_split_pages(tmp_path: Path) -> None:
    dynamic = RENDER.OFFLINE_CHTML_DYNAMIC_PATH
    legacy_polyfill = '<script src="https://polyfill.io/v3/polyfill.min.js?features=es6"></script>'
    mathjax_loader = '<script src="assets/mathjax-4.0.0/mathjax/tex-chtml.js"></script>'
    citation = '<a href="https://www.rfc-editor.org/">source</a>'
    original = (
        f'<html><head>{legacy_polyfill}'
        f'<script>window.MathJax = {{chtml: {{dynamicPrefix: "{dynamic}"}}}};</script>{mathjax_loader}'
        f'</head><body>CallSigner<a href="#fig:witness">1</a>{citation}</body></html>'
    )
    pages = [tmp_path / "index.html", tmp_path / "manuscript__00_graphical_abstract.html"]
    loader = tmp_path / RENDER.MATHJAX_WEB_PATH / "mathjax/tex-chtml.js"
    loader.parent.mkdir(parents=True)
    loader.write_bytes(b"fixture loader")
    for page in pages:
        page.write_text(original)
    assert RENDER.style_web_edition(tmp_path) == 2
    for page in pages:
        styled = page.read_text()
        assert f'dynamicPrefix: new URL("{dynamic}", document.baseURI).href' in styled
        assert 'href="#fig:witness"' in styled
        assert mathjax_loader in styled and citation in styled
        assert legacy_polyfill not in styled
        assert styled.count(RENDER.WEB_PRESENTATION) == 1
    RENDER.validate_web_edition(pages[0])
    with pytest.raises(RENDER.BuildError, match="unique HTML presentation insertion point"):
        RENDER.style_web_edition(tmp_path)


def test_web_edition_refuses_unexpected_remote_script_on_split_page(tmp_path: Path) -> None:
    combined = tmp_path / "index.html"
    split = tmp_path / "manuscript__01_scope.html"
    dynamic = RENDER.OFFLINE_CHTML_DYNAMIC_PATH
    head = f'<html><head><script>window.MathJax = {{chtml: {{dynamicPrefix: "{dynamic}"}}}};</script>'
    tail = '</head><body>CallSigner</body></html>'
    remote = '<script src="https://polyfill.io/v3/polyfill.min.js?features=es5"></script>'
    combined.write_text(head + tail)
    split.write_text(head + remote + tail)
    RENDER.style_web_edition(tmp_path)
    with pytest.raises(RENDER.BuildError, match="remote render assets: manuscript__01_scope.html"):
        RENDER.validate_web_edition(combined)


def test_web_edition_checks_figure_paths_after_export(tmp_path: Path) -> None:
    html = tmp_path / "web/index.html"
    html.parent.mkdir()
    figures = tmp_path / "figures"
    figures.mkdir()
    figure = figures / "figure with spaces.png"
    figure.write_bytes(b"local figure")
    html.write_text('<title>CallSigner</title><img src="../figures/figure%20with%20spaces.png?revision=1">')
    RENDER.validate_web_edition(html)
    figure.unlink()
    with pytest.raises(RENDER.BuildError, match="missing local render asset"):
        RENDER.validate_web_edition(html)


def test_exported_mathjax_must_match_the_staged_closure(tmp_path: Path) -> None:
    root = tmp_path / RENDER.MATHJAX_WEB_PATH
    loader = root / "mathjax/tex-chtml.js"
    font = root / "newcm/chtml/woff2/font.woff2"
    contents = {loader: b"loader", font: b"font"}
    files = []
    rows = []
    for package, (path, content) in zip(RENDER.OFFLINE_PACKAGES, contents.items(), strict=True):
        path.parent.mkdir(parents=True)
        path.write_bytes(content)
        digest = hashlib.sha256(content).hexdigest()
        files.append({"package": package, "path": path.relative_to(tmp_path).as_posix(), "sha256": digest})
        rows.append((f"{package}/{path.relative_to(root / RENDER.MATHJAX_WEB_PACKAGES[package])}", digest))
    expected = {"packages": RENDER.OFFLINE_PACKAGES, "package_lock_sha256": "a" * 64,
                "bytes": sum(map(len, contents.values())), "files": len(files),
                "closure_sha256": RENDER.offline_closure_digest(rows)}
    manifest = root / "asset-manifest.json"
    document = {"schema_version": "template-local-mathjax-assets-v1", "packages": expected["packages"],
                "package_lock_sha256": expected["package_lock_sha256"], "files": files}
    manifest.write_text(json.dumps(document))
    assert RENDER.verify_offline_assets(tmp_path, expected) == RENDER.sha256(manifest)
    extra = root / "extra.js"
    extra.write_bytes(b"unlisted data")
    with pytest.raises(RENDER.BuildError, match="unlisted asset"):
        RENDER.verify_offline_assets(tmp_path, expected)
    extra.unlink()
    font.write_bytes(b"edit")
    with pytest.raises(RENDER.BuildError, match="asset differs from the manifest"):
        RENDER.verify_offline_assets(tmp_path, expected)
    files[1]["sha256"] = RENDER.sha256(font)
    manifest.write_text(json.dumps(document))
    with pytest.raises(RENDER.BuildError, match="differ from the staged closure"):
        RENDER.verify_offline_assets(tmp_path, expected)


@pytest.mark.parametrize("value", ["", "https://doi.org/10.1000/182", "10.1000/a\nb", 193])
def test_cover_refuses_noncanonical_doi_fields(value) -> None:
    with pytest.raises(RENDER.BuildError, match="publication.doi"):
        RENDER.cover_publication({"doi": value})


@pytest.mark.parametrize("value, status", [(None, "Not assigned"), ("10.1000/182", "")])
def test_cover_doi_is_visible_and_links_only_an_assigned_name(tmp_path: Path, value, status) -> None:
    html = tmp_path / "index.html"
    html.write_text(
        f'<html><head><script>const x = {{dynamicPrefix: "{RENDER.OFFLINE_CHTML_DYNAMIC_PATH}"}};</script>'
        '</head><body><div id="paper-cover"><img src="assets/paper-cover.png"></div></body></html>'
    )
    RENDER.style_web_edition(
        tmp_path, RENDER.cover_publication({"doi": value, "doi_status": status}), edition_date="2026-12-03",
    )
    styled = html.read_text()
    assert 'id="paper-doi"' in styled
    assert '<time datetime="2026-12-03">2026-12-03</time>' in styled
    if value is None:
        assert ">DOI: Not assigned</p>" in styled and "citation_doi" not in styled
    else:
        assert f'href="https://doi.org/{value}">{value}</a>' in styled
        assert f'<meta name="citation_doi" content="{value}">' in styled


def test_output_dotdot_alias_cannot_overlap_manuscript(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    with pytest.raises(RENDER.BuildError, match="manuscript source"):
        RENDER.resolve_output(project, Path("build/../manuscript"))


def test_output_symlink_alias_cannot_overlap_manuscript(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    alias = tmp_path / "alias"
    alias.symlink_to(project / "manuscript", target_is_directory=True)
    with pytest.raises(RENDER.BuildError, match="manuscript source"):
        RENDER.resolve_output(project, alias)


def test_output_parent_symlink_alias_cannot_overlap_manuscript(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    alias = tmp_path / "project-alias"
    alias.symlink_to(project, target_is_directory=True)
    with pytest.raises(RENDER.BuildError, match="manuscript source"):
        RENDER.resolve_output(project, alias / "manuscript/new-build")


def test_output_cannot_modify_template_even_through_an_alias(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    template = tmp_path / "template"
    template.mkdir()
    alias = tmp_path / "template-alias"
    alias.symlink_to(template, target_is_directory=True)
    with pytest.raises(RENDER.BuildError, match="template source"):
        RENDER.resolve_output(project, alias / "ignored-output", template)


def test_output_outside_source_or_in_ignored_build_has_one_canonical_path(tmp_path: Path) -> None:
    project = manuscript_copy(tmp_path)
    assert RENDER.resolve_output(project, Path("build/../build/paper")) == (project / "build/paper").resolve()
    assert RENDER.resolve_output(project, tmp_path / "export") == (tmp_path / "export").resolve()


@pytest.mark.parametrize("key", RENDER.NATIVE_ORIGIN_KEYS)
def test_native_public_context_is_not_faked_by_a_standalone_build(key: str) -> None:
    with pytest.raises(RENDER.BuildError, match="actual template custody"):
        RENDER.check_native_context({key: "nominated"})
    RENDER.check_native_context({key: ""})


def test_staged_copy_is_independent_and_preserves_both_inputs(tmp_path: Path) -> None:
    source = tmp_path / "source.txt"
    source.write_bytes(b"reviewed manuscript input\n")
    target = tmp_path / "stage/manuscript/section.md"
    digest = RENDER.independent_copy(source, target, 1024)
    assert digest == RENDER.sha256(source) == RENDER.sha256(target)
    assert source.stat().st_ino != target.stat().st_ino
    assert target.stat().st_nlink == 1
    assert RENDER.independent_copy(source, target, 1024) == digest
    source.write_bytes(b"later changed source\n")
    with pytest.raises(RENDER.BuildError, match="differs; preserved"):
        RENDER.independent_copy(source, target, 1024)
    assert target.read_bytes() == b"reviewed manuscript input\n"


def test_copy_refuses_fifo_without_waiting_for_a_writer(tmp_path: Path) -> None:
    if not hasattr(os, "mkfifo"):
        pytest.skip("platform has no FIFO constructor")
    source = tmp_path / "input.fifo"
    os.mkfifo(source)
    with pytest.raises(RENDER.BuildError, match="bounded ordinary file"):
        RENDER.independent_copy(source, tmp_path / "target", 1024)
    assert not (tmp_path / "target").exists()


def test_staging_parent_alias_is_refused(tmp_path: Path) -> None:
    root = tmp_path / "root"
    root.mkdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (root / "alias").symlink_to(elsewhere, target_is_directory=True)
    with pytest.raises(RENDER.BuildError, match="symlink aliases"):
        RENDER.ordinary_descendant(root, root / "alias/output.txt")


def test_artifact_manifest_covers_the_complete_export_except_its_receipt(tmp_path: Path) -> None:
    output = tmp_path / "export"
    files = {
        "manuscript/00_abstract.md": b"# Abstract\n",
        "manuscript/08_execution_evidence.md": b"# Execution evidence\n",
        "output/pdf/callsigner_combined.pdf": b"public test PDF fixture",
        "output/web/index.html": b"<title>CallSigner</title>",
        "output/web/assets/runtime.js": b"/* public test asset */",
        "output/reports/manuscript_composition.json": b"{}\n",
        "raster/page-01.png": b"public test raster fixture",
    }
    for name, data in files.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    (output / "render-receipt.json").write_text("{}\n")
    result = RENDER.exported_artifacts(output)
    assert result == {
        name: {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)} for name, data in files.items()
    }


def test_artifact_manifest_rejects_a_symlink_directory_escape(tmp_path: Path) -> None:
    output = tmp_path / "export"
    output.mkdir()
    elsewhere = tmp_path / "outside"
    elsewhere.mkdir()
    (elsewhere / "private.txt").write_text("not part of the export")
    (output / "linked").symlink_to(elsewhere, target_is_directory=True)
    with pytest.raises(RENDER.BuildError, match="escapes the output tree"):
        RENDER.exported_artifacts(output)


def test_artifact_manifest_rejects_a_receipt_symlink_before_excluding_it(tmp_path: Path) -> None:
    output = tmp_path / "export"
    output.mkdir()
    source = tmp_path / "outside-receipt.json"
    source.write_text("{}")
    (output / "render-receipt.json").symlink_to(source)
    with pytest.raises(RENDER.BuildError, match="escapes the output tree"):
        RENDER.exported_artifacts(output)
