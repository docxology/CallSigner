"""Build and verify a portable portfolio evidence manifest for one bundle directory.

A manifest lists a bundle's files with their digests and states what each
column's citation check found. It carries no authority: verification shows the
bundle is internally consistent and matches the manifest, and nothing about
who produced it. Pass ``expected_sha256`` when the manifest's own digest
reached you through a channel you trust.
"""

from __future__ import annotations

from datetime import datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from jsonschema import Draft202012Validator

from callsigner.errors import CallSignerError
from callsigner.project import ProjectGraph
from callsigner.registry import Registry

FORMAT = "callsigner-evidence-manifest-v1"
NAME = "manifest.json"
MAX_MANIFEST_BYTES = 64 * 1024
MAX_FILES = 64
MAX_DOCUMENT_BYTES = 1024 * 1024
MAX_FILE_BYTES = 8 * 1024 * 1024
SCHEMA = json.loads(Path(__file__).with_name("evidence-manifest-v1.schema.json").read_bytes())


class ManifestError(ValueError):
    """The manifest or its bundle fails a check. ``code`` is stable; no file content is echoed."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def canonical(manifest: dict) -> bytes:
    return json.dumps(manifest, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode()


def from_receipt(receipt: dict, export: dict) -> dict:
    """Restate a standalone example receipt and its export as a manifest."""
    citation = receipt["citation"]
    return {
        "format": FORMAT, "title": receipt["title"], "scope": receipt["scope"], "at": receipt["at"],
        "inputs": {"rows": len(export["rows"]), "columns": len(export["columns"])},
        "columns": [{key: column[key] for key in ("label", "registry", "registry_sha256", "graph",
                                                  "graph_sha256", "citation")}
                    for column in receipt["columns"]],
        "citation": {"quote": citation["quote"],
                     **{role: {key: citation[role][key] for key in ("path", "sha256", "locator")}
                        for role in ("citing", "cited")}},
        "sha256": dict(receipt["sha256"]),
    }


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ManifestError("duplicate-key")
        result[key] = value
    return result


def _nonfinite(_value: str) -> None:
    raise ManifestError("not-json")


def _file(root: Path, relative: str, limit: int) -> bytes:
    path = root / relative
    # The schema already refuses absolute paths and dot segments; this refuses links.
    if path.is_symlink() or any(parent.is_symlink() for parent in path.parents
                                if root in parent.parents or parent == root):
        raise ManifestError("symlink")
    if not path.resolve().is_relative_to(root.resolve()):
        raise ManifestError("path-escapes-bundle")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
        try:
            info = os.fstat(descriptor)
            if not stat.S_ISREG(info.st_mode):
                raise ManifestError("missing-file")
            if info.st_size > limit:
                raise ManifestError("file-too-large")
            with os.fdopen(descriptor, "rb", closefd=False) as stream:
                data = stream.read(limit + 1)
        finally:
            os.close(descriptor)
    except (FileNotFoundError, NotADirectoryError, IsADirectoryError) as error:
        raise ManifestError("missing-file") from error
    except OSError as error:
        raise ManifestError("file-unreadable") from error
    if len(data) > limit:
        raise ManifestError("file-too-large")
    return data


def verify(bundle: Path, payload: bytes, *, expected_sha256: str | None = None) -> dict:
    """Check ``payload`` against the files under ``bundle`` and return a short report."""
    if type(payload) is not bytes or len(payload) > MAX_MANIFEST_BYTES:
        raise ManifestError("manifest-too-large")
    if expected_sha256 is not None and sha256(payload).hexdigest() != expected_sha256:
        raise ManifestError("manifest-pin-mismatch")
    try:
        manifest = json.loads(payload.decode("utf-8"), object_pairs_hook=_unique,
                              parse_constant=_nonfinite)
    except ManifestError:
        raise
    except (ValueError, RecursionError) as error:
        raise ManifestError("not-json") from error
    if next(Draft202012Validator(SCHEMA).iter_errors(manifest), None) is not None:
        raise ManifestError("schema")
    try:
        normalized = canonical(manifest)
    except (UnicodeError, ValueError) as error:
        raise ManifestError("not-json") from error
    if normalized != payload:
        raise ManifestError("not-canonical")
    listed = manifest["sha256"]
    if NAME in listed:
        raise ManifestError("lists-itself")
    if len(listed) > MAX_FILES:
        raise ManifestError("too-many-files")
    columns = manifest["columns"]
    if (manifest["inputs"]["columns"] != len(columns)
            or len({column["label"] for column in columns}) != len(columns)):
        raise ManifestError("inconsistent-inputs")
    try:
        at = datetime.fromisoformat(manifest["at"])
    except ValueError as error:
        raise ManifestError("invalid-evaluation-time") from error
    root = Path(bundle)
    documents = {manifest["citation"][role]["path"] for role in ("citing", "cited")}
    snapshot_paths = {column[kind] for column in columns for kind in ("registry", "graph")}
    data = {}
    for relative, digest in listed.items():
        content = _file(root, relative, MAX_DOCUMENT_BYTES if relative in documents else MAX_FILE_BYTES)
        if sha256(content).hexdigest() != digest:
            raise ManifestError("digest-mismatch")
        if relative in snapshot_paths:
            data[relative] = content
    for role in ("citing", "cited"):
        document = manifest["citation"][role]
        if listed.get(document["path"]) != document["sha256"]:
            raise ManifestError("document-not-pinned")
    # Recheck what cannot transfer between views: each column's own snapshot pair.
    for column in columns:
        if column["registry"] not in data or column["graph"] not in data:
            raise ManifestError("snapshot-not-listed")
        try:
            registry = Registry.from_json(data[column["registry"]],
                                          expected_sha256=column["registry_sha256"])
            ProjectGraph.from_json(data[column["graph"]], registry=registry,
                                   expected_sha256=column["graph_sha256"])
        except CallSignerError as error:
            raise ManifestError("snapshot-pin-mismatch") from error
        if (registry.namespace, registry.epoch) != (manifest["scope"]["namespace"],
                                                   manifest["scope"]["epoch"]):
            raise ManifestError("scope-mismatch")
        try:
            registry.check_freshness(at)
        except CallSignerError as error:
            raise ManifestError("snapshot-not-fresh") from error
    return {"format": FORMAT, "manifest_sha256": sha256(payload).hexdigest(),
            "files": len(listed), "columns": len(columns),
            "pinned": expected_sha256 is not None,
            "citation": {column["label"]: column["citation"]["status"]
                         for column in columns}}
