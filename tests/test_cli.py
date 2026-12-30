"""Exercise actual process boundaries, exit status, and secret-safe diagnostics."""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from callsigner import __version__, cli
from callsigner.codec import derive, derive_value
from callsigner.registry import Registry

ROOT = Path(__file__).resolve().parents[1]
ID = "01890f3e-7c00-7000-8000-000000000001"
SEED = bytes(range(32))


def command(*args, cwd=None, io_encoding=None):
    environment = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONDONTWRITEBYTECODE="1")
    if io_encoding is not None:
        environment["PYTHONIOENCODING"] = io_encoding
    return subprocess.run([sys.executable, "-m", "callsigner", *map(str, args)],
                          stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          cwd=cwd, env=environment, timeout=15)


@pytest.fixture
def seed_file(tmp_path):
    path = tmp_path / "public-test.seed"
    path.write_bytes(SEED)
    return path


@pytest.fixture
def registry_file(tmp_path):
    snapshot = Registry.from_dict({
        "format": "callsigner-registry", "schema_version": "1.0.0", "namespace": "test",
        "version": "1.0.0", "epoch": 1, "generated": "2026-01-01T00:00:00Z",
        "expires": "2027-01-01T00:00:00Z", "entries": [{
            "canonical_id": ID, "callsign": "TEST-001",
            "code_value": derive_value(SEED, ID, namespace="test", epoch=1).hex(),
        }],
    })
    path = tmp_path / "registry.json"
    path.write_bytes(snapshot.to_json())
    return path, snapshot


def test_derive_decode_verify_in_real_process(seed_file):
    result = command("derive", ID, "--seed-file", seed_file, "--namespace", "test", "--epoch", "1")
    assert result.returncode == 0 and not result.stderr
    code = json.loads(result.stdout)["code"]
    assert code == derive(SEED, ID, namespace="test", epoch=1, surface="v")
    parsed = command("decode", code)
    assert parsed.returncode == 0
    assert json.loads(parsed.stdout)["counterparty_authenticated"] is False
    verified = command("verify", ID, code, "--seed-file", seed_file, "--namespace", "test", "--epoch", "1")
    assert verified.returncode == 0
    assert json.loads(verified.stdout)["verified"] is True
    mismatch = command("verify", ID, code, "--seed-file", seed_file, "--namespace", "test", "--epoch", "2")
    assert mismatch.returncode == 1
    assert json.loads(mismatch.stdout)["verified"] is False


def test_json_preserves_emoji_with_an_ascii_output_encoding(seed_file):
    args = ("derive", ID, "--seed-file", seed_file, "--namespace", "test", "--epoch", "1",
            "--surface", "e")
    expected = derive(SEED, ID, namespace="test", epoch=1, surface="e")
    utf8 = command(*args, io_encoding="utf-8")
    assert utf8.returncode == 0 and expected in utf8.stdout
    ascii_output = command(*args, io_encoding="ascii:replace")
    assert ascii_output.returncode == 0 and not ascii_output.stderr
    assert ascii_output.stdout.isascii()
    assert json.loads(ascii_output.stdout)["code"] == expected


@pytest.mark.parametrize("surface", ["v", "b", "e"])
def test_expand_pinned_snapshot(registry_file, surface):
    path, snapshot = registry_file
    code = derive(SEED, ID, namespace="test", epoch=1, surface=surface)
    result = command("expand", code, "--registry", path, "--sha256", snapshot.sha256,
                     "--at", "2026-11-17T00:00:00Z")
    assert result.returncode == 0, result.stderr
    value = json.loads(result.stdout)
    assert value["identity"]["canonical_id"] == ID
    assert value["registry_sha256"] == snapshot.sha256
    assert value["counterparty_authenticated"] is False
    assert value["assurance"] == "local-registry-membership"


def test_expand_rejects_wrong_pin_and_expired_snapshot(registry_file):
    path, snapshot = registry_file
    code = derive(SEED, ID, namespace="test", epoch=1, surface="b")
    for pin, at in (("0" * 64, "2026-11-17T00:00:00Z"), (snapshot.sha256, "2027-01-01T00:00:00Z")):
        result = command("expand", code, "--registry", path, "--sha256", pin, "--at", at)
        assert result.returncode == 2
        assert not result.stdout
        assert json.loads(result.stderr)["error"]


