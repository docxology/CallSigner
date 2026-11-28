#!/usr/bin/env python3
"""Regenerate the four opening SVGs using checked manuscript and example data."""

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


def case_cards(y, cards, *, dark=False):
    """Display independent scope, exact coverage, and citation findings."""
    parts = []
    for x, (key, case) in zip((40, 569), cards.items(), strict=True):
        scope = case["scope"]
        pins = f'{scope["namespace"]}/{scope["epoch"]}'
        typed = "/".join(str(len(column["retained"])) for column in case["columns"])
        checked = sum(column["citation"]["status"] == "verified" for column in case["columns"])
        parts.extend([
            box(x, y, 511, 104, "#333333" if dark else PAPER, stroke="#797979" if dark else LINE),
            text(x + 16, y + 27, case["project_label"], size=19, mono=True,
                 color=ACCENT_ON_DARK if dark else ACCENT, weight=740, label=f"case-{key}-label"),
            text(x + 361, y + 27, pins, size=17, mono=True,
                 color=LIGHT_TEXT if dark else GRAY_TEXT, label=f"case-{key}-scope"),
            text(x + 16, y + 57, case["lesson"], size=19, weight=720,
                 color=WHITE if dark else INK),
            text(x + 16, y + 84, f"Typed rows {typed} · Citation verified in {checked} of 3 views",
                 size=17, color=LIGHT_TEXT if dark else GRAY_TEXT, label=f"case-{key}-result"),
        ])
    return parts


