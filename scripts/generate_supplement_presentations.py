"""Generate print figures from the six checked portfolio exports."""

from __future__ import annotations

import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
import struct
import subprocess


ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "closure": ("Field dependency closure", "PUBLISH", "The Field pair keeps INSPECT and both dependency targets."),
    "packaging": ("Review packaging", "INSPECT", "The Review graph-only view still carries the INSPECT binding."),
    "composition": ("Harbor and Yard scopes", "YARD INSPECT", "The two INSPECT references carry different scopes."),
    "workshop": ("Workshop Calibration", "RELEASE", "Both task handoffs include CERTIFICATE and LAB."),
    "archive": ("Community Archive Release", "PUBLISH", "The custody graph-only view still carries the PUBLISH binding."),
    "seedbank": ("Seed Library Exchange", "PROTOCOL1", "The superseded protocol resolves only in the full view."),
}
STANDALONE = {"workshop", "archive", "seedbank"}
STATUS = {
    "typed": "Typed",
    "registry-only": "Registry only",
    "absent": "Absent",
    "out-of-scope": "Out of scope",
}
PNG_BINDING = re.compile(rb"<!-- Presentation PNG SHA-256 ([0-9a-f]{64}) -->")
ZOOM = 2


def cell_label(cell: dict) -> str:
    label = STATUS[cell["status"]]
    return f"{label} {cell['kind']}" if cell["status"] == "typed" else label


def checked_export(key: str) -> tuple[dict, list[str]]:
    """Bind the data and exact canonical PNG to the checked replay receipt."""
    if key in STANDALONE:
        directory = ROOT / "examples/case_portfolios" / key
        receipt = json.loads((directory / "receipt.json").read_bytes())
        payload = (directory / "portfolio.json").read_bytes()
        json_pin, png_pin = (receipt["sha256"][name] for name in ("portfolio.json", "portfolio.png"))
        verified = [item["label"] for item in receipt["columns"] if item["citation"]["status"] == "verified"]
    else:
        directory = ROOT / "examples/supplement"
        receipt = json.loads((directory / "receipt.json").read_bytes())
        case = next(item for item in receipt["cases"] if item["case"] == key)
        payload = (directory / f"{key}.json").read_bytes()
        json_pin, png_pin = (case[name] for name in ("portfolio_sha256", "png_sha256"))
        verified = []
    export = json.loads(payload)
    original = (ROOT / "manuscript/figures" / f"supplement-{key}.png").read_bytes()
    if (
        sha256(payload).hexdigest() != json_pin
        or sha256(original).hexdigest() != png_pin
        or export["png"]["sha256"] != png_pin
    ):
        raise ValueError(f"{key} export differs from its canonical replay receipt")
    return export, verified


