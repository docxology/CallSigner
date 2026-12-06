"""Verify workload meaning and bounds without asserting machine-dependent latency."""

import importlib.util
from pathlib import Path
import shutil
import subprocess

import pytest

PATH = Path(__file__).resolve().parents[1] / "scripts/benchmark_reference.py"
SPEC = importlib.util.spec_from_file_location("benchmark_reference", PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def test_small_workload_exercises_every_surface_and_preserves_entropy():
    report = MODULE.benchmark(entries=5, samples=8)
    assert report["entries"] == 5
    assert report["registry_bytes"] < 5 * 1024 * 1024
    assert report["public_fixture_seed"] is True
    assert set(report["surfaces"]) == {"v", "b", "e"}
    assert [report["surfaces"][s]["payload_codepoints"] for s in ("v", "b", "e")] == [47, 26, 32]
    assert all(report["surfaces"][s]["lookup"]["samples"] == 8 for s in report["surfaces"])
    # A nonnegative-latency floor only; this file never asserts machine-dependent timing.
    assert all(report["surfaces"][s]["lookup"]["p99"] >= 0 for s in report["surfaces"])


@pytest.mark.parametrize("entries,samples", [(0, 1), (100001, 1), (True, 1), (1, 0), (1, 10001), (1, True)])
def test_unbounded_workloads_are_rejected(entries, samples):
    with pytest.raises(ValueError):
        MODULE.benchmark(entries, samples)


def test_fixture_capacity_is_lower_than_the_registry_entry_limit():
    with pytest.raises(ValueError, match="entries must be an integer .* for this benchmark fixture"):
        MODULE.benchmark(MODULE.MAX_REGISTRY_ENTRIES, samples=1)


@pytest.mark.skipif(shutil.which("git") is None, reason="git builds the fixture repository")
def test_dirty_source_cannot_be_reported_as_commit_bound(tmp_path, monkeypatch):
    subprocess.run(["git", "init", "--quiet", str(tmp_path)], stdin=subprocess.DEVNULL, check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "commit", "--quiet", "--allow-empty", "-m", "Fixture"], stdin=subprocess.DEVNULL, check=True)
    (tmp_path / "uncommitted.txt").write_text("local change")
    monkeypatch.setattr(MODULE, "ROOT", tmp_path)
    with pytest.raises(ValueError, match="clean committed source"):
        MODULE.main(["--entries", "1", "--samples", "1", "--output", str(tmp_path / "build/out")])
