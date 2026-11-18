"""Explicit offline CLI. Secrets are read from files, never command arguments."""

from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
from importlib.resources import files
import json
import os
from pathlib import Path
import stat
import sys
from typing import TYPE_CHECKING

from . import __version__
from .codec import decode, derive, verify
from .errors import CallSignerError

if TYPE_CHECKING:
    from .project import ProjectRecord

MAX_REGISTRY_BYTES = 5 * 1024 * 1024


def _json(value: object) -> None:
    print(json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False))


def _read_regular(path: Path, maximum: int, label: str) -> bytes:
    try:
        # O_NONBLOCK avoids waiting on a FIFO before fstat can reject it.
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise CallSignerError(f"{label} must be a regular file")
            return stream.read(maximum)
    except OSError as exc:
        raise CallSignerError(f"Cannot read {label.lower()}") from exc


def _seed(path: Path) -> bytes:
    value = _read_regular(path, 33, "Seed file")
    if len(value) != 32:
        raise CallSignerError("Seed file must contain exactly 32 raw bytes")
    return value


def _snapshot(path: Path, pin: str | None = None):
    from .registry import Registry

    payload = _read_regular(path, MAX_REGISTRY_BYTES + 1, "Registry file")
    return Registry.from_json(payload, expected_sha256=pin)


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
    from .project import MAX_PROJECT_GRAPH_BYTES, ProjectGraph, project_graph_schema

    if args.operation == "schema":
        _json(project_graph_schema())
        return
    snapshot = _snapshot(args.registry, args.sha256)
    snapshot.check_freshness(_instant(args.at))
    payload = _read_regular(args.graph, MAX_PROJECT_GRAPH_BYTES + 1, "Project graph file")
    graph = ProjectGraph.from_json(payload, registry=snapshot, expected_sha256=args.graph_sha256)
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
    command.add_argument("--check-update", action="store_true")
    project = commands.add_parser("project", help="Inspect a pinned project graph")
    graph = project.add_subparsers(dest="operation", required=True)
    graph.add_parser("schema", help="Print the bundled project graph JSON Schema")
    for name in ("validate", "resolve"):
        command = graph.add_parser(name)
        if name == "resolve":
            command.add_argument("code")
        command.add_argument("--registry", type=Path, required=True)
        command.add_argument("--sha256", required=True, help="Trusted canonical registry SHA-256")
        command.add_argument("--graph", type=Path, required=True)
        command.add_argument("--graph-sha256", required=True, help="Trusted canonical graph SHA-256")
        command.add_argument("--at", help="Explicit UTC freshness time; default is current UTC")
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
            value = files("callsigner").joinpath("schemas/registry-v1.schema.json").read_text()
            _json(json.loads(value))
        elif args.command == "project":
            _project(args)
        elif args.operation in ("validate", "canonicalize"):
            snapshot = _snapshot(args.path, args.sha256)
            if args.operation == "canonicalize":
                sys.stdout.buffer.write(snapshot.to_json())
            else:
                if args.at:
                    snapshot.check_freshness(_instant(args.at))
                _json({"valid": True, "namespace": snapshot.namespace, "epoch": snapshot.epoch,
                       "version": snapshot.version, "sha256": snapshot.sha256,
                       "entries": len(snapshot.entries),
                       "freshness": "checked" if args.at else "not-checked",
                       "signature_verified": False})
        else:
            from .registry import diff_registries, validate_update

            old, new = _snapshot(args.old), _snapshot(args.new)
            if args.check_update:
                validate_update(old, new)
            _json(diff_registries(old, new))
        return 0
    except (CallSignerError, ValueError) as exc:
        print(json.dumps({"error": type(exc).__name__, "message": str(exc)},
                         ensure_ascii=True), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
