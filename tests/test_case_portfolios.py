from hashlib import sha256
import json
from pathlib import Path
import runpy
from shutil import copytree

import pytest


ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "examples/case_portfolios"
REPLAY = runpy.run_path(str(CASES / "replay.py"))


@pytest.mark.parametrize(("case", "probe", "statuses", "citation_statuses", "typed_counts"), [
    (
        "workshop", "RELEASE", ["typed", "absent", "typed"],
        ["verified", "unavailable", "verified"], [7, 4, 6],
    ),
    (
        "archive", "PUBLISH", ["typed", "registry-only", "absent"],
        ["verified", "unavailable", "unavailable"], [7, 4, 4],
    ),
    (
        "seedbank", "PROTOCOL1", ["typed", "absent", "absent"],
        ["verified", "unavailable", "verified"], [8, 4, 6],
    ),
])
def test_standalone_portfolio(case, probe, statuses, citation_statuses, typed_counts):
    artifacts = REPLAY["reproduce"](CASES / case)
    REPLAY["check_published"](case, artifacts)
    metadata = json.loads(artifacts["portfolio.json"])
    receipt = json.loads(artifacts["receipt.json"])
    rows = {row["label"]: row for row in metadata["rows"]}
    assert {row["surface"] for row in rows.values()} == {"b", "v", "e"}
    assert [cell["status"] for cell in rows[probe]["cells"]] == statuses
    assert [item["citation"]["status"] for item in receipt["columns"]] == citation_statuses
    assert [
        sum(row["cells"][index]["status"] == "typed" for row in rows.values())
        for index in range(3)
    ] == typed_counts
    assert receipt["sha256"] == {
        name: sha256(data).hexdigest() for name, data in artifacts.items() if name != "receipt.json"
    }
    assert receipt["sha256"]["portfolio.png"] == metadata["png"]["sha256"]


def test_changed_document_bytes_fail_replay(tmp_path):
    case = tmp_path / "workshop"
    copytree(CASES / "workshop", case)
    certificate = case / "documents/certificate.md"
    certificate.write_bytes(certificate.read_bytes().replace(b"2.000 kg", b"2.001 kg"))
    with pytest.raises(ValueError, match="document digest differs for documents/certificate.md"):
        REPLAY["reproduce"](case)
