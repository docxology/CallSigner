#!/usr/bin/env python3
"""Regenerate the four opening SVGs using the checked manuscript and Harbor fixtures."""

from __future__ import annotations

import argparse
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "examples/heading-index/heading-index.json"
FIGURE = ROOT / "docs/figures/cover.svg"
INK = "#282828"
GRAY_TEXT = "#5c5c5c"
ACCENT = "#a12427"
SECTION_INK = "#4b4b4b"
WHITE = "#ffffff"
ACCENT_ON_DARK = "#ffaaa4"
LIGHT_TEXT = "#e6e6e6"
LINE = "#d8d8d8"
PAPER = "#f6f6f6"
MID_GRAY = "#efefef"
PANEL = "#eeeeee"
MUTED_GRAY = "#f0f0f0"
ACCENT_PAPER = "#f9ecec"


def text(x, y, value, *, size=24, color=INK, weight=500, mono=False, label=None):
    font = "DejaVu Sans Mono, monospace" if mono else "DejaVu Sans, sans-serif"
    identifier = f' id="{label}"' if label else ""
    return (
        f'<text{identifier} x="{x}" y="{y}" fill="{color}" font-family="{font}" '
        f'font-size="{size}" font-weight="{weight}">{escape(str(value))}</text>'
    )


def box(x, y, width, height, fill, *, stroke=LINE, radius=14):
    return (
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" '
        f'fill="{fill}" stroke="{stroke}"/>'
    )


def arrow(x, y, end, *, color="#6d6d6d"):
    direction = 1 if end > x else -1
    tip = end - 9 * direction
    return (
        f'<path d="M{x} {y}H{end}m{tip-end} -6 {end-tip} 6 {tip-end} 6" fill="none" '
        f'stroke="{color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def svg(height, title, description, content, *, dark=False):
    background = (
        '<defs><linearGradient id="field" x2="1" y2="1" gradientUnits="objectBoundingBox">'
        '<stop stop-color="#1a1a1a"/><stop offset="1" stop-color="#3c3c3c"/></linearGradient></defs>'
        if dark else ""
    )
    fill = "url(#field)" if dark else WHITE
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="{height}" viewBox="0 0 1120 {height}" '
        'role="img" aria-labelledby="title description">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="description">{escape(description)}</desc>',
        background,
        box(0, 0, 1120, height, fill, stroke="none", radius=22 if dark else 0),
        *content,
        "</svg>",
        "",
    ])


def opening(tag, heading, strap):
    return [
        text(34, 37, tag, size=17, color=ACCENT, weight=750),
        text(34, 90, heading, size=42, weight=740),
        text(34, 131, strap, size=23, color=GRAY_TEXT),
        f'<path d="M34 151H1086" stroke="{LINE}" stroke-width="2"/>',
    ]


def emoji_preview(x, y, pair):
    """Draw the LEAK fixture's exact preview as grayscale-safe printable symbols."""
    if pair != "🎈🌻":
        raise ValueError("the opening plates need an illustration for the new LEAK emoji prefix")
    return (
        f'<g transform="translate({x} {y})" aria-label="Balloon and sunflower">'
        '<ellipse cx="11" cy="11" rx="9" ry="11" fill="#ffaaa4"/>'
        '<path d="M11 21l-2 4h4z" fill="#ffaaa4"/>'
        '<path d="M11 25c0 3 5 4 2 8" stroke="#efefef" fill="none" stroke-width="1.4"/>'
        '<g fill="#efefef">'
        '<ellipse cx="42" cy="13" rx="4.5" ry="12"/>'
        '<ellipse cx="42" cy="13" rx="4.5" ry="12" transform="rotate(60 42 13)"/>'
        '<ellipse cx="42" cy="13" rx="4.5" ry="12" transform="rotate(120 42 13)"/>'
        '</g><circle cx="42" cy="13" r="5" fill="#424242"/>'
        '<path d="M42 21v11m0-4 6-4" stroke="#efefef" fill="none" stroke-width="1.4"/>'
        '</g>'
    )


