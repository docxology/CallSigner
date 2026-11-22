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
    prefix = base.split(":")[4][:4]
    title = "Follow one reference from text to record"
    content = opening("GRAPHICAL   /   EXECUTABLE LOOKUP", title,
                      "Read the envelope, select the evidence, and open the exact record.")
    content += [
        box(35, 174, 1050, 132, "#303030", stroke="none"),
        text(55, 214, f'LEAK/{prefix} {leak["number"]}', size=22, color=ACCENT_ON_DARK, mono=True, weight=740),
        emoji_preview(291, 193, leak["emoji_prefix"]),
        text(376, 214, "READING LABEL WITH REAL PAYLOAD PREFIXES",
             size=17, color=LIGHT_TEXT, weight=710),
        text(55, 255, base, size=25, color=WHITE, mono=True, label="abstract-envelope"),
        text(55, 285, "Version · namespace · epoch · surface · payload · checksum", size=17, color=LIGHT_TEXT),
        text(778, 285, f'{len(base.encode("utf-8"))} UTF-8 bytes in this envelope',
             size=17, color=LIGHT_TEXT, label="abstract-base-bytes"),
        text(37, 333, "PACKAGE OUTPUT BY STAGE", size=18, color=SECTION_INK, weight=740),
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
        text(778, 763, f'{len(voice.encode("utf-8"))} UTF-8 bytes in this envelope',
             size=17, color=GRAY_TEXT, label="abstract-voice-bytes"),
        text(55, 795, voice, size=20, mono=True, label="abstract-voice"),
        box(35, 826, 1050, 91, "#303030", stroke="none"),
        emoji_preview(56, 851, leak["emoji_prefix"]),
        text(138, 865, "EMOJI   /   TWO OF 32 PAYLOAD SYMBOLS", size=17, color=ACCENT_ON_DARK, weight=740),
        text(778, 865, f'{len(emoji.encode("utf-8"))} UTF-8 bytes in this envelope',
             size=17, color=LIGHT_TEXT, label="abstract-emoji-bytes"),
        text(138, 894, "The first two symbols encode the first byte. The index gives the full envelope.",
             size=20, color=WHITE),
        text(37, 966, "SELECTION USED IN THIS LOOKUP", size=18, color=ACCENT, weight=740),
        box(35, 984, 1050, 155, PAPER),
        text(55, 1022, "Registry   " + index["registry_sha256"][:16], size=20, mono=True, label="abstract-registry-pin"),
        text(561, 1022, "Graph   " + index["graph_sha256"][:16], size=20, mono=True, label="abstract-graph-pin"),
        text(55, 1063, "As of  " + index["at"], size=20, mono=True, label="abstract-time"),
        text(55, 1103, "Replay with the full digests in the index, then open LEAK under INFO.",
             size=21, color=GRAY_TEXT),
        text(37, 1177, "DECODING READS THE ENVELOPE. SELECTED LOOKUP CHECKS FILES AND FRESHNESS.",
             size=17, color=ACCENT, weight=740),
    ]
    return svg(1204, title, "The Base32 and voice envelopes shown encode the actual LEAK value. The first "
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
        text(36, 1101, "RESOLVE EITHER DOCUMENT IN THE SAME SCOPE", size=18, color=ACCENT, weight=740),
        text(36, 1139, "Citing", size=19, color=GRAY_TEXT, weight=740),
        text(148, 1139, codes["codes"][citation["citing"]["callsign"]]["surfaces"]["b"],
             size=21, mono=True, label="citing-envelope"),
        text(36, 1176, "Source", size=19, color=GRAY_TEXT, weight=740),
        text(148, 1176, citation["source"]["envelope"], size=21, mono=True, label="cited-envelope"),
    ]
    return svg(1204, title, "In fictional Harbor, INSPECT uses CHECKLIST and is assigned to FIELD. "
               "PUBLISH uses both documents and is assigned to REVIEW. The citation links the two printed "
               "section locations and checks the selected revisions by exact digest. The plate prints the "
               "actual INSPECT, GUIDE and CHECKLIST envelopes and the quoted checklist passage.", content)


def portfolio_svg(report, cases):
    title = "Change the selected data, keep the code"
    parts = opening("MATRIX   /   REPRODUCIBLE READING VIEWS", title,
                    "Replay the same three envelopes across three pinned registry and graph pairs.")
    widths = (232, 278, 278, 264)
    xs = (35, 267, 545, 823)
    column_titles = ("Full", "Main graph", "Main paired")
    details = ("Full registry and graph", "Full registry, main graph", "Main registry and graph")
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
        box(35, 820, 1050, 111, PAPER),
        text(53, 853, "A binding can still disclose a UUID when the typed record is absent.", size=21, weight=730),
        text(53, 884, "Full and Main graph share a registry. Main paired binds the reduced graph to a different registry.",
             size=19, color=GRAY_TEXT),
        text(53, 913, "Harbor is outside manuscript/1. Scope rejection occurs before a registry membership check.",
             size=19, color=GRAY_TEXT),
        box(35, 945, 1050, 117, "#303030", stroke="none"),
        text(54, 974, "EXACT PACKAGE EXPORT   /   CANONICAL JSON AND PNG", size=18,
             color=ACCENT_ON_DARK, weight=740),
        text(54, 1007, "As of  " + report["at"], size=20, mono=True, color=WHITE, label="matrix-time"),
        text(773, 1007, f'{report["png"]["width"]} × {report["png"]["height"]} PNG',
             size=20, mono=True, color=WHITE, label="matrix-size"),
        text(54, 1038, "PNG SHA-256  " + report["png"]["sha256"], size=18, mono=True,
             color=WHITE, label="reading-png-digest"),
        text(36, 1094, "APPLY THE SAME EXPORT TO TWO INDEPENDENT PROJECTS",
             size=18, color=ACCENT, weight=740),
        *case_cards(1107, cases),
    ]
    return svg(1231, title, "INFO is typed in all three pinned views. LEAK is typed, registry only, and "
               "absent across those views. Harbor INSPECT lies outside the manuscript scope. The plate "
               "gives the exact PNG digest for the comparison and summarizes two independent replay cases.",
               parts)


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
        "graphical-case": harbor_svg(codes, citation),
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
