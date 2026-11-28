"""Generated lookup evidence stays bound to its receipt, with no typed measurements."""

from __future__ import annotations

import json
from pathlib import Path
import re
import runpy

import pytest

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = runpy.run_path(str(ROOT / "scripts/generate_lookup_evidence.py"))


def test_tracked_outputs_match_the_receipt(capsys):
    assert GENERATOR["main"](["--check"]) == 0
    assert "Verified" in capsys.readouterr().out
    for path in GENERATOR["outputs"]():
        if path.suffix == ".svg":
            assert (ROOT / "manuscript/figures" / f"{path.stem}.png").is_file()


def test_receipt_is_source_bound_and_asserted():
    receipt = json.loads(GENERATOR["RECEIPT"].read_text(encoding="utf-8"))
    assert re.fullmatch(r"[0-9a-f]{40}", receipt["source_commit"])
    assert receipt["source_clean"] is True and receipt["source_unchanged"] is True
    assert receipt["profile"] == "full" and receipt["threads_used"] == 1
    assert all(item["one_more_entry"]["observation"] == "rejected" for item in receipt["capacity"])
    classes = {item["corpus_class"] for item in receipt["workloads"]}
    assert classes == {"registry", "research"}


def test_unbound_receipt_is_refused_before_rendering(tmp_path):
    path = tmp_path / "measurements.json"
    schema = "callsigner-lookup-measurements-v1"
    path.write_text(json.dumps({"schema": schema, "source_commit": "a" * 40,
                               "source_clean": True, "source_unchanged": False}))
    with pytest.raises(ValueError, match="clean source commit unchanged"):
        GENERATOR["read_receipt"](path, schema)


def test_template_holds_no_measured_numerals():
    """Any quantity with a unit in the template must arrive through a token."""
    template = GENERATOR["TEMPLATE"].read_text(encoding="utf-8")
    measured = re.compile(r"\b\d[\d,.]*\s?(?:ns|µs|ms|s|KiB|MiB|B)\b")
    allowed = {"5 MiB"}  # the documented registry limit, a contract constant
    assert [m.group(0) for m in measured.finditer(template) if m.group(0) not in allowed] == []
    assert "{{" not in (ROOT / "manuscript/08_supplement_lookup.md").read_text(encoding="utf-8")


def test_ledger_separates_preprints_and_records_the_repaired_link():
    ledger = json.loads((ROOT / "docs/research/claim-ledger.json").read_text(encoding="utf-8"))
    sources = {source["id"]: source for source in ledger["sources"]}
    assert {source["status"] for source in sources.values()} <= {
        "peer-reviewed", "preprint", "workshop-talk", "requires-verification"}
    assert [key for key, source in sources.items() if source["link_verdict"] == "mismatch"] == [
        "sato2026fastplbf"]
    bibliography = (ROOT / "manuscript/references.bib").read_text(encoding="utf-8")
    section = (ROOT / "manuscript/08_supplement_lookup.md").read_text(encoding="utf-8")
    cited = set(re.findall(r"@([a-z]+\d{4}[a-z]+)", section))
    assert cited and cited <= set(sources)
    for key in cited:
        assert f"{{{key}," in bibliography
        if sources[key]["status"] == "preprint":
            entry = bibliography[bibliography.index(f"{{{key},"):]
            assert "Preprint" in entry[:entry.index("\n}")]
