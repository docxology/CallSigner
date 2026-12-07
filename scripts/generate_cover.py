#!/usr/bin/env python3
"""Regenerate the cover and four manuscript plates from checked inputs."""

from __future__ import annotations

import argparse
from html import escape
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIGURE = ROOT / "docs/figures/cover.svg"
INK = "#172639"
GRAY_TEXT = "#485260"
WHITE = "#ffffff"
IVORY = "#f8f4ea"
TEAL = "#155c56"
TEAL_PAPER = "#e6f3ef"
TEAL_TINT = "#cce4db"
GRID = "#a6b8b5"
GRAY_PAPER = "#d7dbd9"
ABSENCE = "#8c2231"
MATRIX_GRID = (
    ("typed", "absent", "registry-only", "typed", "typed"),
    ("typed", "typed", "absent", "registry-only", "typed"),
    ("typed", "typed", "typed", "absent", "typed"),
    ("out-of-scope", "typed", "typed", "typed", "registry-only"),
)
"""Illustrative statuses of the verification plate: one row per code, one column per file pair."""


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


def overview_svg(baseline):
    purpose = "Python library and CLI for offline record lookup"
    namespace, epoch = baseline["namespace"], baseline["epoch"]
    payloads = baseline["payloads"]
    content = [
        box(0, 0, 1120, 238, INK),
        text(43, 90, "CallSigner", size=78, color=WHITE, weight=750, face="serif"),
        text(47, 132, purpose, size=30, color=WHITE, weight=750, label="cover-package-purpose"),
        rule(46, 151, 1074, color=TEAL_PAPER, width=1),
        text(47, 192, "derive", size=29, color=TEAL_PAPER, weight=750, face="mono", label="cover-derive"),
        text(228, 185, "32-byte secret seed · UUIDv7 · namespace · epoch",
             size=24, color=WHITE, label="cover-derive-inputs"),
        text(228, 218, "HMAC-SHA-256 → first 128 bits → encode with a public checksum",
             size=23, color=WHITE, label="cover-derive-method"),
        text(46, 281, "ENVELOPE", size=21, color=TEAL, weight=750),
        text(211, 281, "cs1:<namespace>:<epoch>:<surface>:<payload>:<checksum>",
             size=25, face="mono", label="cover-envelope-format"),
        rule(46, 308, 1074, color=GRID, width=1),
        text(46, 341, "CLI COMMAND", size=20, color=TEAL, weight=750),
        text(325, 341, "INPUTS AND CHECKS", size=20, color=TEAL, weight=750),
        text(741, 341, "RESULT", size=20, color=TEAL, weight=750),
        rule(46, 356, 1074, color=GRID, width=1),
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
            rule(46, y + 15, 1074, color=GRID, width=1),
        ])
    content.extend([
        text(46, 660, "Registry and graph pins use canonical SHA-256.", size=20, color=TEAL),
        text(588, 660, "The application checks sender identity.", size=20, color=TEAL),
        box(46, 684, 1028, 161, WHITE, stroke=GRID),
        box(46, 684, 5, 161, TEAL),
        text(64, 712, f"PUBLIC CONFORMANCE SPECIMEN · NAMESPACE {namespace} · EPOCH {epoch}",
             size=18, color=TEAL, weight=750, label="cover-specimen-eyebrow"),
        text(64, 745, "DERIVED 128-BIT VALUE · HEX", size=16, color=GRAY_TEXT),
        text(322, 746, baseline["value_hex"], size=22, face="mono", label="cover-surface-value"),
        text(64, 777, f"v · proquint · {len(payloads['v'])}-character payload",
             size=15, color=TEAL, weight=750, label="cover-surface-proquint"),
        text(400, 777, f"b · z-base-32 · {len(payloads['b'])}-character payload",
             size=15, color=TEAL, weight=750, label="cover-surface-zbase32"),
        text(736, 777, f"e · emoji16-v1 · {len(payloads['e'])}-code-point payload",
             size=15, color=TEAL, weight=750, label="cover-surface-emoji16"),
        text(64, 801, "cons bdfghjklmnprstvz · vow aiou", size=15, face="mono"),
        text(400, 801, "ybndrfg8ejkmcpqxot1uwisza345h769", size=15, face="mono"),
        text(736, 801, "a fixed 16-symbol Unicode table", size=16),
        text(64, 831, "One 128-bit value, three reversible surfaces. The public checksum detects "
                      "transcription damage; it is not a MAC.",
             size=16, color=TEAL, label="cover-surfaces-footnote"),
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
        "seed and expected UUID and scope. The application checks sender identity. Registry and "
        "graph pins use canonical SHA-256. A public conformance specimen shows the derived "
        "128-bit value rendered on its proquint, z-base-32, and emoji16-v1 surfaces; the public "
        "checksum detects transcription damage but is not a MAC.",
        content, paper=IVORY,
    )


def abstract_svg(baseline):
    namespace, epoch = baseline["namespace"], baseline["epoch"]
    _, _, _, surface, encoded, checksum = baseline["codes"]["b"].split(":")
    value_hex = baseline["value_hex"]
    envelope = baseline["codes"]["b"]
    title = "From a seeded UUID to a typed record"
    return svg(
        1034, title,
        f"The public conformance specimen runs through the pipeline. Issue derives a 128-bit "
        f"value from a 32-byte seed, UUIDv7 {baseline['canonical_id']}, namespace {namespace}, and "
        f"epoch {epoch} with the first 128 bits of HMAC-SHA-256, then encodes it with a public "
        f"checksum into the envelope {envelope}. Decode establishes syntax, canonical spelling, "
        f"and checksum. Expand matches the value in a digest-pinned registry to obtain a UUID, "
        f"callsign, and tags; a miss stops at the code. Resolve joins that UUID in a pinned graph "
        f"to obtain a typed record; a graph miss still leaves the registry binding. Decoding and "
        f"lookup prove local facts only; neither proves publisher identity nor authenticates a "
        f"speaker.",
        [
            text(40, 82, title, size=48, weight=750),
            text(42, 128, "issue → decode → expand → resolve", size=24, color=TEAL, face="mono"),
            box(40, 154, 1040, 136, TEAL),
            text(62, 188, "STAGE 0 · ISSUE", size=21, color=WHITE, weight=750),
            text(62, 220, f"32-byte seed · UUIDv7 {baseline['canonical_id']} · namespace {namespace} · epoch {epoch}",
                 size=19, color=WHITE, label="abstract-issue-inputs"),
            text(62, 248, "HMAC-SHA-256 · first 128 bits · reserved values rejected",
                 size=19, color=WHITE, label="abstract-issue-method"),
            text(62, 278, envelope, size=24, color=WHITE, face="mono", label="abstract-envelope"),
            text(42, 336, "STAGE 1 · DECODE", size=26, color=TEAL, weight=750),
            text(340, 336, "Establishes: syntax, canonical spelling, checksum", size=23),
            rule(42, 351, 1080, color=GRID, width=1),
            text(42, 384, "NAMESPACE / EPOCH", size=20, color=TEAL, weight=750),
            text(455, 384, "SURFACE", size=20, color=TEAL, weight=750),
            text(812, 384, "CHECKSUM · VALID", size=20, color=TEAL, weight=750),
            text(42, 415, f"{namespace} / epoch {epoch}", size=27, weight=750, label="abstract-code-scope"),
            text(455, 415, f"{surface} · z-base-32", size=24, face="mono", label="abstract-code-surface"),
            text(812, 415, checksum, size=24, face="mono", label="abstract-code-checksum"),
            text(42, 456, "ENCODED PAYLOAD", size=20, color=TEAL, weight=750),
            text(527, 456, "DECODED 128-BIT VALUE · HEX", size=20, color=TEAL, weight=750),
            text(42, 487, encoded, size=23, face="mono", label="abstract-code-value"),
            text(527, 487, value_hex, size=23, face="mono", label="abstract-code-hex"),
            text(42, 535, "STAGE 2 · EXPAND", size=26, color=TEAL, weight=750),
            text(340, 535, "(pinned registry)", size=23, color=GRAY_TEXT),
            rule(42, 550, 1080, color=GRID, width=1),
            text(42, 588, "Inputs: code + registry file + expected canonical SHA-256 + UTC instant",
                 size=22, label="abstract-expand-inputs"),
            text(42, 624, "Output shape: UUID + callsign + tags", size=22, weight=750, label="abstract-expand-output"),
            text(42, 660, "A miss stops at the code.", size=22, color=ABSENCE, weight=750, label="abstract-expand-miss"),
            text(42, 708, "STAGE 3 · RESOLVE", size=26, color=TEAL, weight=750),
            text(340, 708, "(pinned graph)", size=23, color=GRAY_TEXT),
            rule(42, 723, 1080, color=GRID, width=1),
            text(42, 761, "Inputs: add the graph + its expected digest",
                 size=22, label="abstract-resolve-inputs"),
            text(42, 797, "Output shape: record kind + title + typed relations (project members for projects)",
                 size=22, weight=750, label="abstract-resolve-output"),
            text(42, 833, "A graph miss still leaves the registry binding.",
                 size=22, color=ABSENCE, weight=750, label="abstract-resolve-miss"),
            box(40, 872, 1040, 108, TEAL_PAPER),
            text(62, 912, "Decode proves syntax and checksum. Membership proves local snapshot facts.",
                 size=22, label="abstract-assurance-one"),
            text(62, 946, "Neither proves publisher identity or authenticates a speaker.",
                 size=22, label="abstract-assurance-two"),
        ],
    )


def handoff_svg():
    title = "What to send for offline lookup"
    content = [
        text(40, 82, title, size=48, weight=750),
        text(42, 128, "Share the complete code, both files, both expected digests, and one UTC instant.",
             size=23),
        rule(42, 153, 1078, color=TEAL, width=3),
        box(42, 176, 1036, 250, TEAL_PAPER),
        text(64, 210, "RECIPIENT COMMAND", size=21, color=TEAL, weight=750),
        text(64, 250, "callsigner project resolve \\", size=22, weight=750, face="mono",
             label="handoff-command-resolve"),
        text(80, 284, "<complete envelope> \\", size=22, weight=750, face="mono",
             label="handoff-command-envelope"),
        text(80, 318, "--registry <registry.json> --sha256 <expected canonical digest> \\",
             size=22, weight=750, face="mono", label="handoff-command-registry"),
        text(80, 352, "--graph <graph.json> --graph-sha256 <expected canonical digest> \\",
             size=22, weight=750, face="mono", label="handoff-command-graph"),
        text(80, 386, "--at <YYYY-MM-DDTHH:MM:SSZ>", size=22, weight=750, face="mono",
             label="handoff-command-at"),
        box(42, 446, 508, 200, WHITE, stroke=GRID),
        box(570, 446, 508, 200, WHITE, stroke=GRID),
        text(64, 480, "REGISTRY SNAPSHOT", size=21, color=TEAL, weight=750, label="handoff-registry-title"),
        text(592, 480, "PROJECT GRAPH", size=21, color=TEAL, weight=750, label="handoff-graph-title"),
        text(64, 514, "Scope: namespace + epoch.", size=21, label="handoff-registry-scope"),
        text(64, 542, "Version · generated · expires.", size=21),
        text(64, 570, "Each entry maps the 128-bit value", size=21),
        text(64, 598, "to UUID + callsign + optional tags.", size=21),
        text(64, 626, "Canonical SHA-256 identifies the bytes.", size=21),
        text(592, 514, "Binds exactly one registry digest.", size=21, label="handoff-graph-binding"),
        text(592, 542, "Records map each UUID to kind +", size=21),
        text(592, 570, "title + typed relations.", size=21),
        text(42, 690, "TRUST RULES", size=21, color=TEAL, weight=750),
        text(42, 726, "1. Obtain both expected digests through a trusted channel independent of the files.",
             size=22, label="handoff-trust-channel"),
        text(42, 756, "2. Raw-file hashes can differ from canonical pins.", size=22, label="handoff-trust-hashes"),
        text(42, 786, "3. The stated UTC instant reproduces freshness.", size=22, label="handoff-trust-time"),
        text(42, 816, "4. The secret seed stays with the issuer.", size=22, label="handoff-trust-seed"),
        text(42, 846, "5. The application checks senders separately.", size=22, label="handoff-trust-sender"),
        text(42, 900, "RESULT SHAPES", size=21, color=TEAL, weight=750, label="handoff-result-title"),
        text(42, 934, "Registry hit → UUID + callsign. Typed hit → kind, title, relations",
             size=22, label="handoff-result-hit"),
        text(42, 964, "(plus direct members for a project). Misses and wrong scopes are ordinary outcomes.",
             size=22, label="handoff-result-miss"),
    ]
    return svg(
        1040, title,
        "A generic offline-lookup recipe. Send the recipient the complete envelope, the registry "
        "snapshot and project graph files, both expected canonical SHA-256 digests obtained "
        "through a trusted channel independent of the files, and one UTC instant that reproduces "
        "the registry freshness check. The registry maps the decoded 128-bit value to a UUID and "
        "callsign within its namespace and epoch; the graph binds exactly one registry digest and "
        "maps records to kinds, titles, and typed relations. The issuer keeps the secret seed, "
        "and the application checks senders separately. Results depend only on the selected "
        "files; misses and wrong scopes are ordinary outcomes.",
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
        text(40, 82, title, size=48, weight=750),
        text(42, 128, project["title"].upper(), size=22, color=TEAL, weight=750),
        rule(42, 154, 1078, color=GRID, width=1),
        box(54, 201, 6, 186, TEAL),
        text(82, 283, "“", size=82, color=TEAL),
        text(153, 275, quote_start, size=50, weight=750, label="citation-quotation-start"),
        text(153, 347, quote_end, size=50, weight=750, label="citation-quotation-end"),
        text(810, 353, "”", size=82, color=TEAL),
        rule(54, 417, 1066, color=GRID, width=1),
    ]
    for top, item, role, envelope, envelope_id, revision_id in (
        (438, citing, "QUOTED IN", codes[citing["callsign"]]["surfaces"]["b"], "citing-envelope", "citing-revision"),
        (720, source, "CITED SOURCE", source["envelope"], "cited-envelope", "source-revision"),
    ):
        document = records[item["canonical_id"]]
        content.extend([
            text(55, top + 19, role, size=22, color=TEAL, weight=750),
            text(55, top + 68, document["title"], size=38, weight=750),
            text(473, top + 68, item["heading"], size=32, weight=750),
            text(55, top + 113, envelope, size=25, face="mono", label=envelope_id),
            text(55, top + 151, "SHA-256  " + item["sha256"], size=22, face="mono", label=revision_id),
        ])
    content.extend([
        arrow("M64 609V690m-9 -14 9 14 9-14", color=TEAL),
        text(91, 657, "cites", size=23, color=TEAL, weight=750),
        rule(54, 905, 1066, color=GRID, width=1),
        text(55, 945, "Follow the guide’s link to checklist section 1.", size=26),
        text(55, 983, "Check that both exact files contain the quoted line.", size=26),
    ])
    return svg(
        1053, title,
        f"The Access guide section {citing['heading']} quotes the Field checklist section "
        f"{source['heading']}: {citation['quotation']} The plate gives each document reference "
        "and the SHA-256 hash of its selected revision.",
        content, paper=IVORY,
    )


def verification_svg():
    title = "One code set, several selected views"
    cells = {
        "typed": (TEAL_PAPER, INK),
        "registry-only": (TEAL_TINT, INK),
        "absent": (ABSENCE, WHITE),
        "out-of-scope": (GRAY_PAPER, INK),
    }
    content = [
        text(40, 82, title, size=46, weight=750),
        text(42, 122, "ILLUSTRATIVE GRID — NOT MEASURED DATA", size=20, color=TEAL, weight=750,
             label="matrix-schematic-marker"),
        text(42, 154, "Same envelopes and one UTC instant across every column.",
             size=23, label="matrix-constant-note"),
    ]
    for column in range(1, len(MATRIX_GRID[0]) + 1):
        content.append(text(190 + (column - 1) * 180, 206, f"PAIR {column}",
                            size=22, color=TEAL, weight=750, label=f"matrix-column-{column}"))
    for row, statuses in enumerate(MATRIX_GRID, start=1):
        top = 232 + (row - 1) * 92
        content.append(text(42, top + 46, f"CODE {'ONE TWO THREE FOUR'.split()[row - 1]}",
                            size=21, weight=750, face="mono", label=f"matrix-row-{row}"))
        for column, status in enumerate(statuses, start=1):
            x = 190 + (column - 1) * 180
            fill, ink = cells[status]
            content.append(box(x, top, 168, 76, fill))
            content.append(text(x + 14, top + 46, status, size=17, weight=750, color=ink,
                                label=f"matrix-cell-{row}-{column}"))
    legend = (
        (64, 630, "out-of-scope: namespace/epoch differs", "matrix-legend-out-of-scope", GRAY_PAPER),
        (570, 630, "absent: no binding in this registry", "matrix-legend-absent", ABSENCE),
        (64, 678, "registry-only: graph lacks the record", "matrix-legend-registry-only", TEAL_TINT),
        (570, 678, "typed: registry and graph resolve", "matrix-legend-typed", TEAL_PAPER),
    )
    for x, y, wording, label, fill in legend:
        content.append(box(x, y, 26, 26, fill))
        content.append(text(x + 38, y + 20, wording, size=21, label=label))
    content.extend([
        box(42, 760, 1036, 160, TEAL_PAPER),
        text(64, 800, "EXPORT METADATA", size=20, color=TEAL, weight=750, label="matrix-export-title"),
        text(64, 840, "Export metadata records counts, pins, and the exact PNG digest.",
             size=22, label="matrix-export-note"),
        text(64, 876, "Portfolio verify checks the exported bytes against trusted SHA-256 values.",
             size=22, label="matrix-export-verify"),
    ])
    return svg(
        1040, title,
        "This schematic grid illustrates the four documented lookup outcomes for one code set "
        "across five selected file pairs. It is not measured data: real exports carry counts, "
        "pins, and digests. Each cell stops at the first failing stage: out-of-scope when "
        "namespace or epoch differs, absent when the scope matches but the registry has no "
        "binding, registry-only when the binding exists but the graph omits the UUID, and typed "
        "when registry and graph resolve. The same envelopes and one UTC instant apply across "
        "every column, and export metadata records counts, pins, and the exact PNG digest.",
        content,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the checked-in cover and plate SVGs")
    args = parser.parse_args()

    def read(path):
        return json.loads((ROOT / path).read_bytes())

    vectors = read("vectors/codec-v1.json")
    baseline = next(case for case in vectors["cases"] if case["name"] == "baseline")
    fixture = read("examples/project/codes.json")
    codes = fixture["codes"]
    graph = read("examples/project/graph.json")
    records = {record["canonical_id"]: record for record in graph["records"]}
    citation = read("examples/project/citation-evidence.json")
    figures = {
        "cover": overview_svg(baseline),
        "graphical-abstract": abstract_svg(baseline),
        "graphical-handoff": handoff_svg(),
        "graphical-case": harbor_svg(codes, citation, records),
        "graphical-verification": verification_svg(),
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
