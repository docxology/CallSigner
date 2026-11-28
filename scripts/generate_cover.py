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
        text(36, 43, tag, size=19, color=ACCENT, weight=750),
        text(36, 101, heading, size=47, weight=750),
        text(36, 142, strap, size=23, color=GRAY_TEXT),
        f'<path d="M36 164H1084" stroke="{LINE}" stroke-width="2"/>',
        f'<path d="M36 164H122" stroke="{ACCENT}" stroke-width="4"/>',
    ]


def overview_svg():
    title = "Carry one reference across systems"
    parts = [
        text(44, 45, "CALLSIGNER  /  PORTABLE RECORD REFERENCES",
             size=21, color=ACCENT_ON_DARK, weight=740),
        text(42, 106, title, size=51, color=WHITE, weight=750),
        text(44, 150, "Issue a scoped code. Resolve it offline against selected data.", size=25,
             color=LIGHT_TEXT),
        box(42, 187, 1036, 143, PAPER, stroke="none"),
        text(64, 223, "ISSUE", size=18, color=ACCENT, weight=740),
        text(604, 223, "SHARE", size=18, color=ACCENT, weight=740),
        text(64, 267, "Derive a scoped value", size=28, weight=740, label="cover-derive"),
        text(64, 303, "UUIDv7, secret seed, namespace and epoch", size=20, color=GRAY_TEXT),
        arrow(493, 263, 573, color=ACCENT),
        text(604, 267, "Carry the envelope", size=28, weight=740),
        text(604, 303, "z-base-32, proquints, or Emoji16", size=20, color=GRAY_TEXT),
        text(44, 384, "CHOOSE HOW MUCH TO RESOLVE", size=20, color=ACCENT_ON_DARK, weight=740),
    ]
    for x, label, action, detail, ident in (
        (42, "Decode", "Scoped code value", "Envelope and checksum", "cover-decode"),
        (393, "Expand", "UUID and callsign", "Selected registry, pin and time", "cover-expand"),
        (744, "Resolve", "Typed record and links", "Also supply a bound graph and pin", "cover-resolve"),
    ):
        parts.extend([
            box(x, 407, 334, 141, "#303030", stroke="#797979"),
            text(x + 18, 448, label, size=28, color=WHITE, weight=750, label=ident),
            text(x + 18, 489, action, size=21, color=LIGHT_TEXT, weight=680),
            text(x + 18, 524, detail, size=17, color=LIGHT_TEXT),
        ])
    parts.extend([
        text(44, 603, "COMPARE OR CHECK A HANDOFF", size=20, color=ACCENT_ON_DARK, weight=740),
        box(42, 626, 1036, 158, PAPER, stroke="none"),
        text(64, 671, "Export", size=28, weight=740, label="cover-export"),
        text(64, 709, "Run the same references across selected views.", size=19, color=GRAY_TEXT),
        text(64, 744, "Keep canonical JSON and a reproducible PNG.", size=19, color=GRAY_TEXT),
        f'<path d="M558 647V765" stroke="{LINE}" stroke-width="2"/>',
        text(583, 671, "Verify export", size=28, weight=740, label="cover-verify-export"),
        text(583, 709, "Check both files against trusted expected digests.", size=19, color=GRAY_TEXT),
        text(583, 744, "Confirm the JSON binds the received PNG.", size=19, color=GRAY_TEXT),
        text(44, 839, "Your application enrolls records, chooses trusted pins, and controls access.",
             size=23, color=WHITE, label="cover-application"),
    ])
    return svg(
        876, title,
        "CallSigner issues a stable scoped reference and provides three levels of offline lookup. "
        "Decoding checks the envelope and recovers its value. An admitted registry binds the "
        "value to an identity. A bound graph adds a typed record and directed relations. "
        "Portfolio export compares the same envelopes across selected views and creates canonical "
        "JSON and a PNG. Artifact verification checks exact bytes against trusted digests. "
        "The application enrolls identities, selects trust inputs, and makes access decisions.",
        parts, dark=True,
    )


