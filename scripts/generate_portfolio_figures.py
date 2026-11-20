"""Generate the portfolio manuscript's editable diagrams from the frozen replay."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from html import escape
from math import log2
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
    "typed": ("Typed", "#eaeaea", "#3c3c3c"),
    "registry-only": ("Binding only", "#f0f0f0", "#484848"),
    "absent": ("Absent", "#ebebeb", "#525252"),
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
        'text{font-family:"DejaVu Sans",sans-serif;fill:#2f2f2f}',
        '.title{font-size:30px;font-weight:700}.group{font-size:21px;font-weight:700;fill:#ffffff}',
        '.label{font-size:19px;font-weight:700}.detail{font-size:17px;fill:#505050}',
        '.status{font-size:18px;font-weight:700}.count{font-size:20px;font-weight:700}',
        '</style>',
        '<rect width="1080" height="683" rx="17" fill="#f6f6f6"/>',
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
        (0, 1, "Full", "#424242"), (1, 2, "Field", "#484848"), (3, 2, "Review", "#4f4f4f"),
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

    rows.append('<path d="M29 492H1045" fill="none" stroke="#c0c0c0"/>')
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
        label(30, 643, "Typed: registry and graph hit. Binding only: registry hit. Absent: registry miss.", "detail"),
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
        ("typed",): ("#ececec", "#484848"),
        ("miss",): ("#f9ecec", "#585858"),
        ("typed", "typed"): ("#e6e6e6", "#484848"),
        ("typed", "miss"): ("#e6e6e6", "#585858"),
        ("miss", "typed"): ("#e7e7e7", "#5d5d5d"),
        ("miss", "miss"): ("#f0f0f0", "#565656"),
    }
    left, right, row_top = 216, 824, 132
    unit = (right - left) / 7
    summary = "; ".join(
        f"{label}, "
        + ", ".join(
            "/".join(group["flags"]) + " " + str(len(group["records"]))
            for group in status_model[key]["groups"]
        )
        + f", {status_model[key]['mutual_information_bits']:.3f} bits and "
        + f"best single guess {len(status_model[key]['groups'])} in 7"
        for key, label in views
    )
    parts = [
        (
            '<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="552" '
            'viewBox="0 0 1080 552" role="img" aria-labelledby="title description">'
        ),
        "  <title id=\"title\">Observed flags partition the candidate set</title>",
        "  <desc id=\"description\">"
        "Four bars each represent seven equally likely callsigns. Segment widths show "
        "the number of callsigns with a given typed or miss outcome. "
        + escape(summary) + ".</desc>",
        "  <style>",
        "    text {font-family: Arial, DejaVu Sans, sans-serif; fill: #2f2f2f;}",
        "    .title {font-size: 35px; font-weight: 700;}",
        "    .subtitle {font-size: 19px; fill: #565656;}",
        "    .header {font-size: 17px; font-weight: 700; fill: #565656;}",
        "    .row-label {font-size: 21px; font-weight: 700;}",
        "    .flags {font-size: 16px; font-weight: 700;}",
        "    .records {font-size: 16px; font-weight: 600;}",
        (
            "    .bits {font-size: 31px; font-weight: 700; fill: #484848; "
            "font-variant-numeric: tabular-nums;}"
        ),
        "    .foot {font-size: 18px; fill: #565656;}",
        "  </style>",
        '  <rect width="1080" height="552" fill="#ffffff"/>',
        '  <rect x="28" y="109" width="1024" height="354" rx="10" fill="#f6f6f6"/>',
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
    add_text(875, 126, "I (bits)", "header", anchor="middle")
    add_text(994, 126, "Best guess", "header", anchor="middle")

    for index, (key, label) in enumerate(views):
        view = status_model[key]
        top = row_top + 81 * index
        add_text(40, top + 37, label, "row-label")
        add_text(
            875, top + 44, f"{view['mutual_information_bits']:.3f}", "bits", anchor="middle"
        )
        add_text(994, top + 44, f"{len(view['groups'])}/7", "bits", anchor="middle")
        count = 0
        for group in view["groups"]:
            flags = tuple(group["flags"])
            records = group["records"]
            size = len(records)
            start, end = left + count * unit, left + (count + size) * unit
            fill, ink = colors[flags]
            parts.append(
                f'  <rect x="{start:.3f}" y="{top}" width="{end - start:.3f}" height="72" '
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
                add_text(start + 10, top + 43, " · ".join(records[:4]), "records")
                if len(records) > 4:
                    add_text(start + 10, top + 62, " · ".join(records[4:]), "records")
            count += size
        if count != 7:
            raise ValueError(f"{key} must partition the seven candidate callsigns")

    parts.append('  <path d="M32 475H1048" stroke="#dcdcdc" stroke-width="1"/>')
    add_text(32, 502, "T = typed, M = miss. Joint flags are ordered Field, then Review.", "foot")
    add_text(
        32, 528, "Uniform prior and flags only. Best guess is the posterior average one-try success.", "foot"
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


AUDIT_STATES = {
    "typed": ("Typed", "#efefef", "#4c4c4c"),
    "registry-only": ("Registry only", "#f2f2f2", "#4e4e4e"),
    "absent": ("Absent", "#ededed", "#515151"),
    "out-of-scope": ("Out of scope", "#ebebeb", "#464646"),
}
AUDIT_CASES = (
    ("closure", "Field closure", "Full and Field paired"),
    ("packaging", "Review packaging", "Full and two Review packages"),
    ("composition", "Harbor and Yard", "Field, Review and Yard"),
)


def audit_plate(title, description, content, height):
    return "\n".join([
        '<svg xmlns="http://www.w3.org/2000/svg" width="1120" '
        f'height="{height}" viewBox="0 0 1120 {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(description)}</desc>',
        '<style>text{font-family:DejaVu Sans,sans-serif;fill:#292929}'
        '.heading{font-size:36px;font-weight:700}.sub{font-size:22px;fill:#585858}'
        '.column{font-size:17px;font-weight:700;fill:#585858}'
        '.name{font-size:26px;font-weight:700}.count{font-size:28px;font-weight:700}'
        '.note{font-size:20px;fill:#585858}.mono{font-family:DejaVu Sans Mono,monospace;font-size:18px}'
        '.inverse{font-size:21px;fill:#ffffff}.section{font-size:23px;font-weight:700}'
        '</style>',
        f'<rect width="1120" height="{height}" fill="white"/>',
        *content, '</svg>', '',
    ])


def audit_label(x, y, text, style, *, center=False, color=None):
    anchor = ' text-anchor="middle"' if center else ""
    fill = f' style="fill:{color}"' if color else ""
    return f'<text x="{x}" y="{y}" class="{style}"{anchor}{fill}>{escape(str(text))}</text>'


def audit_rect(x, y, width, height, fill, radius=9):
    return f'<rect x="{x}" y="{y}" width="{width}" height="{height}" rx="{radius}" fill="{fill}"/>'


def prior_disclosure_svg(status_model):
    """Compare the same Harbor outcome partitions under two exact priors."""
    rows = (("full", "Full"), ("field", "Field"), ("review", "Review"), ("field+review", "Field + Review"))
    uniform = dict.fromkeys(ROWS, Fraction(1, 7))
    inspection = dict.fromkeys(ROWS, Fraction(1, 20))
    inspection.update(INSPECT=Fraction(13, 20), CHECKLIST=Fraction(2, 20))
    priors = ((uniform, "#4a4a4a"), (inspection, "#a12427"))
    heading = "What the same status report reveals"
    parts = [
        audit_label(38, 54, heading, "heading"),
        audit_label(38, 89, "Harbor hit/miss flags under two priors on the same seven records.", "sub"),
        audit_rect(39, 112, 14, 14, priors[0][1], 2),
        audit_label(63, 125, "Uniform prior", "note"),
        audit_rect(295, 112, 14, 14, priors[1][1], 2),
        audit_label(319, 125, "Inspection-heavy prior", "note"),
        audit_label(229, 171, "Shannon information (bits)", "section"),
        audit_label(709, 171, "Best single guess (probability)", "section"),
    ]
    for start, limit, ticks in ((229, 1.5, (0, .5, 1, 1.5)), (709, 1, (0, .25, .5, .75, 1))):
        for tick in ticks:
            x = start + 305 * tick / limit
            parts.append(f'<path d="M{x:.2f} 191V459" stroke="#cfcfcf" stroke-width="1"/>')
            parts.append(audit_label(round(x, 2), 482, f"{tick:g}", "column", center=True))
    sentence = []
    for position, (key, label) in enumerate(rows):
        top = 202 + 64 * position
        parts.append(audit_label(38, top + 26, label, "section"))
        groups = [group["records"] for group in status_model[key]["groups"]]
        for series, (prior, color) in enumerate(priors):
            masses = [sum(prior[name] for name in group) for group in groups]
            entropy = -sum(float(mass) * log2(float(mass)) for mass in masses)
            guess = sum(max(prior[name] for name in group) for group in groups)
            sentence.append(f"{label}, {entropy:.3f} bits and {float(guess):.3f} one-guess success.")
            for start, value, label_text, limit in (
                (229, entropy, f"{abs(entropy):.3f}", 1.5), (709, guess, f"{float(guess):.3f}", 1)
            ):
                y = top + 24 * series
                length = round(float(value) / limit * 305, 2)
                parts.append(audit_rect(start, y, max(length, 2), 16, color, 2))
                parts.append(audit_label(start + length + 7, y + 14, label_text, "column", color=color))
    parts.append(audit_label(38, 530, "Inspection-heavy weights: INSPECT 13/20, CHECKLIST 2/20, five others 1/20 each.", "note"))
    description = "Paired values show the uniform prior first. " + " ".join(sentence)
    return audit_plate(heading, description, parts, 553)


def supplement_audit_svg(receipt, matrices):
    """Display outcome totals and paired digests from the exact published exports."""
    receipts = {row["case"]: row for row in receipt["cases"]}
    if len(receipt["cases"]) != len(AUDIT_CASES) or set(receipts) != {case for case, _, _ in AUDIT_CASES}:
        raise ValueError("unexpected supplement case inventory")
    title = "Audit the three published exports"
    description = []
    parts = [
        audit_label(30, 51, title, "heading"),
        audit_label(30, 85, f'Fixed selection time {receipt["at"]}. Counts are matrix cells.', "sub"),
        audit_label(35, 132, "EXAMPLE AND INPUT SELECTION", "column"),
        audit_label(552, 132, "LOOKUP OUTCOMES", "column", center=True),
        audit_label(981, 132, "SHA-256 PREFIXES", "column", center=True),
    ]
    for i, (key, example, columns) in enumerate(AUDIT_CASES):
        document_bytes = matrices[key]
        document = json.loads(document_bytes)
        row = receipts[key]
        if sha256(document_bytes).hexdigest() != row["portfolio_sha256"]:
            raise ValueError(f"{key} JSON bytes differ from the published receipt")
        if (row["png_sha256"] != document["png"]["sha256"]
                or (row["width"], row["height"]) != (document["png"]["width"], document["png"]["height"])
                or document["at"] != receipt["at"]
                or len(document["rows"]) != row["rows"] or len(document["columns"]) != row["columns"]
                or any(len(item["cells"]) != row["columns"] for item in document["rows"])):
            raise ValueError(f"{key} receipt and portfolio differ")
        counts = Counter(cell["status"] for item in document["rows"] for cell in item["cells"])
        if not counts.keys() <= AUDIT_STATES.keys():
            raise ValueError(f"{key} has an unknown lookup outcome")
        y = 147 + i * 110
        parts.extend([
            audit_rect(29, y, 1062, 101, "#f7f7f7"),
            audit_label(45, y + 32, example, "name"),
            audit_label(45, y + 60, columns, "note"),
            audit_label(45, y + 87, f'{row["rows"]} × {row["columns"]} queries × views', "note"),
        ])
        for j, (state, (_, background, ink)) in enumerate(AUDIT_STATES.items()):
            x = 356 + 116 * j
            parts.append(audit_rect(x, y + 14, 107, 70, background))
            parts.append(audit_label(x + 54, y + 61, counts[state], "count", center=True, color=ink))
        parts.append(audit_label(838, y + 39, f'JSON {row["portfolio_sha256"][:12]}', "mono"))
        parts.append(audit_label(838, y + 75, f'PNG  {row["png_sha256"][:12]}', "mono"))
        description.append(f"{example}: " + ", ".join(
            f"{counts[state]} {label}" for state, (label, _, _) in AUDIT_STATES.items()
        ))
    for i, (_, (label, _, ink)) in enumerate(AUDIT_STATES.items()):
        parts.append(audit_label(410 + 116 * i, 493, label, "column", center=True, color=ink))
    parts.extend([
        audit_rect(29, 521, 1062, 58, "#303030"),
        audit_label(48, 558, "The full receipt records all 64 hex digits for the input, JSON and PNG.", "inverse"),
    ])
    return audit_plate(title, ". ".join(description) + ".", parts, 600)


def citation_audit_svg(manifest):
    """Follow the exact Harbor editorial fixture from lookup to quoted passage."""
    selection = manifest["selection"]
    project = manifest["project"]
    task = manifest["publication_task"]
    citation = manifest["citation"]
    citing, source = citation["citing"], citation["source"]
    if (project["kind"], task["kind"], citing["kind"], source["kind"]) != (
        "project", "task", "document", "document"
    ):
        raise ValueError("unexpected Harbor citation record kinds")
    if {citing["canonical_id"], source["canonical_id"]} != set(task["uses"]):
        raise ValueError("citation endpoints differ from the publication task inputs")
    checks = manifest["checks"]
    expected = {
        "citation_link_targets_source_section",
        "publication_dependencies_present",
        "quotation_at_selected_sections_matches",
        "recorded_entities_match",
    }
    if checks.keys() != expected or not all(value is True for value in checks.values()):
        raise ValueError("the published citation evidence has failing checks")
    caption = "Audit one citation from the Harbor project"
    parts = [
        audit_label(30, 51, caption, "heading"),
        audit_label(30, 86, f'{selection["namespace"]}, epoch {selection["epoch"]} · {selection["at"]}', "sub"),
        audit_rect(30, 115, 1060, 122, "#303030"),
        audit_label(52, 151, "1   SELECT PROJECT DATA", "inverse"),
        audit_label(52, 189, f'{project["callsign"]} contains {task["callsign"]}, assigned to '
                    f'{task["assigned_to"]["callsign"]}. Its two inputs follow below.', "inverse"),
        audit_label(52, 220, f'Registry  {selection["registry_sha256"][:12]}', "mono", color="#e6e6e6"),
        audit_label(528, 220, f'Graph  {selection["graph_sha256"][:12]}', "mono", color="#e6e6e6"),
        audit_label(35, 283, "2   CHECK BOTH EXACT DOCUMENT REVISIONS", "section"),
    ]
    for x, label, document in ((30, "CITING", citing), (572, "CITED", source)):
        parts.extend([
            audit_rect(x, 308, 517, 148, "#f3f3f3"),
            audit_label(x + 20, 340, f'{label} · {document["callsign"]}', "section"),
            audit_label(x + 20, 372, document["heading"], "note"),
            audit_label(x + 20, 400, f'Recorded author: {document["recorded_author"]["callsign"]}', "note"),
            audit_label(x + 20, 432, f'SHA-256  {document["sha256"][:12]}', "mono"),
        ])
    parts.extend([
        audit_label(35, 500, "3   MATCH THE EDITORIAL OCCURRENCE", "section"),
        audit_rect(30, 524, 1060, 101, "#f9ecec"),
        audit_label(50, 564, f'“{citation["quotation"]}”', "section", color="#a12427"),
        audit_label(50, 599, f'Purpose: {citation["purpose"]}. The quoted words and link match the two anchors.', "note"),
        audit_label(34, 665, "Use the full pins in the sidecar. The citation links two documents in the application.", "note"),
    ])
    description = (
        f'{project["callsign"]} contains {task["callsign"]}. The audit checks selected project bytes, '
        f'both document digests, and an editorial occurrence from {citing["callsign"]} '
        f'{citing["heading"]} to {source["callsign"]} {source["heading"]}.'
    )
    return audit_plate(caption, description, parts, 686)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the editable portfolio diagrams")
    args = parser.parse_args()
    replay = json.loads((ROOT / "examples/portfolios/results.json").read_bytes())
    supplement = ROOT / "examples/supplement"
    receipt = json.loads((supplement / "receipt.json").read_bytes())
    matrices = {key: (supplement / f"{key}.json").read_bytes() for key, _, _ in AUDIT_CASES}
    citation = json.loads((ROOT / "examples/project/citation-evidence.json").read_bytes())
    figures = {
        "citation-audit": citation_audit_svg(citation),
        "supplement-audit": supplement_audit_svg(receipt, matrices),
        "portfolio-views": bundle_matrix_svg(replay),
        "portfolio-information": information_svg(replay["status_model"]),
        "prior-disclosure": prior_disclosure_svg(replay["status_model"]),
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
        print("Verified the editable portfolio diagrams.")


if __name__ == "__main__":
    main()
