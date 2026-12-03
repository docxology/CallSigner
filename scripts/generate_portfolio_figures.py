"""Generate manuscript evidence diagrams from the frozen portfolio replays."""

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
    ("full", "full", "Original pair"),
    ("field", "graph-only", "Graph only"),
    ("field", "paired", "Paired"),
    ("review", "graph-only", "Graph only"),
    ("review", "paired", "Paired"),
)
VIEWS = (("full", "Full"), ("field", "Field"), ("review", "Review"), ("field+review", "Field + Review"))
AUDIT_CASES = (
    ("closure", "Field closure", "Full and Field paired"),
    ("packaging", "Review packaging", "Full and two Review packages"),
    ("composition", "Harbor and Yard", "Field, Review and Yard"),
)
INK, TEAL, GRAY, LINE = "#172639", "#155c56", "#485260", "#a6b8b5"
PAPER, PANEL, WHITE = "#f8f4ea", "#e6f3ef", "#ffffff"
RED = "#8c2231"
STATES = {
    "typed": ("Typed", PANEL, TEAL),
    "registry-only": ("Registry only", WHITE, INK),
    "absent": ("Absent", PAPER, RED),
    "out-of-scope": ("Out of scope", PAPER, GRAY),
}


def text(x, y, value, *, size=21, color=INK, bold=False, anchor="start", mono=False, label=None):
    weight = 700 if bold else 400
    font = "DejaVu Sans Mono, monospace" if mono else "DejaVu Sans, sans-serif"
    identifier = f' id="{label}"' if label else ""
    return (f'<text{identifier} x="{x:g}" y="{y:g}" fill="{color}" font-family="{font}" '
            f'font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">'
            f'{escape(str(value))}</text>')


def box(x, y, width, height, fill=PAPER, *, radius=6, stroke="none"):
    return (f'<rect x="{x:g}" y="{y:g}" width="{width:g}" height="{height:g}" rx="{radius}" '
            f'fill="{fill}" stroke="{stroke}"/>')


def line(x, y, end, *, color=LINE):
    return f'<path d="M{x:g} {y:g}H{end:g}" stroke="{color}" stroke-width="2"/>'


def opening(title, subtitle):
    return [
        box(36, 24, 5, 64, TEAL, radius=0),
        text(52, 54, title, size=38, bold=True),
        text(52, 86, subtitle, color=GRAY),
    ]


def plate(title, description, content, height):
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="{height}" '
        f'viewBox="0 0 1120 {height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{escape(title)}</title>',
        f'<desc id="desc">{escape(description)}</desc>',
        box(0, 0, 1120, height, WHITE, radius=0),
        *content, '</svg>', '',
    ])


def symbol(x, y, status):
    shapes = {
        "typed": f'<circle r="9.5" fill="{TEAL}"/><path d="M-5 0l3 3 6-6" '
                 'stroke="white" stroke-width="1.8" fill="none"/>',
        "registry-only": f'<rect x="-8.5" y="-8.5" width="17" height="17" rx="2" '
                         f'fill="white" stroke="{INK}" stroke-width="1.8"/>'
                         f'<path d="M-4 -2h8m-8 4h8" stroke="{INK}" stroke-width="1.8"/>',
        "absent": f'<circle r="8.5" fill="none" stroke="{RED}" stroke-width="1.5" '
                  f'stroke-dasharray="2 2"/><path d="M-3 -3l6 6m0-6-6 6" stroke="{RED}" stroke-width="1.7"/>',
        "out-of-scope": f'<path d="M0 -9l9 9-9 9-9-9zM-4 4l8-8" fill="none" '
                        f'stroke="{GRAY}" stroke-width="1.7"/>',
    }
    return f'<g aria-hidden="true" transform="translate({x:g} {y:g})">{shapes[status]}</g>'