def abstract_svg(index):
    leak = index["headings"]["LEAK"]
    title = "A portable code carries a reference"
    content = opening(
        "GRAPHICAL ABSTRACT",
        title,
        "Issue it in a named scope. Decode, verify, and resolve it with different inputs.",
    )
    content.extend([
        text(36, 204, "Issue a scoped code", size=25, weight=750),
        text(550, 204, "Check for collisions before enrolling a binding.", size=20, color=GRAY_TEXT),
    ])
    for x, heading, lines in (
        (36, "Choose inputs", ("Canonical UUIDv7", "Namespace and epoch", "32-byte secret seed")),
        (400, "Derive a value", ("HMAC-SHA-256", "First 128 bits", "Reject reserved values")),
        (764, "Render the value", ("v proquint · b z-base-32", "e experimental emoji16-v1", "Append a public checksum")),
    ):
        content.extend([
            box(x, 220, 320, 125, PAPER),
            text(x + 20, 252, heading, size=25, weight=750),
            *[text(x + 20, 279 + 25 * row, line, size=21, color=GRAY_TEXT)
              for row, line in enumerate(lines)],
        ])
    content.extend([
        arrow(365, 281, 390, color=ACCENT),
        arrow(729, 281, 754, color=ACCENT),
        box(36, 362, 1048, 102, "#303030", stroke="none"),
        text(56, 397, "Envelope format · same value on every surface", size=22,
             color=ACCENT_ON_DARK, weight=750),
        text(56, 437, "cs1:<namespace>:<epoch>:<surface>:<payload>:<checksum>",
             size=26, color=WHITE, mono=True, label="abstract-envelope-format"),
        text(36, 505, "Inspect or resolve a received code", size=25, weight=750),
    ])

    for y, operation, output, check, fill, identifier in (
        (521, "Decode", "Scope and 128-bit value", "Check canonical spelling and public checksum",
         PAPER, "abstract-decode"),
        (630, "Registry", "UUID and callsign for an exact match", "Check SHA-256 pin and UTC freshness",
         MID_GRAY, "abstract-registry"),
        (739, "Graph", "Typed record and relations", "Check graph pin and registry binding",
         ACCENT_PAPER, "abstract-graph"),
    ):
        content.extend([
            box(36, y, 681, 92, fill, stroke=ACCENT if operation == "Graph" else LINE),
            text(56, y + (44 if operation == "Graph" else 54), operation, size=26, weight=750),
            text(218, y + 37, output, size=23, weight=750, label=identifier),
            text(218, y + 68, check, size=20, color=GRAY_TEXT),
        ])
    content.append(text(56, 809, "Optional", size=20, color=GRAY_TEXT))
    for y in (613, 722):
        content.append(f'<g transform="rotate(90 105 {y})">{arrow(105, y, 122, color=ACCENT)}</g>')
    content.extend([
        arrow(717, 566, 752, color=ACCENT),
        box(752, 521, 332, 168, WHITE, stroke=ACCENT),
        text(771, 555, "Optional keyed check", size=24, weight=750, label="abstract-verify"),
        text(771, 587, "Seed and expected UUID", size=21, color=GRAY_TEXT),
        text(771, 615, "Namespace and epoch", size=21, color=GRAY_TEXT),
        text(771, 658, "Static derivation match", size=22, color=ACCENT, weight=750),
        box(752, 705, 332, 126, PAPER),
        text(771, 741, "Independent trust", size=24, weight=750),
        text(771, 776, "Caller selects trusted pins.", size=20, color=GRAY_TEXT),
        text(771, 805, "App authenticates parties.", size=20, color=GRAY_TEXT),
        box(36, 860, 1048, 173, "#303030", stroke="none"),
        text(56, 895, "MANUSCRIPT REPLAY", size=19, color=ACCENT_ON_DARK, weight=750),
        text(315, 895, f'LEAK under {leak["parent"]}', size=22, color=LIGHT_TEXT),
        text(56, 935, leak["envelope"], size=24, color=WHITE, mono=True, label="abstract-envelope"),
        text(56, 973, leak["title"], size=23, color=WHITE, weight=750, label="abstract-title"),
        text(56, 1008, "The heading index gives the full registry and graph pins and the UTC evaluation time.",
             size=20, color=LIGHT_TEXT),
    ])
    return svg(
        1054,
        title,
        "To issue a scoped reference, derive a 128-bit value from a canonical UUIDv7, namespace, "
        "and epoch using the caller's secret seed. Render the value in a canonical envelope with "
        "a public checksum. Decode recovers the scope and value. An optional keyed check compares "
        "a static derivation against the code using the seed and expected identity and scope. "
        "With an independently chosen registry digest and UTC evaluation time, scoped lookup "
        "returns the UUID and callsign. A separately pinned graph bound to that registry can "
        "return the typed record and its relations. Applications authenticate live counterparties "
        "separately. The manuscript replay is one concrete example under INFO.",
        content,
    )


