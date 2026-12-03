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
    title = "One envelope. Selected records."
    height = 711
    parts = [
        box(0, 0, 1120, height, "#262626", stroke="none", radius=0),
        text(48, 53, "CALLSIGNER", size=23, color=ACCENT_ON_DARK, weight=750),
        text(46, 116, title, size=52, color=WHITE, weight=750),
        text(48, 158, "Carry a reference between systems and resolve it offline.",
             size=25, color=LIGHT_TEXT),
        box(48, 196, 1024, 110, WHITE, stroke="none"),
        text(73, 232, "Derive a scoped value", size=23, weight=750, label="cover-derive"),
        text(73, 276, "cs1 : namespace : epoch : surface : payload : checksum",
             size=26, color=INK, mono=True),
        '<path d="M470 306v29l-7-8m7 8 7-8" fill="none" stroke="#ffaaa4" '
        'stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>',
        text(48, 361, "INPUTS", size=20, color=ACCENT_ON_DARK, weight=750),
        text(438, 361, "USE THE SAME ENVELOPE", size=20, color=ACCENT_ON_DARK, weight=750),
    ]
    for y, extra, command, result, label in (
        (413, "Envelope alone", "Decode", "Scoped code value", "cover-decode"),
        (473, "Add registry, pin, and time", "Expand", "UUID and callsign", "cover-expand"),
        (533, "Add bound graph and pin", "Resolve", "Typed record and links", "cover-resolve"),
    ):
        parts.extend([
            f'<path d="M48 {y - 35}H1072" stroke="#686868"/>',
            text(48, y, extra, size=24, color=LIGHT_TEXT),
            text(438, y, command, size=28, color=WHITE, weight=750, label=label),
            arrow(596, y - 8, 659, color=ACCENT_ON_DARK),
            text(690, y, result, size=25, color=WHITE, weight=650),
        ])
    parts.extend([
        '<path d="M48 558H1072" stroke="#686868"/>',
        text(48, 608, "Export", size=23, color=WHITE, weight=750, label="cover-export"),
        text(150, 608, "Compare selected views.", size=22, color=LIGHT_TEXT),
        '<path d="M532 582V620" stroke="#686868"/>',
        text(568, 608, "Verify export", size=23, color=WHITE, weight=750,
             label="cover-verify-export"),
        text(749, 608, "Check exact output bytes.", size=22, color=LIGHT_TEXT),
        text(48, 668, "Your application enrolls records, chooses trusted pins, and controls access.",
             size=22, color=LIGHT_TEXT, label="cover-application"),
    ])
    return svg(
        height, title,
        "Carry one scoped envelope between systems. Decode it alone to read the scope and value. "
        "Supply a selected registry, pin, and time to obtain a UUID and callsign. A bound graph "
        "and its pin add a typed record and links. Compare selected views in an export and check "
        "the resulting artifact bytes. The application controls enrollment, trusted pins, and access.",
        parts,
    )