def test_registry_validate_canonicalize_schema_and_diff(registry_file):
    path, snapshot = registry_file
    result = command("registry", "validate", path)
    assert result.returncode == 0
    assert json.loads(result.stdout)["signature_verified"] is False
    assert json.loads(result.stdout)["freshness"] == "not-checked"
    checked = command("registry", "validate", path, "--at", "2026-11-17T00:00:00Z")
    assert checked.returncode == 0
    assert json.loads(checked.stdout)["freshness"] == "checked"
    empty = command("registry", "validate", path, "--at", "")
    assert empty.returncode == 2 and not empty.stdout
    assert json.loads(empty.stderr)["error"] == "CallSignerError"
    canonical = command("registry", "canonicalize", path)
    assert canonical.returncode == 0
    assert canonical.stdout.encode() == snapshot.to_json()
    schema = command("schema")
    assert schema.returncode == 0
    assert json.loads(schema.stdout)["$schema"].endswith("2020-12/schema")
    difference = command("registry", "diff", path, path, "--check-update")
    assert difference.returncode == 0, difference.stderr
    assert isinstance(json.loads(difference.stdout), dict)


def test_registry_diff_checks_both_optional_pins(registry_file):
    path, snapshot = registry_file
    args = ("registry", "diff", path, path, "--check-update")
    checked = command(*args, "--old-sha256", snapshot.sha256, "--new-sha256", snapshot.sha256)
    assert checked.returncode == 0 and not checked.stderr
    assert json.loads(checked.stdout) == json.loads(command(*args).stdout)

    for old, new in (("0" * 64, snapshot.sha256), (snapshot.sha256, "0" * 64)):
        wrong_pin = command(*args, "--old-sha256", old, "--new-sha256", new)
        assert wrong_pin.returncode == 2 and not wrong_pin.stdout
        assert json.loads(wrong_pin.stderr)["error"] == "RegistryError"


def test_project_canonicalize_produces_exact_bytes_with_an_optional_graph_pin():
    fixture = ROOT / "examples" / "project"
    selection = json.loads((fixture / "codes.json").read_bytes())
    args = ("project", "canonicalize", fixture / "graph.json", "--registry",
            fixture / "registry.json", "--sha256", selection["registry_sha256"])
    unpinned = command(*args)
    pinned = command(*args, "--graph-sha256", selection["graph_sha256"])
    assert unpinned.returncode == pinned.returncode == 0
    assert not unpinned.stderr and not pinned.stderr
    assert unpinned.stdout == pinned.stdout
    assert not unpinned.stdout.endswith("\n")
    assert sha256(unpinned.stdout.encode("utf-8")).hexdigest() == selection["graph_sha256"]
    mismatch = command(*args, "--graph-sha256", "0" * 64)
    assert mismatch.returncode == 2 and not mismatch.stdout
    assert json.loads(mismatch.stderr)["error"] == "ProjectGraphError"


@pytest.mark.parametrize("field, value", [("registry", ""), ("graph", "in\0valid.json")])
def test_portfolio_requires_nonempty_snapshot_paths(tmp_path, field, value):
    spec = tmp_path / "spec.json"
    out = tmp_path / "out"
    column = {"label": "FULL", "registry": "registry.json", "graph": "graph.json",
              "registry_sha256": "0" * 64, "graph_sha256": "0" * 64}
    column[field] = value
    spec.write_text(json.dumps({
        "format": "callsigner-portfolio-export-input-v1",
        "title": "HARBOR CHECK", "at": "2026-11-17T12:00:00Z", "columns": [column],
        "rows": [{"label": "HARBOR", "code": "unused"}],
    }), encoding="utf-8")
    result = command("portfolio", "export", spec, "--output-dir", out)
    assert result.returncode == 2 and not result.stdout and not out.exists()
    assert "nonempty snapshot paths" in json.loads(result.stderr)["message"]


def test_portfolio_verify_checks_the_exact_export_pair(tmp_path):
    harbor = ROOT / "examples" / "project"
    fixture = json.loads((harbor / "codes.json").read_bytes())
    spec = tmp_path / "spec.json"
    spec.write_text(json.dumps({
        "format": "callsigner-portfolio-export-input-v1",
        "title": "HARBOR CHECK",
        "at": fixture["at"],
        "columns": [{
            "label": "FULL",
            "registry": str(harbor / "registry.json"),
            "registry_sha256": fixture["registry_sha256"],
            "graph": str(harbor / "graph.json"),
            "graph_sha256": fixture["graph_sha256"],
        }],
        "rows": [{"label": "HARBOR", "code": fixture["codes"]["HARBOR"]["surfaces"]["b"]}],
    }), encoding="utf-8")
    directory = tmp_path / "export"
    previous_umask = os.umask(0o022)
    try:
        exported = command("portfolio", "export", spec, "--output-dir", directory)
    finally:
        os.umask(previous_umask)
    assert exported.returncode == 0, exported.stderr
    assert directory.stat().st_mode & 0o777 == 0o700
    receipt = json.loads(exported.stdout)
    args = ("portfolio", "verify", directory, "--metadata-sha256", receipt["metadata_sha256"],
            "--png-sha256", receipt["png_sha256"])
    checked = command(*args, cwd=tmp_path)
    assert checked.returncode == 0 and not checked.stderr
    assert json.loads(checked.stdout) == {"verified": True, **receipt}

    png = directory / "portfolio.png"
    png.write_bytes(png.read_bytes() + b"changed")
    changed = command(*args)
    assert changed.returncode == 2 and not changed.stdout
    assert json.loads(changed.stderr)["error"] == "CallSignerError"

    png.unlink()
    incomplete = command(*args)
    assert incomplete.returncode == 2 and not incomplete.stdout
    assert "Cannot read portfolio png" == json.loads(incomplete.stderr)["message"]