def bundle_matrix_svg(replay):
    """Display the exact outcomes and selected canonical inputs for five views."""
    views, kinds = replay["portfolios"], replay["kinds"]
    if set(kinds) != set(ROWS):
        raise ValueError("Harbor records differ from the figure layout")
    bundles = [(views[view], views[view]["bundles"][mode]) for view, mode, _ in COLUMNS]
    for (_, graph_only), (_, paired) in zip(bundles[1::2], bundles[2::2], strict=True):
        for name in ROWS:
            status = graph_only["outcomes"][name]
            if paired["outcomes"][name] != ("absent" if status == "registry-only" else status):
                raise ValueError("paired packaging must preserve typed outcomes and remove UUID-only outcomes")
    probes = sum(bundles[0][1]["envelopes"].values())
    title = "Paired copies keep the same typed records"
    scope = f'{replay["namespace"]}/{replay["epoch"]}'
    parts = opening(title, f"{scope}  ·  {probes} envelopes per pair  ·  All three surfaces agree")
    start, step, width = 237, 171, 163
    for index, span, label in ((0, 1, "Full"), (1, 2, "Field"), (3, 2, "Review")):
        x = start + index * step
        group_width = span * step - (step - width)
        parts.extend([
            box(x, 114, group_width, 37, INK if span == 1 else TEAL),
            text(x + group_width / 2, 140, label, color=WHITE, bold=True, anchor="middle"),
        ])
    parts.append(text(36, 177, "Callsign / kind", size=19, color=GRAY, bold=True))
    for index, (_, mode, description) in enumerate(COLUMNS):
        x = start + index * step + width / 2
        parts.extend([
            text(x, 177, description, size=19, bold=True, anchor="middle"),
            text(x, 200, "Reduced registry" if mode == "paired" else "Full registry", size=17,
                 color=GRAY, anchor="middle"),
        ])

    summary = []
    for row, name in enumerate(ROWS):
        top = 215 + row * 43
        parts.extend([
            text(36, top + 26, name, size=18, bold=True, mono=True),
            text(141, top + 26, kinds[name], size=18, color=GRAY),
        ])
        statuses = []
        for index, (_, bundle) in enumerate(bundles):
            status = bundle["outcomes"][name]
            label, fill, ink = STATES[status]
            x = start + index * step
            parts.extend([
                box(x, top, width, 37, fill, stroke=LINE),
                symbol(x + 18, top + 18, status),
                text(x + 32, top + 25, label, size=17, color=ink, bold=True,
                     label=f"status-{name.lower()}-{index}"),
            ])
            statuses.append(label)
        summary.append(f"{name}: {', '.join(statuses)}.")

    parts.append(box(36, 533, 1048, 116, PANEL, radius=5))
    metrics = (
        ("Registry bindings", lambda view, bundle: bundle["registry_entries"]),
        ("Typed graph records", lambda view, bundle: len(view["visible_records"])),
        ("Directed graph edges", lambda view, bundle: len(view["edges"])),
        ("Typed envelopes", lambda view, bundle: f'{bundle["envelopes"]["typed"]}/{probes}'),
    )
    for index, (label, select) in enumerate(metrics):
        y = 556 + index * 28
        parts.append(text(36, y, label, size=18, bold=True))
        for column, (view, bundle) in enumerate(bundles):
            parts.append(text(start + column * step + width / 2, y, select(view, bundle),
                              size=20, bold=True, anchor="middle"))
    parts.append(line(36, 658, 1084))
    for index, (label, key) in enumerate((("Registry SHA-256", "registry"), ("Graph SHA-256", "graph"))):
        y = 685 + 27 * index
        parts.append(text(36, y, label, size=17, color=GRAY, bold=True))
        for column, (_, bundle) in enumerate(bundles):
            parts.append(text(start + column * step + width / 2, y, bundle[f"{key}_sha256"][:12],
                              size=17, mono=True, anchor="middle", label=f"{key}-pin-{column}"))
    parts.extend([
        line(36, 725, 1084),
        text(36, 753, "Registry only means the registry resolves and the graph omits the record.", size=20, color=GRAY),
        text(36, 782, f'Evaluation {replay["as_of"]}  ·  SHA-256 prefixes  ·  Edge totals include contains links.',
             size=18, color=GRAY),
    ])
    description = ("Columns in order: Full, Field graph only, Field paired, Review graph only, Review paired. "
                   "The Field and Review rosters each retain the same typed records in both packages. "
                   "Pairing removes registry bindings for omitted records. Each row compares one callsign "
                   "across the three agreeing surfaces. " + " ".join(summary))
    return plate(title, description, parts, 807)


