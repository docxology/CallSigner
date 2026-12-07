"""Fill the manuscript section templates from their sources and hold the prose free of typed numbers.

Each ``scripts/templates/<section>.md.in`` becomes ``manuscript/<section>.md``.
A template names values as ``<<key>>`` or ``<<key|filter>>``; the modules in
``scripts/manuscript_values`` compute them from fixtures, receipts, package
constants, the paper configuration, and declared analysis inputs.

``--check`` regenerates every section in memory and compares it with the
tracked file. It also scans the editable sources: a digit left in a template or
an untemplated section, outside a value token and the allowed vocabulary, fails
the check, as does a number typed into a value module.
"""

from __future__ import annotations

import argparse
import ast
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]  # the value modules read this checkout's package

from manuscript_values import FILTERS, Sources, collect  # noqa: E402

TEMPLATES = ROOT / "scripts/templates"
MANUSCRIPT = ROOT / "manuscript"
VALUES = ROOT / "scripts/manuscript_values"
OTHER_GENERATORS = {"08_supplement_lookup.md": "scripts/generate_lookup_evidence.py"}
LAYOUT_ONLY = {"preamble.md"}
"""Sources that hold typesetting dimensions rather than reported values."""

TOKEN = re.compile(r"<<([a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+)(?:\|([A-Za-z][A-Za-z0-9_]*))?>>")
VOCABULARY = (
    "HMAC-SHA-256", "SHA-256", "SHA256SUMS", "UUIDv7", "UUIDv4", "UTF-8", "z-base-32", "Base32",
    "Bech32m", "Bech32", "base-32", "Emoji16", "emoji16-v1", "Emoji16-v1", "Z-base-32", "cs1", "u8", "ISO 8601", "FIPS 180-4", "BIP 350",
)
"""Names that contain digits but state no value: algorithms, encodings, and standards."""
STRIP = tuple(re.compile(pattern, re.M) for pattern in (
    r"\[@[^\]]*\]",                         # citations and cross-references
    r"\]\([^)]*\)",                         # link and image targets
    r"\{[#=.][^}]*\}",                      # anchors, attributes, and raw-format markers
    r"\{[^}]*width=[^}]*\}",
    r"`\([A-Z]+(?:/[a-z0-9]+)?\)`",         # callsign labels, checked by the heading index
    r"\b[A-Z]{2,}\d+\b",                     # record callsigns and operator names such as SHA256
    r"\bRFC \d+\b",                         # standards cited by number
    r"`[\w./-]+\.(?:json|md|py|png|svg|pdf|txt|yaml|bib|in|cff|toml)`",  # file names
    r"\{\{[a-z0-9_]+\}\}",                  # tokens the lookup evidence generator fills
    r"`(?:[A-Za-z_.-]+|(?<=[A-Za-z_])\d+)+`",  # field and format names whose digits follow letters
    r"(?<![\w-])--(?:[a-z-]+|(?<=[a-z])\d+)+",  # command-line flags
    r'"\$(?:[A-Z_]+|(?<=[A-Z])\d+)+"',          # quoted shell variables
    r"\bp\d{2}\b",                          # percentile names, read as receipt fields by name
    r"^\s*\d+\.\s",                         # ordered-list markers
))
MATH = re.compile(r"\$\$.*?\$\$|\$[^$\n]+\$", re.S)
STRUCTURAL = re.compile(r"(?<!\d)(?<!\d\.)[012](?!\d|\.\d)")
"""In mathematics, a lone 0, 1, or 2 is structure: an index, a bound, a square."""
SMALL_INTEGERS = {-1, 0, 1, 2}
NAME = re.compile(r"(?:[A-Za-z_./:-]+|(?<=[A-Za-z_])\d+)+")
"""A field, file, or ``module:attribute`` name, such as ``sha256``, in which every digit follows a letter."""


def templates() -> list[Path]:
    return sorted(path for path in TEMPLATES.glob("*.md.in")
                  if path.name.removesuffix(".in") not in OTHER_GENERATORS)


