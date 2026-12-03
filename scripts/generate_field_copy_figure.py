#!/usr/bin/env python3
"""Draw the Field handoff from the checked Harbor graph and portfolio replay."""

from __future__ import annotations

import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SVG = ROOT / "docs/figures/graphical-field-copy.svg"
PNG = ROOT / "manuscript/figures/graphical-field-copy.png"
# Rasterized at 2x with librsvg 2.60.0 and DejaVu 2.37.
PNG_SHA256 = "0d2cb6a66667d71077fd99a9247d73e8b50e1bb7552aa3ad3f00b3915df01087"

INK = "#172639"
MUTED = "#485260"
TEAL = "#155c56"
RULE = "#a6b8b5"
PAPER = "#f8f4ea"
TEAL_PAPER = "#e6f3ef"
WHITE = "#ffffff"
ABSENCE = "#8c2231"


def read_fixture(path: str) -> dict:
    return json.loads((ROOT / path).read_bytes())


def text(x: int, y: int, value: str, *, size: int = 22, color: str = INK,
         weight: int = 400, id_: str = "") -> str:
    label = f' id="{id_}"' if id_ else ""
    return (f'<text{label} x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}">{escape(value)}</text>')


def panel(x: int, y: int, width: int, height: int, fill: str, stroke: str = "none") -> str:
    return (f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
            f'fill="{fill}" stroke="{stroke}"/>')


def connector(id_: str, source: str, relation: str, target: str, path: str,
              x: int, y: int, verb: str) -> str:
    return "\n".join([
        f'<g id="{id_}" data-from="{source}" data-to="{target}" data-relation="{relation}">',
        f'<path d="{path}" fill="none" stroke="{TEAL}" stroke-width="3" '
        'stroke-linejoin="round" marker-end="url(#edge-arrow)"/>',
        text(x, y, verb, size=18, color=TEAL, weight=700),
        '</g>',
    ])


