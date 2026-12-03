#!/usr/bin/env python3
"""Regenerate the cover and four manuscript plates from checked inputs."""

from __future__ import annotations

import argparse
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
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
PLUM = "#594075"
PLUM_PAPER = "#f2ecf7"
PLUM_LINE = "#b7a6c9"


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


def inspection_links(codes, records):
    task = records[codes["INSPECT"]["canonical_id"]]
    links = {edge["relation"]: records[edge["target"]]["title"] for edge in task["relations"]}
    return task, links["uses"], links["assigned-to"]


def overview_svg(codes, records):
    inspect = codes["INSPECT"]
    task, checklist, team = inspection_links(codes, records)
    purpose = "Python library and CLI for offline record lookup"
    envelope = inspect["surfaces"]["b"]
    content = [
        box(0, 0, 1120, 238, COVER_INK),
        text(43, 90, "CallSigner", size=78, color=WHITE, weight=750, face="serif"),
        text(47, 132, purpose, size=30, color=WHITE, weight=750, label="cover-package-purpose"),
        rule(46, 151, 1074, color=COVER_GOLD, width=1),
        text(47, 192, "derive", size=29, color=COVER_GOLD, weight=750, face="mono", label="cover-derive"),
        text(228, 185, "32-byte secret seed · UUIDv7 · namespace · epoch",
             size=24, color=WHITE, label="cover-derive-inputs"),
        text(228, 218, "HMAC-SHA-256 → first 128 bits → encode with a public checksum",
             size=23, color=WHITE, label="cover-derive-method"),
        text(46, 281, "ENVELOPE", size=21, color=COVER_BRASS, weight=750),
        text(211, 281, "cs1:<namespace>:<epoch>:<surface>:<payload>:<checksum>",
             size=25, face="mono", label="cover-envelope-format"),
        rule(46, 308, 1074, color=OCHRE_LINE, width=1),
        text(46, 341, "CLI COMMAND", size=20, color=COVER_BRASS, weight=750),
        text(325, 341, "INPUTS AND CHECKS", size=20, color=COVER_BRASS, weight=750),
        text(741, 341, "RESULT", size=20, color=COVER_BRASS, weight=750),
        rule(46, 356, 1074, color=OCHRE_LINE, width=1),
    ]
    rows = (
        ("decode", "Code and public checksum check", "Scope, surface, 128-bit value", "cover-decode"),
        ("expand", "Code, pinned registry, UTC time", "UUID and callsign", "cover-expand"),
        ("project resolve", "Add the matching pinned graph", "Record kind, title and links", "cover-project-resolve"),
        ("portfolio export", "Codes, pinned pairs, one UTC time", "Results JSON and PNG", "cover-portfolio-export"),
        ("portfolio verify", "JSON, PNG, trusted file SHA-256", "Bytes and JSON→PNG binding", "cover-portfolio-verify"),
        ("verify", "Code, seed, expected UUID + scope", "Derivation match", "cover-verify"),
    )
    for y, (command, inputs, result, label) in zip((387, 433, 479, 525, 571, 617), rows, strict=True):
        content.extend([
            text(46, y, command, size=23, weight=750, face="mono", label=label),
            text(325, y, inputs, size=21),
            text(741, y, result, size=19.5, weight=750),
            rule(46, y + 15, 1074, color=OCHRE_LINE, width=1),
        ])
    content.extend([
        text(46, 660, "Registry and graph pins use canonical SHA-256.", size=20, color=COVER_BRASS),
        text(588, 660, "The application checks sender identity.", size=20, color=COVER_BRASS),
        box(46, 684, 1028, 161, WHITE, stroke=OCHRE_LINE),
        box(46, 684, 5, 161, COVER_BRASS),
        text(64, 714, "FICTIONAL HARBOR SURVEY", size=19, color=COVER_BRASS, weight=750),
        text(471, 714, "A boat landing is where people board and leave boats.",
             size=20, label="cover-landing-definition"),
        text(64, 754, envelope, size=25, face="mono", label="cover-example-envelope"),
        text(64, 797, "Task", size=19, color=COVER_BRASS, weight=750),
        text(64, 828, task["title"], size=29, weight=750, label="cover-example-title"),
        text(480, 797, "Checklist", size=19, color=COVER_BRASS, weight=750),
        text(480, 828, checklist, size=27, weight=750, label="cover-uses"),
        text(785, 797, "Assigned team", size=19, color=COVER_BRASS, weight=750),
        text(785, 828, team, size=27, weight=750, label="cover-assigned-to"),
    ])
    return svg(
        870, f"CallSigner. {purpose}.",
        "Derive a code from a 32-byte secret seed, UUIDv7, namespace and epoch using the first "
        "128 bits of HMAC-SHA-256. The envelope carries the encoded value and a public checksum. "
        "Decode checks the checksum and returns the scope, surface and value. Expand uses a "
        "digest-pinned registry and UTC lookup time to find a UUID and callsign. Project resolve "
        "adds the matching pinned graph to get a record's kind, title and links. Portfolio export "
        "writes results JSON and a deterministic PNG. Portfolio verify checks their exact bytes "
        "against trusted digests and the JSON-to-PNG binding. Verify checks derivation given a "
        "seed and expected UUID and scope. The application checks sender identity. "
        f"In the fictional Harbor survey, the code {envelope} finds {task['title']}, the "
        f"{checklist}, and the assigned {team}. A boat landing is where people board and leave boats.",
        content, paper=COVER_PAPER,
    )


