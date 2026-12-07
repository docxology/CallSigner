"""Manage the authored heading labels and export their portable HTML crosswalk."""

from __future__ import annotations

import argparse
import json
import re
import runpy
from collections import Counter
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from typing import NamedTuple


class Heading(NamedTuple):
    name: str
    callsign: str
    anchor: str
    previous: str
    title: str | None = None
    level: int = 1
    parent: str | None = None


# Keep the original HTML fragments and identity paths when wording changes.
HEADINGS = (
    Heading("00_graphical_abstract.md", "GRAPHICAL", "graphical-abstract", "Graphical abstract"),
    Heading("00_graphical_handoff.md", "FILES", "what-to-send-for-offline-lookup",
            "What to send for offline lookup", "A code, a registry, and a graph"),
    Heading("00_graphical_verification.md", "MATRIX", "portfolio-comparison-and-export",
            "Portfolio comparison and export", "Compare four codes across five file pairs"),
    Heading("00_abstract.md", "ABSTRACT", "abstract", "Abstract"),
    Heading("01_scope.md", "SCOPE", "scope-and-contribution",
            "Scope and contribution", "What a shared code can tell you"),
    Heading("02_model.md", "MODEL", "model-and-assurance",
            "Model and assurance", "Codes, records, and verification rules"),
    Heading("03_codec.md", "CODEC", "codec-methods",
            "Codec methods", "How a UUID becomes a shareable code"),
    Heading("03_information.md", "INFO", "information-representation-and-side-information",
            "Information, representation, and side information", "What codes and lookup results reveal"),
    Heading("04_registry.md", "REGISTRY", "registry-methods",
            "Registry methods", "Resolve codes with pinned registries and graphs"),
    Heading("04_portfolios.md", "PORTFOLIO", "callsign-portfolios",
            "Callsign portfolios", "Choose which records to share"),
    Heading("05_security.md", "TRUST", "cryptographic-evidence-and-trust-boundaries",
            "Cryptographic evidence and trust boundaries", "Separate checks for codes, files, and senders"),
    Heading("06_evaluation.md", "EVALUATION", "evaluation-and-reproducibility",
            "Evaluation and reproducibility", "How we tested and measured CallSigner"),
    Heading("07_discussion.md", "DEPLOY", "interpretation-and-deployment",
            "Interpretation and deployment", "Use CallSigner in an application"),
    Heading("00_graphical_case.md", "CASE", "worked-example-harbor-access-survey",
            "Worked example: Harbor Access Survey", "The guide quotes the Field checklist"),
    Heading("04_project_case.md", "HARBOR", "worked-example-and-typed-project-context",
            "Worked example and typed project context", "Trace a Harbor citation to its source"),
    Heading("08_supplement.md", "SUPPLEMENT", "worked-portfolio-export-supplement",
            "Worked portfolio export supplement", "Replay handoffs in Harbor and Yard"),
    Heading("08_supplement_lookup.md", "LOOKUP", "supplement-lookup",
            "Lookup structure, measured cost, and the decision to keep the dictionary", "Why CallSigner keeps dictionary lookup"),
    Heading("99_references.md", "REFERENCES", "references", "References"),
)
SUBHEADINGS = (
    Heading('02_model.md', 'INPUTS',
            'objects-and-authorities',
            'Objects and authorities', 'Who issues a code and what they supply',
            level=2, parent='MODEL'),
    Heading('02_model.md', 'VERDICT',
            'operation-contracts',
            'Operation contracts', 'What each check establishes',
            level=2, parent='MODEL'),
    Heading('02_model.md', 'IDEAL',
            'collision-model',
            'Collision model', 'How likely are 128-bit collisions?',
            level=2, parent='MODEL'),
    Heading('03_codec.md', 'FRAME',
            'derivation-message',
            'Derivation message', 'Frame the inputs and derive 128 bits',
            level=2, parent='CODEC'),
    Heading('03_codec.md', 'PARSE',
            'envelope-and-parsing',
            'Envelope and parsing', 'Check the six fields of a CallSigner code',
            level=2, parent='CODEC'),
    Heading('03_codec.md', 'ENCODE',
            'reversible-surfaces',
            'Reversible surfaces', 'Proquints, z-base-32, and Emoji16',
            level=2, parent='CODEC'),
    Heading('03_codec.md', 'POLYMOD',
            'checksum-construction',
            'Checksum construction', 'How the public checksum is computed',
            level=2, parent='CODEC'),
    Heading('03_information.md', 'CAPACITY',
            'counting-canonical-envelopes',
            'Counting canonical envelopes', 'Code capacity and what length reveals',
            level=2, parent='INFO'),
    Heading('03_information.md', 'BUDGET',
            'collision-reserve-and-guessing-experiments',
            'Collision, reserve, and guessing experiments', 'Collisions, reserved values, and guesses',
            level=2, parent='INFO'),
    Heading('03_information.md', 'DICT',
            'resolution-with-a-selected-dictionary',
            'Resolution with a selected dictionary', 'What a registry adds to a code',
            level=2, parent='INFO'),
    Heading('03_information.md', 'LEAK',
            'measuring-the-disclosure-of-a-lookup-report',
            'Measuring the disclosure of a lookup report', 'What a lookup report reveals',
            level=2, parent='INFO'),
    Heading('04_registry.md', 'VALIDATE',
            'structure-and-validation-layers',
            'Structure and validation layers', 'What makes a registry snapshot valid?',
            level=2, parent='REGISTRY'),
    Heading('04_registry.md', 'CANON',
            'canonical-content-identity',
            'Canonical content identity', 'How a SHA-256 digest identifies a snapshot',
            level=2, parent='REGISTRY'),
    Heading('04_registry.md', 'RESOLVE',
            'typed-graph-resolution',
            'Resolve the UUID to a record and its links',
            level=2, parent='REGISTRY'),
    Heading('04_registry.md', 'CITATION',
            'citation-evidence-method',
            'Bind a citation to an exact document revision',
            level=2, parent='REGISTRY'),
    Heading('04_registry.md', 'FRESH',
            'time-and-transitions',
            'Time and transitions', 'When a registry expires or can be replaced',
            level=2, parent='REGISTRY'),
    Heading('04_project_case.md', 'ROSTER',
            'read-the-harbor-handoff',
            'Read the Harbor handoff', 'What goes in the Harbor handoff',
            level=2, parent='HARBOR'),
    Heading('04_project_case.md', 'EDGES',
            'type-the-edges-and-close-the-roster',
            'Type the edges and close the roster', 'Follow the links between tasks, documents, and teams',
            level=2, parent='HARBOR'),
    Heading('04_project_case.md', 'RECORDS',
            'resolve-the-project-and-its-individual-records',
            'Resolve the project and its individual records', 'Look up Harbor records offline',
            level=2, parent='HARBOR'),
    Heading('04_project_case.md', 'CITING',
            'resolve-a-cited-source-in-an-editorial-workflow',
            'Resolve a cited source in an editorial workflow', 'Find the checklist cited by the guide',
            level=2, parent='HARBOR'),
    Heading('04_project_case.md', 'QUOTES',
            'verify-the-cited-revision',
            'Verify the cited revision', 'Check the tide quotation against both files',
            level=2, parent='HARBOR'),
    Heading('04_project_case.md', 'CASEQA',
            'reproduce-the-example',
            'Reproduce the example', 'Replay the Harbor lookup and citation',
            level=2, parent='HARBOR'),
    Heading('04_portfolios.md', 'CLOSURE',
            'construct-a-complete-handoff-from-requested-members',
            'Construct a complete handoff from requested members', 'Which dependencies must a handoff keep?',
            level=2, parent='PORTFOLIO'),
    Heading('04_portfolios.md', 'SELECT',
            'select-context-or-select-membership',
            'Select context or select membership', 'Share a smaller graph with a full or smaller registry',
            level=2, parent='PORTFOLIO'),
    Heading('04_portfolios.md', 'FLAGS',
            'information-in-the-reported-outcome',
            'Information in the reported outcome', 'What lookup status flags reveal',
            level=2, parent='PORTFOLIO'),
    Heading('04_portfolios.md', 'EXPORT',
            'export-the-selected-columns',
            'Export the selected columns', 'Export the same lookups across several views',
            level=2, parent='PORTFOLIO'),
    Heading('04_portfolios.md', 'IMAGE',
            'what-the-image-reveals',
            'What the image reveals', 'Details the PNG leaves out',
            level=2, parent='PORTFOLIO'),
    Heading('04_portfolios.md', 'DIGEST',
            'what-the-digests-verify',
            'What the digests verify', 'Verify file digests and replay the lookups',
            level=2, parent='PORTFOLIO'),
    Heading('04_portfolios.md', 'HANDOFF',
            'field-and-review-handoffs',
            'Field and review handoffs', 'Compare the Field and Review files',
            level=2, parent='PORTFOLIO'),
    Heading('05_security.md', 'LINKAGE',
            'keyed-derivation-public-error-control-and-linkability',
            'Keyed derivation, public error control, and linkability', 'Keyed derivation and linkable codes',
            level=2, parent='TRUST'),
    Heading('05_security.md', 'PINNING',
            'snapshot-identity-selection-authority-and-distribution',
            'Snapshot identity, selection authority, and distribution', 'Who supplies a trusted snapshot digest?',
            level=2, parent='TRUST'),
    Heading('05_security.md', 'ATTEST',
            'external-attestation-and-live-exchanges',
            'External attestation and live exchanges', 'Publisher signatures and live authentication',
            level=2, parent='TRUST'),
    Heading('06_evaluation.md', 'CONFORM',
            'conformance-questions',
            'Conformance questions', 'How tests check the protocol',
            level=2, parent='EVALUATION'),
    Heading('06_evaluation.md', 'TIMING',
            'performance-method',
            'Performance method', 'How lookup and export costs were measured',
            level=2, parent='EVALUATION'),
    Heading('06_evaluation.md', 'BUILDS',
            'manuscript-production',
            'Manuscript production', 'Reproduce a manuscript edition',
            level=2, parent='EVALUATION'),
    Heading('06_evaluation.md', 'MEASURE',
            'evidence-reporting-rule',
            'Evidence reporting rule', 'Tie a measurement report to its source commit',
            level=2, parent='EVALUATION'),
    Heading('07_discussion.md', 'SOURCES',
            'relationship-to-the-literature',
            'Relationship to the literature', 'What CallSigner builds on',
            level=2, parent='DEPLOY'),
    Heading('07_discussion.md', 'POLICY',
            'what-the-deployment-has-to-count-and-disclose',
            'What the deployment has to count and disclose', 'Count issuances and check what files disclose',
            level=2, parent='DEPLOY'),
    Heading('07_discussion.md', 'REVISION',
            'persistent-identity-and-document-evidence',
            'Persistent identity and document evidence', 'One document ID can span several revisions',
            level=2, parent='DEPLOY'),
    Heading('07_discussion.md', 'CHANNEL',
            'channel-choice-and-interpretation',
            'Channel choice and interpretation', 'Choose an encoding for voice, text, or display',
            level=2, parent='DEPLOY'),
    Heading('07_discussion.md', 'TAKEAWAY',
            'conclusion',
            'Conclusion', 'Choose files to share with a reference',
            level=2, parent='DEPLOY'),
    Heading('08_supplement.md', 'CELLS',
            'read-one-cell-and-bind-one-image',
            'Read one cell and bind one image', 'Read the result grid and verify the PNG',
            level=2, parent='SUPPLEMENT'),
    Heading('08_supplement.md', 'FIELDSET',
            'field-dependency-closure',
            'Field dependency closure', 'Build a Field copy from the inspection task',
            level=2, parent='SUPPLEMENT'),
    Heading('08_supplement.md', 'PACKAGES',
            'review-packaging-boundary',
            'Review packaging boundary', 'Compare two ways to share the Review records',
            level=2, parent='SUPPLEMENT'),
    Heading('08_supplement.md', 'CROSSES',
            'joint-handoff-and-a-second-scope',
            'Joint handoff and a second scope', 'Distinguish the Harbor and Yard inspection codes',
            level=2, parent='SUPPLEMENT'),
    Heading('08_supplement.md', 'REPLAY',
            'replay-and-verify-the-three-exports',
            'Replay and verify the three exports', 'Reproduce all three exports',
            level=2, parent='SUPPLEMENT'),
    Heading('08_supplement_lookup.md', 'RANK',
            'lookup-formalisms',
            'Rank, window, and exact membership', 'Rank windows still need an exact match',
            level=2, parent='LOOKUP'),
    Heading('08_supplement_lookup.md', 'COSTS',
            'lookup-measurements',
            'What each step costs', 'Benchmark decoding, admission, and lookup',
            level=2, parent='LOOKUP'),
    Heading('08_supplement_lookup.md', 'GEOMETRY',
            'lookup-geometry',
            'Where the keys sit', 'How derived and structured keys differ',
            level=2, parent='LOOKUP'),
    Heading('08_supplement_lookup.md', 'BACKENDS',
            'lookup-structures',
            'Exact and learned structures against the dictionary', 'Compare exact and learned indexes at registry scale',
            level=2, parent='LOOKUP'),
    Heading('08_supplement_lookup.md', 'DECISION',
            'lookup-decision',
            'Decision', 'Why exact lookup stays a dictionary',
            level=2, parent='LOOKUP'),
    Heading('08_supplement_lookup.md', 'RELATED',
            'lookup-related-work',
            'Related work on learned lookup', 'Prior work on learned lookup and filters',
            level=2, parent='LOOKUP'),
)

