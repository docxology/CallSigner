"""Verify navigable implementation contracts."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def test_relative_documentation_links_resolve_to_repository_files():
    sources = [ROOT / "README.md", *(ROOT / "docs").rglob("*.md"), *(ROOT / "examples").rglob("*.md")]
    for path in sources:
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
            if "://" in target or target.startswith("#"):
                continue
            destination = (path.parent / target.split("#", 1)[0]).resolve()
            assert destination.is_relative_to(ROOT), (path.name, target)
            assert destination.is_file(), (path.name, target)