def abstract_svg(codes, records):
    inspect = codes["INSPECT"]
    task, checklist, team = inspection_links(codes, records)
    envelope = inspect["surfaces"]["b"]
    _, namespace, epoch, _, encoded, _ = envelope.split(":")
    scope = f"{namespace} / epoch {epoch}"
    title = "What the inspection code returns"
    content = [
        text(40, 93, title, size=53, weight=750),
        text(42, 147, "Start with the code. Add the registry, then its matching graph.", size=29),
        box(40, 187, 1040, 124, TEAL),
        text(65, 227, "FROM THE FIELD NOTE", size=23, color=WHITE, weight=750),
        text(65, 281, envelope, size=32, color=WHITE, face="mono", label="abstract-envelope"),
        arrow("M72 311V888m-9 -14 9 14 9-14", color=TEAL),
    ]
    for y, label, explanation in (
        (401, "Code alone", "Check the public checksum."),
        (580, "Add the project registry", "Find the record ID."),
        (765, "Add the matching graph", "Look up the task and its links."),
    ):
        content.extend([
            f'<circle cx="72" cy="{y - 10}" r="9" fill="{WHITE}" stroke="{TEAL}" stroke-width="3"/>',
            text(111, y, label, size=26, color=TEAL, weight=750),
            text(111, y + 42, explanation, size=23, color=GRAY_TEXT),
        ])
    content.extend([
        rule(111, 491, 1080, color=TEAL_LINE, width=1),
        rule(111, 687, 1080, color=TEAL_LINE, width=1),
        text(499, 401, scope, size=35, weight=750, label="abstract-code-scope"),
        text(499, 441, "128-bit value in z-base-32", size=21, color=TEAL),
        text(499, 473, encoded, size=27, face="mono", label="abstract-code-value"),
        text(499, 580, "INSPECT", size=39, weight=750, label="abstract-registry-callsign"),
        text(499, 627, inspect["canonical_id"], size=24, face="mono", label="abstract-registry-uuid"),
        text(499, 765, task["title"], size=44, weight=750, label="abstract-task-title"),
        text(499, 825, "Uses", size=25, color=TEAL),
        text(683, 825, checklist, size=30, weight=750, label="abstract-uses"),
        text(499, 881, "Assigned to", size=25, color=TEAL),
        text(683, 881, team, size=30, weight=750, label="abstract-assigned-to"),
        box(40, 926, 1040, 72, TEAL_PAPER),
        text(64, 971, "The graph gives the checklist title. Read the checklist in its own file.", size=23),
    ])
    return svg(
        1034, title,
        f"With the field code alone, the reader checks the checksum and gets {scope} and the "
        "128-bit value. At the selected evaluation time, the pinned registry adds the INSPECT callsign "
        f"and UUID {inspect['canonical_id']}. The matching graph identifies the task {task['title']}, "
        f"its {checklist}, and the assigned {team}. The application separately authenticates the sender.",
        content,
    )


