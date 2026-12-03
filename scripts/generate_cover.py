#!/usr/bin/env python3
"""Regenerate the cover and three manuscript plates from checked inputs."""

from __future__ import annotations

import argparse
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "examples/heading-index/heading-index.json"
FIGURE = ROOT / "docs/figures/cover.svg"
INK = "#252b33"
GRAY_TEXT = "#485260"
WHITE = "#ffffff"
COVER_INK = "#172639"
COVER_GOLD = "#f2cb82"
COVER_PAPER = "#f8f4ea"
COVER_BRASS = "#77531b"
TEAL = "#155c56"
TEAL_PAPER = "#e6f3ef"
TEAL_LINE = "#84aea6"
BLUE = "#264782"
BLUE_PAPER = "#eaf0fa"
BLUE_LINE = "#96a8c8"
OCHRE = "#75431f"
OCHRE_PAPER = "#faf5e9"
OCHRE_LINE = "#b09578"


def text(x, y, value, *, size=24, color=INK, weight=500, face="sans", label=None):
    font = {
        "sans": "DejaVu Sans, sans-serif",
        "serif": "DejaVu Serif, serif",
        "mono": "DejaVu Sans Mono, monospace",
    }[face]
    identifier = f' id="{label}"' if label else ""
    return (
        f'<text{identifier} x="{x}" y="{y}" fill="{color}" font-family="{font}" '
        f'font-size="{size}" font-weight="{weight}">{escape(str(value))}</text>'
    )


def box(x, y, width, height, fill, *, stroke="none"):
    return (
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
        f'fill="{fill}" stroke="{stroke}"/>'
    )


def rule(x, y, end, *, color, width=2):
    return f'<path d="M{x} {y}H{end}" stroke="{color}" stroke-width="{width}"/>'


def arrow(path, *, color):
    return (
        f'<path d="{path}" fill="none" '
        f'stroke="{color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def svg(height, title, description, content, *, paper=WHITE):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="{height}" viewBox="0 0 1120 {height}" '
        'role="img" aria-labelledby="title description">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="description">{escape(description)}</desc>',
        box(0, 0, 1120, height, paper),
        *content,
        "</svg>",
        "",
    ])


def overview_svg(index):
    leak = index["headings"]["LEAK"]
    purpose = "Share a record reference. Look it up offline."
    parts = [
        box(0, 0, 1120, 467, COVER_INK),
        rule(56, 46, 153, color=COVER_GOLD, width=5),
        text(50, 151, "CallSigner", size=104, weight=750, color=WHITE, face="serif"),
        text(57, 209, purpose, size=39, weight=750, color=WHITE, label="cover-package-purpose"),
        text(57, 249, "A Python package for task, document, and citation references.", size=27, color=WHITE),
        rule(57, 274, 1063, color="#8795a8"),
        text(57, 307, "EXAMPLE REVIEW NOTE  /  “CHECK THIS SECTION”", size=20, color=COVER_GOLD, weight=750),
        text(57, 343, leak["envelope"], size=27, color=WHITE, face="mono", label="cover-example-envelope"),
        arrow("M65 363V433m-7 -11 7 11 7-11", color=COVER_GOLD),
        text(96, 382, "RECIPIENT FINDS THE HEADING  /  PINNED LOCAL FILES", size=19, color=COVER_GOLD, weight=750),
        text(94, 431, leak["title"], size=42, color=WHITE, weight=750, face="serif", label="cover-example-title"),
        text(57, 516, "From code to record, offline", size=33, weight=750, color=COVER_INK, face="serif"),
    ]
    for x, operation, lines, label in (
        (57, "Decode", ("Read the value and scope.", "Check the public checksum."), "cover-decode"),
        (402, "Expand", ("Use a pinned registry.", "Get a UUID and callsign."), "cover-expand"),
        (756, "Resolve", ("Add a pinned graph.", "Get a typed record and links."), "cover-resolve"),
    ):
        parts.extend([
            text(x, 568, operation, size=30, weight=750, color=COVER_INK, label=label),
            text(x, 597, lines[0], size=22),
            text(x, 624, lines[1], size=21, color=GRAY_TEXT),
        ])
    parts.extend([
        arrow("M318 559H372m-9 -6 9 6-9 6", color=COVER_BRASS),
        arrow("M663 559H723m-9 -6 9 6-9 6", color=COVER_BRASS),
        rule(57, 649, 1063, color=OCHRE_LINE),
        text(57, 683, "Derive a scoped value", size=24, weight=750, label="cover-derive"),
        text(381, 683, "Issue the code from a secret seed, the record UUID, and its scope.", size=20),
        text(57, 722, "Export", size=23, color=COVER_BRASS, weight=750, label="cover-export"),
        text(154, 722, "Compare selected views.", size=23),
        text(578, 722, "Verify export", size=23, color=COVER_BRASS, weight=750, label="cover-verify-export"),
        text(766, 722, "Check exact file bytes.", size=23),
        rule(57, 745, 1063, color=OCHRE_LINE),
        text(57, 778, "Trust belongs to the application", size=25, weight=750, color=COVER_INK),
        text(57, 810, "Your application enrolls records, chooses trusted pins, and controls access.",
             size=22, label="cover-application"),
        text(57, 838, "Check publisher signatures and live identity separately.", size=22),
    ])
    return svg(
        870, f"CallSigner. {purpose}",
        f"CallSigner is a Python package for sharing references to tasks, documents, and citations. "
        f"A reviewer can put {leak['envelope']} in a note and the recipient can use pinned local files "
        f"to look up the manuscript heading {leak['title']}. A decoder checks the public checksum "
        f"and yields the scope and value. "
        f"A pinned registry can return a UUID and callsign, and a pinned graph supplies a typed record "
        f"and links. Users can compare these outcomes and verify the exported files. The application "
        f"chooses trusted file digests and handles publisher signatures and live authentication.",
        parts, paper=COVER_PAPER,
    )