def harbor_svg(codes, evidence, graph):
    title = "Follow the work to its source"
    named_codes = codes["codes"]
    names = {entry["canonical_id"]: name for name, entry in named_codes.items()}
    records = {names[entry["canonical_id"]]: entry for entry in graph["records"]}
    project = evidence["project"]["callsign"]
    context = evidence["selection"]
    citation = evidence["citation"]
    citing, source = citation["citing"], citation["source"]

    # Each box is positioned explicitly to keep directed lines clear of text.
    boxes = {
        "INSPECT": (54, 386, 288, MID_GRAY), "PUBLISH": (54, 517, 288, MID_GRAY),
        "CHECKLIST": (453, 386, 244, PAPER), "GUIDE": (453, 517, 244, PAPER),
        "FIELD": (835, 386, 227, PANEL), "REVIEW": (835, 517, 227, PANEL),
    }
    members = {names[edge["target"]] for edge in records[project]["relations"]
               if edge["relation"] == "contains"}
    if members != boxes.keys():
        raise ValueError("the Harbor diagram layout must cover every project member")

    def routed_arrow(points, color, *, dashed=False):
        (previous_x, previous_y), (x, y) = points[-2:]
        dx = (x > previous_x) - (x < previous_x)
        dy = (y > previous_y) - (y < previous_y)
        route = "M" + "L".join(f"{px} {py}" for px, py in points)
        head = (
            f"M{x - 10 * dx + 6 * dy} {y - 10 * dy - 6 * dx}"
            f"L{x} {y}L{x - 10 * dx - 6 * dy} {y - 10 * dy + 6 * dx}"
        )
        stroke = f'fill="none" stroke="{color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
        dashes = ' stroke-dasharray="8 6"' if dashed else ""
        return f'<path d="{route}" {stroke}{dashes}/><path d="{head}" {stroke}/>'

    content = opening(
        "WORKED EXAMPLE   /   FICTIONAL HARBOR ACCESS SURVEY", title,
        "Both tasks use the Field checklist. The guide points to an exact revision.",
    )
    content += [
        box(36, 182, 1048, 68, "#303030", stroke="none"),
        text(54, 206, "ISSUED TASK REFERENCE   /   INSPECT", size=17, color=ACCENT_ON_DARK, weight=740),
        text(54, 233, named_codes["INSPECT"]["surfaces"]["b"], size=24, color=WHITE,
             mono=True, label="inspect-envelope"),
        box(36, 266, 1048, 373, WHITE),
        text(54, 300, f'{project}  ·  {records[project]["title"]}', size=25, weight=740),
        text(731, 300, f'{len(members)} members in {context["namespace"]} / {context["epoch"]}',
             size=22, color=GRAY_TEXT),
    ]
    for x, label in ((54, "TASKS"), (453, "DOCUMENTS"), (835, "TEAMS")):
        content.append(text(x, 335, label, size=19, color=ACCENT, weight=740))

    for name, (x, y, width, fill) in boxes.items():
        content += [
            box(x, y, width, 75, fill),
            text(x + 14, y + 31, name, size=25, weight=750),
            text(x + 14, y + 60, records[name]["title"], size=20, color=GRAY_TEXT),
        ]

    for name, (x, y, width, _) in boxes.items():
        for edge in records[name]["relations"]:
            relation = edge["relation"]
            target_x, target_y, target_width, _ = boxes[names[edge["target"]]]
            relation_label = relation.replace("-", " ")
            if relation == "assigned-to":
                origin = x + width // 2
                target = target_x + target_width // 2
                upper = y < 500
                track = 360 if upper else 615
                start = y if upper else y + 75
                end = target_y if upper else target_y + 75
                content += [
                    routed_arrow(((origin, start), (origin, track), (target, track), (target, end)),
                                 "#6d6d6d", dashed=True),
                    box(480, track - 14, 160, 28, WHITE, stroke="none", radius=0),
                    text(496, track + 7, relation_label, size=20, color=SECTION_INK),
                ]
            elif y == target_y:
                content += [
                    text(x + width + (30 if relation == "uses" else 9), y + 35,
                         relation_label, size=20, color=SECTION_INK),
                    arrow(x + width, y + 46, target_x),
                ]
            else:
                # Publication also uses the checklist on the inspection row.
                content += [
                    routed_arrow(((x + width, y + 20), (397, y + 20),
                                  (397, target_y + 65), (target_x, target_y + 65)), ACCENT),
                    text(410, 486, "also " + relation_label, size=20, color=ACCENT, weight=700),
                ]

    content += [
        text(36, 673, "REVISION-LINKED CITATION", size=19, color=ACCENT, weight=740),
        box(36, 691, 1048, 370, PAPER),
        text(54, 733, f'{citing["callsign"]} §{citing["heading"].split(".", 1)[0]}', size=27, weight=740),
        arrow(197, 723, 306, color=ACCENT),
        text(323, 733, f'{source["callsign"]} §{source["heading"].split(".", 1)[0]}',
             size=27, weight=740),
    ]
    for y, item, role, envelope, envelope_id, revision_id in (
        (772, citing, "Citing revision", named_codes[citing["callsign"]]["surfaces"]["b"],
         "citing-envelope", "citing-revision"),
        (882, source, "Source revision", source["envelope"], "cited-envelope", "source-revision"),
    ):
        content += [
            text(54, y, f'{role}  ·  {item["callsign"]}  ·  {item["heading"]}', size=22, weight=720),
            text(54, y + 30, envelope, size=21, mono=True, label=envelope_id),
            text(54, y + 57, "SHA-256  " + item["sha256"], size=19, mono=True, label=revision_id),
        ]
    content += [
        f'<path d="M54 846H1066" stroke="{LINE}" stroke-width="2"/>',
        box(54, 960, 1012, 82, ACCENT_PAPER, stroke="none"),
        text(70, 988, "VERIFIED QUOTATION", size=17, color=ACCENT, weight=740),
        text(70, 1024, f'“{citation["quotation"]}”', size=25, weight=700),
    ]
    return svg(
        1084, title,
        "The Harbor graph includes two tasks, two documents and two teams. Inspection uses the Field "
        "checklist and is assigned to the Field team. Publication uses both documents and is assigned "
        "to the Review desk. Each document points to its recorded author. A separate panel links "
        "Access guide section 2 to Field checklist section 1 and gives their complete revision hashes, "
        "the issued references and the checked quotation.", content,
    )