def overview_svg(codes, graph, citation_evidence, portfolios, cases):
    title = "Carry a reference across the work"
    codes_by_name = codes["codes"]
    names = {row["canonical_id"]: name for name, row in codes_by_name.items()}
    records = {names[row["canonical_id"]]: row for row in graph["records"]}
    project = portfolios["owner"]
    project_prefix = codes_by_name[project]["surfaces"]["b"].split(":")[4][:4]
    members = sum(edge["relation"] == "contains" for edge in records[project]["relations"])
    citation = citation_evidence["citation"]
    envelope = codes_by_name["INSPECT"]["surfaces"]["b"]
    name_scope = f'{codes["namespace"]} / {codes["epoch"]}'

    parts = [
        text(42, 43, "CALLSIGNER   /   PORTABLE REFERENCES FOR WORK RECORDS",
             size=18, color=ACCENT_ON_DARK, weight=740),
        text(40, 105, title, size=51, color=WHITE, weight=750),
        text(42, 143, "Share a code in a message, tracker, or file. Resolve it against selected data offline.",
             size=23, color=LIGHT_TEXT),
    ]
    for x, step, first, second in (
        (40, "ISSUE", "UUIDv7 + namespace + epoch", "Keyed HMAC-SHA-256 → 128 bits"),
        (394, "CARRY", "Base32 · voice · Emoji16", "Context, payload, and checksum"),
        (748, "RESOLVE", "Select registry and graph pins", "Recover identity, kind, and links"),
    ):
        parts.extend([
            box(x, 171, 332, 129, "#333333", stroke="#797979"),
            text(x + 15, 206, step, size=19, color=ACCENT_ON_DARK, weight=750),
            text(x + 15, 243, first, size=19, color=WHITE, weight=690),
            text(x + 15, 275, second, size=18, color=LIGHT_TEXT),
        ])

    parts.extend([
        box(40, 324, 1040, 306, PAPER, stroke="none"),
        text(59, 355, "WORKED CASE   /   FICTIONAL PROJECT", size=17, color=ACCENT, weight=750),
        text(59, 393, f'{project}/{project_prefix}   {records[project]["title"]}',
             size=26, weight=750, label="cover-project"),
        text(667, 391, f"{members} project members", size=19, color=GRAY_TEXT, label="cover-members"),
        text(872, 391, f'Scope  {name_scope}', size=19, color=GRAY_TEXT, label="cover-scope"),
    ])
    for x, label in ((57, "TASK"), (419, "DOCUMENT"), (782, "TEAM ENTITY")):
        parts.append(text(x, 426, label, size=17, color=SECTION_INK, weight=750))
    for y, task, primary_document in ((442, "INSPECT", "CHECKLIST"), (511, "PUBLISH", "GUIDE")):
        targets = records[task]["relations"]
        team, = [names[row["target"]] for row in targets if row["relation"] == "assigned-to"]
        used = {names[row["target"]] for row in targets if row["relation"] == "uses"}
        authors = {names[row["target"]] for row in records[primary_document]["relations"]
                   if row["relation"] == "authored-by"}
        if primary_document not in used or team not in authors:
            raise ValueError(f"cover path differs from Harbor graph for {task}")
        for x, label in ((57, task), (419, primary_document), (782, team)):
            payload = codes_by_name[label]["surfaces"]["b"].split(":")[4]
            parts.extend([
                box(x, y, 280, 57, WHITE, radius=8),
                text(x + 12, y + 25, f"{label}/{payload[:4]}", size=19, mono=True, weight=750,
                     label=f"cover-record-{label.lower()}"),
                text(x + 12, y + 47, records[label]["title"], size=17, color=GRAY_TEXT),
            ])
        for start, end, relation in ((341, 414, "uses"), (704, 777, "author")):
            parts.extend([
                text(start + 2, y + 22, relation, size=14, color=GRAY_TEXT),
                arrow(start, y + 37, end),
            ])
    citing, cited = (citation[key] for key in ("citing", "source"))
    from_section = citing["heading"].split(".", 1)[0]
    to_section = cited["heading"].split(".", 1)[0]
    parts.extend([
        box(57, 582, 1005, 36, ACCENT_PAPER, stroke="none", radius=6),
        text(69, 607, f'CITATION   {citing["callsign"]} §{from_section} cites {cited["callsign"]} §{to_section}',
             size=18, color=ACCENT, weight=750, label="cover-citation"),
        text(628, 607, "Check both selected text revisions.", size=18, color=GRAY_TEXT),
        text(42, 666, "QUERY THIS TASK   /   SAME ENVELOPE IN THREE VIEWS",
             size=18, color=ACCENT_ON_DARK, weight=750),
        text(42, 704, envelope, size=22, color=WHITE, mono=True, label="cover-task-envelope"),
    ])
    states = {"typed": "Task with links", "registry-only": "UUID binding only", "absent": "Absent from registry"}
    for x, name, view, packaging in (
        (40, "Full", "full", "full"),
        (394, "Review graph only", "review", "graph-only"),
        (748, "Review paired", "review", "paired"),
    ):
        bundle = portfolios["portfolios"][view]["bundles"][packaging]
        state = states[bundle["outcomes"]["INSPECT"]]
        typed = sum(result == "typed" for result in bundle["outcomes"].values())
        description = f'{bundle["registry_entries"]} bindings · {typed} typed records'
        parts.extend([
            box(x, 728, 332, 113, "#333333", stroke="#797979"),
            text(x + 15, 761, name, size=22, color=WHITE, weight=750),
            text(x + 15, 793, state, size=20, color=ACCENT_ON_DARK, weight=730,
                 label=f"cover-outcome-{packaging}"),
            text(x + 15, 822, description, size=17, color=LIGHT_TEXT),
        ])
    parts.extend([
        text(42, 884, "REPLAY IN TWO MORE SCOPES   /   ORDERED LOOKUPS AND CITATION CHECKS",
             size=18, color=ACCENT_ON_DARK, weight=740),
        *case_cards(907, cases, dark=True),
        text(42, 1045, "Export ordered outcomes and snapshot pins as JSON and a hashable PNG.",
             size=19, color=WHITE),
        text(42, 1075, "PLANNED PUBLIC SOURCE   docxology/CallSigner",
             size=17, color=LIGHT_TEXT, weight=650, label="cover-source"),
    ])
    return svg(1100, title, "Issue and carry a scoped reference, resolve it locally with selected pins, "
               "follow links between tasks, documents, and teams, and compare outcomes. Harbor illustrates "
               "three outcomes for the same task. Workshop compares paired task handoffs that share a "
               "certificate. Community Archive shows which bindings remain in a custody handoff.",
               parts, dark=True)


