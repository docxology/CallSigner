"""Generate the portfolio manuscript's editable diagrams from the frozen replay."""

from __future__ import annotations

import argparse
import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROWS = ("HARBOR", "INSPECT", "PUBLISH", "CHECKLIST", "GUIDE", "FIELD", "REVIEW")
COLUMNS = (
    ("full", "full", "Complete pair"),
    ("field", "graph-only", "Graph only"),
    ("field", "paired", "Paired"),
    ("review", "graph-only", "Graph only"),
    ("review", "paired", "Paired"),
)
STATUS = {
    "typed": ("Typed", "#e1ebf8", "#203f70"),
    "registry-only": ("Binding", "#ffeddb", "#783d21"),
    "absent": ("Absent", "#e9ebf0", "#495266"),
}


def bundle_matrix_svg(replay):
    """Display the five exact bundle outcomes without repeating the encodings."""
    views = replay["portfolios"]
    kinds = replay["kinds"]
    if set(kinds) != set(ROWS):
        raise ValueError("Harbor records differ from the figure layout")
    aside = ["<desc id=\"desc\">Each cell shows the result for one record across all three surfaces."]
    for name in ROWS:
        descriptions = [
            views[view]["bundles"][mode]["outcomes"][name].replace("-", " ")
            for view, mode, _ in COLUMNS
        ]
        aside.append(f"{name}: {', '.join(descriptions)}.")
    aside.append("Columns: Full, Field graph only, Field paired, Review graph only, Review paired.</desc>")
    rows = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="683" viewBox="0 0 1080 683"',
        '     role="img" aria-labelledby="title desc">',
        '<title id="title">Resolution across five Harbor portfolio bundles</title>',
        *aside,
        '<style>',
        'text{font-family:"DejaVu Sans",sans-serif;fill:#20304b}',
        '.title{font-size:30px;font-weight:700}.group{font-size:21px;font-weight:700;fill:#fff}',
        '.label{font-size:19px;font-weight:700}.detail{font-size:17px;fill:#43516b}',
        '.status{font-size:18px;font-weight:700}.count{font-size:20px;font-weight:700}',
        '</style>',
        '<rect width="1080" height="683" rx="17" fill="#f5f6fa"/>',
    ]

    def label(x, y, value, style, centered=False, color=""):
        anchor = ' text-anchor="middle"' if centered else ""
        fill = f' style="fill:{color}"' if color else ""
        return f'<text x="{x}" y="{y}" class="{style}"{anchor}{fill}>{escape(str(value))}</text>'

    rows.extend([
        label(30, 45, "What five selected bundles return", "title"),
        label(30, 75, "Harbor · epoch 7 · seven records · three surfaces · 105 checks", "detail"),
        label(30, 159, "Callsign", "label"),
        label(176, 159, "Kind", "detail"),
    ])
    for start, span, name, fill in (
        (0, 1, "Full", "#324365"), (1, 2, "Field", "#394779"), (3, 2, "Review", "#6e483d"),
    ):
        left = 275 + start * 155
        width = span * 155 - 6
        rows.append(f'<rect x="{left}" y="96" width="{width}" height="36" rx="7" fill="{fill}"/>')
        rows.append(label(left + width / 2, 121, name, "group", True))

    for index, (_, _, name) in enumerate(COLUMNS):
        rows.append(label(350 + 155 * index, 159, name, "detail", True))

    for number, name in enumerate(ROWS):
        top = 176 + number * 44
        rows.append(f'<rect x="27" y="{top}" width="232" height="38" rx="7" fill="#ffffff"/>')
        rows.append(label(39, top + 26, name, "label"))
        rows.append(label(176, top + 25, kinds[name], "detail"))
        for index, (view, mode, _) in enumerate(COLUMNS):
            outcome = views[view]["bundles"][mode]["outcomes"][name]
            status, fill, foreground = STATUS[outcome]
            left = 275 + index * 155
            rows.append(f'<rect x="{left}" y="{top}" width="149" height="38" rx="7" fill="{fill}"/>')
            rows.append(label(left + 75, top + 26, status, "status", True, foreground))

    rows.append('<path d="M29 492H1045" fill="none" stroke="#b8c0d1"/>')
    metrics = (
        ("Registry bindings", lambda view, bundle: bundle["registry_entries"]),
        ("Typed records", lambda view, bundle: len(view["visible_records"])),
        ("Directed graph edges", lambda view, bundle: len(view["edges"])),
        ("Typed envelopes", lambda view, bundle: f'{bundle["envelopes"]["typed"]} / 21'),
    )
    for index, (name, select) in enumerate(metrics):
        y = 521 + 31 * index
        rows.append(label(32, y, name, "label"))
        for column, (view, mode, _) in enumerate(COLUMNS):
            portfolio = views[view]
            rows.append(label(350 + 155 * column, y, select(portfolio, portfolio["bundles"][mode]), "count", True))
    rows.extend([
        label(30, 643, "Typed: registry and graph hit. Binding: registry hit only. Absent: registry miss.", "detail"),
        label(30, 665, "The three surfaces agree for each cell. Edge totals include HARBOR containment.", "detail"),
        "</svg>",
    ])
    return "\n".join(rows) + "\n"


