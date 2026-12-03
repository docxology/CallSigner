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
GRAY_TEXT = "#505050"
ACCENT = "#a12427"
WHITE = "#ffffff"
ACCENT_ON_DARK = "#ffaaa4"
LIGHT_TEXT = "#e6e6e6"
LINE = "#d0d0d0"
PAPER = "#f5f5f5"
PANEL = "#ededed"
ACCENT_PAPER = "#f9ecec"


def text(x, y, value, *, size=24, color=INK, weight=500, mono=False, label=None):
    font = "DejaVu Sans Mono, monospace" if mono else "DejaVu Sans, sans-serif"
    identifier = f' id="{label}"' if label else ""
    return (
        f'<text{identifier} x="{x}" y="{y}" fill="{color}" font-family="{font}" '
        f'font-size="{size}" font-weight="{weight}">{escape(str(value))}</text>'
    )


def box(x, y, width, height, fill, *, stroke=LINE, radius=8):
    return (
        f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" '
        f'fill="{fill}" stroke="{stroke}"/>'
    )


def rule(x, y, end, *, color=LINE, width=2):
    return f'<path d="M{x} {y}H{end}" stroke="{color}" stroke-width="{width}"/>'


def arrow(x, y, end, *, color=ACCENT):
    return (
        f'<path d="M{x} {y}H{end}m-9 -6 9 6-9 6" fill="none" '
        f'stroke="{color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def svg(height, title, description, content):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="{height}" viewBox="0 0 1120 {height}" '
        'role="img" aria-labelledby="title description">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="description">{escape(description)}</desc>',
        box(0, 0, 1120, height, WHITE, stroke="none", radius=0),
        *content,
        "</svg>",
        "",
    ])


def opening(tag, heading, strap):
    return [
        text(36, 42, tag, size=22, color=ACCENT, weight=750),
        text(36, 100, heading, size=47, weight=750),
        text(36, 142, strap, size=24, color=GRAY_TEXT),
        rule(36, 165, 1084),
        rule(36, 165, 122, color=ACCENT, width=4),
    ]


def overview_svg(index):
    leak = index["headings"]["LEAK"]
    purpose = "A Python package for offline record lookup"
    parts = [
        rule(44, 32, 122, color=ACCENT, width=5),
        text(42, 109, "CallSigner", size=76, weight=750),
        text(44, 158, purpose, size=37, weight=750, label="cover-package-purpose"),
        text(44, 197, "Give a record a reference code you can share.", size=28, color=GRAY_TEXT),
        box(44, 226, 1032, 180, INK, stroke="none"),
        text(65, 258, "WORKED EXAMPLE  /  MANUSCRIPT HEADING", size=21, color=ACCENT_ON_DARK, weight=750),
        text(65, 297, "Input code", size=23, color=LIGHT_TEXT, weight=740),
        text(298, 297, leak["envelope"], size=23, color=WHITE, mono=True, label="cover-example-envelope"),
        rule(65, 316, 1055, color="#747474"),
        text(65, 353, "Output heading", size=23, color=LIGHT_TEXT, weight=740),
        text(298, 353, leak["title"], size=30, color=WHITE, weight=750, label="cover-example-title"),
        text(298, 382, "From a pinned local registry and graph.", size=22, color=LIGHT_TEXT),
        text(44, 446, "Issue the code", size=30, weight=750),
        text(44, 481, "Derive a scoped value", size=24, weight=750, label="cover-derive"),
        text(365, 481, "Use a secret seed, the record UUID, and its scope.", size=24, color=GRAY_TEXT),
        text(44, 529, "Read the code offline", size=30, weight=750),
    ]
    for x, operation, lines, label in (
        (44, "Decode", ("Read the value and scope.", "Check the public checksum."), "cover-decode"),
        (393, "Expand", ("Use a pinned registry.", "Get a UUID and callsign."), "cover-expand"),
        (742, "Resolve", ("Add a pinned graph.", "Get a typed record and links."), "cover-resolve"),
    ):
        parts.extend([
            box(x, 548, 334, 119, PAPER),
            text(x + 15, 583, operation, size=28, weight=750, label=label),
            text(x + 15, 613, lines[0], size=23),
            text(x + 15, 641, lines[1], size=21, color=GRAY_TEXT),
        ])
    parts.extend([
        text(44, 704, "Export", size=23, color=ACCENT, weight=750, label="cover-export"),
        text(144, 704, "Compare selected views.", size=23),
        text(591, 704, "Verify export", size=23, color=ACCENT, weight=750, label="cover-verify-export"),
        text(779, 704, "Check exact file bytes.", size=23),
        box(44, 731, 1032, 115, ACCENT_PAPER, stroke="none"),
        text(62, 765, "Trust belongs to the application", size=25, weight=750),
        text(62, 799, "Your application enrolls records, chooses trusted pins, and controls access.",
             size=23, label="cover-application"),
        text(62, 829, "Publisher signatures and live authentication are separate checks.", size=23),
    ])
    return svg(
        870, f"CallSigner. {purpose}.",
        f"CallSigner is a Python package. It creates a short code for a record and uses selected local "
        f"files to resolve the code offline. The sample {leak['envelope']} resolves to the manuscript "
        f"heading {leak['title']}. A decoder checks the public checksum and yields the scope and value. "
        f"A pinned registry can resolve a UUID and callsign, and a pinned graph supplies a typed record "
        f"and links. Users can compare these outcomes and verify the exported files. The application "
        f"chooses trusted file digests and handles publisher signatures and live authentication.",
        parts,
    )