def _ordered_headings():
    for chapter in HEADINGS:
        yield chapter
        yield from (subsection for subsection in SUBHEADINGS if subsection.name == chapter.name)


CATALOG = tuple(_ordered_headings())


def heading_numbers() -> dict[str, str]:
    """Number the authored catalog, including the opening plates."""
    chapters = {spec.callsign: f"{ordinal:02d}" for ordinal, spec in enumerate(HEADINGS, 1)}
    children = Counter()
    labels = {}
    for spec in CATALOG:
        if spec.parent:
            children[spec.parent] += 1
            labels[spec.callsign] = f"{chapters[spec.parent]}.{children[spec.parent]:02d}"
        else:
            labels[spec.callsign] = chapters[spec.callsign]
    return labels


FIXTURE = Path("examples/heading-index")
DOWNLOADS = {
    "heading-index.json": "heading-index.json",
    "heading-forms.json": "heading-forms.json",
    "registry.json": "heading-registry.json",
    "graph.json": "heading-graph.json",
}
INDEX = "heading-index.html"
LABEL_MARKER = 'id="heading-callsigns-link"'


def base32_preview(form: dict) -> str:
    """Take four symbols from the actual payload for a compact reading label."""
    return form["envelopes"]["b"].split(":")[4][:4]


def heading_label(spec: Heading, form: dict) -> str:
    if spec.level == 2:
        return f"{spec.callsign}/{base32_preview(form)}"
    return spec.callsign


