#!/usr/bin/env python3
"""Build a source-bound methods paper using a separately pinned template.

The --check path uses only the standard library and never imports template code.
Native rendering is intended to run inside GitVault's bounded offline test runner.
"""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, datetime, timezone
import hashlib
from html import escape
from html.parser import HTMLParser
import importlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import re
import runpy
import shutil
import stat
import subprocess
import sys
import tempfile
from typing import Any
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET


PROJECT_NAME = "callsigner"
GRAPHICAL_ABSTRACT = "00_graphical_abstract.md"
GRAPHICAL_ABSTRACT_LABEL = "fig:graphical-abstract"
FRONTMATTER = (
    (GRAPHICAL_ABSTRACT, GRAPHICAL_ABSTRACT_LABEL),
    ("00_graphical_verification.md", "fig:graphical-verification"),
)
COVER_ASSET = "manuscript/figures/cover.png"
COVER_WEB_PATH = "assets/paper-cover.png"
COVER_WEB_MARKER = '<div id="paper-cover"'
HEADING_INDEX = "examples/heading-index/heading-index.json"
CANONICAL_PORTFOLIO_IMAGES = frozenset(
    f"manuscript/figures/supplement-{case}.png"
    for case in ("closure", "packaging", "composition", "workshop", "archive", "seedbank")
)
WEB_OPENING_IDS = (
    "paper-cover", *(f"paper-frontmatter-{index}" for index in range(1, len(FRONTMATTER) + 1)), "TOC",
)
WEB_PRESENTATION = '''<style id="callsigner-presentation">
body {
  width: min(100%, 60rem);
  max-width: 60rem;
  padding-inline: clamp(.5rem, 1.5vw, .875rem);
  padding-block: clamp(.625rem, 1.5vw, 1rem);
}
#title-block-header { margin-block-end: .875rem; }
#title-block-header .title { margin-block: 0 .65rem; }
#title-block-header .subtitle { margin-block: 0 .4rem; }
#title-block-header .author { margin-block: .2rem 0; }
.paper-date, .paper-doi { text-align: center; font-family: sans-serif; margin: .2rem 0; }
.paper-doi { margin-block-end: .7rem; }
.paper-cover-example { text-align: center; font: .95rem/1.5 sans-serif; margin: .6rem auto 1.25rem; }
.paper-cover-example code { display: block; overflow-wrap: anywhere; }
a:not(.skip-link), #TOC a, .figure-full-size-label { color: #a12427; }
a:not(.skip-link):visited, #TOC a:visited { color: #821c26; }
.heading-form {
  display: inline-flex;
  gap: .36em;
  align-items: baseline;
  white-space: nowrap;
  font-size: .78em;
  vertical-align: baseline;
}
.heading-reading-number { font: 600 .86em ui-monospace, monospace; }
.heading-emoji { filter: grayscale(1); font-size: .83em; }
@media (prefers-color-scheme: dark) {
  .theorem-box a:not(.skip-link), .theorem-box a:not(.skip-link):visited { color: #ff9e97; }
}
</style>'''
SECTIONS = (
    *(name for name, _ in FRONTMATTER),
    "00_abstract.md",
    "01_scope.md",
    "02_model.md",
    "03_codec.md",
    "03_information.md",
    "04_registry.md",
    "04_portfolios.md",
    "05_security.md",
    "06_evaluation.md",
    "07_discussion.md",
    "00_graphical_case.md",
    "04_project_case.md",
    "08_supplement.md",
    "08_supplement_workshop.md",
    "08_supplement_archive.md",
    "08_supplement_seedbank.md",
    "08_supplement_lookup.md",
    "99_references.md",
)
MAX_SOURCE_BYTES = 2 * 1024 * 1024
MAX_REPORT_BYTES = 64 * 1024
MAX_DIAGNOSTIC_BYTES = 16 * 1024 * 1024
COMMIT_RE = re.compile(r"[0-9a-f]{40}\Z")
NATIVE_ORIGIN_KEYS = (
    "TEMPLATE_PUBLIC_REFERENCE_ROOT",
    "TEMPLATE_PUBLIC_REFERENCE_COMMIT",
    "TEMPLATE_PUBLIC_REFERENCE_FINGERPRINT",
)
OFFLINE_PACKAGES = {"mathjax": "4.0.0", "@mathjax/mathjax-newcm-font": "4.0.0"}
MATHJAX_WEB_PATH = f"assets/mathjax-{OFFLINE_PACKAGES['mathjax']}"
OFFLINE_CHTML_DYNAMIC_PATH = f"{MATHJAX_WEB_PATH}/newcm/chtml/dynamic"
MATHJAX_WEB_PACKAGES = {"mathjax": "mathjax", "@mathjax/mathjax-newcm-font": "newcm"}
PANDOC_LEGACY_POLYFILL = '<script src="https://polyfill.io/v3/polyfill.min.js?features=es6"></script>'
MAX_ASSET_BYTES = 8 * 1024 * 1024
MAX_ASSET_TOTAL = 96 * 1024 * 1024
MAX_ASSET_FILES = 20_000
FORMALISM = {
    "def": "Definition", "prop": "Proposition", "thm": "Theorem", "lem": "Lemma",
    "cor": "Corollary", "rem": "Remark", "ax": "Axiom", "claim": "Claim", "ex": "Example",
}
NUMBERED = {"eq": "Equation", "fig": "Figure", "tbl": "Table", "sec": "Section", **FORMALISM}
LABEL = re.compile(r"#((?:" + "|".join(NUMBERED) + r"):[a-z0-9]+(?:-[a-z0-9]+)*)(?=[\s}])")
CITATION = re.compile(r"(?<![\w@])@([A-Za-z][\w:-]*)")
FIGURE = re.compile(r"^!\[([^\]\n]+)\]\(\.\./output/figures/([a-z0-9]+(?:-[a-z0-9]+)*\.png)\)\s*\{")


class BuildError(ValueError):
    """An explicit source, dependency, or derivative validation failure."""


def sha256(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise BuildError("duplicate key in manuscript JSON input")
        result[key] = value
    return result


def _nonfinite(_: str) -> None:
    raise BuildError("non-finite number in manuscript JSON input")


def _float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise BuildError("non-finite number in manuscript JSON input")
    return number


def read_input_bytes(path: Path, maximum: int) -> bytes:
    if path.is_symlink():
        raise BuildError(f"input must be a bounded ordinary file: {path.name}")
    try:
        return ordinary_bytes(path, maximum)
    except OSError as exc:
        raise BuildError(f"input must be a bounded ordinary file: {path.name}") from exc


def parse_json(data: bytes, name: str) -> Any:
    try:
        return json.loads(
            data.decode("utf-8"),
            object_pairs_hook=_object,
            parse_constant=_nonfinite,
            parse_float=_float,
        )
    except BuildError:
        raise
    except (ValueError, RecursionError) as exc:
        raise BuildError(f"invalid JSON input: {name}") from exc


def load_json(path: Path, maximum: int) -> Any:
    return parse_json(read_input_bytes(path, maximum), path.name)


def manuscript_lines(source: str):
    """Yield authored prose and Pandoc block syntax outside literal examples."""
    fence = None
    source = re.sub(r"<!--.*?-->", "", source, flags=re.DOTALL)
    for row in source.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})", row)
        if marker and fence is None:
            fence = marker[1]
            continue
        if fence:
            if marker and marker[1].startswith(fence) and not row.strip().strip(fence[0]):
                fence = None
            continue
        yield row.strip()


