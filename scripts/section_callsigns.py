"""Manage the authored heading labels and export their portable HTML crosswalk."""

from __future__ import annotations

import argparse
import json
import re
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


# Keep the original HTML fragment when editorial wording changes. The three
# graphical plates and References use the pinned renderer's literal headings.
HEADINGS = (
    Heading("00_graphical_abstract.md", "GRAPHICAL", "graphical-abstract", "Graphical abstract"),
    Heading("00_graphical_case.md", "CASE", "worked-example-harbor-access-survey",
            "Worked example: Harbor Access Survey"),
    Heading("00_graphical_verification.md", "MATRIX", "portfolio-comparison-and-export",
            "Portfolio comparison and export"),
    Heading("00_abstract.md", "ABSTRACT", "abstract", "Abstract",
            "Portable references and selected offline lookup"),
    Heading("01_scope.md", "SCOPE", "scope-and-contribution", "Scope and contribution",
            "Compact codes for work handoffs and selected lookup"),
    Heading("02_model.md", "MODEL", "model-and-assurance", "Model and assurance",
            "Objects, authorities, and contracts for local resolution"),
    Heading("03_codec.md", "CODEC", "codec-methods", "Codec methods",
            "Deterministic derivation and reversible envelope formats"),
    Heading("03_information.md", "INFO", "information-representation-and-side-information",
            "Information, representation, and side information",
            "Information in the code and in the selected registry"),
    Heading("04_registry.md", "REGISTRY", "registry-methods", "Registry methods",
            "Registry membership, canonical digests, and snapshot changes"),
    Heading("04_project_case.md", "HARBOR", "worked-example-and-typed-project-context",
            "Worked example and typed project context",
            "The Harbor workflow from task lookup to citation verification"),
    Heading("04_portfolios.md", "PORTFOLIO", "callsign-portfolios", "Callsign portfolios",
            "Dependency-preserving portfolios and multi-view comparisons"),
    Heading("05_security.md", "TRUST", "cryptographic-evidence-and-trust-boundaries",
            "Cryptographic evidence and trust boundaries",
            "Cryptographic evidence for derivation, selection, and authentication"),
    Heading("06_evaluation.md", "EVALUATION", "evaluation-and-reproducibility",
            "Evaluation and reproducibility",
            "Conformance, performance method, and reproducible builds"),
    Heading("07_discussion.md", "DEPLOY", "interpretation-and-deployment",
            "Interpretation and deployment", "Interpreting the evidence and choosing a deployment"),
    Heading("08_supplement.md", "SUPPLEMENT", "worked-portfolio-export-supplement",
            "Worked portfolio export supplement",
            "Worked exports for closure, packaging, and independent scopes"),
    Heading("99_references.md", "REFERENCES", "references", "References"),
)
FIXTURE = Path("examples/heading-index")
DOWNLOADS = {
    "heading-index.json": "heading-index.json",
    "registry.json": "heading-registry.json",
    "graph.json": "heading-graph.json",
}
INDEX = "heading-index.html"
LABEL_MARKER = 'id="heading-callsigns-link"'


def display_heading(spec: Heading) -> str:
    if spec.title is None:
        return f"# {spec.previous}"
    return f"# {spec.title} `({spec.callsign})` {{#{spec.anchor}}}"


def reconcile_headings(project: Path, *, apply: bool = False) -> None:
    """Admit the expected first lines and optionally migrate only those lines."""
    pending = []
    for spec in HEADINGS:
        path = project / "manuscript" / spec.name
        first, separator, rest = path.read_bytes().partition(b"\n")
        expected = display_heading(spec).encode("utf-8")
        if first == expected:
            continue
        if not apply or not separator or first != f"# {spec.previous}".encode():
            raise ValueError(f"{spec.name} does not match its declared heading callsign")
        pending.append((path, expected + separator + rest))
    for path, data in pending:
        path.write_bytes(data)