def display_heading(spec: Heading, label: str) -> str:
    title = spec.title or spec.previous
    return f"{'#' * spec.level} {title} `({label})` {{#{spec.anchor}}}"


def _authored_subsections(lines: list[bytes]):
    """Find authored level-two ATX headings while skipping literal examples."""
    fence = b""
    in_comment = False
    for index, line in enumerate(lines):
        if in_comment:
            in_comment = b"-->" not in line
            continue
        marker = re.match(rb"^ {0,3}(`{3,}|~{3,})", line)
        if fence:
            if marker and marker[1].startswith(fence) and not line[marker.end():].strip():
                fence = b""
            continue
        if marker:
            fence = marker[1]
            continue
        if line.lstrip().startswith(b"<!--"):
            in_comment = b"-->" not in line
            continue
        if line.startswith(b"## "):
            yield index


def reconcile_headings(project: Path, *, apply: bool = False, forms: dict | None = None) -> None:
    """Check the authored labels against the exact envelope fixture."""
    if forms is None:
        forms = json.loads((project / FIXTURE / "heading-forms.json").read_bytes())["headings"]
    pending = []
    for chapter in HEADINGS:
        path = project / "manuscript" / chapter.name
        lines = path.read_bytes().splitlines(keepends=True)
        authored = (0, *_authored_subsections(lines))
        expected = (chapter, *(spec for spec in SUBHEADINGS if spec.name == chapter.name))
        if not lines or len(authored) != len(expected):
            raise ValueError(f"{chapter.name} has a different authored heading inventory")
        changed = False
        for index, spec in zip(authored, expected, strict=True):
            line = lines[index]
            text = line.rstrip(b"\r\n")
            label = heading_label(spec, forms[spec.callsign])
            target = display_heading(spec, label).encode("utf-8")
            if text == target:
                continue
            previous = f"{'#' * spec.level} {spec.previous}".encode()
            word_only = display_heading(spec, spec.callsign).encode("utf-8")
            if not apply or text not in (previous, word_only):
                raise ValueError(f"{spec.name} does not match heading callsign {spec.callsign}")
            lines[index] = target + line[len(text):]
            changed = True
        if changed:
            pending.append((path, b"".join(lines)))
    for path, data in pending:
        path.write_bytes(data)