def numbering_inventory(
    sections: dict[str, str], manuscript: Path, *, cover_asset: str | None = None,
    evidence_assets: frozenset[str] = frozenset(),
) -> tuple[dict, set[str]]:
    """Bind numbered objects, citations and image bytes in document order."""
    labels: dict[str, dict[str, Any]] = {}
    references: dict[str, set[str]] = {}
    citations: set[str] = set()
    counters: Counter[str] = Counter()
    headings: list[int] = []
    assets: set[str] = set()
    for section, source in sections.items():
        references[section] = set()
        for line in manuscript_lines(source):
            prose = re.sub(r"`+[^`]*`+", "", line)
            heading = re.match(r"^(#{1,6})\s", line)
            if heading:
                depth = len(heading[1])
                headings = headings[:depth]
                headings.extend([0] * (depth - len(headings)))
                headings[-1] += 1
            line_labels = LABEL.findall(prose)
            for label in line_labels:
                if label in labels:
                    raise BuildError(f"duplicate numbered manuscript label: {label}")
                kind, _ = label.split(":", 1)
                if kind in FORMALISM and (
                    not prose.startswith(":::")
                    or not re.search(r"[{\s]\." + FORMALISM[kind].lower() + r"(?=[\s}])", prose)
                    or re.search(r"[{\s]\.unnumbered(?=[\s}])", prose)
                ):
                    raise BuildError(f"invalid numbered formalism block: {label}")
                if kind == "eq" and "$$" not in line:
                    raise BuildError(f"numbered equation label must follow its display math: {label}")
                if kind == "tbl" and not line.startswith((": ", "Table: ")):
                    raise BuildError(f"numbered table label must follow its caption: {label}")
                if kind == "sec" and not heading:
                    raise BuildError(f"numbered section label must follow its heading: {label}")
                counters[kind] += 1
                number = ".".join(map(str, headings)) if kind == "sec" else str(counters[kind])
                labels[label] = {"section": section, "number": number}
                if kind == "fig":
                    figure = FIGURE.match(line)
                    if figure is None or not figure[1].strip():
                        raise BuildError(f"figure needs a description and a local numbered PNG: {label}")
                    asset = f"manuscript/figures/{figure[2]}"
                    labels[label]["asset"] = asset
                    assets.add(asset)
            if "![" in prose and not (FIGURE.match(line) and any(label.startswith("fig:") for label in line_labels)):
                raise BuildError(f"image needs a local PNG input and a numbered figure label: {section}")
            for key in CITATION.findall(prose):
                if key.split(":", 1)[0] in NUMBERED and ":" in key:
                    references[section].add(key)
                else:
                    citations.add(key)

    referenced = set().union(*references.values())
    unknown = referenced.difference(labels)
    if unknown:
        raise BuildError("unknown numbered manuscript reference: " + ", ".join(sorted(unknown)))
    figure_dir = manuscript / "figures"
    ordinary_descendant(manuscript, figure_dir)
    inventory = {f"manuscript/figures/{path.name}" for path in figure_dir.iterdir()} if figure_dir.is_dir() else set()
    admitted = assets | ({cover_asset} if cover_asset else set()) | evidence_assets
    if cover_asset in assets or assets & evidence_assets or admitted != inventory or len(admitted) > 32:
        raise BuildError("figure inventory differs from the bounded set of named manuscript images")
    return {"labels": labels, "references": {name: sorted(keys) for name, keys in references.items()},
            "assets": sorted(assets)}, citations


def cover_alternative(paper: dict[str, Any]) -> str:
    """Admit the confined cover and one line of author-owned alternative text."""
    cover = paper.get("cover")
    asset = COVER_ASSET.removeprefix("manuscript/")
    if not isinstance(cover, dict) or cover.get("image") != asset:
        raise BuildError(f"paper.cover.image must be the local {asset}")
    alt = cover.get("alt")
    if not isinstance(alt, str) or not 1 <= len(alt) <= 240 or alt != " ".join(alt.split()):
        raise BuildError("paper.cover.alt must be one non-empty line of descriptive text")
    return alt


def cover_publication(publication: dict[str, Any]) -> dict[str, str | None]:
    """Select the bare DOI or its one-line status for both cover formats."""
    doi = publication.get("doi")
    if doi is not None:
        if not isinstance(doi, str) or not re.fullmatch(r"10\.[0-9]+(?:\.[0-9]+)*/[-A-Za-z0-9._/;():+]{1,100}", doi):
            raise BuildError("publication.doi must be a bare DOI with a supported ASCII suffix")
        return {"name": doi, "label": doi, "url": "https://doi.org/" + doi}
    status = publication.get("doi_status", "Not assigned")
    if not isinstance(status, str) or not 1 <= len(status) <= 96 or status != " ".join(status.split()):
        raise BuildError("publication.doi_status must be one nonempty line")
    return {"name": None, "label": status, "url": None}


def cover_doi_html(publication: dict[str, str | None]) -> str:
    name = escape(publication["label"] or "")
    url = publication["url"]
    if url is not None:
        name = f'<a href="{escape(url)}">{name}</a>'
    return f'<p id="paper-doi" class="paper-doi">DOI: {name}</p>'


def iso_date(value: Any, field: str) -> str:
    if isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            pass
    raise BuildError(f"{field} must be a calendar date in YYYY-MM-DD form")


def resolve_edition_date(setting: str, override: str | None, utc_day: date) -> dict[str, str]:
    if setting != "auto":
        if override is not None:
            raise BuildError("--edition-date applies only when paper.date is auto")
        return {"value": iso_date(setting, "paper.date"), "source": "configuration"}
    if override is not None:
        return {"value": iso_date(override, "--edition-date"), "source": "override"}
    return {"value": utc_day.isoformat(), "source": "utc-render-day"}


def cover_date_html(value: str) -> str:
    day = escape(value)
    return (
        '<p class="paper-date" id="paper-edition-date">'
        f'Edition date <time datetime="{day}">{day}</time></p>'
    )


def cover_example(index: dict[str, Any]) -> dict[str, str]:
    """Bind the opening reading link to the published heading fixture."""
    code = "LEAK"
    row = index["headings"][code]
    anchor, envelope, parent = (row[key] for key in ("anchor", "envelope", "parent"))
    if row["level"] != 2 or parent != "INFO":
        raise BuildError("the cover example must identify a subsection of INFO")
    return {"callsign": code, "anchor": anchor, "envelope": envelope, "parent": parent}


def cover_example_html(example: dict[str, str]) -> str:
    anchor, code, envelope = (escape(example[key]) for key in ("anchor", "callsign", "envelope"))
    return (
        '<p class="paper-cover-example" id="paper-opening-links">'
        '<a href="#graphical-abstract">Read and resolve a reference</a> · '
        '<a href="#portfolio-comparison-and-export">Compare and export selected views</a> · '
        '<a href="#TOC">Contents</a> · '
        f'<a href="{COVER_WEB_PATH}">Enlarge cover</a></p>'
        '<p class="paper-cover-example" id="paper-cover-example">'
        'Optional reading replay · <a href="reading-demo.html">Replay the lookup</a> · '
        '<a href="heading-index.html">Browse heading callsigns</a> · '
        f'<a href="#{anchor}">Open the {code} subsection<code>{envelope}</code></a></p>'
        '<p class="paper-cover-example" id="paper-worked-examples">'
        'Worked examples · <a href="#worked-example-harbor-access-survey">Harbor Access Survey</a> · '
        '<a href="#supplement-workshop">Workshop Calibration</a> · '
        '<a href="#supplement-archive">Community Archive Release</a> · '
        '<a href="#supplement-seedbank">Seed Library Exchange</a></p>'
    )


def check_frontmatter(
    paper: dict[str, Any], sections: dict[str, str], numbering: dict[str, Any]
) -> list[dict[str, str]]:
    """Admit the same ordered single-figure plates as the pinned native template."""
    if paper.get("frontmatter") != [name for name, _ in FRONTMATTER]:
        raise BuildError("paper.frontmatter must declare the graphical abstract and portfolio plates in order")
    plates = []
    for number, (section, label) in enumerate(FRONTMATTER, 1):
        lines = sections[section].rstrip().splitlines()
        image = label.removeprefix("fig:") + ".png"
        asset = f"manuscript/figures/{image}"
        expected = {"section": section, "number": str(number), "asset": asset}
        heading = re.fullmatch(
            r"# (?P<title>[^`]+) `\((?P<callsign>[A-Z][A-Z0-9]{1,15})\)` \{#[a-z0-9-]+\}", lines[0]
        ) if lines else None
        if (
            len(lines) != 3
            or heading is None
            or (section == GRAPHICAL_ABSTRACT and heading["title"] != "Graphical abstract")
            or lines[1].strip()
            or not re.fullmatch(
                rf"!\[[^\]\n]+\]\(\.\./output/figures/{re.escape(image)}\)"
                rf"\{{#{re.escape(label)}(?:[ \t][^}}\n]*)?\}}", lines[2]
            )
            or numbering["labels"].get(label) != expected
        ):
            kind = label.removeprefix("fig:").replace("-", " ")
            raise BuildError(f"{kind} must contain one heading and its local numbered figure and caption")
        plates.append({
            **expected, "label": label, "heading": f'{heading["title"]} ({heading["callsign"]})',
        })
    return plates