def handoff_svg(fixture, records):
    codes = fixture["codes"]
    task, checklist, team = inspection_links(codes, records)
    envelope = codes["INSPECT"]["surfaces"]["b"]
    title = "What to send for offline lookup"
    content = [
        text(40, 90, title, size=56, weight=750, face="serif"),
        text(42, 141, "The Harbor inspection uses a code, two files, and a lookup time.", size=27),
        rule(42, 175, 1078, color=PLUM, width=3),
        text(42, 221, "SENDER", size=24, color=PLUM, weight=750),
        text(499, 221, "The secret seed stays with its issuer.", size=25, color=PLUM),
        box(42, 246, 1036, 125, PLUM_PAPER),
        text(64, 292, "Paste this code into the inspection note", size=28, weight=750),
        text(64, 342, envelope, size=31, face="mono", label="handoff-envelope"),
        text(42, 419, "Provide these matching files", size=29, weight=750),
    ]
    for x, name, role, kind in (
        (42, "registry.json", "Finds the record ID and callsign", "registry"),
        (567, "graph.json", "Gives task titles and links", "graph"),
    ):
        digest = fixture[f"{kind}_sha256"]
        content.extend([
            rule(x, 444, x + 511, color=PLUM_LINE, width=1),
            text(x, 491, name, size=35, weight=750, face="mono", label=f"handoff-{kind}-file"),
            text(x, 531, role, size=24, color=GRAY_TEXT),
            text(x, 571, "Canonical SHA-256 prefix", size=22, color=PLUM, weight=750),
            text(x, 611, digest[:12], size=27, face="mono", label=f"handoff-{kind}-prefix"),
        ])
    content.extend([
        text(42, 660, "Obtain both full expected hashes from a trusted source.", size=25),
        rule(42, 683, 1078, color=PLUM_LINE, width=1),
        text(42, 728, "LOOKUP TIME", size=22, color=PLUM, weight=750),
        text(245, 728, fixture["at"], size=27, face="mono", label="handoff-as-of"),
        arrow("M60 752V807m-9 -14 9 14 9-14", color=PLUM),
        text(88, 790, "RECIPIENT  /  CHECK BOTH FILES AND LOOK UP THE CODE", size=22, color=PLUM, weight=750),
        text(88, 857, task["title"], size=54, weight=750, face="serif", label="handoff-task-title"),
        text(89, 898, "Checklist", size=21, color=PLUM),
        text(89, 935, checklist, size=31, weight=750, label="handoff-checklist"),
        text(475, 898, "Assigned team", size=21, color=PLUM),
        text(475, 935, team, size=31, weight=750, label="handoff-team"),
        rule(42, 957, 1078, color=PLUM_LINE, width=1),
        text(42, 997, "Code alone gives the scope and value. Check the sender separately.", size=23),
    ])
    return svg(
        1040, title,
        f"Send the Harbor inspection code {envelope} with matching registry.json and graph.json "
        f"files and the lookup time {fixture['at']}. Obtain the full expected canonical SHA-256 "
        f"hashes from a trusted source: registry {fixture['registry_sha256']}, graph "
        f"{fixture['graph_sha256']}. The secret seed stays with its issuer. After checking the "
        f"files, the recipient can look up {task['title']} and follow its links to {checklist} "
        f"and {team} offline. The code alone reveals the scope and value. Check the sender separately.",
        content,
    )


def harbor_svg(codes, evidence, records):
    title = "Check the guide’s quotation"
    citation = evidence["citation"]
    citing, source = citation["citing"], citation["source"]
    quote_start, quote_end = citation["quotation"].split(" before ", 1)
    quote_start += " before"
    project = records[evidence["project"]["canonical_id"]]
    content = [
        rule(54, 39, 1066, color=OCHRE, width=4),
        text(54, 81, project["title"].upper(), size=24, color=OCHRE, weight=750),
        text(50, 154, title, size=59, weight=750, face="serif"),
        box(54, 201, 6, 186, OCHRE),
        text(82, 283, "“", size=82, color=OCHRE, face="serif"),
        text(153, 275, quote_start, size=50, weight=750, face="serif", label="citation-quotation-start"),
        text(153, 347, quote_end, size=50, weight=750, face="serif", label="citation-quotation-end"),
        text(810, 353, "”", size=82, color=OCHRE, face="serif"),
        rule(54, 417, 1066, color=OCHRE_LINE, width=1),
    ]
    for top, item, role, envelope, envelope_id, revision_id in (
        (438, citing, "QUOTED IN", codes[citing["callsign"]]["surfaces"]["b"], "citing-envelope", "citing-revision"),
        (720, source, "CITED SOURCE", source["envelope"], "cited-envelope", "source-revision"),
    ):
        document = records[item["canonical_id"]]
        content.extend([
            text(55, top + 19, role, size=22, color=OCHRE, weight=750),
            text(55, top + 68, document["title"], size=38, weight=750, face="serif"),
            text(473, top + 68, item["heading"], size=32, weight=750),
            text(55, top + 113, envelope, size=25, face="mono", label=envelope_id),
            text(55, top + 151, "SHA-256  " + item["sha256"], size=22, face="mono", label=revision_id),
        ])
    content.extend([
        arrow("M64 609V690m-9 -14 9 14 9-14", color=OCHRE),
        text(91, 657, "cites", size=23, color=OCHRE, weight=750),
        rule(54, 905, 1066, color=OCHRE_LINE, width=1),
        text(55, 945, "Follow the guide’s link to checklist section 1.", size=26),
        text(55, 983, "Check that both exact files contain the quoted line.", size=26),
    ])
    return svg(
        1053, title,
        f"The Access guide section {citing['heading']} quotes the Field checklist section "
        f"{source['heading']}: {citation['quotation']} The plate gives each document reference "
        "and the SHA-256 hash of its selected revision.",
        content, paper=OCHRE_PAPER,
    )