class _Identifiers(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: Counter[str] = Counter()
        self.headings: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        identifier = dict(attrs).get("id")
        if identifier:
            self.ids[identifier] += 1
            if tag in ("h1", "h2"):
                self.headings.append(identifier)


def _form_badge(form: dict) -> str:
    number, pair = (escape(form[key]) for key in ("number", "emoji_prefix"))
    return (
        f'<span class="heading-reading-number">{number}</span>'
        f'<span class="heading-emoji" aria-hidden="true">{pair}</span>'
    )


def _link_heading_callsigns(source: str, forms: dict, specs: tuple[Heading, ...] = CATALOG) -> str:
    by_anchor = {spec.anchor: spec for spec in specs}
    linked = set()

    def link_label(match):
        attrs, title = match["attrs"], match["title"]
        identifier = re.search(r'(?:^|\s)id="([^"]+)"', attrs)
        spec = by_anchor.get(identifier[1]) if identifier else None
        if spec is None:
            return match[0]
        form = forms[spec.callsign]
        printable = heading_label(spec, form)
        code = f"<code>({escape(printable)})</code>"
        if title.count(code) != 1:
            raise ValueError(f"native heading lacks its label: {spec.callsign}")
        destination = f"{INDEX}#heading-{spec.callsign.lower()}"
        accessible_label = (
            f"{printable} {form['number']}. Find the exact envelopes in the heading index"
        )
        label = (
            f'<a class="heading-form" href="{destination}" aria-label="{escape(accessible_label, quote=True)}">'
            f'{code}{_form_badge(form)}</a>'
        )
        title = title.replace(code, label, 1)
        linked.add(spec.callsign)
        return f'<h{match["level"]}{attrs}>{title}</h{match["level"]}>'

    source = re.sub(
        r'<h(?P<level>[12])(?P<attrs>[^>]*)>(?P<title>.*?)</h(?P=level)>', link_label, source, flags=re.S,
    )
    if len(linked) != len(specs):
        raise ValueError("unable to link every displayed heading callsign")
    return source


def _index_html(manifest: dict, forms: dict) -> str:
    rows = []
    for spec in CATALOG:
        entry = manifest["headings"][spec.callsign]
        title, anchor, envelope = (
            escape(entry[key], quote=True) for key in ("title", "anchor", "envelope")
        )
        form = forms[spec.callsign]
        voice, emoji = (escape(form["envelopes"][surface]) for surface in ("v", "e"))
        preview = (
            f'<code>{escape(base32_preview(form))}</code> ' if spec.level == 2 else ""
        )
        parent_attribute = parent_link = ""
        if spec.parent:
            parent = manifest["headings"][spec.parent]
            parent_anchor = escape(parent["anchor"], quote=True)
            parent_attribute = f' data-parent="{spec.parent}"'
            parent_link = (
                f'<small class="heading-parent">In <a href="index.html#{parent_anchor}">'
                f'{spec.parent}</a></small>'
            )
        rows.append(
            f'<tr id="heading-{spec.callsign.lower()}" data-callsign="{spec.callsign}" data-level="{spec.level}"{parent_attribute}>'
            f'<th scope="row">{spec.callsign}</th><td><a href="index.html#{anchor}">'
            f'{title}</a>{parent_link}<small class="heading-forms-preview">{preview}{_form_badge(form)}</small></td>'
            f'<td><code>{envelope}</code><details><summary>Voice and emoji</summary>'
            f'<p>Voice <code data-surface="v">{voice}</code></p>'
            f'<p>Emoji <code data-surface="e">{emoji}</code></p></details></td></tr>'
        )
    downloads = "\n".join(
        f'<li><a href="assets/{target}" download>{label}</a></li>'
        for target, label in (
            ("heading-index.json", "Heading index JSON"),
            ("heading-forms.json", "Numbers, emoji previews, and exact envelopes JSON"),
            ("heading-registry.json", "Pinned registry JSON"),
            ("heading-graph.json", "Pinned graph JSON"),
        )
    )
    pairs = Counter(form["emoji_prefix"] for form in forms.values())
    distinct_pairs = len(pairs)
    leak = forms["LEAK"]
    example = f'LEAK/{base32_preview(leak)} {leak["number"]}'
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CallSigner manuscript heading callsigns</title>
<style>
:root{color-scheme:light;color:#171717;background:#fff}
body{margin:1.5rem auto;padding:0 1rem;max-width:72rem;font:1rem/1.5 system-ui,sans-serif}
a{color:#a12427}a:visited{color:#821c26}
table{width:100%;border-collapse:collapse;table-layout:fixed}
th,td{padding:.55rem;text-align:left;vertical-align:top;border-bottom:1px solid #bbb;overflow-wrap:anywhere}
th:first-child{width:18%}
@media(max-width:40rem){th,td{padding:.4rem}th:first-child{width:24%}}
code{font-size:.9em}
tbody th{white-space:nowrap}
tr[data-level="1"]{background:#f2f2f2}
tr:target{background:#faeded; outline:2px solid #a12427; outline-offset:-2px}
.heading-parent,.heading-forms-preview{display:block;margin-top:.15rem}
.heading-reading-number{font:600 .95em ui-monospace,monospace; margin-inline-end:.4em}
.heading-emoji,code[data-surface="e"]{filter:grayscale(1)}
details{margin-top:.35rem}
summary{color:#a12427;cursor:pointer}
details p{margin:.25rem 0}
tr[data-level="2"] th{padding-inline-start:1.2rem}
@media(max-width:40rem){
  thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
  tbody tr{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:0 .75rem;
           align-items:baseline;border-bottom:1px solid #bbb}
  tbody th,tbody td{border:0;padding:.4rem .1rem}
  tbody td:last-child{grid-column:1/-1;padding-top:0;padding-bottom:.65rem}
}
</style>
</head>
<body>
<p><a href="index.html">CallSigner manuscript</a> · <a href="reading-demo.html">Replay a lookup</a></p>
<h1>Manuscript heading callsigns</h1>
<p>Each heading combines a callsign word, a catalog number, and a two-symbol
emoji preview. Subsections add four z-base-32 payload symbols after a slash. <strong>""" + escape(example) + """
<span class="heading-emoji" aria-hidden="true">""" + escape(leak["emoji_prefix"]) + """</span></strong>
identifies a subsection of INFO, item """ + escape(forms["INFO"]["number"]) + """ in the authored catalog.</p>
<p>Two positions in the 16-symbol alphabet give 256 possible previews. This
edition uses """ + str(distinct_pairs) + """ distinct pairs across """ + str(len(forms)) + """
headings. Copy the complete z-base-32, voice, or emoji envelope to reproduce
a pinned lookup. All three decode to the same scoped 128-bit value.</p>
<ul>
""" + downloads + """
</ul>
<table>
<thead><tr><th scope="col">Callsign</th><th scope="col">Manuscript heading</th>
<th scope="col">Exact envelopes</th></tr></thead>
<tbody>
""" + "\n".join(rows) + """
</tbody>
</table>
</body>
</html>
"""


def publish_web_index(project: Path, web: Path) -> dict:
    """Verify local links and add the complete download bundle to a rendered edition."""
    reconcile_headings(project)
    fixture = project / FIXTURE
    bundle = {name: (fixture / name).read_bytes() for name in DOWNLOADS}
    manifest = json.loads(bundle["heading-index.json"])
    if not (
        manifest["format"] == "callsigner-manuscript-heading-index"
        and manifest["namespace"] == "manuscript" and manifest["epoch"] == 1
        and set(manifest["headings"]) == {spec.callsign for spec in CATALOG}
    ):
        raise ValueError("heading index has a different edition scope or heading inventory")
    for name, key in (("registry.json", "registry_sha256"), ("graph.json", "graph_sha256")):
        if sha256(bundle[name]).hexdigest() != manifest[key]:
            raise ValueError(f"published heading snapshot does not match its pin: {name}")
    forms_bundle = json.loads(bundle["heading-forms.json"])
    forms = forms_bundle["headings"]
    numbers = heading_numbers()
    if (
        forms_bundle["format"] != "callsigner-heading-forms-v1"
        or forms_bundle["heading_index_sha256"] != sha256(bundle["heading-index.json"]).hexdigest()
        or forms.keys() != numbers.keys()
    ):
        raise ValueError("heading forms differ from the published catalog")
    for spec in CATALOG:
        row = manifest["headings"][spec.callsign]
        form = forms[spec.callsign]
        envelopes = form["envelopes"]
        if not (
            form["number"] == numbers[spec.callsign]
            and envelopes.keys() == {"b", "v", "e"}
            and envelopes["b"] == row["envelope"]
            and re.fullmatch(r"cs1:manuscript:1:v:[a-z-]{47}:[a-z0-9]{6}", envelopes["v"])
            and (emoji := re.fullmatch(r"cs1:manuscript:1:e:([^:]{32}):[a-z0-9]{6}", envelopes["e"]))
            and form["emoji_prefix"] == emoji[1][:2]
        ):
            raise ValueError(f"heading forms differ from the declared heading: {spec.callsign}")
        if not (
            row["title"] == (spec.title or spec.previous)
            and row["source"] == f"manuscript/{spec.name}"
            and row["anchor"] == spec.anchor
            and row["level"] == spec.level
            and row["parent"] == spec.parent
            and re.fullmatch(r"cs1:manuscript:1:b:[a-z0-9]{26}:[a-z0-9]{6}", row["envelope"])
        ):
            raise ValueError(f"heading index entry differs from the declared heading: {spec.callsign}")
    combined = web / "index.html"
    source = combined.read_text(encoding="utf-8")
    parser = _Identifiers()
    parser.feed(source)
    invalid = [spec.anchor for spec in CATALOG if parser.ids[spec.anchor] != 1]
    if invalid:
        raise ValueError(
            "native manuscript lost heading index targets or emitted duplicates: "
            + ", ".join(sorted(invalid))
        )
    anchors = {spec.anchor for spec in CATALOG}
    if [anchor for anchor in parser.headings if anchor in anchors] != [spec.anchor for spec in CATALOG]:
        raise ValueError("native manuscript heading order differs from the authored catalog")
    if source.count("</nav>") != 1 or LABEL_MARKER in source:
        raise ValueError("cannot locate a unique heading index insertion point after the contents")
    source = _link_heading_callsigns(source, forms)
    for chapter in HEADINGS:
        path = web / f"manuscript__{Path(chapter.name).stem}.html"
        if path.exists():
            specs = tuple(spec for spec in CATALOG if spec.name == chapter.name)
            linked = _link_heading_callsigns(path.read_text(encoding="utf-8"), forms, specs)
            path.write_text(linked, encoding="utf-8")
    demo = runpy.run_path(str(project / "scripts/reading_demo_page.py"))
    reading_demo = demo["publish"](project, web, manifest, forms)
    assets = web / "assets"
    for name, target in DOWNLOADS.items():
        with (assets / target).open("xb") as stream:
            stream.write(bundle[name])
    with (web / INDEX).open("x", encoding="utf-8") as stream:
        stream.write(_index_html(manifest, forms))
    link = (
        f'<p {LABEL_MARKER}><a href="{INDEX}">Manuscript heading callsigns and exact envelopes</a></p>'
    )
    combined.write_text(source.replace("</nav>", f"</nav>\n{link}", 1), encoding="utf-8")
    return {
        "sections": len(CATALOG), "major_sections": len(HEADINGS),
        "subsections": len(SUBHEADINGS), "index": INDEX,
        "manifest_sha256": sha256(bundle["heading-index.json"]).hexdigest(),
        "forms_sha256": sha256(bundle["heading-forms.json"]).hexdigest(),
        "reading_demo": reading_demo,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--apply", action="store_true", help="Replace only declared heading lines")
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    options = parser.parse_args()
    try:
        reconcile_headings(options.project, apply=options.apply)
    except (OSError, ValueError) as failure:
        parser.exit(1, f"Manuscript heading callsigns: {failure}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