def information_svg(status_model):
    """Show equally sized candidate units, grouped by the observed flag vector."""
    title = "Two flags yield three candidate groups"
    parts = opening(title, "One uniform draw from seven Harbor identities")
    left, bar_width = 215, 630
    total = len(ROWS)
    unit = bar_width / total
    parts.extend([
        text(36, 136, "Observed views", size=18, color=GRAY, bold=True),
        text(left, 136, "Candidates that produce the same report", size=18, color=GRAY, bold=True),
        text(906, 136, "Bits", size=18, color=GRAY, bold=True, anchor="middle"),
        text(1028, 136, "One guess", size=18, color=GRAY, bold=True, anchor="middle"),
    ])
    summary = []
    flag_labels = {
        ("typed",): "Hit", ("miss",): "Miss", ("typed", "typed"): "Both hit",
        ("typed", "miss"): "Field only", ("miss", "typed"): "Review only",
        ("miss", "miss"): "Both miss",
    }
    for index, (key, label) in enumerate(VIEWS):
        view = status_model[key]
        top = 151 + index * 89
        bits = f'{view["mutual_information_bits"]:.3f}'
        guess = f'{len(view["groups"])}/{total}'
        ink = TEAL if key == "field+review" else INK
        if key == "field+review":
            parts.append(box(35, top, 1049, 78, PANEL, radius=6))
        parts.extend([
            text(36, top + 45, label, size=20, bold=True, color=ink),
            text(906, top + 45, bits, size=26, color=ink, bold=True, anchor="middle"),
            text(1028, top + 45, guess, size=26, color=ink, bold=True, anchor="middle"),
        ])
        count = 0
        summary_groups = []
        for group in view["groups"]:
            flags, records = tuple(group["flags"]), group["records"]
            size = len(records)
            x = left + count * unit
            span = size * unit
            per_line = 2 if size == 4 else 4
            labels = [" · ".join(records[split:split + per_line]) for split in range(0, size, per_line)]
            flag = flag_labels[flags]
            summary_groups.append(f"{flag}: {', '.join(records)}")
            parts.extend([
                box(x + 1, top, span - 2, 78, PAPER if "miss" in flags else PANEL,
                    radius=4, stroke=LINE),
                text(x + span / 2, top + 23, f"{flag} · {size}" if size > 1 else flag, size=16,
                     bold=True, color=RED if flags == ("miss",) else INK, anchor="middle"),
            ])
            for line_number, names in enumerate(labels):
                parts.append(text(x + span / 2, top + 46 + line_number * 19, names,
                                  size=16 if size == 3 else 17, anchor="middle", mono=True))
            count += size
        if count != total:
            raise ValueError(f"{key} must partition the seven candidate callsigns")
        summary.append(f"{label}, {bits} bits, one-guess success {guess}: " + "; ".join(summary_groups) + ".")
    parts.extend([
        line(36, 511, 1084),
        text(36, 541, "A hit means typed resolution. Every failure stage gives one common miss.", size=19, color=GRAY),
        text(36, 568, "Block widths count identities. One guess is the mean probability of a correct guess.",
             size=19, color=GRAY),
    ])
    return plate(title, " ".join(summary), parts, 590)