def abstract_svg(index):
    leak = index["headings"]["LEAK"]
    title = "From a handoff note to a local record"
    content = [
        text(35, 53, "ISSUE AND READ", size=22, color=TEAL, weight=750),
        text(33, 113, title, size=47, weight=750),
        text(35, 153, "Send one code. The recipient chooses local files and an evaluation time.", size=25, color=GRAY_TEXT),
        box(35, 186, 1050, 167, TEAL_PAPER),
        box(35, 186, 128, 167, TEAL),
        text(53, 223, "SENDER", size=21, color=WHITE, weight=750),
        text(189, 224, "Record UUIDv7", size=28, weight=750),
        text(189, 267, "Namespace, epoch and", size=22),
        text(189, 298, "a 32-byte secret seed", size=22),
        arrow("M464 261H548m-11 -7 11 7-11 7", color=TEAL),
        text(571, 224, "HMAC-SHA-256 → 128 bits", size=28, weight=750),
        text(571, 267, "Reject reserved values and choose a surface.", size=22),
        text(571, 298, "Append the public checksum.", size=22),
        arrow("M969 311V368m-7 -11 7 11 7-11", color=TEAL),
        box(35, 378, 1050, 110, WHITE, stroke=TEAL),
        text(54, 411, "REFERENCE IN THE NOTE", size=21, color=TEAL, weight=750),
        text(54, 448, "cs1:<namespace>:<epoch>:<surface>:<payload>:<checksum>",
             size=26, face="mono", label="abstract-envelope-format"),
        text(54, 476, "v Proquint   ·   b z-base-32   ·   e experimental emoji16-v1", size=20, color=GRAY_TEXT),
        box(35, 514, 128, 269, TEAL_PAPER),
        text(51, 555, "READER", size=21, color=TEAL, weight=750),
        arrow("M213 489V776m-7 -11 7 11 7-11", color=TEAL),
        text(253, 533, "ACTION AND LOCAL INPUT", size=19, color=TEAL, weight=750),
        text(610, 533, "WHAT IT RETURNS", size=19, color=TEAL, weight=750),
    ]
    stages = (
        ("Decode", "Check syntax and the checksum.", "Scope and 128-bit value", "abstract-decode"),
        ("Expand", "Use a pinned registry and time.", "UUID and callsign for an exact match",
         "abstract-registry"),
        ("Resolve", "Add the pinned, bound graph.", "Typed record and relations", "abstract-graph"),
    )
    for y, (operation, inputs, output, label) in zip((573, 660, 747), stages, strict=True):
        content.extend([
            f'<circle cx="213" cy="{y - 8}" r="7" fill="{WHITE}" stroke="{TEAL}" stroke-width="3"/>',
            text(253, y, operation, size=29, weight=750),
            text(253, y + 30, inputs, size=20, color=GRAY_TEXT),
            text(610, y, output, size=21, weight=750, label=label),
            rule(253, y + 42, 1085, color=TEAL_LINE, width=1),
        ])
    content.extend([
        text(36, 827, "Keyed verification", size=24, weight=750, label="abstract-verify"),
        text(361, 827, "Seed and expected identity and scope → derivation verdict.", size=21),
        text(36, 867, "Application authority", size=24, weight=750),
        text(361, 867, "Choose trusted pins. Check signatures and live proof.", size=21),
        box(35, 893, 1050, 117, TEAL),
        text(54, 925, "MANUSCRIPT REVIEW  /  LEAK", size=20, color=WHITE, weight=750),
        text(54, 962, leak["envelope"], size=24, face="mono", color=WHITE, label="abstract-envelope"),
        text(54, 994, "Typed result", size=20, color=WHITE, weight=750),
        text(218, 994, leak["title"], size=25, color=WHITE, weight=750, label="abstract-title"),
    ])
    return svg(
        1034, title,
        "A sender derives a 128-bit value with HMAC-SHA-256 over the scope and UUIDv7 under a "
        "secret seed, renders it with a public checksum, and copies the reference into a handoff note. "
        "The recipient decodes the shared envelope. "
        "A selected registry, its expected digest, and an evaluation time enable exact lookup for "
        "a UUID and callsign after checking scope. A bound, pinned graph adds a typed record and "
        "relations. A seed holder can perform a static derivation check against an expected identity "
        "and scope. The application checks pin provenance, publisher signatures, and live identity. "
        f"The example resolves to the heading {leak['title']}.",
        content,
    )