def png_dimensions(data: bytes, name: str) -> tuple[int, int]:
    """Read the image dimensions needed to check the native page placement."""
    if len(data) < 33 or not data.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"):
        raise BuildError(f"manuscript image has an invalid PNG header: {name}")
    width = int.from_bytes(data[16:20], "big")
    height = int.from_bytes(data[20:24], "big")
    if not width or not height:
        raise BuildError(f"manuscript image has invalid PNG dimensions: {name}")
    return width, height


def check_sources(project: Path) -> dict[str, Any]:
    """Validate manuscript inputs without loading template or invoking tools."""
    manuscript = project / "manuscript"
    required = (*SECTIONS, "config.yaml", "preamble.md", "references.bib")
    inputs: dict[str, bytes] = {}
    for name in required:
        path = manuscript / name
        try:
            inputs[name] = read_input_bytes(path, MAX_SOURCE_BYTES)
        except BuildError as exc:
            raise BuildError(f"missing or unsafe manuscript source: {name}") from exc
    hashes = {f"manuscript/{name}": hashlib.sha256(data).hexdigest() for name, data in inputs.items()}
    config = parse_json(inputs["config.yaml"], "config.yaml")
    if not isinstance(config, dict):
        raise BuildError("manuscript config must be a JSON object (valid YAML)")
    paper = config.get("paper")
    if not isinstance(paper, dict) or not isinstance(paper.get("title"), str) or not paper["title"].strip():
        raise BuildError("manuscript config needs a nonempty paper.title")
    cover_alt = cover_alternative(paper)
    expected_formats = {"pdf": True, "html": True, "slides": False, "docx": False, "epub": False}
    render = config.get("render")
    if not isinstance(render, dict) or not isinstance(render.get("formats"), dict):
        raise BuildError("manuscript formats must enable only PDF and HTML")
    formats = render["formats"]
    if set(formats) != set(expected_formats) or any(
        type(formats[key]) is not bool or formats[key] != value for key, value in expected_formats.items()
    ):
        raise BuildError("manuscript formats must enable only PDF and HTML")
    publication = config.get("publication")
    steganography = config.get("steganography")
    bookends = publication.get("transmission_bookends") if isinstance(publication, dict) else None
    if (
        not isinstance(steganography, dict)
        or steganography.get("enabled") is not False
        or not isinstance(bookends, dict)
        or bookends.get("enabled") is not False
    ):
        raise BuildError("unrequested workflow features must be explicitly disabled")
    cover_doi = cover_publication(publication)
    date_setting = paper.get("date")
    if date_setting != "auto":
        iso_date(date_setting, "paper.date")
    elif publication.get("release_status") == "published":
        raise BuildError("a published edition must pin paper.date as YYYY-MM-DD")
    bibliography = inputs["references.bib"].decode("utf-8")
    entries = re.findall(r"@\w+\s*\{\s*([A-Za-z][\w:-]*)\s*,", bibliography)
    if not entries or len(set(entries)) != len(entries):
        raise BuildError("bibliography needs nonduplicate entry keys")
    sections: dict[str, str] = {}
    words = 0
    for name in SECTIONS:
        text = inputs[name].decode("utf-8")
        if not text.strip() or not text.startswith("# "):
            raise BuildError(f"manuscript section needs a leading heading: {name}")
        if re.search(r"\{\{[^}]+\}\}|\[\[(?:FIG|TABLE|EQ|SEC):|\b(?:TODO|TBD)\b", text):
            raise BuildError(f"unresolved manuscript token: {name}")
        if re.search(r"!\[[^\]]*\]\(\s*(?:https?:)?//", text, flags=re.IGNORECASE):
            raise BuildError(f"remote manuscript image is forbidden: {name}")
        sections[name] = text
        words += len(text.split())
    numbering, cited = numbering_inventory(
        sections, manuscript, cover_asset=COVER_ASSET, evidence_assets=CANONICAL_PORTFOLIO_IMAGES,
    )
    unknown = cited.difference(entries)
    if unknown:
        raise BuildError("unknown manuscript citation keys: " + ", ".join(sorted(unknown)))
    frontmatter = check_frontmatter(paper, sections, numbering)
    for asset in (*numbering["assets"], COVER_ASSET, *sorted(CANONICAL_PORTFOLIO_IMAGES)):
        path = project / asset
        ordinary_descendant(manuscript, path)
        if not path.is_file() or path.stat().st_size > MAX_SOURCE_BYTES:
            raise BuildError(f"missing or unsafe manuscript figure: {path.name}")
        data = ordinary_bytes(path, MAX_SOURCE_BYTES)
        png_dimensions(data, path.name)
        hashes[asset] = hashlib.sha256(data).hexdigest()
    return {"source_hashes": hashes, "sections": len(SECTIONS), "bibliography_entries": len(entries),
            "words": words, "numbering": numbering, "cover_alt": cover_alt, "cover_doi": cover_doi,
            "frontmatter": frontmatter, "edition_date_setting": date_setting}


def command(args: list[str], *, cwd: Path | None = None, timeout: int = 30) -> str:
    result = subprocess.run(
        args,
        cwd=cwd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=timeout,
        text=True,
        encoding="utf-8",
        errors="strict",
    )
    if result.returncode:
        # Source paths and native diagnostics are local build information. Never
        # print environment values, credential-bearing argv, or report content.
        raise BuildError(f"{Path(args[0]).name} exited {result.returncode}: {result.stderr[-1200:]}")
    if len(result.stdout.encode("utf-8")) > MAX_DIAGNOSTIC_BYTES:
        raise BuildError(f"{Path(args[0]).name} output exceeded the diagnostic bound")
    return result.stdout


def git(root: Path, *args: str) -> str:
    return command(["git", "-C", str(root), *args]).strip()


def clean_commit(root: Path, expected: str | None, label: str) -> str:
    if not root.is_dir() or root.is_symlink():
        raise BuildError(f"{label} must be an ordinary Git worktree directory")
    if Path(git(root, "rev-parse", "--show-toplevel")).resolve() != root.resolve():
        raise BuildError(f"{label} must be the root of its own Git worktree")
    commit = git(root, "rev-parse", "--verify", "HEAD")
    if not COMMIT_RE.fullmatch(commit):
        raise BuildError(f"{label} HEAD is not a supported immutable commit")
    if expected is not None and commit != expected:
        raise BuildError(f"{label} commit differs from the expected source pin")
    if git(root, "status", "--porcelain", "--untracked-files=all"):
        raise BuildError(f"{label} worktree is dirty; commit or preserve the changes before rendering")
    return commit


def tracked_hashes(project: Path) -> dict[str, str]:
    names = command(["git", "-C", str(project), "ls-files", "-z"]).split("\0")
    result: dict[str, str] = {}
    for name in filter(None, names):
        path = project / name
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(project.resolve()):
            raise BuildError("tracked source contains a nonregular or escaping file")
        result[name] = sha256(path)
    return result