def render(index: dict, forms: dict) -> str:
    info = index["headings"]["INFO"]
    child = index["headings"]["LEAK"]
    if child["parent"] != "INFO":
        raise ValueError("the cover requires LEAK to be a subsection of INFO")
    scope = f'{index["namespace"]} / {index["epoch"]}'
    info_label = f'INFO {forms["INFO"]["number"]}'
    leak = forms["LEAK"]
    leak_label = f'LEAK/{child["envelope"].split(":")[4][:4]} {leak["number"]}'
    parts = [
        text(45, 53, f"MANUSCRIPT WALKTHROUGH    ·    {scope}", size=19, color=ACCENT_ON_DARK, weight=750),
        text(43, 122, "Share the subsection you mean", size=52, color=WHITE, weight=750),
        text(45, 171, "Send an exact reference to one reading location in a document.", size=26, color=LIGHT_TEXT),
        box(44, 207, 1032, 112, "#242424", stroke="#757575"),
        text(64, 246, leak_label, size=23, color=ACCENT_ON_DARK, mono=True, weight=750, label="leak-label"),
        emoji_preview(296, 225, leak["emoji_prefix"]),
        text(382, 246, "COPY THE FULL ENVELOPE FOR LOOKUP", size=18, color=LIGHT_TEXT, weight=700),
        text(64, 289, child["envelope"], size=25, color=WHITE, mono=True, label="leak-envelope"),
    ]
    for x, heading, detail in (
        (44, "Decode", "Recover scope and value"),
        (398, "Resolve", "Select a registry and graph"),
        (752, "Read", "Open LEAK under INFO"),
    ):
        parts += [
            box(x, 354, 324, 95, "#353535", stroke="#6e6e6e"),
            text(x + 17, 393, heading, size=27, color=WHITE, weight=740),
            text(x + 17, 426, detail, size=18, color=LIGHT_TEXT),
        ]
    parts += [arrow(373, 402, 392, color=ACCENT_ON_DARK), arrow(727, 402, 746, color=ACCENT_ON_DARK)]
    parts += [
        box(44, 480, 1032, 181, PANEL, stroke="none"),
        text(66, 516, info_label, size=23, color=ACCENT, mono=True, weight=750),
        text(203, 516, info["title"], size=22, weight=650),
        text(205, 546, info["envelope"], size=17, mono=True, label="info-envelope"),
        text(205, 570, info["canonical_id"], size=16, color=GRAY_TEXT, mono=True, label="info-uuid"),
        '<path d="M86 543V609h32" fill="none" stroke="#a12427" stroke-width="3" stroke-linecap="round"/>',
        text(134, 615, leak_label, size=19, color=ACCENT, mono=True, weight=750),
        text(343, 615, child["title"], size=22, weight=650),
        text(345, 643, child["canonical_id"], size=16, color=GRAY_TEXT, mono=True, label="leak-uuid"),
        text(45, 706, "PIN PREFIXES", size=16, color=ACCENT_ON_DARK, weight=720),
        text(221, 706, "Registry  " + index["registry_sha256"][:16], size=18, color=LIGHT_TEXT, mono=True,
             label="registry-prefix"),
        text(645, 706, "Graph  " + index["graph_sha256"][:16], size=18, color=LIGHT_TEXT, mono=True,
             label="graph-prefix"),
        text(46, 744, "The heading index supplies both pinned files and the exact evaluation time.", size=20, color=LIGHT_TEXT),
    ]
    description = (
        f'{leak_label} {leak["emoji_prefix"]} combines a word, four Base32 symbols, a catalog number, and two emoji symbols. '
        f'Copy {child["envelope"]} to address the subsection. Decode it, select the pinned registry and graph, '
        f'and use the heading index to open the typed subsection under {info_label}. Both headings have an exact '
        'envelope and UUID. The cover also shows the registry and graph digest prefixes.'
    )
    return svg(777, "Share the subsection you mean", description, parts, dark=True)