def render(text: str, values: dict, used: set[str], name: str) -> str:
    def fill(match: re.Match) -> str:
        key, filter_name = match.group(1), match.group(2) or "text"
        if key not in values:
            raise KeyError(f"{name} names unknown value {key}")
        if filter_name not in FILTERS:
            raise KeyError(f"{name} names unknown filter {filter_name}")
        used.add(key)
        return FILTERS[filter_name](values[key])

    result = TOKEN.sub(fill, text)
    if "<<" in result or ">>" in result:
        raise ValueError(f"{name} has a malformed value token")
    return result


def outputs(src: Sources | None = None, only: str | None = None) -> dict[Path, str]:
    values = collect(src or Sources(), skip_failures=only is not None)
    used: set[str] = set()
    selected = [path for path in templates() if only is None or path.name == f"{only}.md.in"]
    if not selected:
        raise ValueError(f"no template named {only}")
    return {MANUSCRIPT / path.name.removesuffix(".in"):
            render(path.read_text(encoding="utf-8"), values, used, path.name)
            for path in selected}


def scan_text(text: str) -> list[tuple[int, str]]:
    """Return (line, word) for each digit outside value tokens and allowed forms."""
    text = TOKEN.sub(" ", text)
    for pattern in STRIP:
        text = pattern.sub(lambda match: re.sub(r"[^\n]", " ", match.group(0)), text)
    text = MATH.sub(lambda match: STRUCTURAL.sub(" ", match.group(0)), text)
    for word in sorted(VOCABULARY, key=len, reverse=True):
        text = re.sub(rf"(?<![\w-]){re.escape(word)}(?!\w)", " " * len(word), text)
    return [(text.count("\n", 0, match.start()) + 1, match.group(0))
            for match in re.finditer(r"\S*\d\S*", text)]


def scan_module(path: Path) -> list[tuple[int, str]]:
    """Return (line, literal) for each number or digit-bearing string a value module types."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    docstrings = {id(node.body[0].value) for node in ast.walk(tree)
                  if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body
                  and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)}
    found = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or id(node) in docstrings or isinstance(node.value, bool):
            continue
        if (isinstance(node.value, (int, float, complex)) and node.value not in SMALL_INTEGERS
                or isinstance(node.value, str) and re.search(r"\d", node.value) and not NAME.fullmatch(node.value)):
            found.append((node.lineno, repr(node.value)))
    return found


def editable_sources() -> list[Path]:
    generated = {path.name.removesuffix(".in") for path in TEMPLATES.glob("*.md.in")}
    return [*TEMPLATES.glob("*.md.in"),
            *(path for path in sorted(MANUSCRIPT.glob("*.md"))
              if path.name not in generated and path.name not in LAYOUT_ONLY)]


def typed_numbers() -> list[str]:
    problems = [f"{path.relative_to(ROOT)}:{line}: {word}"
                for path in editable_sources()
                for line, word in scan_text(path.read_text(encoding="utf-8"))]
    problems += [f"{path.relative_to(ROOT)}:{line}: {literal}"
                 for path in sorted(VALUES.glob("*.py")) if path.name != "__init__.py"
                 for line, literal in scan_module(path)]
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare instead of writing")
    parser.add_argument("--only", metavar="SECTION",
                        help="while drafting, write one section and skip value modules that fail")
    args = parser.parse_args(argv)
    if args.check and args.only:
        parser.error("--check covers every section")
    rendered = outputs(only=args.only)
    if not args.check:
        for path, text in rendered.items():
            path.write_text(text, encoding="utf-8")
        print(f"Wrote {len(rendered)} manuscript sections.")
        return 0
    stale = [str(path.relative_to(ROOT)) for path, text in rendered.items()
             if not path.is_file() or path.read_text(encoding="utf-8") != text]
    typed = typed_numbers()
    for path in stale:
        print(f"Stale: {path} differs from its template; run python scripts/generate_manuscript.py",
              file=sys.stderr)
    for problem in typed:
        print(f"Typed number: {problem}", file=sys.stderr)
    if stale or typed:
        return 1
    print(f"Verified {len(rendered)} generated sections and the editable sources.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