def abstract_svg(index):
    leak = index["headings"]["LEAK"]
    title = "Issue a reference. Resolve it offline."
    content = opening(
        "GRAPHICAL ABSTRACT",
        title,
        "The envelope travels with the reference. The reader chooses the lookup data.",
    )
    content.append(text(36, 203, "ISSUE", size=21, color=ACCENT, weight=750))
    for x, heading, lines in (
        (36, "Issuance inputs", ("Canonical UUIDv7", "Namespace and epoch", "32-byte secret seed")),
        (400, "Keyed derivation", ("HMAC-SHA-256", "Keep the first 128 bits", "Reject reserved values")),
        (764, "Render the envelope",
         ("v  proquints · b  z-base-32", "e  experimental emoji16-v1", "Append public checksum")),
    ):
        content.extend([
            box(x, 218, 320, 116, PAPER),
            text(x + 16, 249, heading, size=24, weight=750),
            *[text(x + 16, 275 + 22 * row, line, size=20, color=GRAY_TEXT)
              for row, line in enumerate(lines)],
        ])
    content.extend([
        arrow(362, 277, 393, color=ACCENT),
        arrow(726, 277, 757, color=ACCENT),
        '<path d="M924 334v16l-6-6m6 6 6-6" fill="none" stroke="#a12427" stroke-width="3" '
        'stroke-linecap="round" stroke-linejoin="round"/>',
        box(36, 352, 1048, 98, "#303030", stroke="none"),
        text(55, 385, "SHARED ENVELOPE", size=19, color=ACCENT_ON_DARK, weight=750),
        text(55, 426, "cs1:<namespace>:<epoch>:<surface>:<payload>:<checksum>",
             size=26, color=WHITE, mono=True, label="abstract-envelope-format"),
        text(36, 489, "USE", size=21, color=ACCENT, weight=750),
        text(760, 489, "INDEPENDENT CHECKS", size=21, color=ACCENT, weight=750),
        '<path d="M106 450v49l-6-6m6 6 6-6" fill="none" stroke="#a12427" stroke-width="3" '
        'stroke-linecap="round" stroke-linejoin="round"/>',
    ])

    for y, height, operation, evidence, inputs, identifier in (
        (506, 86, "Decode", "Scope and 128-bit value", ("Check syntax and public checksum",),
         "abstract-decode"),
        (614, 103, "Expand", "UUID and callsign for an exact match",
         ("Selected registry, expected SHA-256, and UTC time", "Match namespace and epoch"),
         "abstract-registry"),
        (739, 86, "Resolve", "Typed record and relations",
         ("Also supply a bound graph and expected SHA-256",), "abstract-graph"),
    ):
        content.extend([
            box(36, y, 686, height, PAPER if operation != "Resolve" else ACCENT_PAPER),
            text(55, y + 41, operation, size=26, weight=750),
            text(190, y + 35, evidence, size=24, weight=750, label=identifier),
            *[text(190, y + 64 + 22 * row, line, size=19, color=GRAY_TEXT)
              for row, line in enumerate(inputs)],
        ])
    for y in (592, 717):
        content.append(
            f'<path d="M106 {y + 2}v17l-6-6m6 6 6-6" fill="none" stroke="#a12427" '
            'stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    content.extend([
        arrow(727, 548, 754, color=ACCENT),
        box(760, 506, 324, 146, WHITE, stroke="#b8b8b8"),
        text(777, 541, "Keyed verification", size=24, weight=750, label="abstract-verify"),
        text(777, 570, "Seed and expected UUIDv7", size=20, color=GRAY_TEXT),
        text(777, 597, "Expected scope", size=20, color=GRAY_TEXT),
        text(777, 629, "Static derivation verdict", size=21, color=ACCENT, weight=750),
        box(760, 671, 324, 154, WHITE, stroke="#b8b8b8"),
        text(777, 705, "Application authority", size=24, weight=750),
        text(777, 735, "Select trusted pins.", size=19, color=GRAY_TEXT),
        text(777, 763, "Verify publisher attestations.", size=19, color=GRAY_TEXT),
        text(777, 791, "Authenticate live parties.", size=19, color=GRAY_TEXT),
        box(36, 855, 1048, 129, "#303030", stroke="none"),
        text(55, 888, "MANUSCRIPT EXAMPLE", size=18, color=ACCENT_ON_DARK, weight=750),
        text(55, 925, leak["envelope"], size=23, color=WHITE, mono=True, label="abstract-envelope"),
        text(55, 961, "TYPED RESULT", size=18, color=ACCENT_ON_DARK, weight=750),
        text(225, 961, leak["title"], size=22, color=WHITE, weight=750, label="abstract-title"),
    ])
    return svg(
        1008,
        title,
        "An issuer derives a 128-bit value with HMAC-SHA-256 over the scope and UUIDv7 under a "
        "secret seed and renders it with a public checksum. Readers decode the shared envelope. "
        "An optional keyed check compares the expected identity and scope with the issued value. "
        "An independently selected registry, expected digest, and evaluation time support exact "
        "scoped lookup for a UUID and callsign. A bound, pinned graph adds a typed record and "
        "relations. Pin provenance, publisher attestations, and live authentication belong to the "
        "application. The sample resolves a manuscript heading using the full selected pair.",
        content,
    )


