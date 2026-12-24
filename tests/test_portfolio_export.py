"""Check the ordered export, deterministic PNG bytes, and write boundary."""

from __future__ import annotations

from binascii import crc32
from datetime import datetime, timedelta, timezone, tzinfo
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
from zlib import decompress

import pytest

from callsigner import cli
from callsigner.codec import encode
from callsigner.errors import CallSignerError
from callsigner.limits import MAX_PORTFOLIO_METADATA_BYTES, MAX_PORTFOLIO_PNG_BYTES
from callsigner.portfolio import ExportColumn, ExportRow, PortfolioReceipt, build_export, verify_export
from callsigner.project import ProjectGraph
from callsigner.registry import Registry

A = "01890f3e-7c00-7000-8000-000000000001"
B = "01890f3e-7c00-7000-8000-000000000002"
AT = datetime(2026, 11, 17, 12, tzinfo=timezone.utc)


def snapshots(alias: str, namespace: str = "test", *, bind_b: bool = True):
    bindings = [(A, alias, 1), (B, "BINDING", 2)] if bind_b else [(A, alias, 1)]
    registry = Registry.from_dict({
        "format": "callsigner-registry", "schema_version": "1.0.0", "namespace": namespace,
        "version": "1.0.0", "epoch": 3, "generated": "2026-01-01T00:00:00Z",
        "expires": "2027-01-01T00:00:00Z",
        "entries": [
            {"canonical_id": key, "callsign": name, "code_value": number.to_bytes(16, "big").hex()}
            for key, name, number in bindings
        ],
    })
    data = {
        "format": "callsigner-project-graph", "schema_version": "1.0.0",
        "registry_sha256": registry.sha256,
        "records": [{
            "canonical_id": A, "kind": "project", "title": "Public regression record", "relations": [],
        }],
    }
    graph = ProjectGraph.from_json(json.dumps(data), registry=registry)
    return registry, graph


def row(label, value, *, namespace="test", surface="b"):
    return ExportRow(label, encode(value.to_bytes(16, "big"), namespace=namespace,
                                   epoch=3, surface=surface))


@pytest.fixture
def case():
    return {
        "title": "FIXED PORTFOLIO",
        "at": AT,
        "columns": [
            ExportColumn("FULL", *snapshots("A" * 64)),
            ExportColumn("PAIRED", *snapshots("RETURNED-NAME", bind_b=False)),
        ],
        "rows": [
            row("FIRST PROBE", 1), row("SECOND PROBE", 2, surface="v"), row("THIRD PROBE", 3),
            row("FOREIGN", 1, namespace="foreign", surface="e"),
        ],
    }


def png_structure(data):
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    chunks = {}
    cursor = 8
    while cursor < len(data):
        length, kind = unpack_from(">I4s", data, cursor)
        contents = data[cursor + 8:cursor + 8 + length]
        checksum, = unpack_from(">I", data, cursor + 8 + length)
        assert crc32(kind + contents) == checksum
        chunks[kind] = contents
        cursor += length + 12
    assert list(chunks) == [b"IHDR", b"PLTE", b"IDAT", b"IEND"]
    assert chunks[b"IEND"] == b""
    return chunks