def abstract_svg(index, surfaces, forms):
    info = index["headings"]["LEAK"]
    example = surfaces["LEAK"]
    leak = forms["LEAK"]
    prefix = example["envelopes"]["b"].split(":")[4][:4]
    title = "Follow one reference from text to record"
    content = opening("GRAPHICAL   /   EXECUTABLE LOOKUP", title,
                      "A reader gets a compact envelope. The selected data gives that envelope meaning.")
    content += [
        box(35, 174, 1050, 112, "#303030", stroke="none"),
        text(55, 214, f'LEAK/{prefix} {leak["number"]}', size=22, color=ACCENT_ON_DARK, mono=True, weight=740),
        emoji_preview(291, 193, leak["emoji_prefix"]),
        text(376, 214, "READING LABEL WITH REAL PAYLOAD PREFIXES",
             size=17, color=LIGHT_TEXT, weight=710),
        text(55, 255, example["envelopes"]["b"], size=25, color=WHITE, mono=True, label="abstract-envelope"),
        text(37, 329, "PACKAGE OUTPUT BY STAGE", size=18, color=SECTION_INK, weight=740),
    ]
    for y, label, value, description, color, ident in (
        (352, "Decode", example["value"], "128-bit value within manuscript/1", MID_GRAY, "abstract-value"),
        (458, "Registry", info["canonical_id"], "Identity selected by the scoped value", PAPER, "abstract-uuid"),
        (564, "Graph", info["title"], "Typed document record", PANEL, "abstract-title"),
    ):
        content += [
            box(35, y, 1050, 91, color),
            text(55, y + 52, label, size=28, weight=740),
            text(315, y + 36, value, size=23, mono=label != "Graph", label=ident),
            text(317, y + 68, description, size=20, color=GRAY_TEXT),
        ]
    content += [
        text(37, 708, "THREE SURFACES FOR THE SAME VALUE", size=18, color=ACCENT, weight=740),
        box(35, 730, 1050, 86, PAPER),
        text(55, 763, "VOICE   /   COMPLETE ENVELOPE", size=17, color=GRAY_TEXT, weight=740),
        text(55, 795, example["envelopes"]["v"], size=20, mono=True, label="abstract-voice"),
        box(35, 826, 1050, 91, "#303030", stroke="none"),
        emoji_preview(56, 851, leak["emoji_prefix"]),
        text(138, 865, "EMOJI   /   TWO OF 32 PAYLOAD SYMBOLS", size=17, color=ACCENT_ON_DARK, weight=740),
        text(138, 894, "The first two symbols encode the first byte. The index gives the full envelope.",
             size=20, color=WHITE),
        text(37, 966, "SELECTION USED IN THIS LOOKUP", size=18, color=ACCENT, weight=740),
        box(35, 984, 1050, 155, PAPER),
        text(55, 1022, "Registry   " + index["registry_sha256"][:16], size=20, mono=True, label="abstract-registry-pin"),
        text(561, 1022, "Graph   " + index["graph_sha256"][:16], size=20, mono=True, label="abstract-graph-pin"),
        text(55, 1063, "As of  " + index["at"], size=20, mono=True, label="abstract-time"),
        text(55, 1111, "The index checks the complete digests and opens the subsection under INFO.",
             size=21, color=GRAY_TEXT),
    ]
    return svg(1171, title, "The Base32 and voice envelopes shown encode the actual LEAK value. The first "
               "two emoji symbols encode its first byte. The pinned registry returns the printed UUID and "
               "the bound graph supplies the document title. The local index supplies the reading location, "
               "the parent INFO, and the full pins for replay at the printed time.", content)