def prior_disclosure_svg(status_model):
    """Compare the same outcome partitions under two exact probability models."""
    uniform = dict.fromkeys(ROWS, Fraction(1, len(ROWS)))
    inspection = dict.fromkeys(ROWS, Fraction(1, 20))
    inspection.update(INSPECT=Fraction(13, 20), CHECKLIST=Fraction(2, 20))
    priors = (("Uniform", uniform, GRAY), ("Inspection-heavy", inspection, TEAL))
    title = "The prior reverses the Field–Review ranking"
    parts = opening(title, "The Harbor flags are identical. Only the probability of the queried identity changes.")
    parts.extend([
        box(36, 114, 18, 14, WHITE, radius=7, stroke=GRAY), text(63, 127, "Uniform", size=19),
        box(175, 114, 18, 14, TEAL, radius=0), text(202, 127, "Inspection-heavy", size=19),
        text(262, 177, "Shannon information (bits)", size=22, bold=True),
        text(711, 177, "One-guess probability", size=22, bold=True),
    ])
    panels = ((262, 285, 1.5, (0, .5, 1, 1.5)), (711, 285, 1, (0, .25, .5, .75, 1)))
    for start, width, limit, ticks in panels:
        for tick in ticks:
            x = start + width * tick / limit
            parts.extend([
                f'<path d="M{x:g} 195V471" stroke="{LINE}"/>',
                text(x, 497, f"{tick:g}", size=17, color=GRAY, anchor="middle"),
            ])
    summary = []
    for index, (key, label) in enumerate(VIEWS):
        top = 207 + index * 66
        groups = [group["records"] for group in status_model[key]["groups"]]
        parts.append(text(36, top + 27, label, size=22, bold=True))
        for series, (prior_label, prior, color) in enumerate(priors):
            masses = [sum(prior[name] for name in group) for group in groups]
            entropy = -sum(float(mass) * log2(float(mass)) for mass in masses)
            guess = sum(max(prior[name] for name in group) for group in groups)
            summary.append(f"{label}, {prior_label}: {abs(entropy):.3f} bits, {float(guess):.3f} one-guess success.")
            for value, (start, width, limit, _) in zip((abs(entropy), float(guess)), panels, strict=True):
                y, length = top + 24 * series, width * value / limit
                if length:
                    fill = WHITE if series == 0 else color
                    parts.append(box(start, y, length, 15, fill, radius=7 if series == 0 else 0, stroke=color))
                else:
                    parts.append(f'<path d="M{start} {y}v15" stroke="{color}" stroke-width="2"/>')
                parts.append(text(start + length + 9, y + 14, f"{value:.3f}", size=18, color=color, bold=True))
    parts.extend([
        box(36, 520, 1048, 37, PANEL, radius=5),
        text(36, 545, "Inspection-heavy weights  ·  INSPECT 13/20, CHECKLIST 2/20, five others 1/20 each.",
             size=19, color=GRAY),
    ])
    description = ("Field yields more bits for a uniform draw. Review yields more bits for the inspection-heavy draw. "
                   "Under the inspection-heavy prior, INSPECT has probability 13/20, CHECKLIST 2/20, "
                   "and the other five identities 1/20 each. " + " ".join(summary))
    return plate(title, description, parts, 568)


def supplement_audit_svg(receipt, matrices):
    """Cross-check the dimensions, results and pins of the three published exports."""
    receipts = {row["case"]: row for row in receipt["cases"]}
    if len(receipt["cases"]) != len(AUDIT_CASES) or set(receipts) != {case for case, _, _ in AUDIT_CASES}:
        raise ValueError("unexpected supplement case inventory")
    total = sum(row["rows"] * row["columns"] for row in receipts.values())
    title = f"Audit {total} outcomes across three exports"
    parts = opening(title, f'Evaluation {receipt["at"]}  ·  Each count is a query × view cell.')
    parts.extend([
        text(36, 145, "Selected views", size=20, color=GRAY, bold=True),
        text(827, 145, "SHA-256 prefixes", size=20, color=GRAY, bold=True),
    ])
    state_start, step = 333, 121
    for index, (status, (label, _, ink)) in enumerate(STATES.items()):
        x = state_start + index * step + 52.5
        parts.extend([
            symbol(x, 120, status),
            text(x, 148, label, size=18, color=ink, bold=True, anchor="middle"),
        ])
    summary = []
    for index, (key, example, columns) in enumerate(AUDIT_CASES):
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
        if not counts.keys() <= STATES.keys():
            raise ValueError(f"{key} has an unknown lookup outcome")
        top = 164 + index * 116
        parts.extend([
            box(36, top, 1048, 104, PAPER, stroke=LINE),
            box(36, top + 2, 5, 100, TEAL, radius=0),
            text(50, top + 30, example, size=24, bold=True),
            text(50, top + 59, columns, size=18, color=GRAY),
            text(50, top + 87, f'{row["rows"]} queries × {row["columns"]} views', size=19, color=GRAY),
        ])
        for offset, (status, (_, fill, ink)) in enumerate(STATES.items()):
            x = state_start + offset * step
            parts.extend([
                box(x, top + 14, 105, 76, fill if counts[status] else WHITE, stroke=LINE),
                text(x + 52.5, top + 63, counts[status], size=30,
                     color=ink if counts[status] else GRAY, bold=bool(counts[status]), anchor="middle",
                     label=f"{key}-{status}-count"),
            ])
        for offset, (label, field) in enumerate((
            ("Input", "input_sha256"), ("JSON", "portfolio_sha256"), ("PNG", "png_sha256"),
        )):
            y = top + 29 + 27 * offset
            parts.extend([
                text(827, y, label, size=18, color=GRAY, bold=True),
                text(892, y, row[field][:12], size=18, mono=True, label=f"{key}-{label.lower()}-sha256"),
            ])
        summary.append(f"{example}, {row['rows']} queries by {row['columns']} views: " + ", ".join(
            f"{counts[status]} {label}" for status, (label, _, _) in STATES.items()))
    parts.extend([
        line(36, 521, 1084),
        text(36, 551, "Registry-only cells carry a binding. The receipt supplies complete hashes for replay.",
             size=19, color=GRAY),
    ])
    return plate(title, ". ".join(summary) + ".", parts, 574)


