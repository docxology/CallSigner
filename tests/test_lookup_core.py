"""The single exact lookup, its rejection order, resource caps, and snapshot reuse."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sys

import pytest

from callsigner import cli, codec, limits, portfolio, project, registry
from callsigner._loading import SnapshotLoader, load_graph, load_registry
from callsigner.codec import Code, decode, encode
from callsigner.errors import CallSignerError, ProjectGraphError, RegistryError
from callsigner.portfolio import ExportColumn, ExportRow, build_export
from callsigner.project import ProjectGraph
from callsigner.registry import Registry

ROOT = Path(__file__).resolve().parents[1]
HARBOR = ROOT / "examples/project"
CODES = json.loads((HARBOR / "codes.json").read_text(encoding="utf-8"))
AT = datetime(2026, 11, 17, 12, tzinfo=timezone.utc)
A = "01890f3e-7c00-7000-8000-000000000001"


def harbor() -> tuple[Registry, ProjectGraph]:
    snapshot = load_registry(HARBOR / "registry.json", CODES["registry_sha256"])
    return snapshot, load_graph(HARBOR / "graph.json", snapshot, CODES["graph_sha256"])


def small(namespace: str, epoch: int, value: int = 5) -> Registry:
    return Registry.from_dict({
        "format": "callsigner-registry", "schema_version": "1.0.0", "namespace": namespace,
        "version": "1.0.0", "epoch": epoch, "generated": "2026-01-01T00:00:00Z",
        "expires": "2027-01-01T00:00:00Z",
        "entries": [{"canonical_id": A, "callsign": "ONE",
                     "code_value": value.to_bytes(16, "big").hex()}],
    })


def test_decoded_lookup_agrees_with_envelope_lookup_on_every_surface():
    snapshot, graph = harbor()
    for name, entry in CODES["codes"].items():
        resolved = set()
        for surface, code in entry["surfaces"].items():
            parsed = decode(code)
            assert parsed.surface == surface
            assert snapshot.expand_decoded(parsed) is snapshot.expand(code)
            assert graph.resolve_decoded(parsed) is graph.resolve(code)
            resolved.add(snapshot.expand(code).canonical_id)
        assert resolved == {entry["canonical_id"]}, name


def test_scope_is_rejected_before_membership_for_a_shared_raw_value():
    first, second = small("alpha", 1), small("beta", 1)
    later = small("alpha", 2)
    code = encode((5).to_bytes(16, "big"), namespace="alpha", epoch=1, surface="b")
    parsed = decode(code)
    assert first.expand_decoded(parsed).callsign == "ONE"
    for other in (second, later):
        with pytest.raises(RegistryError, match="namespace or epoch does not match"):
            other.expand_decoded(parsed)
        with pytest.raises(RegistryError, match="namespace or epoch does not match"):
            other.expand(code)
    miss = decode(encode((6).to_bytes(16, "big"), namespace="alpha", epoch=1, surface="v"))
    with pytest.raises(RegistryError, match="not present in this registry snapshot"):
        first.expand_decoded(miss)


def test_rejection_order_is_envelope_then_scope_then_membership():
    snapshot = small("alpha", 1)
    # A malformed envelope naming a foreign scope reports the envelope first.
    with pytest.raises(RegistryError, match="not a valid canonical CallSigner envelope"):
        snapshot.expand("cs1:beta:9:b:not-a-payload:aaaaaa")
    # A valid foreign-scope envelope whose value is also absent reports scope.
    foreign = encode((77).to_bytes(16, "big"), namespace="beta", epoch=9, surface="b")
    with pytest.raises(RegistryError, match="namespace or epoch does not match"):
        snapshot.expand(foreign)


@pytest.mark.parametrize("value", [
    None, "cs1:alpha:1:b:x:y", b"\x05" * 16, ("alpha", 1, "b", b"\x05" * 16),
])
def test_decoded_lookup_refuses_values_that_are_not_admitted_codes(value):
    with pytest.raises(RegistryError, match="requires a decoded CallSigner envelope"):
        small("alpha", 1).expand_decoded(value)


def test_a_code_cannot_carry_an_inadmissible_value():
    # Code validates its own fields, so the decoded lookup never sees a short,
    # reserved, or mistyped value even from a hand-built instance.
    for value in ("short", b"\x05" * 15, bytes(16), b"\xff" * 16):
        with pytest.raises(CallSignerError):
            Code("alpha", 1, "b", value)  # type: ignore[arg-type]


def test_a_code_rejects_noncanonical_surface_spellings():
    class SurfaceText(str):
        pass

    for surface in (SurfaceText("x"), SurfaceText("vb"), SurfaceText(""), SurfaceText("vv")):
        with pytest.raises(CallSignerError):
            Code("alpha", 1, surface, b"\x05" * 16)  # type: ignore[arg-type]
    admitted = Code("alpha", 1, SurfaceText("v"), b"\x05" * 16)  # type: ignore[arg-type]
    assert admitted.surface == "v" and type(admitted.surface) is str


def test_lookup_reads_no_clock():
    snapshot = small("alpha", 1)
    code = encode((5).to_bytes(16, "big"), namespace="alpha", epoch=1, surface="e")
    # Membership is a fact about the snapshot bytes: an expired snapshot still
    # answers, and freshness is a separate explicit check.
    assert snapshot.expand(code).canonical_id == A
    with pytest.raises(RegistryError, match="expired"):
        snapshot.check_freshness(datetime(2030, 1, 1, tzinfo=timezone.utc))


def test_each_cap_has_one_definition():
    assert cli.MAX_REGISTRY_BYTES is limits.MAX_REGISTRY_BYTES is registry.MAX_REGISTRY_BYTES
    assert registry.MAX_ENTRIES is limits.MAX_REGISTRY_ENTRIES
    assert project.MAX_PROJECT_GRAPH_BYTES is limits.MAX_PROJECT_GRAPH_BYTES
    assert (portfolio.MAX_COLUMNS, portfolio.MAX_ROWS) == (
        limits.MAX_PORTFOLIO_COLUMNS, limits.MAX_PORTFOLIO_ROWS)
    assert codec.MAX_EPOCH is limits.MAX_EPOCH
    assert (codec.MAX_CODE_CHARACTERS, codec.MAX_CODE_UTF8_BYTES) == (
        limits.MAX_CODE_CHARACTERS, limits.MAX_CODE_UTF8_BYTES)
    assert (portfolio.MAX_TITLE_LENGTH, portfolio.MAX_ROW_LABEL_LENGTH,
            portfolio.MAX_COLUMN_LABEL_LENGTH) == (
        limits.MAX_TITLE_LENGTH, limits.MAX_ROW_LABEL_LENGTH, limits.MAX_COLUMN_LABEL_LENGTH)
    # Any module other than the limits table that assigns a MAX or LIMIT name
    # with a numeric literal or arithmetic is a second definition.
    package = ROOT / "src/callsigner"
    offenders = [
        f"{path.name}:{number}"
        for path in sorted(package.glob("*.py")) if path.name != "limits.py"
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if re.match(r"\s*(?:MAX|LIMIT)\w*\s*=", line) and re.search(r"\d", line)
    ]
    assert offenders == []


def test_diagnostics_state_the_governing_caps():
    megabytes = limits.MAX_REGISTRY_BYTES // (1024 * 1024)
    with pytest.raises(RegistryError, match=f"{megabytes} MiB input limit"):
        Registry.from_json(b" " * (limits.MAX_REGISTRY_BYTES + 1))
    graph_megabytes = limits.MAX_PROJECT_GRAPH_BYTES // (1024 * 1024)
    with pytest.raises(ProjectGraphError, match=f"{graph_megabytes} MiB input limit"):
        ProjectGraph.from_json(b" " * (limits.MAX_PROJECT_GRAPH_BYTES + 1), registry=small("a", 1))
    entry = {"canonical_id": A, "callsign": "ONE", "code_value": "00" * 15 + "05"}
    with pytest.raises(RegistryError, match=f"more than {limits.MAX_REGISTRY_ENTRIES} entries"):
        Registry.from_dict({"entries": [entry] * (limits.MAX_REGISTRY_ENTRIES + 1)})


def test_raw_and_canonical_limits_apply_independently():
    document = json.loads((HARBOR / "registry.json").read_text(encoding="utf-8"))
    compact = json.dumps(document, separators=(",", ":")).encode()
    # Raw limit: canonical content far below the cap, padded past it with whitespace.
    padded = compact[:-1] + b" " * (limits.MAX_REGISTRY_BYTES - len(compact) + 1) + compact[-1:]
    assert len(padded) == limits.MAX_REGISTRY_BYTES + 1
    with pytest.raises(RegistryError, match="input limit"):
        Registry.from_json(padded)
    # At the raw limit exactly, the same padded content is admitted unchanged.
    assert Registry.from_json(padded[:-2] + padded[-1:]).sha256 == CODES["registry_sha256"]
    # Canonical limit: a caller-built mapping has no raw form to bound.
    huge = dict(document, version="1." + "0" * limits.MAX_REGISTRY_BYTES)
    with pytest.raises(RegistryError, match="canonical-data limit"):
        Registry.from_dict(huge)


def test_equivalent_json_has_one_canonical_identity():
    text = (HARBOR / "registry.json").read_text(encoding="utf-8")
    document = json.loads(text)
    reordered = dict(reversed(list(document.items())))
    reordered["entries"] = [dict(reversed(list(item.items())))
                            for item in reversed(document["entries"])]
    variants = [text, json.dumps(reordered, indent=7), json.dumps(reordered, separators=(",", ":"))]
    assert len({v for v in variants}) == 3
    assert {Registry.from_json(v).sha256 for v in variants} == {CODES["registry_sha256"]}
    assert {Registry.from_json(v).to_json() for v in variants} == {harbor()[0].to_json()}


def test_loader_reuses_only_identical_bytes_under_identical_pins(tmp_path):
    loader = SnapshotLoader()
    path, graph_path = HARBOR / "registry.json", HARBOR / "graph.json"
    pin, graph_pin = CODES["registry_sha256"], CODES["graph_sha256"]
    first = loader.registry(path, pin)
    assert loader.registry(path, pin) is first
    graph = loader.graph(graph_path, first, graph_pin)
    assert loader.graph(graph_path, first, graph_pin) is graph
    assert (loader.validations, loader.reuses) == (2, 2)

    # A column that declares another pin for the same bytes gets its own check.
    with pytest.raises(RegistryError, match="does not match the trusted pin"):
        loader.registry(path, "0" * 64)
    with pytest.raises(ProjectGraphError, match="does not match the trusted pin"):
        loader.graph(graph_path, first, "0" * 64)
    unpinned = loader.registry(path, None)
    assert unpinned is not first and unpinned.sha256 == first.sha256

    # Different raw bytes with the same canonical content are validated again.
    copy = tmp_path / "registry.json"
    copy.write_text(json.dumps(json.loads(path.read_text(encoding="utf-8")), indent=1))
    again = loader.registry(copy, pin)
    assert again is not first and again.sha256 == pin

    # Replacing a path between two reads is observed, never served from memory.
    document = json.loads(path.read_text(encoding="utf-8"))
    document["version"] = "9.9.9"
    copy.write_text(json.dumps(document))
    with pytest.raises(RegistryError, match="does not match the trusted pin"):
        loader.registry(copy, pin)
    replaced = loader.registry(copy, None)
    assert replaced.version == "9.9.9" and replaced.sha256 != pin
    # The graph names the original registry, so it cannot bind to the replacement.
    with pytest.raises(ProjectGraphError, match="does not identify the supplied registry"):
        loader.graph(graph_path, replaced, None)


def test_loader_keeps_argument_errors_after_cache_hits():
    class PinText(str):
        pass

    loader = SnapshotLoader()
    path, graph_path = HARBOR / "registry.json", HARBOR / "graph.json"
    pin, graph_pin = CODES["registry_sha256"], CODES["graph_sha256"]
    snapshot = loader.registry(path, pin)
    loader.graph(graph_path, snapshot, graph_pin)

    for invalid_pin in ([], PinText(pin)):
        with pytest.raises(RegistryError, match="expected registry digest"):
            loader.registry(path, invalid_pin)
    for invalid_pin in ([], PinText(graph_pin)):
        with pytest.raises(ProjectGraphError, match="expected graph digest"):
            loader.graph(graph_path, snapshot, invalid_pin)
    with pytest.raises(ProjectGraphError, match="requires a validated registry snapshot"):
        loader.graph(graph_path, object(), graph_pin)
    assert (loader.validations, loader.reuses) == (7, 0)


def _decode_calls(action) -> int:
    """Count real calls into the codec's decode function while ``action`` runs."""
    calls = 0
    target = decode.__code__

    def profile(frame, event, _argument):
        nonlocal calls
        if event == "call" and frame.f_code is target:
            calls += 1

    previous = sys.getprofile()
    sys.setprofile(profile)
    try:
        action()
    finally:
        sys.setprofile(previous)
    return calls