def harbor_svg(codes, evidence):
    title = "Follow a task to the right checklist"
    envelope = codes["codes"]["INSPECT"]["surfaces"]["b"]
    content = opening("CASE   /   FICTIONAL HARBOR ACCESS SURVEY", title,
                      "Carry the INSPECT envelope from a handoff to its task, checklist, and assigned team.")
    content += [
        box(35, 174, 1050, 65, "#303030", stroke="none"),
        text(55, 214, "HARBOR", size=26, color=WHITE, weight=750),
        text(229, 214, "Project record · Six members", size=22, color=LIGHT_TEXT),
        text(861, 214, "Scope  harbor / 7", size=20, color=LIGHT_TEXT),
    ]
    for x, label in ((35, "TASK & ASSIGNMENT"), (420, "DOCUMENT"), (805, "TEAM RECORD")):
        content.append(text(x, 282, label, size=17, color=ACCENT, weight=750))
    for y, task, task_title, doc, doc_title, team, team_title in (
        (306, "INSPECT", "Inspect the landing", "CHECKLIST", "Field checklist", "FIELD", "Field team"),
        (453, "PUBLISH", "Publish the access guide", "GUIDE", "Access guide", "REVIEW", "Review desk"),
    ):
        for x, name, detail, fill in ((35, task, task_title, MID_GRAY), (420, doc, doc_title, PAPER),
                                      (805, team, team_title, PANEL)):
            content += [
                box(x, y, 280, 105, fill),
                text(x + 14, y + 41, name, size=27, weight=750),
                text(x + 14, y + 76, detail, size=19, color=GRAY_TEXT),
            ]
        content += [
            text(50, y + 129, f"Assigned to {team}", size=17, color=SECTION_INK, weight=680),
            text(335, y + 46, "uses", size=18),
            arrow(321, y + 66, 414),
            text(710, y + 46, "authored by", size=15),
            arrow(707, y + 66, 799),
        ]
    citation = evidence["citation"]
    content += [
        text(435, 581, "PUBLISH also uses CHECKLIST", size=17, color=SECTION_INK, weight=680),
        box(35, 600, 1050, 87, ACCENT_PAPER),
        text(53, 636, "GUIDE §2 cites CHECKLIST §1", size=24, color="#a12427", weight=750),
        text(53, 665, evidence["citation"]["quotation"], size=20,
             color=GRAY_TEXT),
        text(36, 730, "ISSUED TASK REFERENCE", size=18, color=ACCENT, weight=740),
        text(36, 767, envelope, size=22, mono=True, label="inspect-envelope"),
        text(36, 822, "EXACT CITATION OCCURRENCE IN TWO SELECTED REVISIONS", size=18, color=ACCENT, weight=740),
    ]
    for y, item, role, identifier in (
        (845, citation["citing"], "Citing document", "citing-revision"),
        (964, citation["source"], "Source document", "source-revision"),
    ):
        content += [
            box(35, y, 1050, 101, PAPER),
            text(55, y + 37, f'{role}   ·   {item["callsign"]}   ·   {item["heading"]}', size=22, weight=700),
            text(55, y + 75, "SHA-256  " + item["sha256"], size=18, mono=True, label=identifier),
        ]
    content += [
        text(36, 1113, "The editor’s evidence binds the quotation to both selected text revisions.", size=20, color=GRAY_TEXT),
        text(36, 1144, "The task and document graph supplies the links and recorded authors.", size=20, color=GRAY_TEXT),
    ]
    return svg(1171, title, "In fictional Harbor, INSPECT uses CHECKLIST and is assigned to FIELD. "
               "PUBLISH uses both documents and is assigned to REVIEW. The citation links the two printed "
               "section locations and checks the selected revisions by exact digest. The plate prints the "
               "actual INSPECT envelope and the quoted checklist passage.", content)