def citation_audit_svg(manifest):
    """Follow the selected work records to the exact revisions and quotation."""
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
    title = "A quotation links two checked revisions"
    scope = f'{selection["namespace"]}/{selection["epoch"]}'
    parts = opening(title, f'{scope}  ·  Evaluation {selection["at"]}')
    parts.extend([
        box(36, 112, 1048, 61, PANEL),
        text(52, 149, "Snapshot pin prefixes", size=19, color=TEAL, bold=True),
        text(355, 149, f'Registry  {selection["registry_sha256"][:12]}', size=18,
             mono=True, label="selected-registry-sha256"),
        text(745, 149, f'Graph  {selection["graph_sha256"][:12]}', size=18,
             mono=True, label="selected-graph-sha256"),
        box(36, 199, 257, 70, PAPER, stroke=LINE),
        text(52, 229, project["callsign"], size=25, bold=True, label="citation-project"),
        text(52, 252, "Project", size=18, color=GRAY),
        f'<path d="M294 234h95m-8-5 8 5-8 5" fill="none" stroke="{TEAL}" stroke-width="2"/>',
        text(342, 221, "contains", size=16, color=GRAY, anchor="middle"),
        box(391, 199, 693, 70, TEAL),
        text(411, 229, task["callsign"], size=25, bold=True, color=WHITE, label="citation-task"),
        text(411, 252, "Publication task", size=18, color=WHITE),
        text(1058, 240, f'Assigned to {task["assigned_to"]["callsign"]}', size=20, color=WHITE, anchor="end"),
        f'<path d="M738 270v27H291v26m-5-8 5 8 5-8m442-18h90v26m-5-8 5 8 5-8" '
        f'fill="none" stroke="{TEAL}" stroke-width="2"/>',
        text(480, 290, "uses", size=17, color=GRAY, anchor="middle"),
        text(795, 289, "uses", size=17, color=GRAY, anchor="middle"),
    ])
    for x, role, document in ((36, "Citing revision", citing), (567, "Source revision", source)):
        parts.extend([
            box(x, 326, 517, 147, PAPER, stroke=LINE),
            text(x + 16, 354, role, size=18, color=GRAY, bold=True),
            text(x + 16, 388, f'{document["callsign"]}  ·  {document["heading"]}', size=22, bold=True),
            text(x + 16, 419, f'Recorded author {document["recorded_author"]["callsign"]}', size=19, color=GRAY),
            text(x + 16, 453, f'SHA-256  {document["sha256"][:12]}', size=18, mono=True,
                 label=f'{document["callsign"].lower()}-revision-sha256'),
        ])
    parts.extend([
        box(36, 492, 1048, 99, PANEL, stroke=LINE),
        box(36, 493, 5, 97, TEAL, radius=0),
        text(54, 522, f'{citing["callsign"]} links to {source["callsign"]} as the {citation["purpose"]}.',
             size=21, color=TEAL, bold=True),
        text(54, 563, f'“{citation["quotation"]}”', size=26, bold=True, label="citation-quotation"),
        text(36, 627, "The audit checks both revision digests, the recorded entities, the link target and the quoted text.",
             size=19, color=GRAY),
    ])
    description = (
        f'{project["callsign"]} contains {task["callsign"]}, which uses both documents. '
        f'{citing["callsign"]} {citing["heading"]} links to {source["callsign"]} {source["heading"]}. '
        f'The quotation reads: {citation["quotation"]} Complete hashes are in the checked evidence sidecar.'
    )
    return plate(title, description, parts, 649)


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