def information_svg(status_model: dict) -> str:
    """Return the printable partition and mutual-information figure."""
    views = (
        ("full", "Full"),
        ("field", "Field"),
        ("review", "Review"),
        ("field+review", "Field + Review"),
    )
    colors = {
        ("typed",): ("#e8ecf7", "#394779"),
        ("miss",): ("#faebe2", "#854e32"),
        ("typed", "typed"): ("#e0e6f6", "#394779"),
        ("typed", "miss"): ("#f2e4d8", "#854e32"),
        ("miss", "typed"): ("#e9e5f0", "#65577a"),
        ("miss", "miss"): ("#eff0f2", "#4f5767"),
    }
    left, right, row_top = 246, 908, 132
    unit = (right - left) / 7
    summary = "; ".join(
        f"{label}, "
        + ", ".join(
            "/".join(group["flags"]) + " " + str(len(group["records"]))
            for group in status_model[key]["groups"]
        )
        + f", {status_model[key]['mutual_information_bits']:.3f} bits"
        for key, label in views
    )
    parts = [
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="493" '
            'viewBox="0 0 1080 493" role="img" aria-labelledby="title description">'
        ),
        "  <title id=\"title\">Observed flags partition the candidate set</title>",
        "  <desc id=\"description\">"
        "Four bars each represent seven equally likely callsigns. Segment widths show "
        "the number of callsigns with a given typed or miss outcome. "
        + escape(summary) + ".</desc>",
        "  <style>",
        "    text {font-family: Arial, DejaVu Sans, sans-serif; fill: #20304b;}",
        "    .title {font-size: 35px; font-weight: 700;}",
        "    .subtitle {font-size: 19px; fill: #485770;}",
        "    .header {font-size: 17px; font-weight: 700; fill: #485770;}",
        "    .row-label {font-size: 21px; font-weight: 700;}",
        "    .flags {font-size: 16px; font-weight: 700;}",
        "    .records {font-size: 16px; font-weight: 600;}",
        (
            "    .bits {font-size: 31px; font-weight: 700; fill: #394779; "
            "font-variant-numeric: tabular-nums;}"
        ),
        "    .foot {font-size: 18px; fill: #485770;}",
        "  </style>",
        '  <rect width="1080" height="493" fill="#ffffff"/>',
        '  <rect x="28" y="109" width="1024" height="297" rx="10" fill="#f5f6fa"/>',
    ]

    def add_text(x, y, value, css, *, anchor="start", color=None):
        shade = "" if color is None else f' style="fill: {color}"'
        parts.append(
            f'  <text x="{x:g}" y="{y:g}" class="{css}" text-anchor="{anchor}"{shade}>'
            f"{escape(str(value))}</text>"
        )

    add_text(31, 49, "Observed flags partition the candidate set", "title")
    add_text(31, 82, "Each bar represents the same seven equally likely callsigns.", "subtitle")
    add_text(40, 126, "Observed views", "header")
    add_text(left, 126, "Candidates compatible with each flag outcome", "header")
    add_text(981, 126, "Mutual info (bits)", "header", anchor="middle")

    for index, (key, label) in enumerate(views):
        view = status_model[key]
        top = row_top + 67 * index
        add_text(40, top + 37, label, "row-label")
        add_text(
            981, top + 39, f"{view['mutual_information_bits']:.3f}", "bits", anchor="middle"
        )
        count = 0
        for group in view["groups"]:
            flags = tuple(group["flags"])
            records = group["records"]
            size = len(records)
            start, end = left + count * unit, left + (count + size) * unit
            fill, ink = colors[flags]
            parts.append(
                f'  <rect x="{start:.3f}" y="{top}" width="{end - start:.3f}" height="57" '
                f'fill="{fill}" stroke="#ffffff" stroke-width="1.5"/>'
            )
            outcome = (
                flags[0].upper() if len(flags) == 1 else "/".join(flag[0].upper() for flag in flags)
            )
            anchor_x = (start + end) / 2
            flag_label = f"{outcome} · {size}/7"
            if size == 1:
                add_text(anchor_x, top + 22, flag_label, "flags", anchor="middle", color=ink)
                add_text(anchor_x, top + 44, records[0], "records", anchor="middle")
            else:
                add_text(start + 12, top + 22, flag_label, "flags", color=ink)
                add_text(start + 12, top + 44, " · ".join(records), "records")
            count += size
        if count != 7:
            raise ValueError(f"{key} must partition the seven candidate callsigns")

    parts.append('  <path d="M32 424H1048" stroke="#d6dce8" stroke-width="1"/>')
    add_text(32, 449, "T = typed, M = miss. Joint flags are ordered Field, then Review.", "foot")
    add_text(
        32, 476, "Uniform toy model. Mutual information is computed from the observed flags alone.", "foot"
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare both editable diagrams")
    args = parser.parse_args()
    replay = json.loads((ROOT / "examples/portfolios/results.json").read_bytes())
    figures = {
        "portfolio-views": bundle_matrix_svg(replay),
        "portfolio-information": information_svg(replay["status_model"]),
    }
    for name, source in figures.items():
        path = ROOT / "docs" / "figures" / f"{name}.svg"
        data = source.encode("utf-8")
        if args.check:
            if path.read_bytes() != data:
                parser.exit(1, f"portfolio diagram differs: {path.name}\n")
        else:
            path.write_bytes(data)
    if args.check:
        print("Verified both editable portfolio diagrams.")


if __name__ == "__main__":
    main()