def tool_path(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        candidates = (Path("/opt/homebrew/bin") / name, Path("/Library/TeX/texbin") / name)
        path = next((str(p) for p in candidates if p.is_file() and os.access(p, os.X_OK)), None)
    if path is None:
        raise BuildError(f"required local rendering tool is unavailable: {name}")
    # TeX selects its format from argv[0]; resolving xelatex to xetex would
    # change behavior. Record the resolved image separately in the receipt.
    return str(Path(path).absolute())


def tool_versions() -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    for name in ("pandoc", "pandoc-crossref", "xelatex", "pdfinfo", "pdftotext", "pdftoppm", "pdfimages"):
        path = tool_path(name)
        flag = "--version" if name in ("pandoc", "pandoc-crossref", "xelatex") else "-v"
        version = subprocess.run(
            [path, flag], stdin=subprocess.DEVNULL, capture_output=True, check=False, timeout=10, text=True
        )
        if version.returncode:
            raise BuildError(f"cannot read local tool version: {name}")
        first = (version.stdout + version.stderr).splitlines()
        result[name] = {"path": path, "resolved_path": str(Path(path).resolve()), "version": first[0][:200] if first else "unreported"}
    return result


def validate_report(path: Path, source_commit: str | None = None) -> tuple[dict[str, Any], str]:
    data = read_input_bytes(path, MAX_REPORT_BYTES)
    report = parse_json(data, path.name)
    commit = report.get("source_commit") if isinstance(report, dict) else None
    if not isinstance(commit, str) or not COMMIT_RE.fullmatch(commit):
        raise BuildError("test report must be an object with an exact source_commit")
    if source_commit is not None and commit != source_commit:
        raise BuildError("test report source_commit differs from the manuscript source")
    return report, hashlib.sha256(data).hexdigest()


def evidence_appendix(path: Path, snapshot: tuple[dict[str, Any], str] | None) -> dict[str, Any] | None:
    text = "# Execution evidence\n\n"
    evidence: dict[str, Any] | None = None
    if snapshot is None:
        text += "No measured execution report was supplied to this build. No passing test count, coverage percentage, or measured latency is asserted by this derivative.\n"
    else:
        report, digest = snapshot
        text += "The following is caller-supplied execution evidence for the exact source commit used by this build. The renderer checks the source binding and records the report digest; it does not independently rerun or certify the reported commands.\n\n"
        text += f"Report SHA-256: `{digest}`.\n\n"
        text += "```json\n" + json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True, allow_nan=False) + "\n```\n"
        evidence = {"sha256": digest, "source_commit": report["source_commit"]}
    path.write_text(text, encoding="utf-8")
    return evidence


class _ResourceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.remote: list[str] = []
        self.local: list[str] = []
        self.cover_alternatives: list[str | None] = []
        self.opening_ids: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        identifier = values.get("id")
        if identifier is not None and identifier in WEB_OPENING_IDS:
            self.opening_ids.append(identifier)
        attributes = {
            "script": ("src",), "img": ("src",), "iframe": ("src",), "source": ("src",),
            "audio": ("src",), "video": ("src", "poster"), "object": ("data",), "embed": ("src",),
        }.get(tag, ())
        if tag == "link" and {"stylesheet", "icon", "preload", "modulepreload"}.intersection(
            (values.get("rel") or "").lower().split()
        ):
            attributes = ("href",)
        if tag == "base" and values.get("href"):
            self.remote.append(tag)
        for attribute in attributes:
            if resource := values.get(attribute):
                self.resource(tag, resource)
        if tag == "img" and values.get("src") == COVER_WEB_PATH:
            self.cover_alternatives.append(values.get("alt"))

    def resource(self, tag: str, resource: str) -> None:
        url = urlsplit(resource.strip())
        if url.scheme == "data":
            return
        if url.scheme or url.netloc or url.path.startswith("/"):
            self.remote.append(tag)
        elif url.path:
            self.local.append(unquote(url.path))


class _NumberedHTML(HTMLParser):
    """Read actual targets, rendered numbers, local links and image sources."""

    VOID = frozenset("area base br col embed hr img input link meta param source track wbr".split())

    def __init__(self, labels: dict[str, Any]) -> None:
        super().__init__()
        self.labels = labels
        self.targets: dict[str, list[str]] = {}
        self.captions: dict[str, list[str]] = {}
        self.links: list[tuple[str, str, list[str]]] = []
        self.images: dict[str, list[tuple[str, str]]] = {}
        self.open: list[tuple[str, str | None, list[str] | None]] = []

    def enclosing_target(self, element: str) -> str | None:
        ancestors = reversed(self.open)
        for tag, identifier, _ in ancestors:
            if tag != element:
                continue
            if identifier in self.labels:
                return identifier
            if element == "table":
                # Pandoc 3.1 places a table's target on a surrounding Div.
                return next((identifier for tag, identifier, _ in ancestors
                             if tag == "div" and identifier in self.labels
                             and identifier.startswith("tbl:")), None)
        return None

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        identifier = values.get("id")
        chunks = None
        if identifier in self.labels:
            if identifier in self.targets:
                raise BuildError(f"duplicate rendered HTML target: {identifier}")
            chunks = self.targets[identifier] = []
        if tag in ("figcaption", "caption"):
            owner = self.enclosing_target("figure" if tag == "figcaption" else "table")
            if owner:
                if owner in self.captions:
                    raise BuildError(f"duplicate rendered HTML caption: {owner}")
                chunks = self.captions[owner] = []
        if tag == "a" and values.get("href"):
            href = urlsplit(values["href"])
            fragment = unquote(href.fragment)
            if fragment in self.labels:
                if href.scheme or href.netloc or href.query:
                    raise BuildError(f"numbered HTML reference must stay in the edition: {fragment}")
                if chunks is None:
                    chunks = []
                self.links.append((unquote(href.path), fragment, chunks))
        if tag == "img" and values.get("src"):
            owner = self.enclosing_target("figure")
            if owner:
                self.images.setdefault(owner, []).append((values["src"], values.get("alt") or ""))
        if tag not in self.VOID:
            self.open.append((tag, identifier, chunks))

    def handle_endtag(self, tag):
        for index in range(len(self.open) - 1, -1, -1):
            if self.open[index][0] == tag:
                del self.open[index:]
                break

    def handle_data(self, data):
        for _, _, chunks in self.open:
            if chunks is not None:
                chunks.append(data)


def html_numbering(web: Path, numbering: dict[str, Any]) -> dict[str, str]:
    labels = numbering["labels"]
    expected = {label: data["number"] for label, data in labels.items()}
    pages = {"index.html": set(labels)}
    owners = {section: f"manuscript__{Path(section).stem}.html" for section in SECTIONS}
    for section, page in owners.items():
        pages[page] = {label for label, data in labels.items() if data["section"] == section}
    required_links = set().union(*(set(keys) for keys in numbering["references"].values()))
    for page, targets in pages.items():
        parser = _NumberedHTML(labels)
        parser.feed(ordinary_bytes(web / page, MAX_DIAGNOSTIC_BYTES).decode("utf-8"))
        if set(parser.targets) != targets:
            raise BuildError(f"numbered HTML target ownership differs in {page}")
        for label, chunks in parser.targets.items():
            kind = label.split(":", 1)[0]
            number = re.escape(expected[label])
            if kind == "eq":
                pattern = rf"(?:\\tag\{{{number}\}}|\({number}\))"
            elif kind == "sec":
                pattern = rf"^{number}(?:\s|$)"
            else:
                pattern = rf"^{NUMBERED[kind]}\s+{number}(?![\d.]+\d)\b"
            if kind in ("fig", "tbl"):
                chunks = parser.captions.get(label, [])
            if not re.search(pattern, " ".join("".join(chunks).split())):
                raise BuildError(f"numbered HTML target renders the wrong number: {label}")
        linked: set[str] = set()
        for path, label, chunks in parser.links:
            owner = owners[labels[label]["section"]]
            destination = page if not path else path.removeprefix("./")
            if destination not in (page, owner) or label not in pages[destination]:
                raise BuildError(f"numbered HTML link has the wrong destination: {label}")
            kind = label.split(":", 1)[0]
            actual = " ".join("".join(chunks).split())
            if kind in FORMALISM:
                number = f"{NUMBERED[kind]} {expected[label]}"
            else:
                number = expected[label]
            if actual.strip("()") != number:
                if kind == "sec" and actual.startswith(number + " "):
                    continue  # The table of contents links the full section title.
                raise BuildError(f"numbered HTML link renders the wrong number: {label}")
            linked.add(label)
        required = required_links if page == "index.html" else set(next(
            keys for section, keys in numbering["references"].items() if owners[section] == page
        ))
        if not required.issubset(linked):
            raise BuildError(f"numbered HTML references are missing from {page}: " + ", ".join(sorted(required - linked)))
        for label in targets:
            if "asset" not in labels[label]:
                continue
            src = "../figures/" + Path(labels[label]["asset"]).name
            if not any(actual == src and alt.strip() for actual, alt in parser.images.get(label, [])):
                raise BuildError(f"numbered HTML figure is missing its local image or alternative: {src}")
    return expected