def field_copy_svg() -> str:
    codebook = read_fixture("examples/project/codes.json")
    graph = read_fixture("examples/project/graph.json")
    report = read_fixture("examples/portfolios/results.json")
    by_id = {record["canonical_id"]: record for record in graph["records"]}
    named = {code: by_id[value["canonical_id"]] for code, value in codebook["codes"].items()}
    name_for_id = {record["canonical_id"]: code for code, record in named.items()}
    full = report["portfolios"]["full"]
    field = report["portfolios"]["field"]
    owner = report["owner"]
    kept = {owner, *field["requested"], *field["closure_added"]}
    omitted = set(full["visible_records"]) - kept
    omitted_order = ("PUBLISH", "GUIDE", "REVIEW")
    full_entries = full["bundles"]["full"]["registry_entries"]
    field_paired = field["bundles"]["paired"]
    field_entries = field_paired["registry_entries"]

    source_edges = {
        (code, edge["relation"], name_for_id[edge["target"]])
        for code, record in named.items() for edge in record["relations"]
    }
    required = {
        ("INSPECT", "uses", "CHECKLIST"),
        ("INSPECT", "assigned-to", "FIELD"),
        ("CHECKLIST", "authored-by", "FIELD"),
        *((owner, "contains", code) for code in kept - {owner}),
    }
    if (owner != "HARBOR" or field["requested"] != ["INSPECT"]
            or kept != {"HARBOR", "INSPECT", "CHECKLIST", "FIELD"}
            or omitted != set(omitted_order) or set(field["visible_records"]) != kept
            or set(full["visible_records"]) != set(named)
            or full_entries != len(named) or field_entries != len(kept)
            or set(field_paired["outcomes"]) != set(named)
            or any(field_paired["outcomes"][key] != "typed" for key in kept)
            or any(field_paired["outcomes"][key] != "absent" for key in omitted)
            or required != {tuple(edge) for edge in field["edges"]}
            or not required <= source_edges
            or report["as_of"] != codebook["at"]):
        raise ValueError("The Field handoff plate requires the checked Harbor paired selection.")

    title = "A smaller copy for the Field team"
    description = (
        f"The full project has {len(named)} records and {full_entries} registry entries. "
        f"The Field paired copy has {len(kept)} records and {field_entries} registry entries. "
        f"It keeps {named[owner]['title']} and starts with {named['INSPECT']['title']}. "
        f"That task uses the {named['CHECKLIST']['title']} and is assigned to the "
        f"{named['FIELD']['title']}. The checklist records the Field team as its author. "
        "Publish the access guide, Access guide, and Review desk are absent from the Field "
        "copy and remain in the full files."
    )
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="700" '
        'viewBox="0 0 1120 700" role="img" aria-labelledby="title description" '
        'font-family="DejaVu Sans, sans-serif">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="description">{escape(description)}</desc>',
        '<defs><marker id="edge-arrow" markerUnits="userSpaceOnUse" markerWidth="12" '
        'markerHeight="12" refX="12" refY="6" orient="auto" viewBox="0 0 12 12">'
        f'<path d="M0 0L12 6L0 12Z" fill="{TEAL}"/></marker></defs>',
        f'<rect width="1120" height="700" fill="{PAPER}"/>',
        text(48, 74, title, size=49, weight=750, id_="field-copy-title"),
        text(48, 113, "Keep the inspection task, its checklist, and the assigned team.",
             size=23, color=MUTED),
        panel(48, 140, 482, 82, WHITE, RULE),
        panel(590, 140, 482, 82, TEAL_PAPER),
        text(68, 172, "Full project", size=23, weight=700),
        text(68, 202, f"{len(named)} records", size=21, id_="full-record-count"),
        text(224, 202, f"{full_entries} registry entries", size=21, color=MUTED,
             id_="full-binding-count"),
        f'<path d="M545 180H574" fill="none" stroke="{TEAL}" stroke-width="3" '
        'marker-end="url(#edge-arrow)"/>',
        text(610, 172, "Field paired copy", size=23, weight=700, id_="field-copy-variant"),
        text(610, 202, f"{len(kept)} records", size=21, id_="field-record-count"),
        text(766, 202, f"{field_entries} registry entries", size=21, color=MUTED,
             id_="field-binding-count"),
        panel(48, 246, 704, 371, WHITE, RULE),
        text(68, 278, f"PROJECT  /  {owner}", size=18, color=TEAL, weight=700),
        text(68, 306, named[owner]["title"], size=25, weight=700, id_="node-harbor"),
        panel(68, 329, 282, 76, TEAL),
        text(86, 357, "START HERE  /  INSPECT", size=17, color=TEAL_PAPER, weight=700),
        text(86, 385, named["INSPECT"]["title"], size=22, color=WHITE, weight=700,
             id_="node-inspect"),
        connector("edge-inspect-checklist", "INSPECT", "uses", "CHECKLIST",
                  "M205 405V495", 139, 455, "uses"),
        connector("edge-inspect-field", "INSPECT", "assigned-to", "FIELD",
                  "M350 368H611V495", 403, 352, "assigned to"),
        connector("edge-checklist-field", "CHECKLIST", "authored-by", "FIELD",
                  "M350 551H490", 367, 532, "credits"),
        panel(68, 500, 282, 79, TEAL_PAPER),
        text(86, 529, "DOCUMENT  /  CHECKLIST", size=17, color=TEAL, weight=700),
        text(86, 559, named["CHECKLIST"]["title"], size=25, weight=700, id_="node-checklist"),
        panel(496, 500, 233, 79, TEAL_PAPER),
        text(514, 529, "TEAM  /  FIELD", size=17, color=TEAL, weight=700),
        text(514, 559, named["FIELD"]["title"], size=25, weight=700, id_="node-field"),
        panel(775, 246, 297, 371, PAPER, RULE),
        text(797, 283, "Left out of this copy", size=22, color=ABSENCE, weight=700),
    ]
    for code, y in zip(omitted_order, (325, 418, 511), strict=True):
        parts.extend([
            f'<path d="M797 {y}H1049" stroke="{RULE}"/>',
            text(797, y + 27, code, size=17, color=ABSENCE, weight=700),
            text(797, y + 55, named[code]["title"], size=18, weight=700,
                 id_=f"excluded-{code.lower()}"),
        ])
    parts.extend([
        text(48, 657, "The full files still contain the records left out of the Field copy.",
             size=21, color=MUTED, id_="field-copy-boundary"),
        '</svg>',
        '',
    ])
    return "\n".join(parts)


def rasterize(svg: bytes, executable: str) -> bytes:
    return subprocess.run([executable, "--zoom", "2"], input=svg, capture_output=True,
                          check=True).stdout


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the saved SVG and PNG")
    parser.add_argument("--rasterizer", help="path to rsvg-convert for rendering or exact PNG replay")
    args = parser.parse_args()
    svg = field_copy_svg().encode("utf-8")
    if args.check:
        if not SVG.is_file() or SVG.read_bytes() != svg:
            parser.error(f"{SVG.name} differs from the checked Harbor fixture")
        if not PNG.is_file() or sha256(PNG.read_bytes()).hexdigest() != PNG_SHA256:
            parser.error(f"{PNG.name} differs from the pinned 2x raster")
        if args.rasterizer and rasterize(svg, args.rasterizer) != PNG.read_bytes():
            parser.error(f"{PNG.name} differs from the replayed 2x raster")
        return 0

    executable = args.rasterizer or shutil.which("rsvg-convert")
    if not executable:
        parser.error("install rsvg-convert or pass its path with --rasterizer")
    png = rasterize(svg, executable)
    SVG.write_bytes(svg)
    PNG.write_bytes(png)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
