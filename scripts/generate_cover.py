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


def abstract_svg(codes, records, registry):
    inspect = codes["INSPECT"]
    task, checklist, team = inspection_links(codes, records)
    envelope = inspect["surfaces"]["b"]
    _, namespace, epoch, surface, encoded, checksum = envelope.split(":")
    binding = next(entry for entry in registry["entries"] if entry["canonical_id"] == inspect["canonical_id"])
    scope = f"{namespace} / epoch {epoch}"
    value = binding["code_value"]
    title = "What the inspection code returns"
    return svg(
        1034, title,
        f"Decode checks the public checksum {checksum} and reads the namespace {namespace}, "
        f"epoch {epoch}, surface {surface}, and 128-bit value {value}. Expand matches "
        f"the value in the selected registry to INSPECT and UUID {inspect['canonical_id']}. Project "
        f"resolve joins that UUID to the matching graph to find the {task['kind']} {task['title']}, "
        f"its checklist {checklist}, and its assigned team {team}. Decoding alone reads only the code. "
        "If the registry has no value, the lookup has no binding. If the graph lacks the UUID, "
        "the registry binding remains available.",
        [
            text(40, 82, title, size=49, weight=750),
            text(42, 128, "decode → expand → project resolve", size=24, color=TEAL, face="mono"),
            box(40, 154, 1040, 102, TEAL),
            text(62, 188, "INSPECT CODE FROM THE FIELD NOTE", size=21, color=WHITE, weight=750),
            text(62, 232, envelope, size=30, color=WHITE, face="mono", label="abstract-envelope"),
            text(42, 303, "01  DECODE", size=26, color=TEAL, weight=750),
            text(469, 303, "Check syntax and the public checksum.", size=23),
            rule(42, 318, 1080, color=TEAL_LINE, width=1),
            text(42, 351, "NAMESPACE / EPOCH", size=20, color=TEAL, weight=750),
            text(455, 351, "SURFACE", size=20, color=TEAL, weight=750),
            text(812, 351, "CHECKSUM · VALID", size=20, color=TEAL, weight=750),
            text(42, 382, scope, size=27, weight=750, label="abstract-code-scope"),
            text(455, 382, f"{surface} · z-base-32", size=24, face="mono", label="abstract-code-surface"),
            text(812, 382, checksum, size=24, face="mono", label="abstract-code-checksum"),
            text(42, 423, "ENCODED PAYLOAD", size=20, color=TEAL, weight=750),
            text(527, 423, "DECODED 128-BIT VALUE · HEX", size=20, color=TEAL, weight=750),
            text(42, 453, encoded, size=23, face="mono", label="abstract-code-value"),
            text(527, 453, value, size=23, face="mono", label="abstract-code-hex"),
            text(42, 500, "02  EXPAND", size=26, color=TEAL, weight=750),
            text(469, 500, "Match the decoded value in the registry.", size=23),
            rule(42, 515, 1080, color=TEAL_LINE, width=1),
            text(42, 552, "Inputs: code, registry file, expected canonical SHA-256, UTC time", size=23),
            text(42, 590, "CALLSIGN", size=20, color=TEAL, weight=750),
            text(347, 590, "UUIDv7 · GRAPH JOIN KEY", size=20, color=TEAL, weight=750),
            text(42, 626, "INSPECT", size=33, weight=750, label="abstract-registry-callsign"),
            text(347, 626, inspect["canonical_id"], size=26, face="mono", label="abstract-registry-uuid"),
            text(42, 678, "03  PROJECT RESOLVE", size=26, color=TEAL, weight=750),
            text(469, 678, "Find that UUID in the matching graph.", size=23),
            rule(42, 693, 1080, color=TEAL_LINE, width=1),
            text(42, 730, "Inputs: add the graph and its trusted canonical digest", size=23),
            text(42, 784, task["kind"], size=25, face="mono", label="abstract-graph-kind"),
            text(170, 784, task["title"], size=40, weight=750, label="abstract-task-title"),
            text(42, 827, "uses", size=24, color=TEAL, face="mono"),
            text(275, 827, checklist, size=27, weight=750, label="abstract-uses"),
            text(42, 869, "assigned-to", size=24, color=TEAL, face="mono"),
            text(275, 869, team, size=27, weight=750, label="abstract-assigned-to"),
            box(40, 905, 1040, 95, TEAL_PAPER),
            text(62, 945, "A registry miss stops at the code. A graph miss still leaves the registry binding.", size=22),
            text(62, 977, "A successful graph lookup gives record titles and links. Read documents in their own files.", size=21),
        ],
    )


