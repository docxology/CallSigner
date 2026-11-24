"""Backend conformance and byte parity against the exact oracle on every checked fixture.

The oracle is ``Registry.expand_decoded`` on a validated snapshot. Each candidate
must return the same identity or the same canonical error for every probe, through
the Python API, the CLI, and the export path.
"""

from __future__ import annotations

from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from callsigner import cli  # noqa: E402
from callsigner.codec import Code, decode, encode  # noqa: E402
from callsigner.errors import CallSignerError, RegistryError  # noqa: E402
from callsigner.portfolio import ExportColumn, ExportRow, build_export  # noqa: E402
from callsigner.project import ProjectGraph  # noqa: E402
from callsigner.registry import Registry, validate_update  # noqa: E402
from experiments.lookup import backends, sidecar  # noqa: E402

SURFACES = ("v", "b", "e")


def _replay():
    spec = importlib.util.spec_from_file_location(
        "case_replay", ROOT / "examples/case_portfolios/replay.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _fixtures():
    """Yield (name, registry bytes, graph bytes, evaluation time) for every checked pair."""
    harbor = json.loads((ROOT / "examples/project/codes.json").read_text(encoding="utf-8"))
    yield ("harbor", (ROOT / "examples/project/registry.json").read_bytes(),
           (ROOT / "examples/project/graph.json").read_bytes(), harbor["at"])
    index = json.loads((ROOT / "examples/heading-index/heading-index.json").read_text("utf-8"))
    yield ("heading-index", (ROOT / "examples/heading-index/registry.json").read_bytes(),
           (ROOT / "examples/heading-index/graph.json").read_bytes(), index["at"])
    replay = _replay()
    for case in replay.CASES:
        artifacts = replay.reproduce(ROOT / "examples/case_portfolios" / case)
        receipt = json.loads(artifacts["receipt.json"])
        for column in receipt["columns"]:
            yield (f"{case}/{column['label']}", artifacts[column["registry"]],
                   artifacts[column["graph"]], receipt["at"])


FIXTURES = list(_fixtures())


def outcome(action):
    """The complete result or the canonical error, in a comparable form."""
    try:
        return ("ok", action())
    except CallSignerError as error:
        return (type(error).__name__, str(error))


def probes(registry: Registry) -> list[Code]:
    """Members on every surface, both ends of the range, neighbours, and foreign scopes."""
    scope = {"namespace": registry.namespace, "epoch": registry.epoch}
    values = sorted(int(entry.code_value, 16) for entry in registry.entries)
    wanted = set(values)
    for value in values:
        wanted.update((value - 1, value + 1))
    wanted.update(((values[0] + values[-1]) // 2, 1, (1 << 128) - 2, values[0] - 1, values[-1] + 1))
    result = []
    for value in sorted(v for v in wanted if 0 < v < (1 << 128) - 1):
        raw = value.to_bytes(16, "big")
        result.extend(decode(encode(raw, **scope, surface=surface)) for surface in SURFACES)
    member = values[0].to_bytes(16, "big")
    result.append(Code("other-" + registry.namespace[:8], registry.epoch, "b", member))
    result.append(Code(registry.namespace, registry.epoch + 1, "v", member))
    return result


@pytest.mark.parametrize("name,registry_bytes,graph_bytes,at", FIXTURES,
                         ids=[item[0] for item in FIXTURES])
def test_every_backend_returns_the_oracle_result_or_error(name, registry_bytes, graph_bytes, at):
    registry = Registry.from_json(registry_bytes)
    graph = ProjectGraph.from_json(graph_bytes, registry=registry)
    items = probes(registry)
    oracle = [outcome(lambda parsed=parsed: registry.expand_decoded(parsed)) for parsed in items]
    assert {kind for kind, _ in oracle} == {"ok", "RegistryError"}

    good = sidecar.build(registry)
    candidates = {
        "sorted-sidecar": sidecar.Resolver(
            registry, sidecar.build(registry, algorithm=sidecar.ALGORITHM_SORTED), audit=True),
        "piecewise-sidecar": sidecar.Resolver(registry, good, audit=True),
        "zero-epsilon-sidecar": sidecar.Resolver(registry, sidecar.build(registry, epsilon=0)),
        "truncated-sidecar": sidecar.Resolver(registry, good[:-3]),
        "no-sidecar": sidecar.Resolver(registry),
    }
    for label, resolver in candidates.items():
        got = [outcome(lambda parsed=parsed, resolver=resolver: resolver.expand_decoded(parsed))
               for parsed in items]
        assert got == oracle, (name, label)
        assert resolver.counts["mismatch"] == 0
    assert candidates["truncated-sidecar"].unavailable in ("truncated", "damaged")
    assert candidates["piecewise-sidecar"].counts["fallback"] == 0

    # The in-memory structures agree on positions for the same key set.
    keys = sorted(int(entry.code_value, 16) for entry in registry.entries)
    truth = {key: position for position, key in enumerate(keys)}
    for cls in backends.ALL:
        structure = cls(keys)
        for parsed in items:
            value = int.from_bytes(parsed.value, "big")
            assert structure.find(value) == truth.get(value, -1), (name, structure.name)

    # The envelope facade and the graph agree with the decoded lookup.
    for parsed, expected in zip(items, oracle, strict=True):
        code = encode(parsed.value, namespace=parsed.namespace, epoch=parsed.epoch,
                      surface=parsed.surface)
        assert outcome(lambda code=code: registry.expand(code)) == expected
        typed = outcome(lambda code=code: graph.resolve(code))
        again = outcome(lambda parsed=parsed: graph.resolve_decoded(parsed))
        assert typed == again
        if expected[0] != "ok":
            assert typed == expected


@pytest.mark.parametrize("name,registry_bytes,graph_bytes,at", FIXTURES,
                         ids=[item[0] for item in FIXTURES])
def test_cli_and_export_agree_with_the_python_api(name, registry_bytes, graph_bytes, at,
                                                  tmp_path, capsys):
    registry = Registry.from_json(registry_bytes)
    graph = ProjectGraph.from_json(graph_bytes, registry=registry)
    (tmp_path / "registry.json").write_bytes(registry_bytes)
    (tmp_path / "graph.json").write_bytes(graph_bytes)
    scope = {"namespace": registry.namespace, "epoch": registry.epoch}
    values = sorted(int(entry.code_value, 16) for entry in registry.entries)
    chosen = [values[0], values[-1], values[len(values) // 2], values[0] + 1]
    rows = []
    for number, value in enumerate(chosen):
        code = encode(value.to_bytes(16, "big"), **scope, surface=SURFACES[number % 3])
        rows.append(ExportRow(f"ROW {number}", code))
        expected = outcome(lambda code=code: registry.expand(code))
        status = cli.main(["expand", code, "--registry", str(tmp_path / "registry.json"),
                           "--sha256", registry.sha256, "--at", at])
        captured = capsys.readouterr()
        if expected[0] == "ok":
            assert status == 0
            printed = json.loads(captured.out)
            assert printed["identity"] == expected[1].to_dict()
            assert printed["registry_sha256"] == registry.sha256
        else:
            assert status == 2
            assert json.loads(captured.err) == {"error": expected[0], "message": expected[1]}
    foreign = encode(values[0].to_bytes(16, "big"), namespace="elsewhere", epoch=9, surface="b")
    rows.append(ExportRow("FOREIGN", foreign))

    instant = datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    direct = build_export(title="CONFORMANCE", at=instant,
                          columns=[ExportColumn("ONLY", registry, graph)], rows=rows)
    cells = [row["cells"][0] for row in json.loads(direct.metadata)["rows"]]
    for row, cell in zip(rows, cells, strict=True):
        kind, value = outcome(lambda row=row: registry.expand(row.code))
        if kind == "ok":
            assert cell["status"] in ("typed", "registry-only")
            assert cell["canonical_id"] == value.canonical_id
        elif "does not match" in value:
            assert cell == {"status": "out-of-scope"}
        else:
            assert cell == {"status": "absent"}
    spec = {"format": "callsigner-portfolio-export-input-v1", "title": "CONFORMANCE", "at": at,
            "columns": [{"label": "ONLY", "registry": "registry.json",
                         "registry_sha256": registry.sha256, "graph": "graph.json",
                         "graph_sha256": graph.sha256}],
            "rows": [{"label": row.label, "code": row.code} for row in rows]}
    (tmp_path / "spec.json").write_text(json.dumps(spec), encoding="utf-8")
    assert cli.main(["portfolio", "export", str(tmp_path / "spec.json"),
                     "--output-dir", str(tmp_path / "out")]) == 0
    capsys.readouterr()
    assert (tmp_path / "out/portfolio.json").read_bytes() == direct.metadata
    assert (tmp_path / "out/portfolio.png").read_bytes() == direct.png


def test_same_epoch_addition_and_epoch_transition_keep_backends_exact():
    document = json.loads((ROOT / "examples/project/registry.json").read_text(encoding="utf-8"))
    first = Registry.from_dict(document)
    added = json.loads(json.dumps(document))
    added["version"] = "1.1.0"
    added["entries"].append({"canonical_id": "01a1e6cd-a800-7000-8000-0000000000ff",
                             "callsign": "ADDED", "code_value": "00" * 15 + "7b"})
    second = Registry.from_dict(added)
    validate_update(first, second)
    rotated_document = json.loads(json.dumps(document))
    rotated_document.update(version="2.0.0", epoch=document["epoch"] + 1)
    rotated = Registry.from_dict(rotated_document)
    validate_update(first, rotated)

    new_code = decode(encode(bytes.fromhex("00" * 15 + "7b"), namespace=first.namespace,
                             epoch=first.epoch, surface="b"))
    for registry in (first, second, rotated):
        for resolver in (registry, sidecar.Resolver(registry, sidecar.build(registry), audit=True)):
            for parsed in probes(first) + [new_code]:
                got = outcome(lambda r=resolver, c=parsed: r.expand_decoded(c))
                assert got == outcome(lambda r=registry, c=parsed: r.expand_decoded(c))
    # Existing bindings are unchanged by the addition and unreachable after rotation.
    for entry in first.entries:
        parsed = decode(encode(bytes.fromhex(entry.code_value), namespace=first.namespace,
                               epoch=first.epoch, surface="v"))
        assert second.expand_decoded(parsed) == entry
        with pytest.raises(RegistryError, match="namespace or epoch"):
            rotated.expand_decoded(parsed)
    assert second.expand_decoded(new_code).callsign == "ADDED"
    with pytest.raises(RegistryError, match="not present"):
        first.expand_decoded(new_code)
    # A sidecar built before the addition is stale for the new snapshot.
    assert sidecar.Resolver(second, sidecar.build(first)).unavailable == "stale-parent"


def test_fixture_replays_reproduce_pins_json_png_and_citations():
    replay = _replay()
    for case in replay.CASES:
        artifacts = replay.reproduce(ROOT / "examples/case_portfolios" / case)
        replay.check_published(case, artifacts)
        receipt = json.loads(artifacts["receipt.json"])
        assert {column["citation"]["status"] for column in receipt["columns"]} <= {
            "verified", "unavailable"}
        assert receipt["columns"][0]["citation"]["status"] == "verified"
    comparison = json.loads((ROOT / "examples/case_portfolios/seedbank/lookup-comparison.json")
                            .read_text(encoding="utf-8"))
    for column in comparison["columns"]:
        assert column["paths"]["unavailable"] == {
            "admitted": False, "diagnostic": "stale-parent", "accelerated_lookups": 0,
            "exact_fallback_lookups": len(column["results"])}
        assert column["paths"]["piecewise-linear"]["exact_fallback_lookups"] == 0