def test_export_uses_per_column_binding_and_preserves_order(case):
    result = build_export(**case)
    metadata = json.loads(result.metadata)
    assert result.metadata == json.dumps(metadata, sort_keys=True, separators=(",", ":"),
                                         ensure_ascii=False).encode("utf-8")
    assert result.metadata_sha256 == sha256(result.metadata).hexdigest()
    assert metadata["format"] == "callsigner-portfolio-export-v1"
    assert metadata["at"] == "2026-11-17T12:00:00Z"
    assert [column["label"] for column in metadata["columns"]] == ["FULL", "PAIRED"]
    assert [entry["label"] for entry in metadata["rows"]] == [r.label for r in case["rows"]]
    statuses = [[cell["status"] for cell in entry["cells"]] for entry in metadata["rows"]]
    assert statuses == [
        ["typed", "typed"], ["registry-only", "absent"], ["absent", "absent"],
        ["out-of-scope", "out-of-scope"],
    ]
    first, second = metadata["rows"][0]["cells"]
    assert first["callsign"] == "A" * 64 and second["callsign"] == "RETURNED-NAME"
    assert first["kind"] == "project" and first["relations"] == []
    assert metadata["rows"][1]["cells"][0] == {
        "status": "registry-only", "canonical_id": B, "callsign": "BINDING",
    }
    assert metadata["rows"][3]["surface"] == "e"
    assert metadata["rows"][3]["cells"][0] == {"status": "out-of-scope"}
    assert metadata["png"] == {
        "sha256": result.png_sha256, "width": result.width, "height": result.height,
        "profile": "callsigner-indexed-png-v1",
    }
    assert sha256(result.png).hexdigest() == result.png_sha256
    assert result == build_export(**case)
    assert result.png_sha256 == "87940f4e107b962c0a5966384d65d7cdb351a278e718d9dbd9cac4d1032f6b80"

    parts = png_structure(result.png)
    assert unpack_from(">IIBBBBB", parts[b"IHDR"]) == (result.width, result.height, 4, 3, 0, 0, 0)
    stride = result.width // 2 + 1
    pixels = decompress(parts[b"IDAT"])
    assert len(pixels) == stride * result.height
    assert not any(pixels[::stride])
    # Same color on the first covered pixel of the typed pair, distinct from
    # binding, miss and scope tiles in later rows. Text labels are supplementary.
    def color(x, y):
        byte = pixels[y * stride + 1 + x // 2]
        return (byte & 15) if x % 2 else byte >> 4

    assert [color(285, y) for y in (184, 241, 298, 355)] == [5, 7, 9, 11]


def check_received_bytes(metadata, png):
    return verify_export(
        metadata, png,
        expected_metadata_sha256=sha256(metadata).hexdigest(),
        expected_png_sha256=sha256(png).hexdigest(),
    )


def compact_json(document):
    return json.dumps(document, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def test_verify_export_reports_exact_pair_and_checks_each_pin(case):
    artifact = build_export(**case)
    pins = {
        "expected_metadata_sha256": artifact.metadata_sha256,
        "expected_png_sha256": artifact.png_sha256,
    }
    receipt = verify_export(artifact.metadata, artifact.png, **pins)
    assert receipt == PortfolioReceipt(
        artifact.metadata_sha256, artifact.png_sha256, artifact.width, artifact.height, 4, 2,
    )
    with pytest.raises(CallSignerError, match="metadata SHA-256 does not match"):
        verify_export(artifact.metadata + b"\n", artifact.png, **pins)
    with pytest.raises(CallSignerError, match="PNG SHA-256 does not match"):
        verify_export(artifact.metadata, artifact.png[:-1], **pins)
    with pytest.raises(CallSignerError, match="Expected PNG SHA-256 must use 64 lowercase"):
        verify_export(artifact.metadata, artifact.png, **{**pins, "expected_png_sha256": "A" * 64})


def test_verify_export_bounds_immutable_artifacts():
    with pytest.raises(CallSignerError, match="metadata must be bytes within"):
        check_received_bytes(bytearray(b"{}"), b"")
    with pytest.raises(CallSignerError, match="metadata must be bytes within"):
        check_received_bytes(b" " * (MAX_PORTFOLIO_METADATA_BYTES + 1), b"")
    with pytest.raises(CallSignerError, match="PNG must be bytes within"):
        check_received_bytes(b"{}", b" " * (MAX_PORTFOLIO_PNG_BYTES + 1))


@pytest.mark.parametrize("metadata", [b"\xff", b'{"a":0,"a":1}', b"{}\n", b'{"a":NaN}'])
def test_verify_export_rejects_noncanonical_metadata(metadata):
    with pytest.raises(CallSignerError, match="canonical UTF-8 JSON"):
        check_received_bytes(metadata, b"")


@pytest.mark.parametrize("change", [
    lambda d: d.update(at="not-a-timestamp"),
    lambda d: d.update(at="2026-11-17T12:00:00+00:00"),
    lambda d: d.update(at="2026-11-17 12:00:00Z"),
    lambda d: d.update(at="2026-1-7T12:00:00Z"),
    lambda d: d.update(title="lowercase"),
    lambda d: d.update(title=""),
    lambda d: d["columns"][0].pop("namespace"),
    lambda d: d["columns"][0].update(extra=1),
    lambda d: d["columns"][0].update(registry_sha256="0" * 63),
    lambda d: d["columns"][0].update(graph_sha256="A" * 64),
    lambda d: d["columns"][0].update(epoch="3"),
    lambda d: d["columns"][0].update(epoch=0),
    lambda d: d["columns"][0].update(registry_version="1.0"),
    lambda d: d["columns"][0].update(namespace="TEST"),
    lambda d: d["columns"][0].update(label="lowercase"),
    lambda d: d["columns"][1].update(label=d["columns"][0]["label"]),
    lambda d: d["rows"][0].pop("surface"),
    lambda d: d["rows"][0].update(extra=1),
    lambda d: d["rows"][0].update(label=" lowercase"),
    lambda d: d["rows"][1].update(label=d["rows"][0]["label"]),
    lambda d: d["rows"][0].update(code="cs1:test:3:b:bad:bad"),
    lambda d: d["rows"][0].update(code=1),
    lambda d: d["rows"][0].update(surface="v"),
    lambda d: d["rows"][0]["cells"].__setitem__(0, 1),
    lambda d: d["rows"][0]["cells"][0].update(status="unknown"),
    lambda d: d["rows"][0]["cells"][0].pop("kind"),
    lambda d: d["rows"][0]["cells"][0].update(extra=1),
    lambda d: d["rows"][0]["cells"][0].update(kind="other"),
    lambda d: d["rows"][0]["cells"][0].update(title=""),
    lambda d: d["rows"][0]["cells"][0].update(relations=[{"relation": "uses"}]),
    lambda d: d["rows"][0]["cells"][0].update(relations="uses"),
    lambda d: d["rows"][0]["cells"][0].update(
        relations=[{"relation": "uses", "target": A}, {"relation": "uses", "target": A}],
    ),
    lambda d: d["rows"][0]["cells"][0].update(
        relations=[{"relation": "uses", "target": "not-a-uuid"}],
    ),
    lambda d: d["rows"][0]["cells"][1].update(canonical_id="not-a-uuid"),
    lambda d: d["rows"][0]["cells"][1].update(callsign="lowercase"),
    lambda d: d["rows"][3]["cells"][0].update(extra=1),
])
def test_verify_export_rejects_metadata_outside_the_versioned_shape(case, change):
    artifact = build_export(**case)
    document = json.loads(artifact.metadata)
    change(document)
    with pytest.raises(CallSignerError, match="versioned output shape"):
        check_received_bytes(compact_json(document), artifact.png)


def test_verify_export_rejects_empty_column_and_row_objects(case):
    artifact = build_export(**case)
    document = json.loads(artifact.metadata)
    document["columns"] = [{}]
    document["rows"] = [{"cells": [{}]}]
    with pytest.raises(CallSignerError, match="versioned output shape"):
        check_received_bytes(compact_json(document), artifact.png)


def test_export_and_verify_accept_typed_relations(case):
    artifact = build_export(**case)
    document = json.loads(artifact.metadata)
    document["rows"][0]["cells"][0]["relations"] = [
        {"relation": "contains", "target": B},
    ]
    check_received_bytes(compact_json(document), artifact.png)


@pytest.mark.parametrize("change", [
    lambda d: d["rows"][0]["cells"][0].update(relations=[
        {"relation": "contains", "target": B},
        {"relation": "uses", "target": B},
    ]),
    lambda d: d["rows"][0]["cells"][0].update(kind="task", relations=[
        {"relation": "contains", "target": B},
    ]),
    lambda d: d["rows"][0]["cells"][0].update(kind="document", relations=[
        {"relation": "uses", "target": B},
    ]),
    lambda d: d["rows"][0]["cells"][0].update(kind="entity", relations=[
        {"relation": "authored-by", "target": B},
    ]),
    lambda d: d["rows"][0]["cells"].__setitem__(0, {"status": "out-of-scope"}),
    lambda d: d["rows"][3]["cells"].__setitem__(0, {"status": "absent"}),
    lambda d: d["rows"][3]["cells"].__setitem__(0, {
        "status": "registry-only", "canonical_id": A, "callsign": "A" * 64,
    }),
    lambda d: d["rows"][3]["cells"].__setitem__(0, dict(d["rows"][0]["cells"][0])),
])
def test_verify_export_rejects_cell_status_outside_scope_and_relation_kind(case, change):
    artifact = build_export(**case)
    document = json.loads(artifact.metadata)
    change(document)
    with pytest.raises(CallSignerError, match="versioned output shape"):
        check_received_bytes(compact_json(document), artifact.png)


@pytest.mark.parametrize("change, reason", [
    (lambda d: d.update(format="other"), "versioned output shape"),
    (lambda d: d["rows"][0].update(cells=[]), "invalid row or column layout"),
    (lambda d: d["png"].update(width=831), "invalid PNG profile or dimensions"),
    (lambda d: d["png"].update(sha256="0" * 64), "does not bind the supplied PNG"),
])
def test_verify_export_checks_layout_and_embedded_png_digest(case, change, reason):
    artifact = build_export(**case)
    document = json.loads(artifact.metadata)
    change(document)
    with pytest.raises(CallSignerError, match=reason):
        check_received_bytes(compact_json(document), artifact.png)


def test_verify_export_rejects_bad_png_framing_with_matching_digests(case):
    artifact = build_export(**case)
    document = json.loads(artifact.metadata)
    bad_crc = artifact.png[:-13] + bytes((artifact.png[-13] ^ 1,)) + artifact.png[-12:]
    for png in (artifact.png[:-1], bad_crc):
        document["png"]["sha256"] = sha256(png).hexdigest()
        with pytest.raises(CallSignerError, match="PNG does not match the recorded profile"):
            check_received_bytes(compact_json(document), png)


@pytest.mark.parametrize("field,value,reason", [
    ("title", "", "title"),
    ("title", "lowercase", "title"),
    ("title", " TRAILING", "title"),
    ("title", "A" * 43, "title"),
    ("at", "2026-11-17", "UTC"),
    ("at", AT.replace(tzinfo=None), "UTC"),
    ("at", AT.replace(microsecond=1), "second"),
    ("at", datetime(2027, 1, 1, tzinfo=timezone.utc), "expired"),
    ("columns", [], "columns"),
    ("columns", [None], "ExportColumn"),
    ("columns", [None] * 9, "columns"),
    ("rows", [], "rows"),
    ("rows", [None], "ExportRow"),
    ("rows", [None] * 25, "rows"),
    ("rows", [ExportRow("GOOD LABEL", "invalid")], "envelope"),
    ("rows", [ExportRow("a bad label", "invalid")], "row label"),
])
def test_export_validation(case, field, value, reason):
    case[field] = value
    with pytest.raises(CallSignerError, match=reason):
        build_export(**case)


@pytest.mark.parametrize("offset", [0, timedelta(days=1)])
def test_export_rejects_invalid_utc_offsets(case, offset):
    class InvalidOffset(tzinfo):
        def utcoffset(self, _instant):
            return offset

    case["at"] = AT.replace(tzinfo=InvalidOffset())
    with pytest.raises(CallSignerError, match="UTC at exact second precision"):
        build_export(**case)


def test_export_uses_one_utc_offset_for_all_columns_and_artifacts(case):
    class Clock(tzinfo):
        calls = 0

        def utcoffset(self, _instant):
            self.calls += 1
            return timedelta(hours=self.calls - 1)

    expected = build_export(**case)
    clock = Clock()
    case["at"] = AT.replace(tzinfo=clock)
    assert build_export(**case) == expected
    assert clock.calls == 1


def test_export_rejects_ambiguous_and_unbound_pairs(case):
    both = case["columns"]
    bad_pairs = (
        [both[0], both[0]],
        [ExportColumn("MISBOUND", both[0].registry, both[1].graph)],
        [ExportColumn("WRONG TYPE", both[0].registry, None)],
        [ExportColumn("!" * 17, both[0].registry, both[0].graph)],
    )
    for pair in bad_pairs:
        with pytest.raises(CallSignerError):
            build_export(**{**case, "columns": pair})
    with pytest.raises(CallSignerError, match="row labels must be distinct"):
        build_export(**{**case, "rows": case["rows"][:1] * 2})


def test_binding_distinct_columns_changes_render_hash(case):
    artifact = build_export(**case)
    columns = case["columns"]
    changed = [
        columns[0], ExportColumn("PAIRED", *snapshots("DIFFERENT-ALIAS", bind_b=False)),
    ]
    assert build_export(**{**case, "columns": changed}).png_sha256 != artifact.png_sha256


def test_harbor_checklist_title_changes_json_and_preserves_png():
    fixture = Path(__file__).resolve().parents[1] / "examples/project"
    codes = json.loads((fixture / "codes.json").read_bytes())
    registry = Registry.from_json(
        (fixture / "registry.json").read_bytes(), expected_sha256=codes["registry_sha256"],
    )
    graph_file = (fixture / "graph.json").read_bytes()
    original = ProjectGraph.from_json(
        graph_file, registry=registry, expected_sha256=codes["graph_sha256"],
    )
    checklist = codes["codes"]["CHECKLIST"]
    revision = json.loads(graph_file)
    record, = [item for item in revision["records"]
               if item["canonical_id"] == checklist["canonical_id"]]
    assert record["title"] == "Field checklist"
    record["title"] = "Field checklist (revision two)"
    revised = ProjectGraph.from_json(
        json.dumps(revision), registry=registry,
        expected_sha256="2cce1fab0c46c18a25fce5752b7ec8080142ba20d2df870c077dd378cad4f4a4",
    )
    assert revised.sha256 != original.sha256

    selection = {
        "title": "FIELD CHECKLIST EVIDENCE",
        "at": datetime.fromisoformat(codes["at"]),
        "rows": [ExportRow("CHECKLIST", checklist["surfaces"]["b"])],
    }
    baseline = build_export(**selection, columns=[ExportColumn("FULL", registry, original)])
    changed = build_export(**selection, columns=[ExportColumn("FULL", registry, revised)])
    assert baseline.metadata != changed.metadata
    for artifact, graph, title, digest in (
        (baseline, original, "Field checklist",
         "47a301bc3ed072134f8af7676f4285a38dc8bd8baff4720697fa86796d4562ab"),
        (changed, revised, "Field checklist (revision two)",
         "b22f2b7e28df4bfae83c7852ba91551ec5a2e6c42dfc01fc3b5e769714327dc3"),
    ):
        metadata = json.loads(artifact.metadata)
        assert metadata["columns"][0]["graph_sha256"] == graph.sha256
        cell = metadata["rows"][0]["cells"][0]
        assert (cell["status"], cell["kind"], cell["callsign"], cell["title"]) == (
            "typed", "document", "CHECKLIST", title,
        )
        assert sha256(artifact.metadata).hexdigest() == digest
        assert metadata["png"]["sha256"] == artifact.png_sha256

    assert (baseline.width, baseline.height) == (832, 334)
    assert baseline.png == changed.png
    assert baseline.png_sha256 == changed.png_sha256 == (
        "44a0f6257da351f13f2747395375f1164a3bfa4e829d803ee406871157c0481e"
    )
    assert sha256(baseline.png).hexdigest() == baseline.png_sha256


@pytest.fixture
def cli_input(tmp_path, case):
    inputs = tmp_path / "casefiles"
    inputs.mkdir()
    columns = []
    for index, column in enumerate(case["columns"]):
        registry_name, graph_name = f"s{index}.json", f"g{index}.json"
        (inputs / registry_name).write_bytes(column.registry.to_json())
        (inputs / graph_name).write_bytes(column.graph.to_json())
        columns.append({
            "label": column.label, "registry": registry_name, "graph": graph_name,
            "registry_sha256": column.registry.sha256, "graph_sha256": column.graph.sha256,
        })
    document = {
        "format": "callsigner-portfolio-export-input-v1", "title": case["title"],
        "at": "2026-11-17T12:00:00Z", "columns": columns,
        "rows": [{"label": item.label, "code": item.code} for item in case["rows"]],
    }
    spec = inputs / "spec.json"
    spec.write_text(json.dumps(document), encoding="utf-8")
    return spec, document


def cli_export(spec, target):
    return cli.main(["portfolio", "export", str(spec), "--output-dir", str(target)])


def test_cli_hashes_match_api_and_refuse_existing_output(tmp_path, cli_input, case, capsys):
    spec, _ = cli_input
    output = tmp_path / "portfolio"
    assert cli_export(spec, output) == 0
    summary = json.loads(capsys.readouterr().out)
    result = build_export(**case)
    assert (output / "portfolio.json").read_bytes() == result.metadata
    assert (output / "portfolio.png").read_bytes() == result.png
    assert summary == {
        "png_sha256": result.png_sha256, "metadata_sha256": sha256(result.metadata).hexdigest(),
        "width": result.width, "height": result.height, "rows": 4, "columns": 2,
    }
    assert cli_export(spec, output) == 2
    assert "new directory" in capsys.readouterr().err
    assert (output / "portfolio.png").read_bytes() == result.png


@pytest.mark.parametrize("mutate", [
    lambda d: d.update(format="unsupported"),
    lambda d: d.update(at=None),
    lambda d: d["columns"][0].update(registry_sha256="0" * 64),
    lambda d: d["columns"][0].update(graph_sha256="0" * 64),
    lambda d: d["columns"][0].update(graph=2),
    lambda d: d.update(rows=[]),
])
def test_cli_invalid_spec_never_reserves_output(tmp_path, cli_input, capsys, mutate):
    spec, document = cli_input
    mutate(document)
    spec.write_text(json.dumps(document), encoding="utf-8")
    out = tmp_path / "out"
    assert cli_export(spec, out) == 2
    assert not out.exists()
    assert json.loads(capsys.readouterr().err)["error"]


@pytest.mark.parametrize("raw", [b'{"name":1,"name":2}', b'\xff', b" " * (64 * 1024 + 1)])
def test_cli_rejects_duplicate_malformed_or_oversized_input(tmp_path, capsys, raw):
    spec = tmp_path / "bad.json"
    spec.write_bytes(raw)
    assert cli_export(spec, tmp_path / "out") == 2
    assert json.loads(capsys.readouterr().err)["error"] == "CallSignerError"


@pytest.mark.parametrize("name", ["embedded\x00null", "unpaired\ud800surrogate"])
def test_cli_reports_unreadable_specification_paths(tmp_path, capsys, name):
    output = tmp_path / "out"
    assert cli_export(tmp_path / name, output) == 2
    assert json.loads(capsys.readouterr().err) == {
        "error": "CallSignerError",
        "message": "Cannot read portfolio specification",
    }
    assert not output.exists()


def test_cli_recovers_from_ordinary_output_failure(tmp_path, cli_input, capsys, monkeypatch):
    spec, _ = cli_input
    target = tmp_path / "new"

    def rejected(_):
        raise OSError("synthetic disk write error")

    monkeypatch.setattr(cli.os, "fsync", rejected)
    assert cli_export(spec, target) == 2
    assert "Cannot write complete portfolio" in capsys.readouterr().err
    assert not target.exists()