def presentation(key: str, export: dict, verified: list[str]) -> bytes:
    """Lay out ordered states with direct text labels and a separate evidence note."""
    title, focus, takeaway = CASES[key]
    columns, rows = export["columns"], export["rows"]
    width, margin, label_width, table_y, row_height = 1120, 32, 290, 132, 45
    column_width = (width - 2 * margin - label_width) // len(columns)
    footer_y = table_y + len(rows) * row_height + 26
    height = footer_y + (122 if verified else 88)
    time = export["at"][:16].replace("T", " ") + " UTC"
    digest = export["png"]["sha256"]
    scopes = [f'{item["namespace"]}/{item["epoch"]}' for item in columns]
    typed_totals = [sum(row["cells"][index]["status"] == "typed" for row in rows) for index in range(len(columns))]
    one_scope = len(set(scopes)) == 1
    context = f"Checked portfolio at {time}" + (f" · {scopes[0]}" if one_scope else "")
    citation = "Citation verifies in " + " and ".join(verified) + "." if verified else ""
    description = [f"{time}. The selected views, in column order, are " + "; ".join(
        f"{column['label']} ({scope}), {typed} of {len(rows)} rows typed"
        for column, scope, typed in zip(columns, scopes, typed_totals, strict=True)
    ) + "."]
    for row in rows:
        description.append(row["label"] + " reads " + ", ".join(cell_label(cell) for cell in row["cells"]) + ".")
    description.append(takeaway)
    if citation:
        description.append(citation)
    description.append(f"Canonical PNG SHA-256 {digest}. This figure is a separate presentation.")

    def text(x, y, value, style, *, center=False):
        anchor = ' text-anchor="middle"' if center else ""
        return f'<text x="{x}" y="{y}" class="{style}"{anchor}>{escape(str(value))}</text>'

    svg = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"',
        '     role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(" ".join(description))}</desc>',
        '<style>',
        'text{font-family:"DejaVu Sans",sans-serif;fill:#242424}',
        '.title{font-size:38px;font-weight:700}.column{font-size:24px;font-weight:700}',
        '.detail{fill:#505050;font-size:20px}.label{font-size:23px;font-weight:700}',
        '.value{font-size:24px}.typed{font-weight:700}.focus,.registry-only{fill:#a12427}',
        '.evidence{font-size:24px;font-weight:700}.digest{font-family:"DejaVu Sans Mono",monospace;font-size:21px}',
        '.rule{stroke:#c4c4c4;stroke-width:1.5}.row-focus{fill:#f8eded}',
        '</style>',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        text(margin, 48, title, "title"),
        text(margin, 78, context, "detail"),
        text(margin, 121, "Envelope row", "column"),
    ]
    centers = [margin + label_width + column_width * (2 * index + 1) // 2 for index in range(len(columns))]
    for index, (column, center, typed) in enumerate(zip(columns, centers, typed_totals, strict=True)):
        detail = f"{typed} of {len(rows)} typed"
        if not one_scope:
            detail = f"{scopes[index]} · {detail}"
        svg.extend([
            text(center, 101, column["label"], "column", center=True),
            text(center, 125, detail, "detail", center=True),
        ])

    for index, row in enumerate(rows):
        y = table_y + index * row_height
        selected = row["label"] == focus
        if selected:
            svg.append(f'<rect x="{margin}" y="{y}" width="{width - 2 * margin}" height="{row_height}" class="row-focus"/>')
            svg.append(f'<rect x="{margin}" y="{y}" width="5" height="{row_height}" fill="#a12427"/>')
        svg.append(f'<path d="M{margin} {y}H{width - margin}" class="rule"/>')
        svg.append(text(margin + 13, y + 30, row["label"], "label focus" if selected else "label"))
        for cell, center in zip(row["cells"], centers, strict=True):
            svg.append(text(center, y + 30, cell_label(cell), f"value {cell['status']}", center=True))

    last = table_y + len(rows) * row_height
    svg.append(f'<path d="M{margin} {last}H{width - margin}" class="rule"/>')
    svg.append(text(margin, footer_y + 7, takeaway, "evidence"))
    if citation:
        svg.append(text(margin, footer_y + 38, citation, "detail"))
        footer_y += 34
    svg.extend([
        text(margin, footer_y + 46, f"Canonical PNG SHA-256 begins {digest[:16]}", "digest"),
        text(margin, footer_y + 73, "Presentation derived from checked JSON. The fixture receipt gives the full canonical digest.", "detail"),
        '</svg>',
    ])
    return ("\n".join(svg) + "\n").encode("utf-8")


def update(key: str, *, check: bool, rasterizer: str) -> None:
    slug = f"supplement-{key}-presentation"
    svg_path = ROOT / "docs/figures" / f"{slug}.svg"
    png_path = ROOT / "manuscript/figures" / f"{slug}.png"
    layout = presentation(key, *checked_export(key))
    if check:
        header, _, artwork = svg_path.read_bytes().partition(b"\n")
        binding = PNG_BINDING.fullmatch(header)
        if binding is None or artwork != layout or binding[1].decode("ascii") != sha256(png_path.read_bytes()).hexdigest():
            raise ValueError(f"{slug} SVG or PNG differs from the checked presentation")
    else:
        result = subprocess.run(
            [rasterizer, "--zoom", str(ZOOM)], input=layout, capture_output=True, timeout=30, check=True,
        )
        png = result.stdout
        width, height = re.search(rb'width="(\d+)" height="(\d+)"', layout).groups()
        if (
            len(png) < 24 or not png.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR")
            or struct.unpack(">II", png[16:24]) != (int(width) * ZOOM, int(height) * ZOOM)
        ):
            raise ValueError(f"invalid raster output for {slug}")
        binding = f"<!-- Presentation PNG SHA-256 {sha256(png).hexdigest()} -->\n".encode("ascii")
        png_path.write_bytes(png)
        svg_path.write_bytes(binding + layout)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify SVG source and the checked PNG digest")
    parser.add_argument("--rasterizer", default="rsvg-convert", help="librsvg executable used for generation")
    arguments = parser.parse_args()
    try:
        for key in CASES:
            update(key, check=arguments.check, rasterizer=arguments.rasterizer)
    except (KeyError, OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Supplement presentation check failed. {exc}\n")
    print("Verified six supplement presentations." if arguments.check else "Generated six supplement presentations.")


if __name__ == "__main__":
    main()
