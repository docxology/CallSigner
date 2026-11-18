"""Reproduce the three supplemental CallSigner portfolio handoffs and their PNGs."""

from __future__ import annotations

import argparse
import json
import struct
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from callsigner import derive
from callsigner.codec import derive_value
from callsigner.project import ProjectGraph
from callsigner.registry import Registry

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
HARBOR = ROOT / "examples/project"
PORTFOLIOS = ROOT / "examples/portfolios"
AS_OF = "2026-11-17T12:00:00Z"
YARD_IDS = {
    "YARD": "01a1e6cd-a800-7000-8000-000000000101",
    "INSPECT": "01a1e6cd-a800-7000-8000-000000000102",
    "CREW": "01a1e6cd-a800-7000-8000-000000000103",
}
YARD_REGISTRY = "9d32aba4742c826edc87758d0719c92fd49985bb586076a5c3a6993bc052a919"
YARD_GRAPH = "0f80536e3fe18ff0e64857f0ae30044d50926ee0eb8b2aa497c5f4d258282778"
CASES = (
    (
        "closure", "FIELD DEPENDENCY CLOSURE",
        ("FULL", "FIELD PAIRED"),
        (
            ("HARBOR", "harbor", "HARBOR", "b"),
            ("INSPECT", "harbor", "INSPECT", "b"),
            ("CHECKLIST", "harbor", "CHECKLIST", "b"),
            ("FIELD", "harbor", "FIELD", "b"),
            ("PUBLISH", "harbor", "PUBLISH", "b"),
        ),
        (
            ("typed", "typed"), ("typed", "typed"), ("typed", "typed"),
            ("typed", "typed"), ("typed", "absent"),
        ),
    ),
    (
        "packaging", "REVIEW PACKAGING",
        ("FULL", "REVIEW GRAPH", "REVIEW PAIRED"),
        (
            ("INSPECT", "harbor", "INSPECT", "v"),
            ("PUBLISH", "harbor", "PUBLISH", "v"),
            ("FIELD", "harbor", "FIELD", "v"),
        ),
        (("typed", "registry-only", "absent"), ("typed", "typed", "typed"), ("typed", "typed", "typed")),
    ),
    (
        "composition", "HARBOR AND YARD SCOPES",
        ("FIELD PAIRED", "REVIEW PAIRED", "YARD FULL"),
        (
            ("HARBOR INSPECT", "harbor", "INSPECT", "e"),
            ("HARBOR PUBLISH", "harbor", "PUBLISH", "e"),
            ("HARBOR CHECKLIST", "harbor", "CHECKLIST", "e"),
            ("YARD INSPECT", "yard", "INSPECT", "b"),
        ),
        (
            ("typed", "absent", "out-of-scope"),
            ("absent", "typed", "out-of-scope"),
            ("typed", "typed", "out-of-scope"),
            ("out-of-scope", "out-of-scope", "typed"),
        ),
    ),
)