def pdf_numbering(pdf: Path, numbering: dict[str, Any], tools: dict[str, dict[str, str]]) -> dict[str, str]:
    """Check resolved TeX labels and formalism text from the compiled PDF."""
    labels = numbering["labels"]
    aux = ordinary_bytes(pdf.parent / "_combined_manuscript.aux", MAX_DIAGNOSTIC_BYTES).decode("utf-8")
    resolved = dict(re.findall(r"\\newlabel\{([^}]+)\}\{\{([0-9.]+)\}", aux))
    text = " ".join(command([tools["pdftotext"]["path"], str(pdf), "-"]).split())
    tex = ordinary_bytes(pdf.parent / "_combined_manuscript.tex", MAX_DIAGNOSTIC_BYTES).decode("utf-8")
    checked = {}
    for label, data in labels.items():
        kind = label.split(":", 1)[0]
        number = data["number"]
        if kind in FORMALISM:
            if not re.search(rf"\\(?:label|hypertarget)\{{{re.escape(label)}\}}", tex):
                raise BuildError(f"numbered PDF formalism target is missing: {label}")
            if not re.search(rf"\b{NUMBERED[kind]}\s+{number}\s*[.(]", text):
                raise BuildError(f"numbered PDF formalism is not visible: {label}")
        elif resolved.get(label) != number:
            raise BuildError(f"compiled PDF label renders the wrong number: {label}")
        checked[label] = number
    return checked


def validate_web_edition(html: Path) -> None:
    """Check the combined and split pages' directly referenced render assets."""
    root = html.parent.parent
    for page in sorted(html.parent.glob("*.html")):
        source = ordinary_bytes(page, MAX_DIAGNOSTIC_BYTES).decode("utf-8")
        resources = _ResourceParser()
        resources.feed(source)
        if resources.remote or re.search(r"url\(\s*['\"]?(?:https?:)?//", source, re.IGNORECASE):
            raise BuildError(f"generated HTML contains remote render assets: {page.name}")
        for relative in sorted(set(resources.local)):
            # The renderer uses ../figures for the published manuscript figures.
            target = Path(os.path.normpath(page.parent / relative))
            ordinary_descendant(root, target)
            if not target.is_file():
                raise BuildError(f"generated HTML references a missing local render asset: {page.name}: {target.name}")
        if page == html and "CallSigner" not in source:
            raise BuildError("generated HTML does not contain the manuscript title")


def validate_derivatives(pdf: Path, html: Path, tools: dict[str, dict[str, str]]) -> dict[str, Any]:
    if not pdf.is_file() or pdf.stat().st_size < 1000 or not html.is_file():
        raise BuildError("renderer did not produce nonempty PDF and HTML artifacts")
    with pdf.open("rb") as handle:
        handle.seek(max(0, pdf.stat().st_size - 4096))
        if b"%%EOF" not in handle.read():
            raise BuildError("rendered PDF has no final EOF marker")
    info = command([tools["pdfinfo"]["path"], str(pdf)])
    match = re.search(r"^Pages:\s+(\d+)\s*$", info, flags=re.MULTILINE)
    if match is None or not 2 <= int(match[1]) <= 80:
        raise BuildError("rendered PDF has an unexpected page count")
    xml = command([tools["pdftotext"]["path"], "-bbox-layout", str(pdf), "-"])
    try:
        pages = ET.fromstring(xml).findall(".//{*}page")
    except ET.ParseError as exc:
        raise BuildError("PDF text geometry could not be parsed") from exc
    if len(pages) != int(match[1]):
        raise BuildError("PDF metadata and text geometry page counts differ")
    words = 0
    for page in pages:
        width, height = float(page.get("width", "nan")), float(page.get("height", "nan"))
        page_words = page.findall(".//{*}word")
        if not page_words or not math.isfinite(width) or not math.isfinite(height):
            raise BuildError("PDF has an empty or invalid geometry page")
        for word in page_words:
            x0, y0, x1, y1 = (float(word.get(k, "nan")) for k in ("xMin", "yMin", "xMax", "yMax"))
            if not (0 <= x0 <= x1 <= width and 0 <= y0 <= y1 <= height):
                raise BuildError("PDF text extends outside its page bounds")
        words += len(page_words)
    validate_web_edition(html)
    return {"pages": len(pages), "words_checked": words, "out_of_page_words": 0, "remote_html_assets": 0}


def validate_opening(
    root: Path, pdf: Path, html: Path, preflight: dict[str, Any], tools: dict[str, dict[str, str]]
) -> dict[str, Any]:
    """Verify the native cover, two full plates and following contents."""
    web_cover = ordinary_bytes(html.parent / COVER_WEB_PATH, MAX_SOURCE_BYTES)
    parser = _ResourceParser()
    web = ordinary_bytes(html, MAX_DIAGNOSTIC_BYTES).decode("utf-8")
    parser.feed(web)
    marker = cover_doi_html(preflight["cover_doi"])
    if web.count(marker + "\n" + COVER_WEB_MARKER) != 1:
        raise BuildError("HTML cover DOI differs from publication metadata")
    edition_date = preflight["edition_date"]["value"]
    if web.count('id="paper-edition-date"') != 1 or cover_date_html(edition_date) + "\n" + marker not in web:
        raise BuildError("HTML cover date differs from the bound edition date")
    if web.count(cover_example_html(preflight["cover_example"])) != 1:
        raise BuildError("HTML cover example differs from its heading index entry")
    page_one = command([tools["pdftotext"]["path"], "-f", "1", "-l", "1", str(pdf), "-"])
    page_one_text = " ".join(page_one.split())
    if "DOI: " + preflight["cover_doi"]["label"] not in page_one_text:
        raise BuildError("PDF cover DOI differs from publication metadata")
    if edition_date not in page_one_text.split():
        raise BuildError("PDF cover date differs from the bound edition date")
    if (
        hashlib.sha256(web_cover).hexdigest() != preflight["source_hashes"][COVER_ASSET]
        or parser.cover_alternatives != [preflight["cover_alt"]]
    ):
        raise BuildError("HTML cover must contain the source artwork and its exact alternative text")
    if parser.opening_ids != list(WEB_OPENING_IDS):
        raise BuildError("HTML cover, graphical plates and contents must appear in their declared order")
    plates = preflight["frontmatter"]
    final_plate_page = 1 + len(plates)
    listing = command([tools["pdfimages"]["path"], "-f", "1", "-l", str(final_plate_page), "-list", str(pdf)])
    images = {
        (int(page), int(width), int(height))
        for page, width, height in re.findall(r"(?m)^\s*(\d+)\s+\d+\s+image\s+(\d+)\s+(\d+)\s", listing)
    }
    for page, name in enumerate((COVER_ASSET, *(plate["asset"] for plate in plates)), 1):
        path = root / name
        dimensions = png_dimensions(ordinary_bytes(path, MAX_SOURCE_BYTES), path.name)
        if (page, *dimensions) not in images:
            raise BuildError(f"PDF opening page {page} is missing its planned image: {path.name}")
    numbers = {}
    for page, plate in enumerate(plates, 2):
        raw = command([tools["pdftotext"]["path"], "-f", str(page), "-l", str(page), str(pdf), "-"])
        text = " ".join(raw.split())
        if plate["heading"] not in text or not re.search(rf"\bFigure\s+{plate['number']}\s*:", text):
            raise BuildError(f"{plate['label']} heading and numbered caption must appear on PDF page {page}")
        numbers[plate["label"]] = page
    toc_page = str(final_plate_page + 1)
    toc = command([tools["pdftotext"]["path"], "-f", toc_page, "-l", toc_page, str(pdf), "-"])
    if not toc.lstrip().startswith("Contents\n"):
        raise BuildError(f"PDF table of contents must open on page {toc_page}")
    return {
        "cover_pdf_page": 1,
        "cover_doi": preflight["cover_doi"],
        "edition_date": edition_date,
        "cover_example": preflight["cover_example"],
        "graphical_abstract_pdf_page": numbers[GRAPHICAL_ABSTRACT_LABEL],
        "frontmatter_pdf_pages": numbers,
        "table_of_contents_pdf_page": int(toc_page),
        "html_cover_alternative": True,
        "html_opening_order": parser.opening_ids,
    }


