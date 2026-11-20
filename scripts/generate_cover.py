#!/usr/bin/env python3
"""Regenerate the title-page SVG from the paper's executable callsign index."""

from __future__ import annotations

import argparse
from html import escape
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "examples/heading-index/heading-index.json"
FIGURE = ROOT / "docs/figures/cover.svg"
NAVY = "#132d46"
WHITE = "#ffffff"
MINT = "#ade2d2"
PALE = "#d8e9f3"


def text(x, y, value, *, size=24, color=WHITE, weight=500, mono=False, label=None):
    font = "DejaVu Sans Mono, monospace" if mono else "DejaVu Sans, sans-serif"
    identifier = f' id="{label}"' if label else ""
    return (
        f'<text{identifier} x="{x}" y="{y}" fill="{color}" font-family="{font}" '
        f'font-size="{size}" font-weight="{weight}">{escape(value)}</text>'
    )


def card(x, y, number, title, detail):
    return [
        f'<rect x="{x}" y="{y}" width="320" height="125" rx="14" fill="#1b3a53" stroke="#537086"/>',
        text(x + 16, y + 32, number, size=18, color=MINT, weight=700),
        text(x + 16, y + 70, title, size=23, weight=700),
        text(x + 16, y + 101, detail, size=18, color=PALE),
    ]


def render(index: dict) -> str:
    row = index["headings"]["INFO"]
    scope = f'{index["namespace"]} / {index["epoch"]}'
    envelope = row["envelope"]
    uuid = row["canonical_id"]
    registry = index["registry_sha256"][:16]
    graph = index["graph_sha256"][:16]
    count = len(index["headings"])
    description = (
        f"The callsign INFO addresses the information theory section. Decode {envelope}, look up its value "
        f"in the selected {scope} registry to obtain {uuid}, then join it to the document record in the "
        "bound graph. The heading index provides the full SHA-256 pins and the evaluation time."
    )
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="722" viewBox="0 0 1120 722" '
        'role="img" aria-labelledby="title description">',
        "<title id=\"title\">Resolve a section of this paper with CallSigner</title>",
        f'<desc id="description">{escape(description)}</desc>',
        '<defs><linearGradient id="background" x2="1" y2="1" gradientUnits="objectBoundingBox">'
        '<stop stop-color="#0d1c32"/><stop offset="1" stop-color="#1b4356"/></linearGradient></defs>',
        '<rect width="1120" height="722" rx="24" fill="url(#background)"/>',
        text(44, 59, "RESOLVE A SECTION OF THIS PAPER", size=21, color=MINT, weight=750),
        text(44, 123, "From shared code to a place to read", size=48, weight=760),
        text(45, 169, "Start with INFO, the callsign beside the information theory section title.", size=24, color=PALE),
        '<rect x="43" y="198" width="1034" height="111" rx="15" fill="#10253b" stroke="#56798c"/>',
        text(62, 234, f"INFO  ·  SCOPE {scope}  ·  Z-BASE-32 ENVELOPE", size=20, color=MINT, weight=730),
        text(62, 281, envelope, size=26, mono=True, label="info-envelope"),
        *card(43, 336, "1   DECODE", "Read scope and value", "Check form and checksum"),
        *card(400, 336, "2   LOOK UP", "Read the selected registry", "Bind the scoped value to a UUID"),
        *card(757, 336, "3   JOIN", "Read the bound graph", "Get section title and membership"),
        f'<path d="M368 399h23m-8-6 8 6-8 6M725 399h23m-8-6 8 6-8 6" '
        f'fill="none" stroke="{MINT}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>',
        '<rect x="43" y="488" width="1034" height="95" rx="12" fill="#e5f3ef"/>',
        text(63, 522, "DOCUMENT RECORD  ·  SECTION IDENTITY", size=19, color=NAVY, weight=750),
        text(63, 560, uuid, size=24, color=NAVY, mono=True, label="info-uuid"),
        text(723, 558, "Project membership: MANUSCRIPT", size=20, color=NAVY, weight=650),
        text(46, 629, "PIN PREFIXES", size=18, color=MINT, weight=740),
        text(220, 629, f"Registry  {registry}", size=19, color=PALE, mono=True, label="registry-prefix"),
        text(615, 629, f"Graph  {graph}", size=19, color=PALE, mono=True, label="graph-prefix"),
        text(46, 674, f"The heading index holds {count} section records, both full pins, and the exact evaluation time.",
             size=21, color=PALE),
        "</svg>",
    ]
    return "\n".join(parts) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the SVG with the checked-in source")
    args = parser.parse_args()
    expected = render(json.loads(INDEX.read_text(encoding="utf-8")))
    if args.check:
        if FIGURE.read_text(encoding="utf-8") != expected:
            parser.exit(1, "cover SVG differs from the executable heading index\n")
    else:
        FIGURE.write_text(expected, encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