def harbor_svg(codes, evidence, graph):
    title = "Trace a task to the cited passage"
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
    content = opening(
        "WORKED CASE   /   " + project["title"].upper(), title,
        "Resolve INSPECT in the full Harbor selection, then verify the guide’s source.",
    )
    content += [
        text(36, 207, "FULL REGISTRY + GRAPH", size=18, color=ACCENT, weight=750),
        text(419, 207, f'{selection["namespace"]}/{selection["epoch"]}', size=21, mono=True),
        text(675, 207, "As of  " + selection["at"], size=20, color=GRAY_TEXT, mono=True),
        box(36, 227, 1048, 78, "#303030", stroke="none", radius=8),
        text(54, 253, "ISSUED TASK REFERENCE", size=17, color=ACCENT_ON_DARK, weight=750),
        text(54, 286, by_name["INSPECT"]["surfaces"]["b"], size=24, color=WHITE, mono=True,
             label="inspect-envelope"),
        box(36, 327, 467, 144, PANEL, radius=8),
        text(54, 358, "TYPED RESULT", size=17, color=ACCENT, weight=750),
        text(54, 391, f'INSPECT  ·  {inspect["kind"].capitalize()}', size=21, weight=720),
        text(54, 423, inspect["title"], size=26, weight=750),
        text(54, 452, inspect_id, size=18, mono=True, color=GRAY_TEXT, label="inspect-uuid"),
        box(519, 327, 565, 144, PAPER, radius=8),
        text(537, 358, "OUTGOING LINKS IN THE SELECTED GRAPH", size=17, color=SECTION_INK, weight=750),
    ]
    for y, edge in zip((395, 438), edges, strict=True):
        target_id = edge["target"]
        target_name, target = names[target_id], records[target_id]
        content += [
            text(537, y, edge["relation"], size=18, mono=True),
            arrow(667, y - 6, 709, color=ACCENT),
            text(726, y, f'{target_name}  ·  {target["title"]}', size=20, weight=680),
        ]

    content += [
        text(36, 512, "EDITORIAL POLICY", size=18, color=ACCENT, weight=750),
        text(267, 512, f'{publisher["callsign"]} uses both {citing["callsign"]} and {source["callsign"]}.',
             size=23, weight=700),
        box(36, 533, 1048, 508, PAPER, radius=8),
        text(54, 567, "CITATION BETWEEN TWO CHECKED REVISIONS", size=17, color=SECTION_INK, weight=750),
        text(54, 612, f'{citing["callsign"]} §{citing["heading"].split(".", 1)[0]}', size=30, weight=750),
        text(240, 594, "cites", size=19, color=ACCENT, weight=740),
        arrow(216, 609, 314, color=ACCENT),
        text(334, 612, f'{source["callsign"]} §{source["heading"].split(".", 1)[0]}', size=30, weight=750),
    ]
    for y, item, role, envelope, envelope_id, revision_id in (
        (662, citing, "Citing", by_name[citing["callsign"]]["surfaces"]["b"],
         "citing-envelope", "citing-revision"),
        (785, source, "Source", source["envelope"], "cited-envelope", "source-revision"),
    ):
        record = records[item["canonical_id"]]
        content += [
            text(54, y, f'{role}  ·  {record["title"]}  ·  {item["heading"]}', size=23, weight=740),
            text(54, y + 35, envelope, size=22, mono=True, label=envelope_id),
            text(54, y + 65, "SHA-256  " + item["sha256"], size=20, mono=True, label=revision_id),
        ]
    content += [
        f'<path d="M54 750H1066" stroke="{LINE}" stroke-width="2"/>',
        box(54, 882, 1012, 100, ACCENT_PAPER, stroke="none", radius=8),
        text(70, 912, "MATCHING QUOTATION", size=17, color=ACCENT, weight=750),
        text(70, 953, f'“{citation["quotation"]}”', size=26, weight=740),
        text(54, 1016, "Purpose · " + citation["purpose"], size=20, color=GRAY_TEXT),
    ]
    return svg(
        1065, title,
        "The exact INSPECT envelope under the full Harbor registry and graph resolves to the inspection "
        "task. The selected graph links the task to the Field checklist and Field team. The editorial "
        "check finds both documents among publication’s inputs, ties the guide’s citation to exact "
        "document revisions and section locations, and compares the quotation.", content,
    )


