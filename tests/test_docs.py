"""Protect the historical input and navigable implementation contracts."""

import hashlib
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def test_original_proposal_is_preserved_byte_for_byte():
    path = ROOT / "docs/specification-v1.0-draft.md"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == "6d470ee3f444d773a0cf3bf6b2a610d8b1597734e780550595eef7e6936b7bfd"


def test_relative_documentation_links_resolve_to_repository_files():
    sources = [ROOT / "README.md", *(ROOT / "docs").glob("*.md")]
    for path in sources:
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
            if "://" in target or target.startswith("#"):
                continue
            destination = (path.parent / target.split("#", 1)[0]).resolve()
            assert destination.is_relative_to(ROOT), (path.name, target)
            assert destination.is_file(), (path.name, target)