def abstract_svg(index):
    leak = index["headings"]["LEAK"]
    title = "A code travels without its lookup files"
    content = opening(
        "ISSUE AND READ", title,
        "The issuer holds the seed. The reader selects the local files.",
    )
    content.extend([
        box(36, 186, 1048, 172, PAPER),
        box(36, 186, 5, 172, ACCENT, radius=0, stroke="none"),
        text(55, 225, "ISSUER INPUTS", size=22, color=ACCENT, weight=750),
        text(55, 269, "Record UUIDv7", size=29, weight=750),
        text(55, 307, "Namespace, epoch and a 32-byte", size=24, color=GRAY_TEXT),
        text(55, 335, "secret seed", size=24, color=GRAY_TEXT),
        arrow(470, 263, 531),
        text(552, 225, "DERIVE AND ENCODE", size=22, color=ACCENT, weight=750),
        text(552, 269, "HMAC-SHA-256 → 128 bits", size=29, weight=750),
        text(552, 307, "Reject reserved values and choose a surface.", size=23, color=GRAY_TEXT),
        text(552, 335, "Append the public checksum.", size=23, color=GRAY_TEXT),
        box(36, 381, 1048, 125, INK, stroke="none"),
        text(55, 412, "SHARED ENVELOPE", size=22, color=ACCENT_ON_DARK, weight=750),
        text(55, 450, "cs1:<namespace>:<epoch>:<surface>:<payload>:<checksum>",
             size=27, color=WHITE, mono=True, label="abstract-envelope-format"),
        text(55, 483, "v Proquint   ·   b z-base-32   ·   e experimental emoji16-v1",
             size=22, color=LIGHT_TEXT),
        text(36, 548, "READER ACTION", size=22, color=ACCENT, weight=750),
        text(627, 548, "WHAT IT RETURNS", size=22, color=ACCENT, weight=750),
    ])
    stages = (
        ("Decode", "Check syntax and the checksum", "Scope and 128-bit value", "abstract-decode"),
        ("Expand", "Use a pinned registry and time", "UUID and callsign for an exact match",
         "abstract-registry"),
        ("Resolve", "Add the pinned, bound graph", "Typed record and relations", "abstract-graph"),
    )
    for top, (operation, inputs, output, label) in zip((564, 625, 686), stages, strict=True):
        content.extend([
            box(36, top, 1048, 56, PAPER, stroke="none"),
            text(52, top + 37, operation, size=27, weight=750),
            text(181, top + 37, inputs, size=21, color=GRAY_TEXT),
            arrow(576, top + 29, 609),
            text(627, top + 37, output, size=21, weight=750, label=label),
        ])
    content.extend([
        box(36, 761, 1048, 101, ACCENT_PAPER, stroke="none"),
        text(52, 797, "Keyed verification", size=24, weight=750, label="abstract-verify"),
        text(373, 797, "Seed and expected identity and scope → derivation verdict.", size=21),
        text(52, 837, "Application authority", size=24, weight=750),
        text(373, 837, "Choose trusted pins. Check signatures and live proof.", size=21),
        box(36, 884, 1048, 126, INK, stroke="none"),
        text(54, 916, "MANUSCRIPT EXAMPLE  /  LEAK", size=22, color=ACCENT_ON_DARK, weight=750),
        text(54, 955, leak["envelope"], size=25, mono=True, color=WHITE, label="abstract-envelope"),
        text(54, 988, "Typed result", size=22, color=LIGHT_TEXT, weight=750),
        text(221, 988, leak["title"], size=26, color=WHITE, weight=750, label="abstract-title"),
    ])
    return svg(
        1034, title,
        "An issuer derives a 128-bit value with HMAC-SHA-256 over the scope and UUIDv7 under a "
        "secret seed and renders it with a public checksum. Readers decode the shared envelope. "
        "A selected registry, its expected digest, and an evaluation time enable exact lookup for "
        "a UUID and callsign after checking scope. A bound, pinned graph adds a typed record and "
        "relations. A seed holder can perform a static derivation check against an expected identity "
        "and scope. The application checks pin provenance, publisher signatures, and live identity. "
        f"The example resolves to the heading {leak['title']}.",
        content,
    )