def handoff_svg(fixture, records):
    codes = fixture["codes"]
    inspect = codes["INSPECT"]
    task, checklist, team = inspection_links(codes, records)
    envelope = inspect["surfaces"]["b"]
    title = "What to send for offline lookup"
    content = [
        text(40, 75, title, size=52, weight=750, face="serif"),
        text(42, 124, "Harbor Full files · commands to run from", size=24),
        text(606, 124, "examples/project", size=24, color=PLUM, face="mono"),
        rule(42, 153, 1078, color=PLUM, width=3),
        text(42, 190, "Share the whole code, both files, and the UTC time. The issuer keeps the seed.", size=23),
        box(42, 213, 1036, 345, PLUM_PAPER),
        text(64, 249, "RECIPIENT COMMAND", size=21, color=PLUM, weight=750),
        text(64, 292, "callsigner project resolve \\", size=24, weight=750, face="mono"),
        text(64, 330, envelope, size=23, face="mono", label="handoff-envelope"),
        text(76, 368, "--registry", size=22, color=PLUM, face="mono"),
        text(280, 368, "registry.json", size=22, face="mono", label="handoff-registry-file"),
        text(76, 406, "--sha256", size=22, color=PLUM, face="mono"),
        text(280, 406, fixture["registry_sha256"], size=19.5, face="mono", label="handoff-registry-sha256"),
        text(76, 444, "--graph", size=22, color=PLUM, face="mono"),
        text(280, 444, "graph.json", size=22, face="mono", label="handoff-graph-file"),
        text(76, 482, "--graph-sha256", size=22, color=PLUM, face="mono"),
        text(280, 482, fixture["graph_sha256"], size=19.5, face="mono", label="handoff-graph-sha256"),
        text(76, 520, "--at", size=22, color=PLUM, face="mono"),
        text(280, 520, fixture["at"], size=22, face="mono", label="handoff-as-of"),
        text(42, 613, "EXPECTED HASHES AND TIME", size=23, color=PLUM, weight=750),
        text(42, 650, "Get both full canonical SHA-256 digests from a trusted source.", size=24),
        text(42, 684, "Raw JSON file hashes can differ. The graph must name the selected registry digest.", size=23),
        text(42, 718, "Use the stated UTC instant to reproduce the lookup and its registry freshness check.", size=23),
        rule(42, 744, 1078, color=PLUM_LINE, width=1),
        text(42, 782, "RESULT WITH THESE FILES", size=23, color=PLUM, weight=750),
        text(42, 835, task["title"], size=44, weight=750, face="serif", label="handoff-task-title"),
        text(42, 872, inspect["canonical_id"], size=23, face="mono", label="handoff-task-uuid"),
        text(42, 922, "Checklist", size=21, color=PLUM),
        text(171, 922, checklist, size=25, weight=750, label="handoff-checklist"),
        text(562, 922, "Assigned team", size=21, color=PLUM),
        text(760, 922, team, size=25, weight=750, label="handoff-team"),
        rule(42, 949, 1078, color=PLUM_LINE, width=1),
        text(42, 990, "Lookup matches local records. Check the sender separately.", size=23),
    ]
    for y, x in ((330, 820), (368, 481), (406, 1054), (444, 448), (482, 1054)):
        content.append(text(x, y, "\\", size=22, color=PLUM, face="mono"))
    return svg(
        1040, title,
        f"From examples/project, run callsigner project resolve with {envelope}, --registry registry.json, "
        f"--sha256 {fixture['registry_sha256']}, --graph graph.json, --graph-sha256 "
        f"{fixture['graph_sha256']}, and --at {fixture['at']}. Use the full expected canonical hashes "
        f"from a trusted source. Keep the issuer seed private and check the sender separately. "
        f"The lookup returns {task['title']} with UUID {inspect['canonical_id']} and links to {checklist} and {team}.",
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
    title = "Which records can each team look up?"
    publish = codes["PUBLISH"]
    envelope = publish["surfaces"]["b"]
    task = records[publish["canonical_id"]]
    views = report["portfolios"]
    columns = (
        ("full", "full", "full", "Full", "Full pair"),
        ("field", "graph-only", "field-graph-only", "Field", "Graph only"),
        ("field", "paired", "field-paired", "Field", "Paired"),
        ("review", "graph-only", "review-graph-only", "Review", "Graph only"),
        ("review", "paired", "review-paired", "Review", "Paired"),
    )
    rows = ("INSPECT", "CHECKLIST", "PUBLISH", "GUIDE")
    number_cells = (209, 382, 555, 728, 901)
    selections = tuple(views[view]["bundles"][bundle] for view, bundle, *_ in columns)
    if tuple(bundle["outcomes"]["PUBLISH"] for bundle in selections[:3]) != ("typed", "registry-only", "absent"):
        raise ValueError("the Harbor PUBLISH comparison differs from the checked portfolio outcomes")
    content = [
        text(39, 80, title, size=46, weight=750, face="serif"),
        text(42, 127, "Use the same row code and UTC lookup time across all five file pairs.", size=24),
        text(42, 169, "LOOKUP TIME", size=20, color=BLUE, weight=750),
        text(219, 169, report["as_of"], size=23, face="mono", label="portfolio-evaluation-time"),
        box(42, 197, 1038, 147, BLUE_PAPER),
        text(56, 240, "FILES", size=22, color=BLUE, weight=750),
        text(56, 293, "Registry entries", size=18, color=GRAY_TEXT),
        text(56, 321, "/ graph records", size=18, color=GRAY_TEXT),
        rule(42, 344, 1080, color=BLUE, width=2),
    ]
    for x, (view, _, key, group, variant), bundle in zip(number_cells, columns, selections, strict=True):
        counts = f'{bundle["registry_entries"]} / {len(views[view]["visible_records"])}'
        content.extend([
            text(x + 13, 239, group, size=25, color=BLUE, weight=750),
            text(x + 13, 270, variant, size=21, weight=750),
            text(x + 13, 319, counts, size=26, weight=750, label=f"portfolio-count-{key}"),
        ])

    descriptions = []
    for y, callsign in zip((397, 463, 529, 595), rows, strict=True):
        record = records[codes[callsign]["canonical_id"]]
        content.append(text(56, y, callsign, size=23, face="mono", weight=750))
        labels = []
        for x, (_, _, key, _, _), bundle in zip(number_cells, columns, selections, strict=True):
            status = bundle["outcomes"][callsign]
            label = {"typed": record["kind"].capitalize(), "registry-only": "ID only", "absent": "Miss"}[status]
            labels.append(label)
            if status == "registry-only":
                content.append(box(x, y - 42, 173, 66, BLUE_PAPER))
            content.append(text(x + 13, y, label, size=23, weight=750, label=f"portfolio-{callsign.lower()}-{key}"))
        content.append(rule(42, y + 24, 1080, color=BLUE_LINE, width=1))
        descriptions.append(f"{callsign}: {', '.join(labels)}")
    content.extend([
        '<path d="M209 197V619M382 197V619M555 197V619M728 197V619M901 197V619M1080 197V619" '
        f'stroke="{BLUE_LINE}"/>',
        text(42, 667, "Task / Document", size=22, weight=750, color=BLUE),
        text(42, 697, "Typed graph record", size=21),
        text(400, 667, "ID only", size=22, weight=750, color=BLUE),
        text(400, 697, "UUID and callsign from registry", size=21),
        text(795, 667, "Miss", size=22, weight=750, color=BLUE),
        text(795, 697, "No binding in that registry", size=21),
        rule(42, 727, 1080, color=BLUE, width=2),
        text(42, 765, "WORKED EXAMPLE", size=21, color=BLUE, weight=750),
        text(274, 765, "PUBLISH", size=21, color=BLUE, weight=750, label="portfolio-graph-only-callsign"),
        text(42, 808, envelope, size=25, face="mono", label="portfolio-envelope"),
        text(42, 850, "Full", size=22, color=BLUE, weight=750),
        text(330, 850, task["title"], size=25, weight=750, label="portfolio-full-result"),
        text(42, 895, "Field graph only", size=22, color=BLUE, weight=750),
        text(330, 895, "UUID and callsign", size=24, weight=750, label="portfolio-graph-only-result"),
        text(330, 929, publish["canonical_id"], size=23, face="mono", label="portfolio-graph-only-uuid"),
        text(42, 974, "Field paired", size=22, color=BLUE, weight=750),
        text(330, 974, "No match in these files", size=24, weight=750, label="portfolio-paired-result"),
    ])
    return svg(
        1040, title,
        f"Replay the same row codes at {report['as_of']} against Full, Field graph-only, Field paired, "
        f"Review graph-only, and Review paired files. {'; '.join(descriptions)}. Task and Document mean "
        "a typed graph record. ID only means the registry supplies a UUID and callsign. Miss means "
        "there is no matching binding in the selected registry. "
        f"The PUBLISH code {envelope} resolves to {task['title']} with the Full pair, returns UUID "
        f"{publish['canonical_id']} and the PUBLISH callsign with the Field graph-only pair, "
        "and misses in the Field paired registry.",
        content,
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
        "graphical-abstract": abstract_svg(codes, records, read("examples/project/registry.json")),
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