def style_native_css(source: str) -> str:
    """Apply the publication palette to the template's embedded styles."""
    def palette(match: re.Match) -> str:
        digits = match[0][1:]
        if len(digits) == 3:
            digits = "".join(channel * 2 for channel in digits)
        red, green, blue = (int(digits[i:i + 2], 16) for i in (0, 2, 4))
        if red > max(green, blue) + 32 and abs(green - blue) < 32:
            return match[0]  # Retain the template's existing red emphasis.
        shade = round((2126 * red + 7152 * green + 722 * blue) / 10000)
        return "#" + f"{shade:02x}" * 3

    def declaration(match: re.Match) -> str:
        value = re.sub(r"(?<![\w-])#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![\w-])", palette, match["value"])
        return match["key"] + value

    def recolor(style: re.Match) -> str:
        return re.sub(r"(?P<key>\b[a-z-]+:\s*)(?P<value>[^;{}]+)(?=;|})", declaration, style[0])

    return re.sub(r"<style(?:\s[^>]*)?>.*?</style>", recolor, source, flags=re.S)


def style_web_edition(
    web: Path, cover_doi: dict[str, str | None] | None = None, example: dict[str, str] | None = None,
    *, edition_date: str | None = None,
) -> int:
    """Apply project presentation after native rendering and before export hashing."""
    pages = sorted(web.glob("*.html"))
    for path in pages:
        source = ordinary_bytes(path, MAX_DIAGNOSTIC_BYTES).decode("utf-8")
        # Older Pandoc HTML templates add this tag before the local MathJax loader.
        source = source.replace(PANDOC_LEGACY_POLYFILL, "")
        if source.count("</head>") != 1 or 'id="callsigner-presentation"' in source:
            raise BuildError(f"cannot locate the unique HTML presentation insertion point in {path.name}")
        literal_prefix = f'dynamicPrefix: "{OFFLINE_CHTML_DYNAMIC_PATH}"'
        if source.count(literal_prefix) != 1:
            raise BuildError(f"cannot locate the unique offline MathJax dynamic font path in {path.name}")
        # MathJax resolves relative component URLs from its loader directory.
        # Resolve the bundled font path from the reading page before startup.
        page_prefix = f'dynamicPrefix: new URL("{OFFLINE_CHTML_DYNAMIC_PATH}", document.baseURI).href'
        source = source.replace(literal_prefix, page_prefix, 1)
        source = style_native_css(source)
        head = WEB_PRESENTATION
        if path.name == "index.html" and cover_doi is not None:
            if source.count(COVER_WEB_MARKER) != 1 or 'id="paper-doi"' in source:
                raise BuildError("cannot locate the unique HTML cover DOI insertion point")
            lead, marker, tail = source.partition(COVER_WEB_MARKER)
            if example is not None:
                cover, closing, remainder = tail.partition("</div>")
                if not closing:
                    raise BuildError("HTML cover is missing its closing element")
                tail = cover + closing + "\n" + cover_example_html(example) + remainder
            cover_metadata = cover_doi_html(cover_doi) + "\n"
            if edition_date is not None:
                if 'id="paper-edition-date"' in source:
                    raise BuildError("HTML cover already has an edition date marker")
                cover_metadata = cover_date_html(edition_date) + "\n" + cover_metadata
            source = lead + cover_metadata + marker + tail
            if cover_doi["name"] is not None:
                head += f'\n<meta name="citation_doi" content="{escape(cover_doi["name"])}">'
        path.write_text(source.replace("</head>", head + "\n</head>", 1), encoding="utf-8")
    return len(pages)


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, prefix=".receipt-", delete=False) as handle:
        temporary = Path(handle.name)
        json.dump(value, handle, ensure_ascii=True, sort_keys=True, indent=2, allow_nan=False)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def resolve_output(project: Path, selected: Path, template: Path | None = None) -> Path:
    """Resolve aliases before refusing paths that overlap either source tree."""
    source = project.resolve()
    expanded = selected.expanduser()
    output = (source / expanded).resolve() if not expanded.is_absolute() else expanded.resolve()
    if output == source or output in source.parents or output.is_relative_to(source / "manuscript"):
        raise BuildError("output must not replace or contain manuscript source")
    if template is not None:
        template_source = template.resolve()
        if output == template_source or output in template_source.parents or output.is_relative_to(template_source):
            raise BuildError("output must not overlap the pinned template source tree")
    return output


def check_native_context(environment: dict[str, str]) -> None:
    """Do not impersonate the separate native-public acceptance producer."""
    if any(environment.get(name) for name in NATIVE_ORIGIN_KEYS):
        raise BuildError("native-origin environment requires actual template custody; this is an ordinary manuscript build")


def ordinary_bytes(path: Path, maximum: int) -> bytes:
    """Read a bounded ordinary file without following a final symlink or FIFO."""
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    descriptor = os.open(path, flags)
    try:
        info = os.fstat(descriptor)
        if not stat.S_ISREG(info.st_mode) or info.st_size > maximum:
            raise BuildError(f"dependency input is not a bounded ordinary file: {path.name}")
        with os.fdopen(descriptor, "rb", closefd=False) as handle:
            data = handle.read(maximum + 1)
        if len(data) > maximum or len(data) != info.st_size:
            raise BuildError(f"dependency input changed or exceeded its bound: {path.name}")
        return data
    finally:
        os.close(descriptor)


def independent_copy(source: Path, destination: Path, maximum: int) -> str:
    data = ordinary_bytes(source, maximum)
    if destination.exists() or destination.is_symlink():
        if destination.is_symlink() or not destination.is_file() or ordinary_bytes(destination, maximum) != data:
            raise BuildError(f"existing staged dependency differs; preserved: {destination.name}")
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        with destination.open("xb") as handle:
            handle.write(data)
    if destination.stat().st_nlink != 1:
        raise BuildError("staged input must be an independent file")
    return hashlib.sha256(data).hexdigest()


def ordinary_descendant(root: Path, path: Path) -> None:
    try:
        relative = path.absolute().relative_to(root.absolute())
    except ValueError as exc:
        raise BuildError("staging path escapes its selected root") from exc
    if ".." in relative.parts:
        raise BuildError("staging path escapes its selected root")
    if root.is_symlink() or any((root / Path(*relative.parts[:i])).is_symlink() for i in range(1, len(relative.parts) + 1)):
        raise BuildError("staging and dependency paths must not contain symlink aliases")


def require_ignored(template: Path, path: Path) -> None:
    ordinary_descendant(template, path)
    check = subprocess.run(
        ["git", "-C", str(template), "check-ignore", "--quiet", str(path)],
        stdin=subprocess.DEVNULL, check=False,
    )
    if check.returncode:
        raise BuildError("template staging/dependency destination must be explicitly Git-ignored")


def prepare_project(project: Path, template: Path, source_hashes: dict[str, str]) -> Path:
    parent = template / "projects" / "working"
    require_ignored(template, parent / f"{PROJECT_NAME}-stage")
    parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=f"{PROJECT_NAME}-", dir=parent))
    for name, digest in source_hashes.items():
        target = stage / name
        if independent_copy(project / name, target, MAX_SOURCE_BYTES) != digest:
            raise BuildError(f"manuscript source changed before staging: {name}")
    return stage