def harbor_svg(codes, evidence, graph):
    title = "Check a citation before publishing"
    by_name = codes["codes"]
    names = {entry["canonical_id"]: name for name, entry in by_name.items()}
    records = {entry["canonical_id"]: entry for entry in graph["records"]}
    inspect_id = by_name["INSPECT"]["canonical_id"]
    inspect = records[inspect_id]
    edges = sorted(inspect["relations"], key=lambda edge: edge["relation"] != "uses")
    if len(edges) != 2:
        raise ValueError("the Harbor plate expects the two INSPECT task relations")
    selection = evidence["selection"]
    citation = evidence["citation"]
    citing, source = citation["citing"], citation["source"]
    publisher = evidence["publication_task"]
    task_inputs = {edge["target"] for edge in records[publisher["canonical_id"]]["relations"]
                   if edge["relation"] == "uses"}
    if task_inputs != {citing["canonical_id"], source["canonical_id"]}:
        raise ValueError("the Harbor publication task must use the two cited document records")

    project = records[evidence["project"]["canonical_id"]]
    content = [
        rule(50, 36, 1070, color=OCHRE, width=4),
        text(50, 75, project["title"].upper(), size=22, color=OCHRE, weight=750),
        text(48, 139, title, size=45, weight=750, face="serif"),
        text(50, 178, "Follow the task to its checklist, then check the guide’s quoted text.", size=24),
        rule(50, 195, 1070, color=OCHRE_LINE, width=1),
        text(50, 234, "PINNED TASK LOOKUP", size=21, color=OCHRE, weight=750),
        text(611, 234, f'{selection["namespace"]}/{selection["epoch"]}  ·  {selection["at"]}',
             size=20, color=OCHRE, face="mono"),
        text(50, 271, by_name["INSPECT"]["surfaces"]["b"], size=26, face="mono", label="inspect-envelope"),
        text(50, 321, inspect["title"], size=36, weight=750, face="serif"),
        text(50, 356, f'{inspect["kind"].capitalize()}  /  INSPECT', size=20, color=OCHRE, weight=750),
        text(50, 386, inspect_id, size=21, color=GRAY_TEXT, face="mono", label="inspect-uuid"),
        text(547, 306, "LINKS IN THE SELECTED GRAPH", size=20, color=OCHRE, weight=750),
    ]
    for y, edge in zip((345, 382), edges, strict=True):
        target_id = edge["target"]
        target_name, target = names[target_id], records[target_id]
        content.extend([
            text(547, y, edge["relation"], size=20, color=GRAY_TEXT, face="mono"),
            arrow(f"M694 {y - 7}H726m-9 -6 9 6-9 6", color=OCHRE),
            text(741, y, f'{target_name}  ·  {target["title"]}', size=20, weight=700),
        ])

    content.extend([
        rule(50, 413, 1070, color=OCHRE, width=2),
        text(50, 449, "CITATION AUDIT", size=22, color=OCHRE, weight=750),
        text(50, 481, f'{publisher["callsign"]} uses both {citing["callsign"]} and {source["callsign"]}.',
             size=23),
        box(50, 505, 5, 87, OCHRE),
        text(72, 541, f'“{citation["quotation"]}”', size=32, weight=650, face="serif"),
        text(72, 576, "Matching quotation  ·  Purpose: " + citation["purpose"], size=21, color=OCHRE),
        text(50, 639, "EXACT REVISION LEDGER", size=21, color=OCHRE, weight=750),
        rule(50, 653, 1070, color=OCHRE_LINE, width=1),
    ])
    for top, item, role, envelope, envelope_id, revision_id in (
        (662, citing, "CITING", by_name[citing["callsign"]]["surfaces"]["b"], "citing-envelope", "citing-revision"),
        (842, source, "SOURCE", source["envelope"], "cited-envelope", "source-revision"),
    ):
        record = records[item["canonical_id"]]
        section = item["heading"].split(".", 1)[0]
        content.extend([
            text(55, top + 34, f'{item["callsign"]} §{section}  /  {role}', size=22, weight=750, color=OCHRE),
            text(435, top + 34, f'{record["title"]}  ·  {item["heading"]}', size=24, weight=750),
            text(55, top + 78, envelope, size=24, face="mono", label=envelope_id),
            text(55, top + 114, "SHA-256  " + item["sha256"], size=22, face="mono", label=revision_id),
        ])
    content.extend([
        arrow("M64 796V834m-7 -11 7 11 7-11", color=OCHRE),
        text(87, 824, "cites", size=21, weight=750, color=OCHRE),
        rule(50, 991, 1070, color=OCHRE, width=3),
    ])
    return svg(
        1053, title,
        "The exact INSPECT envelope under the full Harbor registry and graph resolves to the inspection "
        "task. The selected graph links the task to the Field checklist and Field team. The editorial "
        "check finds both documents among publication’s inputs, ties the guide’s citation to exact "
        f"document revisions and section locations, and verifies the matching quotation: {citation['quotation']}",
        content, paper=OCHRE_PAPER,
    )