def portfolio_svg(report):
    title = "Change the selected data, keep the code"
    parts = opening("MATRIX   /   REPRODUCIBLE READING VIEWS", title,
                    "Replay the same three envelopes across three pinned registry and graph pairs.")
    widths = (232, 278, 278, 264)
    xs = (35, 267, 545, 823)
    column_titles = ("Full", "Main graph", "Main paired")
    details = ("All headings", "Full registry", "Main-only registry")
    for x, width, name, detail in zip(xs[1:], widths[1:], column_titles, details, strict=True):
        parts += [
            box(x, 184, width - 9, 81, "#303030", stroke="none"),
            text(x + 16, 218, name, size=23, color=WHITE, weight=700),
            text(x + 16, 248, detail, size=18, color=LIGHT_TEXT),
        ]
    outcomes = {
        "typed": ("Typed document", PANEL),
        "registry-only": ("Registry binding only", MUTED_GRAY),
        "absent": ("Absent from registry", ACCENT_PAPER),
        "out-of-scope": ("Out of scope", PAPER),
    }
    for index, row in enumerate(report["rows"]):
        y = 285 + 94 * index
        parts += [
            box(xs[0], y, widths[0] - 9, 75, MID_GRAY),
            text(xs[0] + 13, y + 46, row["label"], size=19, mono=True, weight=700),
        ]
        for x, width, cell in zip(xs[1:], widths[1:], row["cells"], strict=True):
            label, fill = outcomes[cell["status"]]
            parts += [box(x, y, width - 9, 75, fill), text(x + 14, y + 46, label, size=20, weight=670)]
    parts += [
        text(36, 608, "WHAT CHANGES BETWEEN THE COLUMNS", size=18, color=ACCENT, weight=740),
        text(36, 642, "Digest prefixes for the selected snapshots", size=20, color=GRAY_TEXT),
        text(51, 699, "Registry", size=19, weight=740),
        text(51, 767, "Graph", size=19, weight=740),
    ]
    for position, (x, width, column) in enumerate(zip(xs[1:], widths[1:], report["columns"], strict=True)):
        for y, key in ((665, "registry"), (733, "graph")):
            shared = key == "registry" and position in (0, 1)
            parts += [
                box(x, y, width - 9, 53, PANEL if shared else PAPER),
                text(x + 15, y + 33, column[f"{key}_sha256"][:16], size=19, mono=True,
                     label=f"selection-{position}-{key}"),
            ]
    parts += [
        box(35, 824, 1050, 99, PAPER),
        text(53, 865, "Full and Main graph share a registry. Only the graph changes.", size=22, weight=730),
        text(53, 897, "Main paired changes both selections. Harbor is outside manuscript/1.", size=20, color=GRAY_TEXT),
        box(35, 948, 1050, 190, "#303030", stroke="none"),
        text(54, 990, "EXACT PACKAGE EXPORT", size=18, color=ACCENT_ON_DARK, weight=740),
        text(54, 1029, "As of  " + report["at"], size=20, mono=True, color=WHITE, label="matrix-time"),
        text(54, 1067, "PNG SHA-256  " + report["png"]["sha256"], size=18, mono=True, color=WHITE, label="reading-png-digest"),
        text(54, 1107, "Canonical JSON records the full pins and the outcome of every cell.", size=20, color=LIGHT_TEXT),
    ]
    return svg(1171, title, "INFO is a typed document in all three pinned views. LEAK is typed, registry only, and "
               "absent across those views. A Harbor inspection envelope lies outside all three scopes. The figure "
               "shows the digest of the package-produced PNG for these exact cells.", parts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare all four checked-in opening SVGs")
    args = parser.parse_args()

    def read(path):
        return json.loads((ROOT / path).read_bytes())

    index = read(INDEX)
    source = Path("examples/heading-index")
    forms = read(source / "heading-forms.json")["headings"]
    figures = {
        "cover": render(index, forms),
        "graphical-abstract": abstract_svg(index, read(source / "reading-surfaces.json"), forms),
        "graphical-case": harbor_svg(
            read("examples/project/codes.json"), read("examples/project/citation-evidence.json"),
        ),
        "graphical-verification": portfolio_svg(read(source / "reading-portfolio.json")),
    }
    for name, expected in figures.items():
        path = FIGURE.with_name(name + ".svg")
        if args.check:
            if path.read_text(encoding="utf-8") != expected:
                parser.exit(1, f"{path.name} differs from the checked opening figure source\n")
        else:
            path.write_text(expected, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
