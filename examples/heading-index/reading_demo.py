"""Replay a heading lookup across full, graph-only, and paired snapshots."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import runpy
import sys

from callsigner import CallSignerError, decode, encode
from callsigner.portfolio import ExportColumn, ExportRow, build_export
from callsigner.registry import Registry

HERE = Path(__file__).resolve().parent
TITLE = "READING THE CALLSIGNER MANUSCRIPT"
PORTFOLIO_JSON = "reading-portfolio.json"
PORTFOLIO_PNG = "reading-portfolio.png"
SURFACE_JSON = "reading-surfaces.json"


def selections():
    """Return the exact published full files and two main-only views."""
    replay = runpy.run_path(str(HERE / "replay.py"))
    manifest, full_graph = replay["load_selected_fixture"]()
    full_registry = Registry.from_json(
        (HERE / "registry.json").read_bytes(), expected_sha256=manifest["registry_sha256"],
    )
    helpers = runpy.run_path(str(HERE.parent / "portfolios/replay.py"))
    members = {item["canonical_id"] for item in manifest["headings"].values() if item["level"] == 1}
    owner = manifest["project"]["canonical_id"]
    main_registry = helpers["selected_registry"](full_registry, members | {owner})
    project_view = helpers["project_view"]
    return manifest, (
        ExportColumn("FULL", full_registry, full_graph),
        ExportColumn("MAIN GRAPH", full_registry, project_view(full_graph, full_registry, owner, members)),
        ExportColumn("MAIN PAIRED", main_registry, project_view(full_graph, main_registry, owner, members)),
    )


def examples(manifest):
    harbor = json.loads((HERE.parent / "project/codes.json").read_bytes())
    return (
        ExportRow("INFO", manifest["headings"]["INFO"]["envelope"]),
        ExportRow("LEAK", manifest["headings"]["LEAK"]["envelope"]),
        ExportRow("HARBOR INSPECT", harbor["codes"]["INSPECT"]["surfaces"]["b"]),
    )


def compare(code):
    """Run the package against any canonical envelope and the three demo pairs."""
    manifest, columns = selections()
    return build_export(title=TITLE, at=datetime.fromisoformat(manifest["at"]),
                        columns=columns, rows=(ExportRow("QUERY", code),))


def artifacts():
    manifest, columns = selections()
    rows = examples(manifest)
    result = build_export(title=TITLE, at=datetime.fromisoformat(manifest["at"]), columns=columns, rows=rows)
    rendered = {}
    for row in rows:
        parsed = decode(row.code)
        rendered[row.label] = {
            "value": parsed.value.hex(),
            "envelopes": {
                surface: encode(parsed.value, namespace=parsed.namespace, epoch=parsed.epoch, surface=surface)
                for surface in ("b", "v", "e")
            },
        }
    surface_bytes = (json.dumps(rendered, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    return {PORTFOLIO_JSON: result.metadata, PORTFOLIO_PNG: result.png, SURFACE_JSON: surface_bytes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="reproduce the checked JSON, surface pairs, and PNG")
    emit = commands.add_parser("emit", help="write the complete comparison to a new directory")
    emit.add_argument("directory", type=Path)
    lookup = commands.add_parser("compare", help="compare any canonical envelope in the three views")
    lookup.add_argument("envelope")
    args = parser.parse_args()
    try:
        if args.command == "compare":
            sys.stdout.buffer.write(compare(args.envelope).metadata + b"\n")
            return 0
        content = artifacts()
        if args.command == "emit":
            args.directory.mkdir()
            for name, data in content.items():
                (args.directory / name).write_bytes(data)
        else:
            for name, data in content.items():
                if (HERE / name).read_bytes() != data:
                    raise ValueError(f"checked reading comparison differs: {name}")
    except (CallSignerError, OSError, ValueError) as exc:
        parser.exit(1, f"Reading comparison: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