def portfolio_svg(report):
    title = "Compare lookup results across views"
    parts = opening("PORTFOLIO  /  COMPARE AND EXPORT", title,
                    "Choose the envelopes, snapshot pairs, and evaluation time.")
    parts.append(text(36, 208, "SELECT INPUTS", size=18, color=ACCENT, weight=750))
    for x, label, title_line, detail in (
        (36, "ROWS", "Ordered envelopes", "One canonical envelope per label"),
        (390, "COLUMNS", "Ordered snapshot pairs", "Pin the registry and bound graph"),
        (744, "AS OF", "One UTC instant", "Each registry must be fresh"),
    ):
        parts += [
            box(x, 226, 340, 106, PAPER, radius=8),
            text(x + 15, 251, label, size=16, color=SECTION_INK, weight=740),
            text(x + 15, 287, title_line, size=23, weight=740),
            text(x + 15, 312, detail, size=17, color=GRAY_TEXT),
        ]

    parts += [
        text(36, 379, "Resolve each row against each column", size=29, weight=750),
        text(36, 411, "Validate the snapshots and envelope before classifying the cell.",
             size=21, color=GRAY_TEXT),
        text(51, 449, "OUTCOME", size=17, color=SECTION_INK, weight=750),
        text(353, 449, "DECISION", size=17, color=SECTION_INK, weight=750),
        text(758, 449, "CELL CONTENTS", size=17, color=SECTION_INK, weight=750),
    ]
    outcomes = {
        "out-of-scope": ("Scope mismatch", "Namespace or epoch differs", "Status only"),
        "absent": ("In-scope miss", "Value has no registry binding", "Status only"),
        "registry-only": ("Registry only", "Binding found, graph record absent", "UUID and callsign"),
        "typed": ("Typed record", "Registry and graph both resolve", "UUID, callsign, kind, title, links"),
    }
    for index, (status, (label, decision, fields)) in enumerate(outcomes.items()):
        y = 462 + index * 54
        color = ACCENT if status == "registry-only" else INK
        parts += [
            box(36, y, 1048, 48, ACCENT_PAPER if status == "registry-only" else PAPER, radius=6),
            text(51, y + 21, label, size=20, color=color, weight=740, label=f"portfolio-{status}"),
            text(51, y + 39, status, size=14, mono=True, color=GRAY_TEXT),
            text(353, y + 30, decision, size=20),
            text(758, y + 30, fields, size=19, color=color),
        ]

    parts.append(text(36, 718, "Export the ordered results", size=29, weight=750))
    for x, file, first, second in (
        (36, "portfolio.json", "Canonical JSON with the full cell results,", "selected digests, UTC time, and PNG SHA-256."),
        (570, "portfolio.png", "Exact image bytes for the same ordered grid.", "Compare its hash with the PNG digest in JSON."),
    ):
        parts += [
            box(x, 735, 514, 108, "#2e2e2e", stroke="none", radius=8),
            text(x + 16, 768, file, size=23, color=ACCENT_ON_DARK, mono=True, weight=740),
            text(x + 16, 798, first, size=20, color=WHITE),
            text(x + 16, 824, second, size=19, color=LIGHT_TEXT),
        ]
    parts.append(text(36, 874, "Verify both file digests from a trusted source and check the JSON-to-PNG binding.",
                      size=21, color=GRAY_TEXT))

    leak = next(row for row in report["rows"] if row["label"] == "LEAK")
    scope = f'{leak["namespace"]}/{leak["epoch"]}'
    parts += [
        box(36, 898, 1048, 144, PANEL, radius=8),
        text(51, 925, "HEADING-INDEX EXAMPLE  /  ONE SELECTED ROW", size=16, color=ACCENT, weight=750),
        text(51, 952, f"LEAK in {scope}", size=20, weight=740),
        text(369, 952, "Outcomes from the complete package export", size=19, color=GRAY_TEXT),
    ]
    for x, column, cell in zip((51, 394, 737), report["columns"], leak["cells"], strict=True):
        status = cell["status"]
        parts += [
            box(x, 967, 332, 62, WHITE, radius=6),
            text(x + 12, 990, column["label"], size=16, color=SECTION_INK, weight=740),
            text(x + 12, 1017, outcomes[status][0], size=21, weight=740,
                 label="portfolio-example-" + column["label"].lower().replace(" ", "-"),
                 color=ACCENT if status == "registry-only" else INK),
        ]
    return svg(1064, title, "A portfolio evaluates ordered canonical envelopes against ordered pinned "
               "registry and graph pairs at one UTC time. Its four outcomes distinguish scope mismatch, "
               "an in-scope miss, a registry binding alone, and a typed record. Canonical JSON records "
               "the full ordered results and the SHA-256 of the exact PNG bytes. The heading-index "
               "example shows one selected row from the complete package export.", parts)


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
        "cover": overview_svg(),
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
