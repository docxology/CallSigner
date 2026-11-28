"""Explicit offline CLI. Secrets are read from files, never command arguments."""

from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from importlib.resources import files
import json
import os
from pathlib import Path
import sys
from typing import TYPE_CHECKING

from . import __version__
from ._files import read_regular as _read_regular
from .codec import decode, derive, verify
from .errors import CallSignerError
from .limits import MAX_PORTFOLIO_SPEC_BYTES, MAX_REGISTRY_BYTES, SEED_BYTES

if TYPE_CHECKING:
    from .portfolio import PortfolioExport
    from .project import ProjectRecord
    from .registry import Registry

__all__ = ["MAX_REGISTRY_BYTES", "main", "parser"]


def _json(value: object) -> None:
    output = json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)
    # Preserve Unicode values even when stdout uses a limited encoding.
    if sys.stdout.encoding and not output.isascii():
        try:
            output.encode(sys.stdout.encoding, errors="strict")
        except UnicodeEncodeError:
            output = json.dumps(value, ensure_ascii=True, sort_keys=True, allow_nan=False)
    print(output)


def _seed(path: Path) -> bytes:
    value = _read_regular(path, SEED_BYTES + 1, "Seed file")
    if len(value) != SEED_BYTES:
        raise CallSignerError("Seed file must contain exactly 32 raw bytes")
    return value


def _snapshot(path: Path, pin: str | None = None) -> Registry:
    from ._loading import load_registry

    return load_registry(path, pin)


def _instant(value: str | None) -> datetime:
    if value is None:
        return datetime.now(timezone.utc)
    try:
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError as exc:
        raise CallSignerError("Time must be a valid UTC YYYY-MM-DDTHH:MM:SSZ value") from exc
    if parsed.isoformat(timespec="seconds").replace("+00:00", "Z") != value:
        raise CallSignerError("Time must use canonical UTC second precision")
    return parsed


def _project_record(record: ProjectRecord) -> dict[str, object]:
    return {**record.to_dict(), "callsign": record.callsign}


def _project(args: argparse.Namespace) -> None:
    from ._loading import load_graph
    from .project import project_graph_schema

    if args.operation == "schema":
        _json(project_graph_schema())
        return
    snapshot = _snapshot(args.registry, args.sha256)
    if args.operation == "canonicalize":
        graph = load_graph(args.path, snapshot, args.graph_sha256)
        sys.stdout.buffer.write(graph.to_json())
        return
    snapshot.check_freshness(_instant(args.at))
    graph = load_graph(args.graph, snapshot, args.graph_sha256)
    result = {
        "namespace": snapshot.namespace,
        "epoch": snapshot.epoch,
        "registry_version": snapshot.version,
        "registry_sha256": snapshot.sha256,
        "graph_sha256": graph.sha256,
        "freshness": "checked",
        "assurance": "local-registry-and-project-membership",
        "counterparty_authenticated": False,
    }
    if args.operation == "validate":
        _json({
            **result,
            "valid": True,
            "records": len(graph.records),
            "relations": sum(len(record.relations) for record in graph.records),
        })
        return
    record = graph.resolve(args.code)
    view = {**result, "record": _project_record(record)}
    if record.kind == "project":
        view["members"] = [_project_record(member) for member in graph.members(record.canonical_id)]
    _json(view)


def _portfolio_input(path: Path) -> dict:
    from .portfolio import INPUT_FORMAT, MAX_COLUMNS, MAX_ROWS
    from .registry import _duplicate_free_object

    limit = MAX_PORTFOLIO_SPEC_BYTES
    raw = _read_regular(path, limit + 1, "Portfolio specification")
    if len(raw) > limit:
        raise CallSignerError("Portfolio specification exceeds the 64 KiB input limit")
    try:
        document = json.loads(raw.decode("utf-8"), object_pairs_hook=_duplicate_free_object)
    except (ValueError, RecursionError) as exc:
        raise CallSignerError("Portfolio specification must be duplicate-free UTF-8 JSON") from exc
    if (
        not isinstance(document, dict)
        or set(document) != {"format", "title", "at", "columns", "rows"}
        or document["format"] != INPUT_FORMAT
        or not isinstance(document["title"], str)
        or not isinstance(document["at"], str)
    ):
        raise CallSignerError("Portfolio specification does not match its versioned input shape")
    for key, maximum, fields in (
        ("columns", MAX_COLUMNS, {"label", "registry", "registry_sha256", "graph", "graph_sha256"}),
        ("rows", MAX_ROWS, {"label", "code"}),
    ):
        items = document[key]
        if not isinstance(items, list) or not 1 <= len(items) <= maximum:
            raise CallSignerError(f"Portfolio specification requires 1–{maximum} {key}")
        if any(
            not isinstance(item, dict) or set(item) != fields
            or any(not isinstance(value, str) for value in item.values())
            for item in items
        ):
            raise CallSignerError(f"Portfolio specification {key} have invalid fields")
    if any(
        not column[key] or "\0" in column[key]
        for column in document["columns"]
        for key in ("registry", "graph")
    ):
        raise CallSignerError("Portfolio specification requires nonempty snapshot paths without NUL")
    return document