def portfolio_svg(report):
    title = "Check whether the handoff will resolve"
    content = [
        text(35, 52, "PORTFOLIO COMPARISON", size=22, color=BLUE, weight=750),
        text(33, 119, title, size=48, weight=750, face="serif"),
        text(35, 159, "Replay one reference against different pinned files at one UTC time.", size=25),
        rule(35, 187, 1085, color=BLUE, width=3),
    ]
    for x, label, value in (
        (35, "ROWS", "Ordered envelopes"),
        (385, "COLUMNS", "Ordered, pinned pairs"),
        (735, "AS OF", "One UTC evaluation time"),
    ):
        content.extend([
            text(x, 221, label, size=19, color=BLUE, weight=750),
            text(x, 255, value, size=24, weight=740),
        ])
    content.extend([
        text(35, 325, "Where lookup stops", size=34, weight=750, face="serif"),
        box(35, 346, 1050, 44, BLUE),
        text(49, 375, "LAST CHECK", size=19, color=WHITE, weight=750),
        text(538, 375, "OUTCOME", size=19, color=WHITE, weight=750),
        text(802, 375, "DATA RETURNED", size=19, color=WHITE, weight=750),
    ])
    stages = (
        ("Scope", "Namespace or epoch differs", "out-of-scope", "Scope mismatch", "Status only"),
        ("Registry", "No matching binding", "absent", "In-scope miss", "Status only"),
        ("Graph", "No graph record", "registry-only", "Registry only", "UUID and callsign"),
        ("Result", "Both lookups succeeded", "typed", "Typed record", "Identity and record"),
    )
    outcomes = {}
    for top, (name, condition, status, outcome, fields) in zip((390, 443, 496, 549), stages, strict=True):
        outcomes[status] = outcome
        if status == "registry-only":
            content.append(box(35, top, 1050, 53, BLUE_PAPER))
        content.extend([
            rule(35, top + 53, 1085, color=BLUE_LINE, width=1),
            text(49, top + 35, name, size=25, weight=750),
            text(194, top + 35, condition, size=22, color=GRAY_TEXT),
            text(538, top + 35, outcome, size=24, weight=750, label=f"portfolio-{status}"),
            text(802, top + 35, fields, size=23),
        ])
    content.extend([
        '<path d="M35 390V602M518 390V602M782 390V602M1085 390V602" '
        f'stroke="{BLUE_LINE}"/>',
        text(35, 656, "One checked row across three views", size=31, weight=750, face="serif"),
        box(35, 674, 1050, 111, WHITE, stroke=BLUE),
        box(35, 674, 1050, 44, BLUE_PAPER),
    ])
    leak = next(row for row in report["rows"] if row["label"] == "LEAK")
    scope = f'{leak["namespace"]}/{leak["epoch"]}'
    content.extend([
        text(49, 704, "REFERENCE", size=19, color=BLUE, weight=750),
        text(49, 746, "LEAK", size=27, weight=750),
        text(49, 773, scope, size=18, color=GRAY_TEXT, face="mono"),
        rule(35, 718, 1085, color=BLUE, width=1),
    ])
    replay_summary = []
    for x, column, cell in zip((239, 517, 795), report["columns"], leak["cells"], strict=True):
        status = cell["status"]
        identifier = "portfolio-example-" + column["label"].lower().replace(" ", "-")
        replay_summary.append(f'{column["label"]} gives {outcomes[status].lower()}')
        content.extend([
            f'<path d="M{x} 674V785" stroke="{BLUE}"/>',
            text(x + 13, 704, column["label"], size=20, weight=750, color=BLUE),
            text(x + 13, 759, outcomes[status], size=24, weight=750, label=identifier),
        ])

    content.extend([
        text(35, 842, "Verify the exported pair", size=34, weight=750, face="serif"),
        rule(35, 863, 1085, color=BLUE, width=2),
        text(35, 900, "portfolio.json", size=26, color=BLUE, face="mono", weight=750),
        text(606, 900, "portfolio.png", size=26, color=BLUE, face="mono", weight=750),
        text(35, 929, "Ordered results, selected pins and UTC time", size=21),
        text(606, 929, "Reproducible image of the ordered results", size=21),
        text(35, 957, "Includes the expected PNG digest", size=21, color=GRAY_TEXT),
        text(606, 957, "Match its digest against the JSON value", size=21, color=GRAY_TEXT),
        rule(35, 976, 1085, color=BLUE_LINE, width=1),
        text(35, 1011, "Verify both files against trusted digests, then check the JSON-to-PNG binding.", size=22),
    ])
    replay_detail = ", ".join(replay_summary)
    return svg(
        1040, title,
        "A portfolio fixes an ordered list of canonical envelopes, ordered snapshot pairs, and one "
        "UTC evaluation time. A valid cell first checks scope, then looks for the value in the "
        "registry, then joins its UUID to the graph. Scope mismatch and registry absence report a status. "
        "A registry-only cell also returns the UUID and callsign. Successful graph resolution adds the "
        "record kind, title, and links to that identity. "
        f"In the manuscript LEAK replay, {replay_detail}. Canonical JSON stores the full results and "
        "expected PNG hash. Verification uses trusted digests for both files and checks their binding.",
        content,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the checked-in cover and plate SVGs")
    args = parser.parse_args()

    def read(path):
        return json.loads((ROOT / path).read_bytes())

    index = read(INDEX)
    source = Path("examples/heading-index")
    codes = read("examples/project/codes.json")
    graph = read("examples/project/graph.json")
    citation = read("examples/project/citation-evidence.json")
    figures = {
        "cover": overview_svg(index),
        "graphical-abstract": abstract_svg(index),
        "graphical-case": harbor_svg(codes, citation, graph),
        "graphical-verification": portfolio_svg(read(source / "reading-portfolio.json")),
    }
    for name, expected in figures.items():
        path = FIGURE.with_name(name + ".svg")
        if args.check:
            if path.read_text(encoding="utf-8") != expected:
                parser.exit(1, f"{path.name} differs from the checked cover or plate source\n")
        else:
            path.write_text(expected, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