def harbor_svg(codes, evidence, graph):
    title = "From one task to the exact cited text"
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
        "WORKED CASE  /  " + project["title"].upper(), title,
        "Resolve INSPECT locally, then compare the guide with its cited source.",
    )
    content.extend([
        box(36, 186, 1048, 143, INK, stroke="none"),
        text(55, 221, "PINNED LOOKUP", size=22, color=ACCENT_ON_DARK, weight=750),
        text(283, 221, f'{selection["namespace"]}/{selection["epoch"]}  ·  {selection["at"]}',
             size=22, color=LIGHT_TEXT, mono=True),
        rule(55, 239, 1065, color="#737373"),
        text(55, 271, "INSPECT reference", size=22, color=LIGHT_TEXT, weight=740),
        text(55, 306, by_name["INSPECT"]["surfaces"]["b"], size=27, color=WHITE, mono=True,
             label="inspect-envelope"),
        box(36, 348, 454, 148, PANEL, stroke="none"),
        text(54, 385, f'INSPECT  ·  {inspect["kind"].capitalize()}', size=22, color=ACCENT, weight=750),
        text(54, 423, inspect["title"], size=33, weight=750),
        text(54, 464, inspect_id, size=18, color=GRAY_TEXT, mono=True, label="inspect-uuid"),
        box(506, 348, 578, 148, PAPER, stroke="none"),
        text(522, 385, "Links in the selected graph", size=24, weight=750),
    ])
    for y, edge in zip((424, 465), edges, strict=True):
        target_id = edge["target"]
        target_name, target = names[target_id], records[target_id]
        content += [
            text(522, y, edge["relation"], size=21, color=GRAY_TEXT, mono=True),
            arrow(672, y - 7, 712),
            text(727, y, f'{target_name}  ·  {target["title"]}', size=21, weight=700),
        ]

    content.extend([
        text(36, 550, "Citation audit", size=34, weight=750),
        text(36, 586, f'{publisher["callsign"]} uses both {citing["callsign"]} and {source["callsign"]}.',
             size=25, weight=700),
        rule(36, 604, 1084),
        text(36, 641, f'{citing["callsign"]} §{citing["heading"].split(".", 1)[0]}', size=29, weight=750),
        text(225, 626, "cites", size=21, color=ACCENT, weight=750),
        arrow(199, 636, 308),
        text(332, 641, f'{source["callsign"]} §{source["heading"].split(".", 1)[0]}', size=29, weight=750),
    ])
    for top, item, role, envelope, envelope_id, revision_id in (
        (660, citing, "Citing", by_name[citing["callsign"]]["surfaces"]["b"], "citing-envelope", "citing-revision"),
        (786, source, "Source", source["envelope"], "cited-envelope", "source-revision"),
    ):
        record = records[item["canonical_id"]]
        content.extend([
            box(36, top, 1048, 111, PAPER, stroke="none"),
            text(54, top + 30, f'{role}  ·  {record["title"]}  ·  {item["heading"]}', size=24, weight=750),
            text(54, top + 64, envelope, size=23, mono=True, label=envelope_id),
            text(54, top + 94, "SHA-256  " + item["sha256"], size=21, mono=True, label=revision_id),
        ])
    content.extend([
        box(36, 918, 1048, 113, ACCENT_PAPER, stroke="none"),
        text(54, 951, "MATCHING QUOTATION", size=21, color=ACCENT, weight=750),
        text(54, 987, f'“{citation["quotation"]}”', size=28, weight=740),
        text(54, 1014, "Purpose · " + citation["purpose"], size=21, color=GRAY_TEXT),
    ])
    return svg(
        1053, title,
        "The exact INSPECT envelope under the full Harbor registry and graph resolves to the inspection "
        "task. The selected graph links the task to the Field checklist and Field team. The editorial "
        "check finds both documents among publication’s inputs, ties the guide’s citation to exact "
        f"document revisions and section locations, and verifies the matching quotation: {citation['quotation']}",
        content,
    )