@pytest.mark.parametrize("size", [0, 31, 33, 100000])
def test_bad_seed_length_never_discloses_content(tmp_path, size):
    path = tmp_path / "secret.seed"
    marker = b"DO-NOT-DISCLOSE-THIS-CONTENT"
    path.write_bytes((marker * (size // len(marker) + 1))[:size])
    result = command("derive", ID, "--seed-file", path, "--namespace", "test", "--epoch", "1")
    assert result.returncode == 2
    assert not result.stdout
    assert marker.decode() not in result.stderr
    assert "Traceback" not in result.stderr


def test_missing_file_bad_time_and_argument_errors(tmp_path, seed_file, registry_file):
    absent = command("derive", ID, "--seed-file", tmp_path / "absent", "--namespace", "test", "--epoch", "1")
    assert absent.returncode == 2 and json.loads(absent.stderr)["message"] == "Cannot read seed file"
    bad = command("decode", "not-a-code")
    assert bad.returncode == 2 and not bad.stdout and "Traceback" not in bad.stderr
    path, snapshot = registry_file
    code = derive(SEED, ID, namespace="test", epoch=1, surface="v")
    for at in ("2026-2-01T00:00:00Z", "2026-11-17", "2026-11-17T00:00:00+00:00", "2026-02-30T00:00:00Z"):
        result = command("expand", code, "--registry", path, "--sha256", snapshot.sha256, "--at", at)
        assert result.returncode == 2 and not result.stdout
    assert command("derive", ID, "--seed-file", seed_file, "--namespace", "test", "--epoch", "1", "--surface", "unknown").returncode == 2
    assert command("expand", code, "--registry", path).returncode == 2
    assert command("--version").stdout.strip() == __version__


def test_missing_and_oversized_registry_rejected(tmp_path):
    missing = command("registry", "validate", tmp_path / "missing.json")
    assert missing.returncode == 2
    path = tmp_path / "large.json"
    path.write_bytes(b" " * (5 * 1024 * 1024 + 1))
    assert command("registry", "validate", path).returncode == 2


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="POSIX FIFO boundary")
def test_special_input_files_are_rejected_without_waiting(tmp_path):
    fifo = tmp_path / "input.pipe"
    os.mkfifo(fifo)
    seed = command("derive", ID, "--seed-file", fifo, "--namespace", "test", "--epoch", "1")
    assert seed.returncode == 2 and "regular file" in seed.stderr
    registry = command("registry", "validate", fifo)
    assert registry.returncode == 2 and "regular file" in registry.stderr


def test_expand_uses_current_utc_when_at_is_omitted(registry_file, monkeypatch, capsys):
    path, snapshot = registry_file
    code = derive(SEED, ID, namespace="test", epoch=1, surface="v")

    class FixedDatetime(datetime):
        instant = datetime(2026, 6, 1, tzinfo=timezone.utc)

        @classmethod
        def now(cls, tz=None):
            return cls.instant

    monkeypatch.setattr(cli, "datetime", FixedDatetime)
    assert cli.main(["expand", code, "--registry", str(path),
                     "--sha256", snapshot.sha256]) == 0
    assert json.loads(capsys.readouterr().out)["identity"]["canonical_id"] == ID

    FixedDatetime.instant = datetime(2027, 6, 1, tzinfo=timezone.utc)
    assert cli.main(["expand", code, "--registry", str(path),
                     "--sha256", snapshot.sha256]) == 2
    assert "expired" in json.loads(capsys.readouterr().err)["message"]


def test_registry_diff_enforces_update_rules_only_with_check_update(registry_file, tmp_path):
    path, snapshot = registry_file
    weaker_path = tmp_path / "weaker.json"
    weaker_path.write_bytes(snapshot.to_json().replace(b'"version":"1.0.0"', b'"version":"0.9.0"'))
    unchecked = command("registry", "diff", path, weaker_path)
    assert unchecked.returncode == 0, unchecked.stderr
    difference = json.loads(unchecked.stdout)
    assert difference["from"]["version"] == "1.0.0"
    assert difference["to"]["version"] == "0.9.0"
    assert difference["epoch_changed"] is False
    enforced = command("registry", "diff", path, weaker_path, "--check-update")
    assert enforced.returncode == 2 and not enforced.stdout
    assert "increase the stable semantic version" in json.loads(enforced.stderr)["message"]
