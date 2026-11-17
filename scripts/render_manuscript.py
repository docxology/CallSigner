#!/usr/bin/env python3
"""Build a source-bound methods paper using a separately pinned template.

The --check path uses only the standard library and never imports template code.
Native rendering is intended to run inside GitVault's bounded offline test runner.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import importlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from typing import Any
import xml.etree.ElementTree as ET


SECTIONS = (
    "00_abstract.md",
    "01_scope.md",
    "02_model.md",
    "03_codec.md",
    "04_registry.md",
    "05_security.md",
    "06_evaluation.md",
    "07_discussion.md",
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
MAX_ASSET_BYTES = 8 * 1024 * 1024
MAX_ASSET_TOTAL = 96 * 1024 * 1024
MAX_ASSET_FILES = 20_000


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


def load_json(path: Path, maximum: int) -> Any:
    if not path.is_file() or path.is_symlink() or path.stat().st_size > maximum:
        raise BuildError(f"input must be a bounded ordinary file: {path.name}")
    try:
        return json.loads(
            path.read_bytes().decode("utf-8"),
            object_pairs_hook=_object,
            parse_constant=_nonfinite,
            parse_float=_float,
        )
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise BuildError(f"invalid JSON input: {path.name}") from exc


def check_sources(project: Path) -> dict[str, Any]:
    """Validate manuscript inputs without loading template or invoking tools."""
    manuscript = project / "manuscript"
    required = (*SECTIONS, "config.yaml", "preamble.md", "references.bib")
    hashes: dict[str, str] = {}
    for name in required:
        path = manuscript / name
        if not path.is_file() or path.is_symlink() or path.stat().st_size > MAX_SOURCE_BYTES:
            raise BuildError(f"missing or unsafe manuscript source: {name}")
        hashes[f"manuscript/{name}"] = sha256(path)
    config = load_json(manuscript / "config.yaml", MAX_SOURCE_BYTES)
    if not isinstance(config, dict):
        raise BuildError("manuscript config must be a JSON object (valid YAML)")
    paper = config.get("paper")
    if not isinstance(paper, dict) or not isinstance(paper.get("title"), str) or not paper["title"].strip():
        raise BuildError("manuscript config needs a nonempty paper.title")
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
    bibliography = (manuscript / "references.bib").read_text(encoding="utf-8")
    entries = re.findall(r"@\w+\s*\{\s*([A-Za-z][\w:-]*)\s*,", bibliography)
    if not entries or len(set(entries)) != len(entries):
        raise BuildError("bibliography needs nonduplicate entry keys")
    cited: set[str] = set()
    words = 0
    for name in SECTIONS:
        text = (manuscript / name).read_text(encoding="utf-8")
        if not text.strip() or not text.startswith("# "):
            raise BuildError(f"manuscript section needs a leading heading: {name}")
        if re.search(r"\{\{[^}]+\}\}|\[\[(?:FIG|TABLE|EQ|SEC):|\b(?:TODO|TBD)\b", text):
            raise BuildError(f"unresolved manuscript token: {name}")
        if re.search(r"!\[[^\]]*\]\(\s*(?:https?:)?//", text, flags=re.IGNORECASE):
            raise BuildError(f"remote manuscript image is forbidden: {name}")
        cited.update(re.findall(r"(?<![\w@])@([A-Za-z][\w:-]*)", text))
        words += len(text.split())
    unknown = cited.difference(entries)
    if unknown:
        raise BuildError("unknown manuscript citation keys: " + ", ".join(sorted(unknown)))
    return {"source_hashes": hashes, "sections": len(SECTIONS), "bibliography_entries": len(entries), "words": words}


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
    for name in ("pandoc", "xelatex", "pdfinfo", "pdftotext", "pdftoppm"):
        path = tool_path(name)
        flag = "--version" if name in ("pandoc", "xelatex") else "-v"
        version = subprocess.run(
            [path, flag], stdin=subprocess.DEVNULL, capture_output=True, check=False, timeout=10, text=True
        )
        if version.returncode:
            raise BuildError(f"cannot read local tool version: {name}")
        first = (version.stdout + version.stderr).splitlines()
        result[name] = {"path": path, "resolved_path": str(Path(path).resolve()), "version": first[0][:200] if first else "unreported"}
    return result


def validate_report(path: Path, source_commit: str | None = None) -> dict[str, Any]:
    report = load_json(path, MAX_REPORT_BYTES)
    if not isinstance(report, dict) or not COMMIT_RE.fullmatch(str(report.get("source_commit", ""))):
        raise BuildError("test report must be an object with an exact source_commit")
    if source_commit is not None and report["source_commit"] != source_commit:
        raise BuildError("test report source_commit differs from the manuscript source")
    return report


def evidence_appendix(path: Path, report_path: Path | None, source_commit: str) -> dict[str, Any] | None:
    text = "# Execution evidence\n\n"
    evidence: dict[str, Any] | None = None
    if report_path is None:
        text += "No measured execution report was supplied to this build. No passing test count, coverage percentage, or measured latency is asserted by this derivative.\n"
    else:
        report = validate_report(report_path, source_commit)
        digest = sha256(report_path)
        text += "The following is caller-supplied execution evidence for the exact source commit used by this build. The renderer checks the source binding and records the report digest; it does not independently rerun or certify the reported commands.\n\n"
        text += f"Report SHA-256: `{digest}`.\n\n"
        text += "```json\n" + json.dumps(report, ensure_ascii=True, indent=2, sort_keys=True, allow_nan=False) + "\n```\n"
        evidence = {"sha256": digest, "source_commit": source_commit}
    path.write_text(text, encoding="utf-8")
    return evidence


class _ResourceParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.remote: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        resource = values.get("src") if tag in ("script", "img", "iframe", "source") else None
        if tag == "link" and "stylesheet" in (values.get("rel") or "").lower().split():
            resource = values.get("href")
        if resource and re.match(r"(?:https?:)?//", resource, flags=re.IGNORECASE):
            self.remote.append(tag)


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
    html_text = html.read_text(encoding="utf-8")
    resources = _ResourceParser()
    resources.feed(html_text)
    if resources.remote or re.search(r"url\(\s*['\"]?(?:https?:)?//", html_text, re.IGNORECASE):
        raise BuildError("generated HTML contains remote render assets")
    if "CallSigner" not in html_text:
        raise BuildError("generated HTML does not contain the manuscript title")
    return {"pages": len(pages), "words_checked": words, "out_of_page_words": 0, "remote_html_assets": 0}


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
    require_ignored(template, parent / "callsigner-m0-probe")
    parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix="callsigner-m0-", dir=parent))
    for name, digest in source_hashes.items():
        target = stage / name
        if independent_copy(project / name, target, MAX_SOURCE_BYTES) != digest:
            raise BuildError(f"manuscript source changed before staging: {name}")
    return stage


def prepare_assets(template: Path, assets_from: Path | None) -> dict[str, Any]:
    """Copy only the two offline runtime packages; never install or download."""
    declarations = load_json(template / "package.json", 1024 * 1024)
    lock = load_json(template / "package-lock.json", 8 * 1024 * 1024)
    source_root = assets_from.expanduser().resolve() if assets_from is not None else template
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
    combined = hashlib.sha256()
    for name, digest in sorted(rows):
        combined.update(f"{name}\0{digest}\n".encode("utf-8"))
    return {
        "packages": OFFLINE_PACKAGES, "files": len(rows), "bytes": total,
        "source": str(source_root), "closure_sha256": combined.hexdigest(),
        "package_lock_sha256": sha256(template / "package-lock.json"),
    }


def export_derivatives(stage: Path, output: Path, pdf: Path) -> tuple[Path, Path]:
    """Copy final editions and their consumed manuscript, excluding raw logs."""
    for folder in ("manuscript", "output/web", "output/reports"):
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
    preflight = check_sources(project)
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
    if report_path is not None:
        validate_report(report_path, source_commit)
    tools = tool_versions()
    output.mkdir(parents=True, exist_ok=True)
    stage = prepare_project(project, template, preflight["source_hashes"])
    print(json.dumps({"state": "staged", "directory": str(stage)}), flush=True)
    assets = prepare_assets(template, args.assets_from)
    manuscript = stage / "manuscript"
    appendix = manuscript / "08_execution_evidence.md"
    report_evidence = evidence_appendix(appendix, report_path, source_commit)
    staged_hashes = {str(path.relative_to(stage)): sha256(path) for path in manuscript.iterdir() if path.is_file()}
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
        pdf = manager.render_combined_pdf(sections, manuscript, project_name="callsigner-m0")
        html = manager.render_combined_web(sections, manuscript, project_name="callsigner-m0")
    finally:
        os.chdir(previous_cwd)
    from infrastructure.rendering.latex_log_quality import collect_latex_log_findings
    findings = collect_latex_log_findings(list((stage / "output/pdf").glob("*.log")))
    if findings:
        kinds = sorted({finding.kind for finding in findings})
        raise BuildError("LaTeX quality gate failed: " + ", ".join(kinds))
    checks = validate_derivatives(pdf, html, tools)
    for name, digest in staged_hashes.items():
        if sha256(stage / name) != digest:
            raise BuildError("staged manuscript changed during rendering")
    pdf, html = export_derivatives(stage, output, pdf)
    validate_derivatives(pdf, html, tools)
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
    if report_path is not None and report_evidence is not None and sha256(report_path) != report_evidence["sha256"]:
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
    parser.add_argument("--assets-from", type=Path, help="read-only local template checkout holding exact offline MathJax packages")
    parser.add_argument("--output", type=Path, default=Path("build/manuscript"))
    parser.add_argument("--test-report", type=Path, help="bounded caller evidence JSON bound by source_commit")
    parser.add_argument("--raster", action="store_true", help="write every page as a PNG for visual review")
    parser.add_argument("--check", action="store_true", help="pure source preflight; no template import or native tools")
    args = parser.parse_args(argv)
    project = Path(__file__).resolve().parents[1]
    try:
        if args.check:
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
