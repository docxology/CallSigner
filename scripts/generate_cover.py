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
INK = "#152b44"
SLATE = "#496071"
TEAL = "#006861"
BLUE = "#294f86"
WHITE = "#ffffff"
MINT = "#ade2d2"
PALE = "#d8e9f3"
LINE = "#cedae3"
PAPER = "#f3f7fa"
ICE = "#e8f0fa"
SAGE = "#e3f2ed"
AMBER = "#f9efda"
ROSE = "#f8e9ee"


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


def arrow(x, y, end, *, color="#527289"):
    direction = 1 if end > x else -1
    tip = end - 9 * direction
    return (
        f'<path d="M{x} {y}H{end}m{tip-end} -6 {end-tip} 6 {tip-end} 6" fill="none" '
        f'stroke="{color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def svg(height, title, description, content, *, dark=False):
    background = (
        '<defs><linearGradient id="field" x2="1" y2="1" gradientUnits="objectBoundingBox">'
        '<stop stop-color="#0c1c32"/><stop offset="1" stop-color="#18435a"/></linearGradient></defs>'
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
        text(34, 37, tag, size=17, color=TEAL, weight=750),
        text(34, 90, heading, size=42, weight=740),
        text(34, 131, strap, size=23, color=SLATE),
        f'<path d="M34 151H1086" stroke="{LINE}" stroke-width="2"/>',
    ]


def stage(x, y, width, number, title, detail, fill):
    return [
        box(x, y, width, 123, fill),
        text(x + 16, y + 30, number, size=16, color=TEAL, weight=750),
        text(x + 16, y + 69, title, size=25, weight=730),
        text(x + 16, y + 100, detail, size=18, color=SLATE),
    ]


def render(index: dict) -> str:
    info = index["headings"]["INFO"]
    child = index["headings"]["LEAK"]
    if info["level"] != 1 or child["level"] != 2 or child["parent"] != "INFO":
        raise ValueError("the cover requires LEAK to be a subsection of INFO")
    scope = f'{index["namespace"]} / {index["epoch"]}'
    parts = [
        text(43, 51, f"WORKING EXAMPLE   /   SCOPE {scope}", size=18, color=MINT, weight=750),
        text(41, 117, "Find a precise place to read", size=53, color=WHITE, weight=750),
        text(45, 162, "This paper uses CallSigner to address a section or one subsection.", size=25, color=PALE),
    ]
    for y, label, row, level in (
        (192, "INFO", info, "MAIN SECTION"),
        (316, "LEAK", child, "SUBSECTION OF INFO"),
    ):
        x = 43 if label == "INFO" else 89
        parts.extend([
            box(x, y, 1076 - x, 105, "#152f49", stroke="#587389"),
            text(x + 17, y + 31, label, size=22, color=MINT, mono=True, weight=750),
            text(x + 119, y + 29, level, size=15, color=MINT, weight=720),
            text(x + 17, y + 60, row["title"], size=22, color=WHITE, weight=660),
            text(x + 17, y + 89, row["envelope"], size=21, color=PALE, mono=True,
                 label=label.lower() + "-envelope"),
        ])
    parts += [
        f'<path d="M57 303V368H80" fill="none" stroke="{MINT}" stroke-width="3"/>',
        box(43, 449, 1034, 112, "#e6f3ef", stroke="none"),
        text(62, 480, "DECODE → PINNED REGISTRY → BOUND GRAPH → HEADING INDEX", size=21, color=TEAL, weight=750),
        text(62, 518, "Main UUID", size=15, color=SLATE, weight=700),
        text(560, 518, "Subsection UUID", size=15, color=SLATE, weight=700),
        text(62, 543, info["canonical_id"], size=18, mono=True, label="info-uuid"),
        text(560, 543, child["canonical_id"], size=18, mono=True, label="leak-uuid"),
        text(44, 607, f'{len(index["headings"])} headings in the MANUSCRIPT project. The index adds parent links and locations.',
             size=22, color=WHITE, weight=620),
        text(44, 643, "Pin prefixes", size=17, color=MINT, weight=700),
        text(220, 643, "Registry  " + index["registry_sha256"][:16], size=18, color=PALE, mono=True,
             label="registry-prefix"),
        text(635, 643, "Graph  " + index["graph_sha256"][:16], size=18, color=PALE, mono=True, label="graph-prefix"),
        text(44, 679, "Use the full pins and the recorded evaluation time from the heading index.", size=20, color=PALE),
    ]
    description = (
        f'INFO is a main section identified by {info["envelope"]}. LEAK is its subsection, identified by '
        f'{child["envelope"]}. The selected registry resolves each envelope to a distinct UUID. The bound graph '
        "returns a heading document and the index identifies its rendered location and parent."
    )
    return svg(716, "Find a precise place to read", description, parts, dark=True)


def abstract_svg():
    title = "Carry a reference between tools"
    content = opening("GRAPHICAL   /   THE METHOD", title,
                      "Publish an envelope in one place. Resolve it using selected data somewhere else.")
    content += [
        box(35, 176, 1050, 122, "#163551", stroke="none"),
        text(56, 211, "ISSUE", size=17, color=MINT, weight=740),
        text(56, 254, "Seed + scope + UUIDv7", size=28, color=WHITE, weight=700),
        arrow(412, 244, 472, color=MINT),
        text(500, 254, "128-bit value", size=28, color=WHITE, weight=700),
        text(500, 279, "Truncated HMAC-SHA-256", size=16, color=PALE),
        arrow(737, 244, 796, color=MINT),
        text(824, 241, "Envelope", size=27, color=WHITE, weight=740),
        text(824, 273, "Voice · Base32 · emoji", size=17, color=PALE),
        text(37, 344, "RESOLVE OFFLINE", size=18, color=BLUE, weight=730),
        *stage(35, 366, 330, "1  /  DECODE", "Recover the scoped key", "Check form and checksum.", ICE),
        *stage(395, 366, 330, "2  /  SELECT A REGISTRY", "Resolve the identity", "Find the canonical UUID.", PAPER),
        *stage(755, 366, 330, "3  /  JOIN A GRAPH", "Recover the record", "Get its kind, title and links.", SAGE),
        arrow(370, 427, 391), arrow(731, 427, 750),
        box(35, 520, 1050, 91, PAPER),
        text(53, 555, "Inputs supplied by the reader", size=22, color=BLUE, weight=730),
        text(53, 585, "Expected digests for the selected snapshots and an evaluation time for registry freshness.",
             size=20, color=SLATE),
        text(36, 668, "What you can open", size=24, weight=750),
        text(36, 706, "A project roster, a task with dependencies, a document, or a named entity.", size=22, color=SLATE),
        text(36, 743, "Compare multiple selected views in a portfolio export with JSON and a hashable PNG.",
             size=21, color=SLATE),
    ]
    return svg(777, title, "Issuer data creates an envelope. A reader checks it and looks up the scoped value "
               "in a pinned registry, then uses the bound graph to recover the kind, title, and links. "
               "A portfolio applies the same queries across selected views.", content)


def harbor_svg(codes):
    title = "Two tasks share one source"
    envelope = codes["codes"]["INSPECT"]["surfaces"]["b"]
    content = opening("CASE   /   FICTIONAL HARBOR ACCESS SURVEY", title,
                      "Field inspects a landing. Review prepares an access guide from the same procedure.")
    content += [
        box(35, 174, 1050, 65, "#163551", stroke="none"),
        text(55, 214, "HARBOR", size=26, color=WHITE, weight=750),
        text(229, 214, "Project record · Six members", size=22, color=PALE),
        text(861, 214, "Scope  harbor / 7", size=20, color=PALE),
    ]
    for x, label in ((35, "TASK & ASSIGNMENT"), (420, "DOCUMENT"), (805, "TEAM RECORD")):
        content.append(text(x, 282, label, size=17, color=TEAL, weight=750))
    for y, task, task_title, doc, doc_title, team, team_title in (
        (306, "INSPECT", "Inspect the landing", "CHECKLIST", "Field checklist", "FIELD", "Field team"),
        (453, "PUBLISH", "Publish the access guide", "GUIDE", "Access guide", "REVIEW", "Review desk"),
    ):
        for x, name, detail, fill in ((35, task, task_title, ICE), (420, doc, doc_title, PAPER),
                                      (805, team, team_title, SAGE)):
            content += [
                box(x, y, 280, 105, fill),
                text(x + 14, y + 41, name, size=27, weight=750),
                text(x + 14, y + 76, detail, size=19, color=SLATE),
            ]
        content += [
            text(50, y + 129, f"Assigned to {team}", size=17, color=BLUE, weight=680),
            text(335, y + 46, "uses", size=18),
            arrow(321, y + 66, 414),
            text(710, y + 46, "authored by", size=15),
            arrow(707, y + 66, 799),
        ]
    content += [
        box(35, 600, 1050, 87, ROSE),
        text(53, 636, "GUIDE §2 cites CHECKLIST §1", size=24, color="#7b2d49", weight=750),
        text(53, 665, "Publication also uses CHECKLIST. The citation verifier checks the quoted revision.", size=20,
             color=SLATE),
        text(36, 736, "Published INSPECT envelope", size=21, weight=750),
        text(36, 770, envelope, size=22, mono=True, label="inspect-envelope"),
    ]
    return svg(804, title, "HARBOR is a fictional project. INSPECT uses CHECKLIST and is assigned to FIELD. "
               "PUBLISH uses both documents and is assigned to REVIEW. Each team authors its text. "
               "The access guide cites the inspection checklist. The figure prints the checked INSPECT envelope.", content)


def portfolio_svg(replay, composition):
    title = "Compare what each view can recover"
    parts = opening("MATRIX   /   PORTABLE RESULTS", title,
                    "Keep the query fixed. Change the pinned snapshots selected for the lookup.")
    parts += [
        box(35, 177, 1050, 99, "#163551", stroke="none"),
        text(55, 215, "SAME QUERY  /  INSPECT", size=19, color=MINT, weight=750),
        text(55, 251, "Three Harbor columns give three results at one evaluation time.", size=24, color=WHITE),
    ]
    status = {
        "typed": ("Typed task", "UUID and task context", SAGE),
        "registry-only": ("Registry binding only", "UUID still available", AMBER),
        "absent": ("Absent from registry", "No binding for the scoped key", ROSE),
    }
    views = replay["portfolios"]
    for i, (view, package, name) in enumerate((
        ("full", "full", "Full"), ("review", "graph-only", "Review graph-only"), ("review", "paired", "Review paired"),
    )):
        x = 35 + i * 354
        portfolio = views[view]
        bundle = portfolio["bundles"][package]
        outcome, meaning, fill = status[bundle["outcomes"]["INSPECT"]]
        parts += [
            box(x, 307, 342, 181, fill),
            text(x + 16, 348, name, size=25, weight=740),
            text(x + 16, 385, f'{bundle["registry_entries"]} bindings · {len(portfolio["visible_records"])} records',
                 size=17, color=SLATE),
            text(x + 16, 435, outcome, size=22, weight=730),
            text(x + 16, 464, meaning, size=18, color=SLATE),
        ]
    yard = next(i for i, c in enumerate(composition["columns"]) if c["namespace"] == "yard")
    harbor_probe = next(r for r in composition["rows"] if r["label"] == "HARBOR INSPECT" and r["namespace"] == "harbor")
    if harbor_probe["cells"][yard]["status"] != "out-of-scope":
        raise ValueError("the worked Equipment Yard example must exclude the Harbor inspection")
    parts += [
        box(35, 516, 1050, 105, PAPER),
        text(54, 556, "Equipment Yard", size=24, color=BLUE, weight=750),
        text(54, 590, "The Harbor envelope is out of scope. Yard has a distinct task also called INSPECT.",
             size=21, color=SLATE),
        box(35, 653, 1050, 91, "#163551", stroke="none"),
        text(54, 688, "EXPORT", size=17, color=MINT, weight=740),
        text(54, 720, "Canonical JSON records the selections, results, and SHA-256 of the exact PNG.",
             size=22, color=WHITE, weight=580),
    ]
    return svg(774, title, "Three Harbor views supply a typed task, a registry binding only, or no binding "
               "for the same inspection envelope. Equipment Yard excludes it by scope. A canonical JSON result "
               "records the comparison and the SHA-256 of its PNG.", parts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare all four checked-in opening SVGs")
    args = parser.parse_args()

    def read(path):
        return json.loads((ROOT / path).read_bytes())

    figures = {
        "cover": render(read(INDEX)),
        "graphical-abstract": abstract_svg(),
        "graphical-case": harbor_svg(read("examples/project/codes.json")),
        "graphical-verification": portfolio_svg(
            read("examples/portfolios/results.json"), read("examples/supplement/composition.json"),
        ),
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