def _write_portfolio(output: Path, artifact: PortfolioExport) -> None:
    try:
        output.mkdir(mode=0o700)
    except OSError as exc:
        raise CallSignerError("Portfolio output requires a new directory with an existing parent") from exc

    png = output / "portfolio.png"
    pending = output / ".portfolio.json.pending"
    try:
        with png.open("xb") as stream:
            stream.write(artifact.png)
            stream.flush()
            os.fsync(stream.fileno())
        with pending.open("xb") as stream:
            stream.write(artifact.metadata)
            stream.flush()
            os.fsync(stream.fileno())
        # Canonical metadata is the completion marker. A partial image alone is
        # never a verifiable portfolio, including after abrupt interruption.
        pending.replace(output / "portfolio.json")
    except OSError as exc:
        try:
            pending.unlink(missing_ok=True)
            png.unlink(missing_ok=True)
            output.rmdir()
        except OSError:
            pass
        raise CallSignerError("Cannot write complete portfolio output") from exc


def _portfolio_export(args: argparse.Namespace) -> None:
    from ._loading import SnapshotLoader
    from .portfolio import ExportColumn, ExportRow, build_export

    document = _portfolio_input(args.spec)
    at = _instant(document["at"])
    base = args.spec.parent
    columns = []
    # Columns that name identical bytes under identical pins share one validated
    # snapshot. Each file is still read per column and each pin is still checked.
    loader = SnapshotLoader()
    for column in document["columns"]:
        registry = loader.registry(base / column["registry"], column["registry_sha256"])
        graph = loader.graph(base / column["graph"], registry, column["graph_sha256"])
        columns.append(ExportColumn(column["label"], registry, graph))
    rows = [ExportRow(**row) for row in document["rows"]]
    artifact = build_export(title=document["title"], at=at, columns=columns, rows=rows)
    _write_portfolio(args.output_dir, artifact)
    _json({
        "png_sha256": artifact.png_sha256,
        "metadata_sha256": artifact.metadata_sha256,
        "width": artifact.width,
        "height": artifact.height,
        "rows": len(rows),
        "columns": len(columns),
    })


def _portfolio_verify(args: argparse.Namespace) -> None:
    from .limits import MAX_PORTFOLIO_METADATA_BYTES, MAX_PORTFOLIO_PNG_BYTES
    from .portfolio import verify_export

    metadata = _read_regular(args.directory / "portfolio.json", MAX_PORTFOLIO_METADATA_BYTES + 1,
                             "Portfolio metadata")
    png = _read_regular(args.directory / "portfolio.png", MAX_PORTFOLIO_PNG_BYTES + 1,
                        "Portfolio PNG")
    receipt = verify_export(
        metadata, png,
        expected_metadata_sha256=args.metadata_sha256,
        expected_png_sha256=args.png_sha256,
    )
    _json({"verified": True, **asdict(receipt)})