def prepare_assets(template: Path, assets_from: Path | None) -> dict[str, Any]:
    """Copy only the two offline runtime packages; never install or download."""
    declarations = load_json(template / "package.json", 1024 * 1024)
    lock_path = template / "package-lock.json"
    lock_bytes = read_input_bytes(lock_path, MAX_ASSET_BYTES)
    lock = parse_json(lock_bytes, lock_path.name)
    source_root = assets_from.expanduser().absolute() if assets_from is not None else template
    if not source_root.is_dir() or source_root.is_symlink():
        raise BuildError("--assets-from must name an ordinary read-only template checkout")
    if assets_from is not None:
        origin = git(source_root, "remote", "get-url", "origin").removesuffix(".git").rstrip("/")
        if origin not in ("https://github.com/docxology/template", "git@github.com:docxology/template"):
            raise BuildError("offline asset source must identify docxology/template")
    rows: list[tuple[str, str]] = []
    total = 0
    for name, version in OFFLINE_PACKAGES.items():
        declared = declarations.get("dependencies", {}).get(name) or declarations.get("devDependencies", {}).get(name)
        pinned = lock.get("packages", {}).get(f"node_modules/{name}", {})
        if declared != version or pinned.get("version") != version or not str(pinned.get("integrity", "")).startswith("sha512-"):
            raise BuildError("pinned template does not declare the supported exact offline MathJax closure")
        source = source_root / "node_modules" / name
        ordinary_descendant(source_root, source)
        if not source.is_dir():
            raise BuildError("offline MathJax packages are missing; supply --assets-from with an existing local checkout")
        metadata = load_json(source / "package.json", 1024 * 1024)
        if metadata.get("name") != name or metadata.get("version") != version:
            raise BuildError("installed offline package identity differs from the pinned declaration")
        files = sorted(source.rglob("*")) if name == "mathjax" else [
            *sorted((source / "chtml").rglob("*")), source / "chtml.js", source / "package.json"
        ]
        target = template / "node_modules" / name
        require_ignored(template, target)
        for item in files:
            ordinary_descendant(source_root, item)
            if item.is_symlink():
                raise BuildError("offline package source contains a symlink")
            if item.is_dir():
                continue
            size = item.stat().st_size
            if total + size > MAX_ASSET_TOTAL or len(rows) + 1 > MAX_ASSET_FILES:
                raise BuildError("offline package closure exceeds the bounded build allowance")
            relative = item.relative_to(source)
            ordinary_descendant(template, target / relative)
            digest = independent_copy(item, target / relative, MAX_ASSET_BYTES)
            total += size
            rows.append((f"{name}/{relative.as_posix()}", digest))
    return {
        "packages": OFFLINE_PACKAGES, "files": len(rows), "bytes": total,
        "source": str(source_root), "closure_sha256": offline_closure_digest(rows),
        "package_lock_sha256": hashlib.sha256(lock_bytes).hexdigest(),
    }


def offline_closure_digest(rows: list[tuple[str, str]]) -> str:
    combined = hashlib.sha256()
    for name, digest in sorted(rows):
        combined.update(f"{name}\0{digest}\n".encode("utf-8"))
    return combined.hexdigest()


def verify_offline_assets(web: Path, expected: dict[str, Any]) -> str:
    """Bind the exported MathJax files and manifest to the staged package bytes."""
    root = web / MATHJAX_WEB_PATH
    manifest = root / "asset-manifest.json"
    ordinary_descendant(web, manifest)
    manifest_bytes = read_input_bytes(manifest, MAX_ASSET_BYTES)
    data = parse_json(manifest_bytes, manifest.name)
    if (not isinstance(data, dict) or data.get("schema_version") != "template-local-mathjax-assets-v1"
            or data.get("package_lock_sha256") != expected["package_lock_sha256"]
            or data.get("packages") != expected["packages"]):
        raise BuildError("exported MathJax manifest differs from staged package identities")
    files = data.get("files")
    if not isinstance(files, list) or not 0 < len(files) == expected["files"] <= MAX_ASSET_FILES:
        raise BuildError("exported MathJax manifest has an unexpected file count")
    paths: set[Path] = set()
    rows = []
    total = 0
    for entry in files:
        if (not isinstance(entry, dict) or set(entry) != {"package", "path", "sha256"}
                or not isinstance(entry["package"], str) or entry["package"] not in MATHJAX_WEB_PACKAGES
                or not isinstance(entry["path"], str)):
            raise BuildError("invalid exported MathJax manifest entry")
        name = entry["package"]
        relative = Path(entry["path"])
        prefix = Path(MATHJAX_WEB_PATH) / MATHJAX_WEB_PACKAGES[name]
        if (relative.as_posix() != entry["path"] or not relative.is_relative_to(prefix)
                or relative == prefix or relative in paths):
            raise BuildError("exported MathJax manifest path is duplicated or outside its package")
        path = web / relative
        ordinary_descendant(web, path)
        content = read_input_bytes(path, MAX_ASSET_BYTES)
        digest = hashlib.sha256(content).hexdigest()
        if digest != entry["sha256"]:
            raise BuildError(f"exported MathJax asset differs from the manifest: {relative}")
        total += len(content)
        if total > MAX_ASSET_TOTAL:
            raise BuildError("exported MathJax assets exceed the bounded build allowance")
        paths.add(relative)
        rows.append((f"{name}/{relative.relative_to(prefix).as_posix()}", digest))
    if total != expected["bytes"] or offline_closure_digest(rows) != expected["closure_sha256"]:
        raise BuildError("exported MathJax assets differ from the staged closure")
    for path in root.rglob("*"):
        ordinary_descendant(root, path)
        if not path.is_dir() and path != manifest and path.relative_to(web) not in paths:
            raise BuildError(f"exported MathJax directory contains an unlisted asset: {path.name}")
    return hashlib.sha256(manifest_bytes).hexdigest()


def export_derivatives(stage: Path, output: Path, pdf: Path) -> tuple[Path, Path]:
    """Copy final editions and their consumed manuscript, excluding raw logs."""
    for folder in ("manuscript", "output/figures", "output/web", "output/reports"):
        source = stage / folder
        if not source.exists():
            continue
        for path in sorted(source.rglob("*")):
            ordinary_descendant(stage, path)
            if path.is_dir():
                continue
            independent_copy(path, output / path.relative_to(stage), MAX_ASSET_BYTES)
    final_pdf = output / pdf.relative_to(stage)
    independent_copy(pdf, final_pdf, MAX_DIAGNOSTIC_BYTES)
    return final_pdf, output / "output/web/index.html"


def exported_artifacts(output: Path) -> dict[str, dict[str, Any]]:
    """Bind every exported regular file, apart from the receipt being written."""
    if output.is_symlink() or not output.is_dir():
        raise BuildError("export root must be an ordinary directory")
    root = output.resolve()
    result: dict[str, dict[str, Any]] = {}
    for path in sorted(output.rglob("*")):
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise BuildError("exported artifact escapes the output tree")
        if path.is_dir():
            continue
        info = path.stat()
        if not stat.S_ISREG(info.st_mode):
            raise BuildError("exported artifact must be an ordinary file")
        relative = path.relative_to(output).as_posix()
        if relative == "render-receipt.json":
            continue
        result[relative] = {"sha256": sha256(path), "bytes": info.st_size}
    return result