def portfolio_svg(report):
    title = "One envelope, four possible outcomes"
    content = opening(
        "PORTFOLIO COMPARISON",
        title,
        "Keep the queries fixed. Apply them to each selected registry and graph pair.",
    )
    for x, label, value in (
        (36, "ROWS", "Ordered envelopes"),
        (390, "COLUMNS", "Ordered, pinned pairs"),
        (744, "AS OF", "One UTC evaluation time"),
    ):
        content.extend([
            box(x, 185, 340, 80, PAPER, radius=8),
            text(x + 14, 215, label, size=18, color=ACCENT, weight=750),
            text(x + 14, 246, value, size=20, weight=720),
        ])

    content.extend([
        text(36, 312, "Where each lookup stops", size=29, weight=750),
        text(36, 343, "A cell starts with a valid envelope and an admitted snapshot pair.",
             size=21, color=GRAY_TEXT),
    ])
    stages = (
        ("Scope", "Match envelope scope", "Mismatch", "out-of-scope", "Scope mismatch", "Status only"),
        ("Registry", "Find the scoped value", "No binding", "absent", "In-scope miss", "Status only"),
        ("Graph", "Join on the UUID", "No graph record", "registry-only", "Registry only", "UUID and callsign"),
        ("Result", "Both lookups succeeded", "Success", "typed", "Typed record", "Identity, kind, title, links"),
    )
    positions = (36, 302, 568, 834)
    outcomes = {}
    for x, (name, operation, condition, status, outcome, fields) in zip(positions, stages, strict=True):
        outcomes[status] = outcome
        highlighted = status == "registry-only"
        result_color = ACCENT if highlighted else INK
        content.extend([
            box(x, 362, 250, 79, PAPER, radius=8),
            text(x + 15, 394, name, size=24, weight=740),
            text(x + 15, 423, operation, size=18, color=GRAY_TEXT),
            f'<path d="M{x + 163} 441V463" stroke="{ACCENT if highlighted else LINE}" stroke-width="3"/>',
            text(x + 14, 456, condition, size=18, color=GRAY_TEXT),
            box(x, 463, 250, 71, ACCENT_PAPER if highlighted else PAPER,
                stroke=ACCENT if highlighted else LINE, radius=8),
            text(x + 15, 494, outcome, size=22, weight=750, color=result_color, label=f"portfolio-{status}"),
            text(x + 15, 519, fields, size=18, color=result_color),
        ])
    for x in positions[:-1]:
        content.append(arrow(x + 250, 402, x + 266))

    leak = next(row for row in report["rows"] if row["label"] == "LEAK")
    scope = f'{leak["namespace"]}/{leak["epoch"]}'
    content.extend([
        box(36, 566, 1048, 179, PANEL, radius=8),
        text(52, 599, f"CHECKED EXAMPLE  /  LEAK IN {scope.upper()}", size=18, color=ACCENT, weight=740),
        text(52, 632, "One row from the manuscript heading replay", size=22, weight=720),
    ])
    for x, column, cell in zip((52, 395, 738), report["columns"], leak["cells"], strict=True):
        status = cell["status"]
        highlighted = status == "registry-only"
        identifier = "portfolio-example-" + column["label"].lower().replace(" ", "-")
        content.extend([
            box(x, 654, 330, 73, WHITE, stroke=ACCENT if highlighted else LINE, radius=7),
            text(x + 13, 680, column["label"], size=18, weight=740, color=GRAY_TEXT),
            text(x + 13, 711, outcomes[status], size=23, weight=750,
                 color=ACCENT if highlighted else INK, label=identifier),
        ])

    content.append(text(36, 794, "Export and verify the two files", size=29, weight=750))
    for x, filename, line, detail in (
        (36, "portfolio.json", "Full results, selected pins, and UTC time", "Records the SHA-256 of the PNG"),
        (570, "portfolio.png", "Reproducible image of the ordered outcomes", "Check against the PNG digest in JSON"),
    ):
        content.extend([
            box(x, 815, 514, 126, "#303030", stroke="none", radius=8),
            text(x + 16, 850, filename, size=25, color=ACCENT_ON_DARK, mono=True, weight=750),
            text(x + 16, 886, line, size=19, color=WHITE),
            text(x + 16, 918, detail, size=19, color=LIGHT_TEXT),
        ])
    content.append(text(36, 980, "Verify both exact files against trusted digests and check the JSON-to-PNG binding.",
                        size=21, color=GRAY_TEXT))
    return svg(
        1010, title,
        "A portfolio fixes an ordered list of canonical envelopes, ordered snapshot pairs, and one "
        "UTC evaluation time. A valid cell first checks scope, then looks for the value in the "
        "registry, then joins its UUID to the graph. Scope mismatch and registry absence report a status. "
        "A registry-only cell also returns the UUID and callsign. Successful graph resolution adds the "
        "record kind, title, and links. The LEAK replay illustrates three outcomes using the manuscript "
        "heading dataset. Canonical JSON stores the full results and the expected PNG hash. File "
        "verification uses trusted expected digests for both artifacts and checks their binding.",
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