class _Identifiers(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.ids: Counter[str] = Counter()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        identifier = dict(attrs).get("id")
        if identifier:
            self.ids[identifier] += 1


def _index_html(manifest: dict) -> str:
    rows = []
    for spec in HEADINGS:
        entry = manifest["headings"][spec.callsign]
        title, anchor, envelope = (
            escape(entry[key], quote=True) for key in ("title", "anchor", "envelope")
        )
        rows.append(
            f'<tr><th scope="row">{spec.callsign}</th><td><a href="index.html#{anchor}">'
            f'{title}</a></td><td><code>{envelope}</code></td></tr>'
        )
    downloads = "\n".join(
        f'<li><a href="assets/{target}" download>{label}</a></li>'
        for target, label in (
            ("heading-index.json", "Heading index JSON"),
            ("heading-registry.json", "Pinned registry JSON"),
            ("heading-graph.json", "Pinned graph JSON"),
        )
    )
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CallSigner manuscript heading callsigns</title>
<style>
body{margin:1.5rem auto;padding:0 1rem;max-width:72rem;font:1rem/1.5 system-ui,sans-serif}
a{color:#a12427}a:visited{color:#821c26}
table{width:100%;border-collapse:collapse;table-layout:fixed}
th,td{padding:.55rem;text-align:left;vertical-align:top;border-bottom:1px solid #bbb;overflow-wrap:anywhere}
th:first-child{width:18%}
@media(max-width:40rem){th,td{padding:.4rem}th:first-child{width:24%}}
code{font-size:.9em}
tbody th{white-space:nowrap}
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
<p><a href="index.html">CallSigner manuscript</a></p>
<h1>Manuscript heading callsigns</h1>
<p>Each row connects one authored section to its full CallSigner envelope and its
location in this edition. Copy the envelope to run a pinned lookup in the
source package. Choose a heading to open that section in this local copy.</p>
<ul>
""" + downloads + """
</ul>
<table>
<thead><tr><th scope="col">Callsign</th><th scope="col">Manuscript heading</th>
<th scope="col">Exact envelope</th></tr></thead>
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
        and set(manifest["headings"]) == {spec.callsign for spec in HEADINGS}
    ):
        raise ValueError("heading index has a different edition scope or heading inventory")
    for name, key in (("registry.json", "registry_sha256"), ("graph.json", "graph_sha256")):
        if sha256(bundle[name]).hexdigest() != manifest[key]:
            raise ValueError(f"published heading snapshot does not match its pin: {name}")
    for spec in HEADINGS:
        row = manifest["headings"][spec.callsign]
        if not (
            row["title"] == (spec.title or spec.previous)
            and row["source"] == f"manuscript/{spec.name}"
            and row["anchor"] == spec.anchor
            and re.fullmatch(r"cs1:manuscript:1:b:[a-z0-9]{26}:[a-z0-9]{6}", row["envelope"])
        ):
            raise ValueError(f"heading index entry differs from the declared heading: {spec.callsign}")
    combined = web / "index.html"
    source = combined.read_text(encoding="utf-8")
    parser = _Identifiers()
    parser.feed(source)
    invalid = [spec.anchor for spec in HEADINGS if parser.ids[spec.anchor] != 1]
    if invalid:
        raise ValueError(
            "native manuscript lost heading index targets or emitted duplicates: "
            + ", ".join(sorted(invalid))
        )
    if source.count("</nav>") != 1 or LABEL_MARKER in source:
        raise ValueError("cannot locate a unique heading index insertion point after the contents")
    assets = web / "assets"
    for name, target in DOWNLOADS.items():
        with (assets / target).open("xb") as stream:
            stream.write(bundle[name])
    with (web / INDEX).open("x", encoding="utf-8") as stream:
        stream.write(_index_html(manifest))
    link = (
        f'<p {LABEL_MARKER}><a href="{INDEX}">Manuscript heading callsigns and exact envelopes</a></p>'
    )
    combined.write_text(source.replace("</nav>", f"</nav>\n{link}", 1), encoding="utf-8")
    return {"sections": len(HEADINGS), "index": INDEX,
            "manifest_sha256": sha256(bundle["heading-index.json"]).hexdigest()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--check", action="store_true")
    action.add_argument("--apply", action="store_true", help="Replace only the declared first lines")
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    options = parser.parse_args()
    try:
        reconcile_headings(options.project, apply=options.apply)
    except (OSError, ValueError) as failure:
        parser.exit(1, f"Manuscript heading callsigns: {failure}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