def portfolio_svg(report):
    title = "What changes when the files change?"
    content = opening(
        "COMPARE AND VERIFY", title,
        "Run the same envelope against each selected registry and graph pair.",
    )
    content.append(box(36, 187, 1048, 81, INK, stroke="none"))
    for x, label, value in (
        (54, "ROWS", "Ordered envelopes"),
        (397, "COLUMNS", "Ordered, pinned pairs"),
        (741, "AS OF", "One UTC evaluation time"),
    ):
        content.extend([
            text(x, 217, label, size=21, color=ACCENT_ON_DARK, weight=750),
            text(x, 247, value, size=23, weight=740, color=WHITE),
        ])
    content.extend([
        text(36, 313, "Where each lookup stops", size=33, weight=750),
        text(54, 352, "LAST CHECK", size=21, weight=750, color=GRAY_TEXT),
        text(544, 352, "OUTCOME", size=21, weight=750, color=GRAY_TEXT),
        text(811, 352, "DATA RETURNED", size=21, weight=750, color=GRAY_TEXT),
        rule(36, 366, 1084),
    ])

    stages = (
        ("Scope", "Namespace or epoch differs", "out-of-scope", "Scope mismatch", "Status only"),
        ("Registry", "No matching binding", "absent", "In-scope miss", "Status only"),
        ("Graph", "No graph record", "registry-only", "Registry only", "UUID and callsign"),
        ("Result", "Both lookups succeeded", "typed", "Typed record", "Identity and record"),
    )
    outcomes = {}
    for top, (name, condition, status, outcome, fields) in zip((380, 438, 496, 554), stages, strict=True):
        outcomes[status] = outcome
        registry_only = status == "registry-only"
        content.extend([
            box(36, top, 1048, 51, ACCENT_PAPER if registry_only else PAPER, stroke="none"),
            text(54, top + 33, name, size=25, weight=750),
            text(191, top + 33, condition, size=23, color=GRAY_TEXT),
            text(544, top + 33, outcome, size=25, weight=750, color=ACCENT if registry_only else INK,
                 label=f"portfolio-{status}"),
            text(811, top + 33, fields, size=23),
        ])

    leak = next(row for row in report["rows"] if row["label"] == "LEAK")
    scope = f'{leak["namespace"]}/{leak["epoch"]}'
    replay_summary = []
    content.extend([
        text(36, 654, f"CHECKED EXAMPLE  /  LEAK IN {scope.upper()}", size=22, color=ACCENT, weight=750),
        text(36, 689, "One row from the manuscript heading replay", size=27, weight=750),
    ])
    for x, column, cell in zip((36, 390, 744), report["columns"], leak["cells"], strict=True):
        status = cell["status"]
        highlighted = status == "registry-only"
        identifier = "portfolio-example-" + column["label"].lower().replace(" ", "-")
        replay_summary.append(f'{column["label"]} gives {outcomes[status].lower()}')
        content.extend([
            box(x, 708, 340, 88, PAPER, stroke=ACCENT if highlighted else LINE),
            text(x + 14, 740, column["label"], size=21, weight=750, color=GRAY_TEXT),
            text(x + 14, 774, outcomes[status], size=26, weight=750,
                 color=ACCENT if highlighted else INK, label=identifier),
        ])

    content.append(text(36, 849, "Export and verify two files", size=33, weight=750))
    for x, filename, detail, binding in (
        (36, "portfolio.json", "Ordered results, selected pins and UTC time", "Includes the expected PNG digest"),
        (570, "portfolio.png", "Reproducible image of the ordered results", "Match its digest against the JSON value"),
    ):
        content.extend([
            box(x, 869, 514, 114, INK, stroke="none"),
            text(x + 16, 905, filename, size=26, color=ACCENT_ON_DARK, mono=True, weight=750),
            text(x + 16, 935, detail, size=21, color=WHITE),
            text(x + 16, 962, binding, size=21, color=LIGHT_TEXT),
        ])
    content.append(text(36, 1018, "Verify both files against trusted digests, then check the JSON-to-PNG binding.",
                        size=22, color=GRAY_TEXT))
    replay_detail = ", ".join(replay_summary)
    return svg(
        1040, title,
        "A portfolio fixes an ordered list of canonical envelopes, ordered snapshot pairs, and one "
        "UTC evaluation time. A valid cell first checks scope, then looks for the value in the "
        "registry, then joins its UUID to the graph. Scope mismatch and registry absence report a status. "
        "A registry-only cell also returns the UUID and callsign. Successful graph resolution adds the "
        "record kind, title, and links to that identity. "
        f"In the manuscript LEAK replay, {replay_detail}. Canonical JSON stores the full results and "
        "expected PNG hash. Verification uses trusted digests for both "
        "files and checks their binding.",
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