def parser() -> argparse.ArgumentParser:
    result = argparse.ArgumentParser(prog="callsigner", description=__doc__)
    result.add_argument("--version", action="version", version=__version__)
    commands = result.add_subparsers(dest="command", required=True)
    for name in ("derive", "verify"):
        command = commands.add_parser(name)
        command.add_argument("canonical_id")
        if name == "verify":
            command.add_argument("code")
        else:
            command.add_argument("--surface", choices=("v", "b", "e"), default="v")
        command.add_argument("--seed-file", type=Path, required=True)
        command.add_argument("--namespace", required=True)
        command.add_argument("--epoch", type=int, required=True)
    command = commands.add_parser("decode")
    command.add_argument("code")
    command = commands.add_parser("expand")
    command.add_argument("code")
    command.add_argument("--registry", type=Path, required=True)
    command.add_argument("--sha256", required=True, help="Trusted canonical snapshot SHA-256")
    command.add_argument("--at", help="Explicit UTC freshness time; default is current UTC")
    commands.add_parser("schema")
    registry = commands.add_parser("registry").add_subparsers(dest="operation", required=True)
    for name in ("validate", "canonicalize"):
        command = registry.add_parser(name)
        command.add_argument("path", type=Path)
        command.add_argument("--sha256")
        if name == "validate":
            command.add_argument("--at", help="Check freshness at this explicit UTC instant")
    command = registry.add_parser("diff")
    command.add_argument("old", type=Path)
    command.add_argument("new", type=Path)
    command.add_argument("--old-sha256", help="Trusted canonical SHA-256 of the old snapshot")
    command.add_argument("--new-sha256", help="Trusted canonical SHA-256 of the new snapshot")
    command.add_argument("--check-update", action="store_true", help="Enforce snapshot update rules")
    project = commands.add_parser("project", help="Inspect a pinned project graph")
    graph = project.add_subparsers(dest="operation", required=True)
    graph.add_parser("schema", help="Print the bundled project graph JSON Schema")
    canonicalize = graph.add_parser("canonicalize", help="Write canonical graph bytes")
    canonicalize.add_argument("path", type=Path)
    canonicalize.add_argument("--registry", type=Path, required=True)
    canonicalize.add_argument("--sha256", required=True, help="Trusted canonical registry SHA-256")
    canonicalize.add_argument("--graph-sha256", help="Optional trusted canonical graph SHA-256")
    for name in ("validate", "resolve"):
        command = graph.add_parser(name)
        if name == "resolve":
            command.add_argument("code")
        command.add_argument("--registry", type=Path, required=True)
        command.add_argument("--sha256", required=True, help="Trusted canonical registry SHA-256")
        command.add_argument("--graph", type=Path, required=True)
        command.add_argument("--graph-sha256", required=True, help="Trusted canonical graph SHA-256")
        command.add_argument("--at", help="Explicit UTC freshness time; default is current UTC")
    portfolio = commands.add_parser("portfolio", help="Export and verify portfolio lookups")
    portfolio_commands = portfolio.add_subparsers(dest="operation", required=True)
    export = portfolio_commands.add_parser("export", help="Write an ordered JSON and PNG pair")
    export.add_argument("spec", type=Path, help="Versioned portfolio specification JSON")
    export.add_argument("--output-dir", type=Path, required=True, help="New directory for the export")
    verify_pair = portfolio_commands.add_parser("verify", help="Check an exported JSON and PNG pair")
    verify_pair.add_argument("directory", type=Path, help="Directory containing portfolio.json and portfolio.png")
    verify_pair.add_argument("--metadata-sha256", required=True, help="Trusted SHA-256 of the JSON bytes")
    verify_pair.add_argument("--png-sha256", required=True, help="Trusted SHA-256 of the PNG bytes")
    return result


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "derive":
            code = derive(_seed(args.seed_file), args.canonical_id, namespace=args.namespace,
                          epoch=args.epoch, surface=args.surface)
            _json({"code": code, "assurance": "seed-derived-identifier"})
        elif args.command == "verify":
            valid = verify(_seed(args.seed_file), args.canonical_id, args.code,
                           namespace=args.namespace, epoch=args.epoch)
            _json({"verified": valid, "assurance": "shared-secret-derivation",
                   "counterparty_authenticated": False})
            return 0 if valid else 1
        elif args.command == "decode":
            parsed = decode(args.code)
            _json({"namespace": parsed.namespace, "epoch": parsed.epoch,
                   "surface": parsed.surface, "code_value": parsed.value.hex(),
                   "checksum_valid": True, "counterparty_authenticated": False})
        elif args.command == "expand":
            snapshot = _snapshot(args.registry, args.sha256)
            snapshot.check_freshness(_instant(args.at))
            identity = snapshot.expand(args.code)
            _json({"identity": asdict(identity), "namespace": snapshot.namespace,
                   "epoch": snapshot.epoch, "registry_version": snapshot.version,
                   "registry_sha256": snapshot.sha256, "assurance": "local-registry-membership",
                   "counterparty_authenticated": False})
        elif args.command == "schema":
            schema = files("callsigner").joinpath("schemas", "registry-v1.schema.json")
            value = schema.read_text(encoding="utf-8")
            _json(json.loads(value))
        elif args.command == "project":
            _project(args)
        elif args.command == "portfolio":
            if args.operation == "export":
                _portfolio_export(args)
            else:
                _portfolio_verify(args)
        elif args.operation in ("validate", "canonicalize"):
            snapshot = _snapshot(args.path, args.sha256)
            if args.operation == "canonicalize":
                sys.stdout.buffer.write(snapshot.to_json())
            else:
                check_freshness = args.at is not None
                if check_freshness:
                    snapshot.check_freshness(_instant(args.at))
                _json({"valid": True, "namespace": snapshot.namespace, "epoch": snapshot.epoch,
                       "version": snapshot.version, "sha256": snapshot.sha256,
                       "entries": len(snapshot.entries),
                       "freshness": "checked" if check_freshness else "not-checked",
                       "signature_verified": False})
        else:
            from .registry import diff_registries, validate_update

            old = _snapshot(args.old, args.old_sha256)
            new = _snapshot(args.new, args.new_sha256)
            if args.check_update:
                validate_update(old, new)
            _json(diff_registries(old, new))
        return 0
    except ValueError as exc:
        print(json.dumps({"error": type(exc).__name__, "message": str(exc)},
                         ensure_ascii=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