def json_bytes(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def run_python(*arguments: str) -> None:
    """Use the current interpreter for both public commands."""
    reply = subprocess.run(
        [sys.executable, "-B", *arguments], stdin=subprocess.DEVNULL,
        capture_output=True, text=True, encoding="utf-8", timeout=30, check=False,
    )
    if reply.returncode:
        detail = reply.stderr.strip().splitlines()
        raise ValueError(f"replay command failed ({reply.returncode}): {detail[-1][:240] if detail else ''}")


def yard_fixture():
    """Create a three-record example with a separate namespace and public seed."""
    context = {"namespace": "yard", "epoch": 1}
    seed = bytes(range(32))  # Published synthetic input.
    registry = Registry.from_dict({
        "format": "callsigner-registry", "schema_version": "1.0.0", "version": "1.0.0",
        **context, "generated": "2026-11-17T00:00:00Z", "expires": "2027-11-17T00:00:00Z",
        "entries": [
            {
                "canonical_id": identity, "callsign": name, "tags": ["example"],
                "code_value": derive_value(seed, identity, **context).hex(),
            }
            for name, identity in YARD_IDS.items()
        ],
    })
    graph = ProjectGraph.from_json(json_bytes({
        "format": "callsigner-project-graph", "schema_version": "1.0.0",
        "registry_sha256": registry.sha256,
        "records": [
            {
                "canonical_id": YARD_IDS[name], "kind": kind, "title": title,
                "relations": [{"relation": relation, "target": YARD_IDS[target]} for relation, target in edges],
            }
            for name, kind, title, edges in (
                ("YARD", "project", "Equipment Yard", (("contains", "INSPECT"), ("contains", "CREW"))),
                ("INSPECT", "task", "Inspect the gantry", (("assigned-to", "CREW"),)),
                ("CREW", "entity", "Yard crew", ()),
            )
        ],
    }), registry=registry)
    return registry, graph, derive(seed, YARD_IDS["INSPECT"], surface="b", **context)


def prepare_inputs(directory: Path):
    inputs = directory / "inputs"
    inputs.mkdir()
    harbor = inputs / "harbor"
    run_python(str(PORTFOLIOS / "replay.py"), "--emit", str(harbor))
    receipt_data = (PORTFOLIOS / "results.json").read_bytes()
    if (harbor / "results.json").read_bytes() != receipt_data:
        raise ValueError("Harbor projections differ from the published fixture")
    views = json.loads(receipt_data)["portfolios"]
    harbor_codes = json.loads((HARBOR / "codes.json").read_bytes())
    if harbor_codes["at"] != AS_OF:
        raise ValueError("Harbor evaluation instant differs from the supplement")
    cases = harbor_codes["codes"]

    columns = {}
    for label, portfolio, mode in (
        ("FULL", "full", "full"),
        ("FIELD PAIRED", "field", "paired"),
        ("REVIEW GRAPH", "review", "graph-only"),
        ("REVIEW PAIRED", "review", "paired"),
    ):
        bundle = views[portfolio]["bundles"][mode]
        columns[label] = {
            "label": label,
            "registry": f"inputs/harbor/{bundle['registry']}",
            "graph": f"inputs/harbor/{bundle['graph']}",
            "registry_sha256": bundle["registry_sha256"],
            "graph_sha256": bundle["graph_sha256"],
        }
    registry, graph, yard_code = yard_fixture()
    if (registry.sha256, graph.sha256) != (YARD_REGISTRY, YARD_GRAPH):
        raise ValueError("Yard registry or graph differs from its published pin")
    (inputs / "yard-registry.json").write_bytes(registry.to_json())
    (inputs / "yard-graph.json").write_bytes(graph.to_json())
    columns["YARD FULL"] = {
        "label": "YARD FULL",
        "registry": "inputs/yard-registry.json", "registry_sha256": YARD_REGISTRY,
        "graph": "inputs/yard-graph.json", "graph_sha256": YARD_GRAPH,
    }
    return cases, yard_code, columns


def reproduce(directory: Path) -> bytes:
    cases, yard_code, available = prepare_inputs(directory)
    outputs = []
    for name, title, columns, rows, expected in CASES:
        spec = {
            "format": "callsigner-portfolio-export-input-v1", "title": title, "at": AS_OF,
            "columns": [available[label] for label in columns],
            "rows": [
                {"label": label, "code": cases[callsign]["surfaces"][surface] if source == "harbor" else yard_code}
                for label, source, callsign, surface in rows
            ],
        }
        spec_path = directory / f"{name}.input.json"
        spec_bytes = json_bytes(spec)
        spec_path.write_bytes(spec_bytes)
        result = directory / name
        run_python("-m", "callsigner", "portfolio", "export", str(spec_path), "--output-dir", str(result))

        metadata = (result / "portfolio.json").read_bytes()
        png = (result / "portfolio.png").read_bytes()
        parsed = json.loads(metadata)
        actual = tuple(tuple(cell["status"] for cell in row["cells"]) for row in parsed["rows"])
        if actual != expected:
            raise ValueError(f"unexpected portfolio outcomes for {name}")
        if tuple(row["label"] for row in parsed["rows"]) != tuple(row[0] for row in rows):
            raise ValueError(f"row order changed for {name}")
        if tuple(column["label"] for column in parsed["columns"]) != columns:
            raise ValueError(f"column order changed for {name}")
        if not png.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR") or len(png) < 24:
            raise ValueError(f"invalid PNG or missing IHDR for {name}")
        width, height = struct.unpack(">II", png[16:24])
        png_sha256 = sha256(png).hexdigest()
        if parsed["png"] != {
            "sha256": png_sha256, "width": width, "height": height,
            "profile": "callsigner-indexed-png-v1",
        }:
            raise ValueError(f"PNG and structured metadata disagree for {name}")
        outputs.append({
            "case": name, "columns": len(columns), "rows": len(rows), "width": width, "height": height,
            "input_sha256": sha256(spec_bytes).hexdigest(),
            "portfolio_sha256": sha256(metadata).hexdigest(),
            "png_sha256": png_sha256,
        })
    receipt = json_bytes({"format": "callsigner-supplement-replay-v1", "at": AS_OF, "cases": outputs})
    (directory / "receipt.json").write_bytes(receipt)
    return receipt


def check(directory: Path) -> None:
    receipt = reproduce(directory)
    if (HERE / "receipt.json").read_bytes() != receipt:
        raise ValueError("supplement receipt differs from the published fixture")
    for name, *_ in CASES:
        current = directory / name
        expected_png = ROOT / "manuscript/figures" / f"supplement-{name}.png"
        if (current / "portfolio.png").read_bytes() != expected_png.read_bytes():
            raise ValueError(f"supplement-{name}.png differs from the published figure")
        if (current / "portfolio.json").read_bytes() != (HERE / f"{name}.json").read_bytes():
            raise ValueError(f"{name}.json differs from the published structured export")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="compare the three frozen PNG and JSON pairs")
    mode.add_argument("--emit", type=Path, metavar="NEW_DIRECTORY", help="write inputs, receipts and outputs")
    args = parser.parse_args()
    try:
        if args.check:
            with TemporaryDirectory(prefix="callsigner-supplement-") as scratch:
                check(Path(scratch))
            print("Verified three supplemental exports and all 31 lookup outcomes.")
        else:
            target = args.emit.resolve()
            target.mkdir()
            reproduce(target)
            print(target)
    except (OSError, KeyError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
