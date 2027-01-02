"""Verify navigable implementation contracts."""

import json
from pathlib import Path
import re
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def test_codemeta_matches_the_package():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    metadata = json.loads((ROOT / "codemeta.json").read_text(encoding="utf-8"))
    assert metadata["version"] == project["version"]
    assert metadata["description"] == project["description"]
    assert metadata["license"] == f"https://spdx.org/licenses/{project['license']}"


def test_verification_commands_reference_shipped_scripts():
    guide = (ROOT / "docs/verification.md").read_text(encoding="utf-8")
    scripts = re.findall(r"(?:^|`)(?:python )?([\w/-]+\.py)\b", guide, flags=re.MULTILINE)
    assert scripts
    for script in scripts:
        assert (ROOT / script).is_file(), script


def test_security_policy_offers_the_private_fallback_contact():
    policy = (ROOT / "SECURITY.md").read_text(encoding="utf-8")
    assert "Daniel@ActiveInference.Institute" in policy
    assert "https://github.com/docxology/.github/blob/main/SECURITY.md" in policy
    assert "open a public issue that says a private" not in policy


def test_relative_documentation_links_resolve_to_repository_files():
    sources = [ROOT / "README.md", *(ROOT / "docs").rglob("*.md"), *(ROOT / "examples").rglob("*.md")]
    for path in sources:
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
            if "://" in target or target.startswith("#"):
                continue
            destination = (path.parent / target.split("#", 1)[0]).resolve()
            assert destination.is_relative_to(ROOT), (path.name, target)
            assert destination.is_file(), (path.name, target)