def abstract_svg(index, surfaces, forms):
    info = index["headings"]["LEAK"]
    example = surfaces["LEAK"]
    leak = forms["LEAK"]
    base, voice, emoji = (example["envelopes"][surface] for surface in ("b", "v", "e"))
    _, namespace, epoch, _, payload, _ = base.split(":")
    title = "A code locates a record in pinned data"
    content = opening(
        "GRAPHICAL ABSTRACT",
        title,
        "Decode LEAK, then trace its value through a pinned registry and graph.",
    )
    content += [
        box(36, 174, 1048, 60, "#303030", stroke="none"),
        text(56, 213, f'LEAK/{payload[:4]} {leak["number"]}',
             size=24, color=ACCENT_ON_DARK, mono=True, weight=740),
        emoji_preview(300, 187, leak["emoji_prefix"]),
        text(384, 213, f'Manuscript heading under {info["parent"]}', size=22, color=LIGHT_TEXT),
        box(36, 246, 1048, 150, PAPER),
        text(56, 280, "Base32 envelope", size=23, weight=740),
        text(695, 280, f'{len(base.encode("utf-8"))} UTF-8 bytes in this envelope',
             size=21, color=GRAY_TEXT, label="abstract-base-bytes"),
        text(56, 318, base, size=28, mono=True, label="abstract-envelope"),
    ]
    # The tick marks align with the actual monospaced field spans, excluding separators.
    offset = 0
    advance = 28 * 0.602
    for value, name, label_x, anchor_x in zip(
        base.split(":"),
        ("Version", "Namespace", "Epoch", "Surface", "Payload", "Checksum"),
        (56, 153, 293, 375, 552, 816),
        (87, 212, 326, 418, 594, 875),
        strict=True,
    ):
        start = 56 + offset * advance
        end = start + len(value) * advance
        middle = (start + end) / 2
        content.extend([
            f'<path d="M{start + 1:.1f} 328H{end - 1:.1f}" fill="none" stroke="{ACCENT}" '
            'stroke-linecap="round" stroke-width="2.5"/>',
            f'<path d="M{middle:.1f} 329V337L{anchor_x} 347V353" '
            f'fill="none" stroke="{ACCENT}" stroke-width="1.5"/>',
            text(label_x, 380, name, size=20, weight=700),
        ])
        offset += len(value) + 1

    content.append(text(36, 432, "From envelope to record", size=24, weight=740))
    for y, label, value, detail, fill, identifier in (
        (446, "Decode", example["value"], f"Public checksum checked · 128-bit value in {namespace}/{epoch}",
         PAPER, "abstract-value"),
        (535, "Registry", info["canonical_id"], "Scoped value selects a UUID in the fresh pinned registry",
         MID_GRAY, "abstract-uuid"),
        (624, "Graph", info["title"], "Bound graph joins the UUID to the typed document record",
         ACCENT_PAPER, "abstract-title"),
    ):
        content.extend([
            box(36, y, 1048, 73, fill, stroke=ACCENT if label == "Graph" else LINE),
            text(61, y + 45, label, size=27, weight=740),
            text(252, y + 30, value, size=24, weight=740 if label == "Graph" else 500,
                 mono=label != "Graph", label=identifier),
            text(252, y + 58, detail, size=20, color=GRAY_TEXT),
        ])
    for y in (519, 608):
        content.append(f'<g transform="rotate(90 110 {y})">{arrow(110, y, 126, color=ACCENT)}</g>')

    content += [
        box(36, 710, 1048, 80, WHITE),
        text(56, 741, "Selected SHA-256 pin prefixes", size=21, weight=740),
        text(640, 741, "As of  " + index["at"], size=21, mono=True, label="abstract-time"),
        text(56, 771, "Registry   " + index["registry_sha256"][:16],
             size=21, mono=True, label="abstract-registry-pin"),
        text(640, 771, "Graph   " + index["graph_sha256"][:16],
             size=21, mono=True, label="abstract-graph-pin"),
        text(36, 825, "Two other renderings of the same value", size=24, weight=740),
        box(36, 838, 1048, 82, PAPER),
        text(56, 868, "Voice envelope", size=23, weight=740),
        text(695, 868, f'{len(voice.encode("utf-8"))} UTF-8 bytes in this envelope',
             size=21, color=GRAY_TEXT, label="abstract-voice-bytes"),
        text(56, 904, voice, size=21, mono=True, label="abstract-voice"),
        box(36, 929, 1048, 79, "#303030", stroke="none"),
        emoji_preview(60, 950, leak["emoji_prefix"]),
        text(133, 959, "Emoji preview · first two of 32 symbols",
             size=22, color=ACCENT_ON_DARK, weight=740),
        text(695, 959, f'{len(emoji.encode("utf-8"))} UTF-8 bytes in this envelope',
             size=21, color=LIGHT_TEXT, label="abstract-emoji-bytes"),
        text(133, 989, "These two symbols encode the first byte.", size=21, color=WHITE),
        text(36, 1048, "Keyed verification requires a seed. This replay uses a checksum and local lookup.",
             size=22, color=GRAY_TEXT),
    ]
    return svg(
        1070,
        title,
        "The Base32 and voice envelopes show the actual LEAK reference. The six Base32 fields are "
        "version, namespace, epoch, surface, payload, and checksum. The first two emoji symbols "
        "encode the first byte of the same 128-bit value. Decoding checks the public checksum. The "
        "pinned registry returns the canonical UUID, and its bound graph supplies the typed document "
        "record. The heading index contains the full emoji envelope, the complete pins for the "
        "recorded evaluation time, and the reading location under INFO. Keyed verification is "
        "a separate operation that takes a seed.",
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
        "CASE   /   FICTIONAL HARBOR ACCESS SURVEY", title,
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


def portfolio_svg(report, cases):
    title = "A reduced view can still reveal a UUID"
    rows = {row["label"]: row for row in report["rows"]}
    columns = report["columns"]
    first_column = columns[0]
    scope = f'{first_column["namespace"]}/{first_column["epoch"]}'
    left, starts, width = 36, (254, 533, 812), 272

    parts = opening(f"PORTFOLIO COMPARISON  /  {scope.upper()}", title,
                    "The same LEAK envelope probes three pinned views.")
    for x, column, detail in zip(
        starts, columns, ("Complete snapshots", "Reduced graph", "Reduced pair"), strict=True,
    ):
        parts += [
            text(x + 13, 193, column["label"], size=23, weight=720),
            text(x + 13, 222, detail, size=20, color=GRAY_TEXT),
        ]

    def icon(x, y, status):
        shapes = {
            "typed": f'<circle cx="13" cy="13" r="12" fill="{INK}"/>'
                     '<path d="M7 13l4 4 8-8" stroke="white" stroke-width="2.3" fill="none"/>',
            "registry-only": f'<rect x="2" y="2" width="22" height="22" rx="3" '
                             f'fill="white" stroke="{ACCENT}" stroke-width="2.4"/>'
                             f'<path d="M7 10h12m-12 6h12" stroke="{ACCENT}" stroke-width="2.4"/>',
            "absent": f'<circle cx="13" cy="13" r="11" fill="white" stroke="{GRAY_TEXT}" '
                      f'stroke-width="2" stroke-dasharray="3 2"/>'
                      f'<path d="M9 9l8 8m0-8-8 8" stroke="{GRAY_TEXT}" stroke-width="2"/>',
            "out-of-scope": f'<path d="M13 2l11 11-11 11L2 13Z" fill="white" stroke="{GRAY_TEXT}" '
                            f'stroke-width="2"/><path d="M8 18L18 8" stroke="{GRAY_TEXT}" '
                            'stroke-width="2"/>',
        }
        return f'<g aria-hidden="true" transform="translate({x} {y})">{shapes[status]}</g>'

    results = {"registry-only": "Registry only", "absent": "Absent", "out-of-scope": "Out of scope"}
    findings = {
        "typed": "UUID + graph record",
        "registry-only": "UUID still resolves",
        "absent": "Registry miss",
    }
    for name, top, height, note in (
        ("LEAK", 244, 110, "Subsection of INFO"),
        ("INFO", 365, 62, "Main heading"),
        ("HARBOR INSPECT", 438, 62, f'{rows["HARBOR INSPECT"]["namespace"]}/{rows["HARBOR INSPECT"]["epoch"]}'),
    ):
        focal = name == "LEAK"
        parts += [
            box(left, top, 208, height, PANEL if focal else WHITE, radius=7),
            text(left + 14, top + (47 if focal else 27), name,
                 size=31 if focal else 21, mono=True, weight=740),
            text(left + 14, top + (76 if focal else 51), note, size=19, color=GRAY_TEXT),
        ]
        for x, cell in zip(starts, rows[name]["cells"], strict=True):
            status = cell["status"]
            result = f'Typed {cell["kind"]}' if status == "typed" else results[status]
            binding = status == "registry-only"
            color = ACCENT if binding else INK
            fill = ACCENT_PAPER if binding else PANEL if focal else PAPER
            parts += [
                box(x, top, width, height, fill, stroke=ACCENT if binding else LINE, radius=7),
                icon(x + 14, top + (22 if focal else 18), status),
                text(x + 48, top + (43 if focal else 39), result, size=21, color=color, weight=740),
            ]
            if focal:
                parts.append(text(x + 15, top + 78, findings[status], size=22,
                                  color=color if binding else GRAY_TEXT))
    parts += [
        text(left, 533, "Harbor/7 fails scope before the registry is queried.", size=21, color=GRAY_TEXT),
        f'<path d="M36 556H1084" stroke="{LINE}" stroke-width="2"/>',
        text(left, 595, "Selected snapshot SHA-256 prefixes", size=25, weight=740),
    ]
    for key, top, names in (
        ("registry", 613, ("Full registry", "Full registry (shared)", "Reduced registry")),
        ("graph", 679, ("Full graph", "Main-heading graph", "Main graph (paired)")),
    ):
        parts.append(text(left, top + 38, key.title(), size=22, weight=700))
        for index, (x, column, name) in enumerate(zip(starts, columns, names, strict=True)):
            shared = key == "registry" and column["registry_sha256"] == first_column["registry_sha256"]
            parts += [
                box(x, top, width, 58, PANEL if shared else PAPER, radius=6),
                text(x + 14, top + 23, name, size=18, color=GRAY_TEXT),
                text(x + 14, top + 48, column[f"{key}_sha256"][:16], size=19,
                     mono=True, label=f"selection-{index}-{key}"),
            ]

    parts.append(text(left, 777, "Two independent project replays", size=25, weight=740))
    for key, x in (("workshop", left), ("archive", 567)):
        case = cases[key]
        case_columns = case["columns"]
        case_scope = case["scope"]
        case_scope_label = f'{case_scope["namespace"]}/{case_scope["epoch"]}'
        coverage = " · ".join(f'{len(column["retained"])} {column["label"].title()}' for column in case_columns)
        verified = [column["label"].title() for column in case_columns if column["citation"]["status"] == "verified"]
        if key == "workshop":
            shared = (case["citation"]["cited"]["record"], case["citation"]["cited"]["author"])
            if not all(set(shared) <= set(column["retained"]) for column in case_columns[1:]):
                raise ValueError("workshop task views need both the certificate and its author")
            result = f"Both task views retain {shared[0]} and {shared[1]}."
        else:
            _, graph_only, paired = case_columns
            if graph_only["retained"] != paired["retained"]:
                raise ValueError("archive custody views need the same typed records")
            removed = graph_only["bindings"] - paired["bindings"]
            result = f"{removed} UUID-only results become registry misses."
        citation = f"Citation verified in {' and '.join(verified)}."
        if len(verified) == 1:
            citation = f"Citation verified only in {verified[0]}."
        parts += [
            box(x, 795, 517, 159, PAPER, radius=8),
            text(x + 15, 827, case["title"].title(), size=25, weight=740),
            text(x + 15, 854, case["project_label"], size=18, mono=True, color=ACCENT,
                 label=f"case-{key}-label"),
            text(x + 207, 854, case_scope_label, size=18, mono=True, color=GRAY_TEXT,
                 label=f"case-{key}-scope"),
            text(x + 15, 885, f"Typed  {coverage}", size=18, weight=680,
                 label=f"case-{key}-result"),
            text(x + 15, 912, result, size=20),
            text(x + 15, 940, citation, size=20, color=GRAY_TEXT),
        ]

    png = report["png"]
    parts += [
        box(left, 971, 1048, 111, PANEL, radius=8),
        text(left + 15, 999, "EXACT REPLAY  /  CANONICAL JSON AND PNG", size=17,
             color=ACCENT, weight=740),
        text(left + 15, 1033, "As of  " + report["at"], size=21, mono=True, label="matrix-time"),
        text(872, 1033, f'{png["width"]} × {png["height"]} PNG', size=21,
             mono=True, label="matrix-size"),
        text(left + 15, 1065, "PNG SHA-256  " + png["sha256"], size=21, mono=True,
             label="reading-png-digest"),
    ]
    description = (
        f"The same LEAK envelope in {scope} returns a typed document in Full, its UUID binding only "
        "in Main graph, and a registry miss in Main paired. Full and Main graph share a registry. "
        "Main paired uses a reduced registry with a main-heading graph rebound to it. INFO stays typed "
        "in all columns. Harbor INSPECT fails scope before registry lookup. The plate prints snapshot "
        f"digest prefixes, the exact PNG digest and the evaluation time {report['at']}. Workshop retains "
        "the certificate and its author across Calibration and Release. Community Archive retains the same "
        "typed records in both custody views while publication probes change from UUID bindings to misses."
    )
    return svg(1102, title, description, parts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare all four checked-in opening SVGs")
    args = parser.parse_args()

    def read(path):
        return json.loads((ROOT / path).read_bytes())

    index = read(INDEX)
    source = Path("examples/heading-index")
    forms = read(source / "heading-forms.json")["headings"]
    codes = read("examples/project/codes.json")
    graph = read("examples/project/graph.json")
    citation = read("examples/project/citation-evidence.json")
    portfolios = read("examples/portfolios/results.json")
    cases = {
        case: {**read(f"examples/case_portfolios/{case}/receipt.json"), "lesson": lesson}
        for case, lesson in (
            ("workshop", "One certificate across two task handoffs"),
            ("archive", "One custody graph, two binding policies"),
        )
    }
    figures = {
        "cover": overview_svg(codes, graph, citation, portfolios, cases),
        "graphical-abstract": abstract_svg(index, read(source / "reading-surfaces.json"), forms),
        "graphical-case": harbor_svg(codes, citation, graph),
        "graphical-verification": portfolio_svg(read(source / "reading-portfolio.json"), cases),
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