def build(args: argparse.Namespace, project: Path) -> Path:
    utc_day = datetime.now(timezone.utc).date()
    preflight = check_sources(project)
    edition_date = resolve_edition_date(preflight["edition_date_setting"], args.edition_date, utc_day)
    preflight["edition_date"] = edition_date
    check_native_context(dict(os.environ))
    source_commit = clean_commit(project, args.source_commit, "CallSigner")
    source_hashes = tracked_hashes(project)
    template = args.template.expanduser().absolute()
    template_commit = clean_commit(template, args.template_commit, "template")
    if git(template, "remote", "get-url", "origin").removesuffix(".git").rstrip("/") not in (
        "https://github.com/docxology/template", "git@github.com:docxology/template"
    ):
        raise BuildError("template origin does not identify docxology/template")
    output = resolve_output(project, args.output, template)
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise BuildError("output directory must be new or empty; preserve prior builds")
    if output.is_relative_to(project):
        check = subprocess.run(["git", "-C", str(project), "check-ignore", "--quiet", str(output)], stdin=subprocess.DEVNULL, check=False)
        if check.returncode:
            raise BuildError("in-repository output directory must be ignored")
    report_path = args.test_report.expanduser().absolute() if args.test_report else None
    report_snapshot = validate_report(report_path, source_commit) if report_path is not None else None
    tools = tool_versions()
    output.mkdir(parents=True, exist_ok=True)
    stage = prepare_project(project, template, preflight["source_hashes"])
    print(json.dumps({"state": "staged", "directory": str(stage)}), flush=True)
    assets = prepare_assets(template, args.assets_from)
    manuscript = stage / "manuscript"
    staged_hashes = dict(preflight["source_hashes"])
    if preflight["edition_date_setting"] == "auto":
        staged_config = manuscript / "config.yaml"
        metadata = load_json(staged_config, MAX_SOURCE_BYTES)
        metadata["paper"]["date"] = edition_date["value"]
        atomic_json(staged_config, metadata)
        staged_hashes["manuscript/config.yaml"] = sha256(staged_config)
    appendix = manuscript / "08_execution_evidence.md"
    report_evidence = evidence_appendix(appendix, report_snapshot)
    staged_hashes["manuscript/08_execution_evidence.md"] = sha256(appendix)
    for name in preflight["numbering"]["assets"]:
        staged_figure = stage / "output/figures" / Path(name).name
        digest = independent_copy(stage / name, staged_figure, MAX_SOURCE_BYTES)
        if digest != staged_hashes[name]:
            raise BuildError(f"figure input changed during staging: {name}")
        staged_hashes[staged_figure.relative_to(stage).as_posix()] = digest
    sections = [manuscript / name for name in SECTIONS[:-1]]
    sections += [appendix, manuscript / SECTIONS[-1]]
    # Select the reviewed source package before any template import. Template
    # and TeX are trusted build inputs; the surrounding runner denies network.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(template))
    for key in ("GH_TOKEN", "GITHUB_TOKEN", "OPENAI_API_KEY", "ANTHROPIC_API_KEY", "AWS_SECRET_ACCESS_KEY"):
        os.environ.pop(key, None)
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    os.environ["SOURCE_DATE_EPOCH"] = git(project, "show", "-s", "--format=%ct", source_commit)
    try:
        rendering = importlib.import_module("infrastructure.rendering")
    except ImportError as exc:
        raise BuildError("template rendering dependencies are unavailable in this interpreter") from exc
    if not Path(rendering.__file__).resolve().is_relative_to(template.resolve()):
        raise BuildError("template import resolved outside the selected worktree")
    config = rendering.RenderingConfig(
        manuscript_dir=str(manuscript), figures_dir=str(stage / "output/figures"),
        output_dir=str(stage / "output"), pdf_dir=str(stage / "output/pdf"), web_dir=str(stage / "output/web"),
        slides_dir=str(stage / "output/slides"), template_dir=str(template / "infrastructure/rendering/templates"),
        latex_compiler=tools["xelatex"]["path"], pandoc_path=tools["pandoc"]["path"],
        enable_pdf=True, enable_html=True, enable_slides=False, web_asset_mode="local",
    )
    previous_cwd = Path.cwd()
    try:
        os.chdir(template)
        manager = rendering.RenderManager(config, manuscript_dir=manuscript, figures_dir=stage / "output/figures")
        pdf = manager.render_combined_pdf(sections, manuscript, project_name=PROJECT_NAME)
        html = manager.render_combined_web(sections, manuscript, project_name=PROJECT_NAME)
    finally:
        os.chdir(previous_cwd)
    heading_index = load_json(project / HEADING_INDEX, MAX_SOURCE_BYTES)
    preflight["cover_example"] = cover_example(heading_index)
    styled_pages = style_web_edition(
        html.parent, preflight["cover_doi"], preflight["cover_example"], edition_date=edition_date["value"],
    )
    from infrastructure.rendering.latex_log_quality import collect_latex_log_findings
    findings = collect_latex_log_findings(list((stage / "output/pdf").glob("*.log")))
    if findings:
        kinds = sorted({finding.kind for finding in findings})
        raise BuildError("LaTeX quality gate failed: " + ", ".join(kinds))
    checks = validate_derivatives(pdf, html, tools)
    heading_tools = runpy.run_path(str(project / "scripts/section_callsigns.py"))
    try:
        checks["heading_callsigns"] = heading_tools["publish_web_index"](project, html.parent)
    except (OSError, ValueError) as exc:
        raise BuildError(f"cannot publish the manuscript heading index: {exc}") from exc
    checks["web_presentation_pages"] = styled_pages
    checks["opening"] = validate_opening(stage, pdf, html, preflight, tools)
    numbering = preflight["numbering"]
    if numbering["labels"]:
        pdf_numbers = pdf_numbering(pdf, numbering, tools)
        html_numbers = html_numbering(html.parent, numbering)
        if pdf_numbers != html_numbers:
            raise BuildError("PDF and HTML numbering differs")
        checks["numbering"] = {"labels": pdf_numbers, "combined_html": True, "split_html": True}
    for name, digest in staged_hashes.items():
        if sha256(stage / name) != digest:
            raise BuildError("staged manuscript changed during rendering")
    pdf, html = export_derivatives(stage, output, pdf)
    validate_derivatives(pdf, html, tools)
    assets["web_manifest_sha256"] = verify_offline_assets(html.parent, assets)
    validate_opening(output, pdf, html, preflight, tools)
    if numbering["labels"] and html_numbering(html.parent, numbering) != pdf_numbers:
        raise BuildError("exported HTML numbering differs from the verified PDF")
    if args.raster:
        raster = output / "raster"
        raster.mkdir()
        command([tools["pdftoppm"]["path"], "-r", "100", "-png", str(pdf), str(raster / "page")], timeout=120)
        rasters = sorted(raster.glob("page-*.png"))
        if len(rasters) != checks["pages"]:
            raise BuildError("raster count differs from the verified PDF page count")
    else:
        rasters = []
    if clean_commit(project, source_commit, "CallSigner") != source_commit or tracked_hashes(project) != source_hashes:
        raise BuildError("CallSigner source changed during rendering")
    clean_commit(template, template_commit, "template")
    if report_path is not None and report_evidence is not None:
        final_report = read_input_bytes(report_path, MAX_REPORT_BYTES)
        if hashlib.sha256(final_report).hexdigest() != report_evidence["sha256"]:
            raise BuildError("test report changed during rendering")
    artifacts = exported_artifacts(output)
    dependencies = {}
    for distribution in ("PyYAML", "Pillow", "matplotlib", "pypandoc"):
        try:
            dependencies[distribution] = importlib.metadata.version(distribution)
        except importlib.metadata.PackageNotFoundError:
            dependencies[distribution] = None
    receipt = {
        "format": "callsigner-manuscript-build-v1", "checked_at": datetime.now(timezone.utc).isoformat(),
        "source_commit": source_commit, "source_hashes": source_hashes,
        "edition_date": edition_date,
        "template": {"repository": "https://github.com/docxology/template", "commit": template_commit, "clean": True},
        "staging": {"directory": str(stage), "source_hashes": staged_hashes, "preserved": True},
        "offline_assets": assets,
        "runtime": {"python": sys.version.split()[0], "executable": sys.executable, "dependencies": dependencies},
        "tools": tools, "preflight": preflight, "test_report": report_evidence,
        "checks": checks, "source_unchanged": True,
        "artifacts": artifacts,
        "visual_review": "not performed by this producer; inspect every raster before delivery",
        "network_boundary": "requires an external offline runner; this script is not a network sandbox",
    }
    destination = output / "render-receipt.json"
    atomic_json(destination, receipt)
    return destination


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", type=Path, help="clean pinned docxology/template worktree")
    parser.add_argument("--template-commit", help="expected full template commit; required to render")
    parser.add_argument("--source-commit", help="optional expected full CallSigner commit")
    parser.add_argument("--edition-date", help="replay an automatic edition date (YYYY-MM-DD, default UTC render day)")
    parser.add_argument("--assets-from", type=Path, help="read-only local template checkout holding exact offline MathJax packages")
    parser.add_argument("--output", type=Path, default=Path("build/manuscript"))
    parser.add_argument("--test-report", type=Path, help="bounded caller evidence JSON bound by source_commit")
    parser.add_argument("--raster", action="store_true", help="write every page as a PNG for visual review")
    parser.add_argument("--check", action="store_true", help="pure source preflight; no template import or native tools")
    args = parser.parse_args(argv)
    project = Path(__file__).resolve().parents[1]
    try:
        if args.check:
            if args.edition_date is not None:
                raise BuildError("--edition-date is available when rendering")
            result = check_sources(project)
            if args.test_report:
                validate_report(args.test_report, args.source_commit)
            print(json.dumps({"status": "passed", **result}, sort_keys=True))
            return 0
        if args.template is None or not COMMIT_RE.fullmatch(args.template_commit or ""):
            raise BuildError("rendering requires --template and a full --template-commit pin")
        if args.source_commit is not None and not COMMIT_RE.fullmatch(args.source_commit):
            raise BuildError("--source-commit must be a full lowercase commit")
        receipt = build(args, project)
        print(json.dumps({"status": "rendered-and-checked", "receipt": str(receipt)}))
        return 0
    except Exception as exc:  # CLI boundary: third-party renderer failures must remain nonzero and explicit.
        print(f"CallSigner manuscript build refused: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