def test_export_decodes_each_row_once_for_any_number_of_columns():
    snapshot, graph = harbor()
    rows = [ExportRow(name[:20], entry["surfaces"]["b"]) for name, entry in CODES["codes"].items()]
    results = {}
    for width in (1, 3, limits.MAX_PORTFOLIO_COLUMNS):
        columns = [ExportColumn(f"VIEW {i}", snapshot, graph) for i in range(width)]
        calls = _decode_calls(lambda columns=columns, width=width: results.__setitem__(
            width, build_export(title="DECODE ONCE", at=AT, columns=columns, rows=rows)))
        assert calls == len(rows), width
    cells = json.loads(results[3].metadata)["rows"][0]["cells"]
    assert [cell["status"] for cell in cells] == ["typed"] * 3


def test_cli_export_is_identical_with_and_without_shared_snapshots(tmp_path, capsys):
    spec = json.loads((ROOT / "examples/supplement/closure.json").read_text(encoding="utf-8"))
    document = {
        "format": portfolio.INPUT_FORMAT, "title": "SHARED SNAPSHOTS", "at": CODES["at"],
        "columns": [
            {"label": label, "registry": "registry.json", "registry_sha256": CODES["registry_sha256"],
             "graph": "graph.json", "graph_sha256": CODES["graph_sha256"]}
            for label in ("FIRST", "SECOND", "THIRD")
        ],
        "rows": [{"label": row["label"], "code": row["code"]} for row in spec["rows"]],
    }
    for name in ("registry.json", "graph.json"):
        (tmp_path / name).write_bytes((HARBOR / name).read_bytes())
    (tmp_path / "spec.json").write_text(json.dumps(document))
    assert cli.main(["portfolio", "export", str(tmp_path / "spec.json"),
                     "--output-dir", str(tmp_path / "out")]) == 0
    summary = json.loads(capsys.readouterr().out)
    snapshot, graph = harbor()
    direct = build_export(
        title="SHARED SNAPSHOTS", at=AT,
        columns=[ExportColumn(label, snapshot, graph) for label in ("FIRST", "SECOND", "THIRD")],
        rows=[ExportRow(row["label"], row["code"]) for row in spec["rows"]])
    assert (tmp_path / "out/portfolio.json").read_bytes() == direct.metadata
    assert (tmp_path / "out/portfolio.png").read_bytes() == direct.png
    assert summary["png_sha256"] == direct.png_sha256

    # One column with a wrong pin fails the whole export and writes nothing.
    document["columns"][2]["graph_sha256"] = "0" * 64
    (tmp_path / "bad.json").write_text(json.dumps(document))
    assert cli.main(["portfolio", "export", str(tmp_path / "bad.json"),
                     "--output-dir", str(tmp_path / "bad")]) == 2
    assert "ProjectGraphError" in capsys.readouterr().err
    assert not (tmp_path / "bad").exists()


def test_error_types_remain_callsigner_errors():
    for error in (RegistryError, ProjectGraphError):
        assert issubclass(error, CallSignerError)
