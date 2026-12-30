"""Keep the development citation and archived manuscript independently verifiable."""

from datetime import date
import json
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tomllib

import pytest
import yaml

from callsigner import __version__


ROOT = Path(__file__).resolve().parents[1]


def test_software_and_paper_identities():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    version = project["version"]
    assert version == __version__
    assert re.fullmatch(r"[0-9]{4}\.[0-9]{2}\.[0-9]{2}(?:\.[1-9][0-9]*)?", version)
    day = date(*map(int, version.split(".")[:3]))
    citation = yaml.safe_load((ROOT / "CITATION.cff").read_text())
    overview = yaml.safe_load((ROOT / "docs/manuscript/config.yaml").read_text())
    assert version == citation["version"] == overview["paper"]["version"]
    assert str(overview["paper"]["date"]) == day.isoformat()
    headings = re.findall(r"^## \[?[0-9].*$", (ROOT / "CHANGELOG.md").read_text(), re.MULTILINE)
    planned = headings[0] == f"## [{version}] (planned)"
    assert planned == (overview["publication"]["release_status"] == "unreleased")
    if planned:
        assert not {"date-released", "doi"} & citation.keys()
        assert "doi" not in overview["publication"]
    preferred = citation["preferred-citation"]
    assert preferred["version"] == "1.0.1"
    assert preferred["doi"] == "10.5281/zenodo.24955337"


@pytest.mark.parametrize(
    ("path", "keys", "wrong", "error"),
    [
        ("CITATION.cff", ["version"], "1.0.1", "Software citation"),
        ("CITATION.cff", ["preferred-citation", "version"], "0.0.0", "edition versions"),
        ("CITATION.cff", ["preferred-citation", "doi"], "other", "assigned DOI"),
        ("docs/manuscript/config.yaml", ["paper", "version"], "1.0.1", "development overview"),
        ("docs/publication/zenodo-preprint.json", ["record", "doi"], "other", "archived DOI"),
        (
            "docs/publication/zenodo-preprint.json",
            ["record", "publication_date"],
            "1900-01-01",
            "publication date",
        ),
    ],
)
def test_publication_check_rejects_drift(tmp_path, path, keys, wrong, error):
    for name in (
        "scripts/check_publication.py",
        "pyproject.toml",
        "CITATION.cff",
        "docs/manuscript/config.yaml",
        "docs/publication/zenodo-preprint.json",
        "manuscript/config.yaml",
        "manuscript/00_abstract.md",
    ):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    destination = tmp_path / path
    data = yaml.safe_load(destination.read_text())
    value = data
    for key in keys[:-1]:
        value = value[key]
    value[keys[-1]] = wrong
    destination.write_text(json.dumps(data))
    result = subprocess.run(
        [sys.executable, "scripts/check_publication.py"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
    assert error in result.stderr


def test_distribution_preserves_padded_source_version_and_normalizes_archives():
    check = runpy.run_path(str(ROOT / "scripts/check_distribution.py"))["check_versions"]
    check("2027.01.05.2", "2027.01.05.2", "2027.1.5.2", "2027.1.5.2")
    check("1.0.1", "1.0.1", "1.0.1", "1.0.1")
    for position in range(4):
        versions = ["2027.01.05", "2027.01.05", "2027.1.5", "2027.1.5"]
        versions[position] = "2027.1.6"
        with pytest.raises(ValueError, match="versions differ"):
            check(*versions)