def portfolio_svg(codes, report, records):
    title = "What can the field team look up?"
    publish = codes["PUBLISH"]
    envelope = publish["surfaces"]["b"]
    task = records[publish["canonical_id"]]
    views = report["portfolios"]
    selections = (
        views["full"]["bundles"]["full"],
        views["field"]["bundles"]["graph-only"],
        views["field"]["bundles"]["paired"],
    )
    if tuple(bundle["outcomes"]["PUBLISH"] for bundle in selections) != ("typed", "registry-only", "absent"):
        raise ValueError("the Harbor PUBLISH comparison differs from the checked portfolio outcomes")
    return svg(
        1040, title,
        f"The same PUBLISH code is checked at {report['as_of']} with three selections of files. "
        f"The full registry and graph resolve {task['title']}. The full registry with the smaller "
        f"Field graph returns the PUBLISH callsign and UUID {publish['canonical_id']}, with no graph "
        "record. The smaller Field registry and its bound graph have no matching binding for the code.",
        [
            text(39, 104, title, size=54, weight=750, face="serif"),
            text(41, 160, "One publication code and one lookup time. Only the files change.", size=28),
            box(40, 194, 1040, 127, BLUE_PAPER),
            text(62, 237, "PUBLICATION CODE  /  PUBLISH", size=23, color=BLUE, weight=750),
            text(62, 294, envelope, size=31, face="mono", label="portfolio-envelope"),
            text(40, 366, "Checked at", size=23, color=BLUE, weight=750),
            text(198, 366, report["as_of"], size=23, face="mono", label="portfolio-evaluation-time"),
            rule(40, 398, 1080, color=BLUE, width=3),
            text(40, 438, "FILES", size=22, color=BLUE, weight=750),
            text(450, 438, "LOOKUP RESULT", size=22, color=BLUE, weight=750),
            rule(40, 460, 1080, color=BLUE_LINE, width=1),
            text(40, 528, "Full files", size=36, weight=750),
            text(40, 573, "Full registry and full graph", size=24, color=GRAY_TEXT),
            text(450, 528, task["title"], size=38, weight=750, label="portfolio-full-result"),
            text(450, 573, "Task record", size=24, color=GRAY_TEXT),
            rule(40, 619, 1080, color=BLUE_LINE, width=1),
            text(40, 682, "Smaller graph", size=36, weight=750),
            text(40, 726, "Full registry and Field graph", size=24, color=GRAY_TEXT),
            text(40, 766, "Publication task missing from graph", size=19, color=GRAY_TEXT),
            text(450, 682, "UUID and callsign", size=37, weight=750, label="portfolio-graph-only-result"),
            text(450, 727, "PUBLISH", size=25, color=BLUE, weight=750, label="portfolio-graph-only-callsign"),
            text(450, 769, publish["canonical_id"], size=25, face="mono", label="portfolio-graph-only-uuid"),
            rule(40, 812, 1080, color=BLUE_LINE, width=1),
            text(40, 864, "Smaller registry", size=34, weight=750),
            text(40, 904, "and graph", size=34, weight=750),
            text(40, 946, "Field registry and Field graph", size=24, color=GRAY_TEXT),
            text(450, 878, "No match in these files", size=36, weight=750, label="portfolio-paired-result"),
            text(450, 923, "No registry entry for this code", size=24, color=GRAY_TEXT),
            rule(40, 977, 1080, color=BLUE, width=3),
        ],
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the checked-in cover and plate SVGs")
    args = parser.parse_args()

    def read(path):
        return json.loads((ROOT / path).read_bytes())

    fixture = read("examples/project/codes.json")
    codes = fixture["codes"]
    graph = read("examples/project/graph.json")
    records = {record["canonical_id"]: record for record in graph["records"]}
    citation = read("examples/project/citation-evidence.json")
    figures = {
        "cover": overview_svg(codes, records),
        "graphical-abstract": abstract_svg(codes, records),
        "graphical-handoff": handoff_svg(fixture, records),
        "graphical-case": harbor_svg(codes, citation, records),
        "graphical-verification": portfolio_svg(codes, read("examples/portfolios/results.json"), records),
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
