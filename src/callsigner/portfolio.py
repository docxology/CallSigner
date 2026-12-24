"""Ordered, digest-bound local lookup reports as canonical JSON and PNG."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import hmac
import json
import re

from ._portfolio_png import FONT, PROFILE, dimensions, matches_png_layout, render_png
from .codec import Code, decode, validate_identity, validate_namespace
from .errors import CallSignerError, ProjectGraphError, RegistryError
from .limits import MAX_COLUMN_LABEL_LENGTH, MAX_EPOCH, MAX_ROW_LABEL_LENGTH, MAX_TITLE_LENGTH
from .limits import MAX_PORTFOLIO_COLUMNS as MAX_COLUMNS
from .limits import MAX_PORTFOLIO_METADATA_BYTES, MAX_PORTFOLIO_PNG_BYTES
from .limits import MAX_PORTFOLIO_ROWS as MAX_ROWS
from .project import ProjectGraph, _EDGE_KINDS
from .registry import Registry, _canonical_bytes

INPUT_FORMAT = "callsigner-portfolio-export-input-v1"
EXPORT_FORMAT = "callsigner-portfolio-export-v1"
_DIGEST = re.compile(r"[0-9a-f]{64}")
_VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")
_CALLSIGN = re.compile(r"[A-Z0-9][A-Z0-9-]{0,63}")
_COLUMN_FIELDS = frozenset({
    "label", "namespace", "epoch", "registry_version", "registry_sha256", "graph_sha256",
})
_ROW_FIELDS = frozenset({"label", "code", "namespace", "epoch", "surface", "cells"})
_CELL_FIELDS = {
    "out-of-scope": frozenset({"status"}),
    "absent": frozenset({"status"}),
    "registry-only": frozenset({"status", "canonical_id", "callsign"}),
    "typed": frozenset({"status", "callsign", "canonical_id", "kind", "title", "relations"}),
}
_RELATION_FIELDS = frozenset({"relation", "target"})
_KINDS = frozenset({"project", "task", "document", "entity"})
_RELATIONS = frozenset({"contains", "uses", "assigned-to", "authored-by"})
_RELATION_ORIGINS = {
    relation: frozenset(origin for origin, _ in pairs)
    for relation, pairs in _EDGE_KINDS.items()
}
_SHAPE_ERROR = "Portfolio metadata does not match its versioned output shape"


@dataclass(frozen=True, slots=True)
class ExportColumn:
    """Display label and one validated pair of registry and graph snapshots."""

    label: str
    registry: Registry
    graph: ProjectGraph


@dataclass(frozen=True, slots=True)
class ExportRow:
    """Display label and one canonical Callsigner envelope to probe."""

    label: str
    code: str


@dataclass(frozen=True, slots=True)
class PortfolioExport:
    """Canonical metadata and an exact, hashable visualization."""

    metadata: bytes
    png: bytes
    png_sha256: str
    width: int
    height: int

    @property
    def metadata_sha256(self) -> str:
        """Return the SHA-256 digest of the exact canonical JSON bytes."""
        return sha256(self.metadata).hexdigest()


@dataclass(frozen=True, slots=True)
class PortfolioReceipt:
    """Exact file digests and layout counts for a verified export pair."""

    metadata_sha256: str
    png_sha256: str
    width: int
    height: int
    rows: int
    columns: int


def _check_artifact(payload: bytes, expected: str, maximum: int, name: str) -> str:
    if type(expected) is not str or _DIGEST.fullmatch(expected) is None:
        raise CallSignerError(
            f"Expected {name} SHA-256 must use 64 lowercase hexadecimal characters"
        )
    if type(payload) is not bytes or len(payload) > maximum:
        raise CallSignerError(
            f"Portfolio {name} must be bytes within the {maximum // (1024 ** 2)} MiB limit"
        )
    actual = sha256(payload).hexdigest()
    if not hmac.compare_digest(actual, expected):
        raise CallSignerError(f"Portfolio {name} SHA-256 does not match the expected digest")
    return actual


def _valid_label(value: object, maximum: int) -> bool:
    return (
        type(value) is str and 1 <= len(value) <= maximum
        and value == value.strip() and all(character in FONT for character in value)
    )


def _valid_namespace(value: object) -> bool:
    try:
        validate_namespace(value)
    except CallSignerError:
        return False
    return True


def _valid_identity(value: object) -> bool:
    try:
        validate_identity(value)
    except CallSignerError:
        return False
    return True


def _valid_title(value: object) -> bool:
    return (
        type(value) is str and 1 <= len(value) <= 160
        and value.isprintable() and value.strip() == value
    )


def _valid_relation(edge: object) -> bool:
    return (
        isinstance(edge, dict) and set(edge) == _RELATION_FIELDS
        and type(edge["relation"]) is str and edge["relation"] in _RELATIONS
        and _valid_identity(edge["target"])
    )


def _valid_cell(cell: object) -> bool:
    if not isinstance(cell, dict) or not isinstance(cell.get("status"), str):
        return False
    status = cell["status"]
    if status not in _CELL_FIELDS or set(cell) != _CELL_FIELDS[status]:
        return False
    if status in {"out-of-scope", "absent"}:
        return True
    if not _valid_identity(cell["canonical_id"]):
        return False
    callsign = cell["callsign"]
    if type(callsign) is not str or _CALLSIGN.fullmatch(callsign) is None:
        return False
    if status == "registry-only":
        return True
    if type(cell["kind"]) is not str or cell["kind"] not in _KINDS:
        return False
    if not _valid_title(cell["title"]):
        return False
    relations = cell["relations"]
    if not isinstance(relations, list) or len(relations) > 256:
        return False
    if not all(_valid_relation(edge) for edge in relations):
        return False
    if any(cell["kind"] not in _RELATION_ORIGINS[edge["relation"]] for edge in relations):
        return False
    seen = {(edge["relation"], edge["target"]) for edge in relations}
    return len(seen) == len(relations)


def _valid_column(column: object) -> bool:
    if not isinstance(column, dict) or set(column) != _COLUMN_FIELDS:
        return False
    if not _valid_label(column["label"], MAX_COLUMN_LABEL_LENGTH):
        return False
    if not _valid_namespace(column["namespace"]):
        return False
    epoch = column["epoch"]
    if type(epoch) is not int or not 1 <= epoch <= MAX_EPOCH:
        return False
    version = column["registry_version"]
    if (
        type(version) is not str or not 5 <= len(version) <= 32
        or _VERSION.fullmatch(version) is None
    ):
        return False
    return all(
        type(column[field]) is str and _DIGEST.fullmatch(column[field]) is not None
        for field in ("registry_sha256", "graph_sha256")
    )


def _valid_row(row: object, columns: list[dict[str, object]]) -> bool:
    if not isinstance(row, dict) or set(row) != _ROW_FIELDS:
        return False
    if not _valid_label(row["label"], MAX_ROW_LABEL_LENGTH):
        return False
    code = row["code"]
    if type(code) is not str:
        return False
    try:
        parsed = decode(code)
    except CallSignerError:
        return False
    if (parsed.namespace, parsed.epoch, parsed.surface) != (
        row["namespace"], row["epoch"], row["surface"],
    ):
        return False
    cells = row["cells"]
    if not isinstance(cells, list) or len(cells) != len(columns):
        return False
    for cell, column in zip(cells, columns, strict=True):
        if not _valid_cell(cell):
            return False
        out_of_scope = (row["namespace"], row["epoch"]) != (
            column["namespace"], column["epoch"],
        )
        if (cell["status"] == "out-of-scope") != out_of_scope:
            return False
    return True


def verify_export(
    metadata: bytes,
    png: bytes,
    *,
    expected_metadata_sha256: str,
    expected_png_sha256: str,
) -> PortfolioReceipt:
    """Check exact export bytes against trusted digests and check their binding.

    The receipt reports the recorded layout. Verification uses the supplied pins
    and checks the canonical version 1 metadata shape without loading the
    selected snapshots.
    """
    metadata_sha256 = _check_artifact(
        metadata, expected_metadata_sha256, MAX_PORTFOLIO_METADATA_BYTES, "metadata",
    )
    png_sha256 = _check_artifact(png, expected_png_sha256, MAX_PORTFOLIO_PNG_BYTES, "PNG")
    canonical_error = "Portfolio metadata must be canonical UTF-8 JSON"
    try:
        document = json.loads(metadata.decode("utf-8"))
        canonical = _canonical_bytes(document)
    except (ValueError, RecursionError):
        raise CallSignerError(canonical_error) from None
    if canonical != metadata:
        raise CallSignerError(canonical_error)
    if (
        not isinstance(document, dict)
        or set(document) != {"format", "title", "at", "columns", "rows", "png"}
        or document["format"] != EXPORT_FORMAT
        or not isinstance(document["title"], str)
        or not isinstance(document["at"], str)
    ):
        raise CallSignerError(_SHAPE_ERROR)

    title, at = document["title"], document["at"]
    if not _valid_label(title, MAX_TITLE_LENGTH):
        raise CallSignerError(_SHAPE_ERROR)
    try:
        parsed_at = datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        raise CallSignerError(_SHAPE_ERROR) from None
    if parsed_at.isoformat(timespec="seconds").replace("+00:00", "Z") != at:
        raise CallSignerError(_SHAPE_ERROR)

    columns, rows = document["columns"], document["rows"]
    if (
        not isinstance(columns, list) or not 1 <= len(columns) <= MAX_COLUMNS
        or not isinstance(rows, list) or not 1 <= len(rows) <= MAX_ROWS
        or any(not isinstance(column, dict) for column in columns)
        or any(
            not isinstance(row, dict) or not isinstance(row.get("cells"), list)
            or len(row["cells"]) != len(columns)
            for row in rows
        )
    ):
        raise CallSignerError("Portfolio metadata has invalid row or column layout")
    if (
        not all(_valid_column(column) for column in columns)
        or len({column["label"] for column in columns}) != len(columns)
        or not all(_valid_row(row, columns) for row in rows)
        or len({row["label"] for row in rows}) != len(rows)
    ):
        raise CallSignerError(_SHAPE_ERROR)

    width, height = dimensions(len(columns), len(rows))
    image = document["png"]
    if (
        not isinstance(image, dict) or set(image) != {"sha256", "width", "height", "profile"}
        or image["profile"] != PROFILE
        or type(image["width"]) is not int or image["width"] != width
        or type(image["height"]) is not int or image["height"] != height
    ):
        raise CallSignerError("Portfolio metadata has invalid PNG profile or dimensions")
    if image["sha256"] != png_sha256:
        raise CallSignerError("Portfolio metadata does not bind the supplied PNG SHA-256")
    if not matches_png_layout(png, width, height):
        raise CallSignerError("Portfolio PNG does not match the recorded profile and dimensions")
    return PortfolioReceipt(metadata_sha256, png_sha256, width, height, len(rows), len(columns))


def _label(value: str, maximum: int, field: str) -> None:
    if (
        type(value) is not str or not 1 <= len(value) <= maximum
        or value != value.strip() or any(character not in FONT for character in value)
    ):
        raise CallSignerError(
            f"Portfolio {field} must use 1–{maximum} supported uppercase display characters"
            " without surrounding spaces"
        )


def _column(column: ExportColumn, at: datetime) -> dict[str, object]:
    if not isinstance(column, ExportColumn):
        raise CallSignerError("Portfolio columns require ExportColumn values")
    _label(column.label, MAX_COLUMN_LABEL_LENGTH, "column label")
    registry, graph = column.registry, column.graph
    if not isinstance(registry, Registry) or not isinstance(graph, ProjectGraph):
        raise CallSignerError("Portfolio column requires a validated registry and project graph")
    if not hmac.compare_digest(registry.sha256, graph.registry_sha256):
        raise CallSignerError("Portfolio graph does not identify its column registry snapshot")
    registry.check_freshness(at)
    return {
        "label": column.label,
        "namespace": registry.namespace,
        "epoch": registry.epoch,
        "registry_version": registry.version,
        "registry_sha256": registry.sha256,
        "graph_sha256": graph.sha256,
    }


def _cell(parsed: Code, column: ExportColumn) -> dict[str, object]:
    registry, graph = column.registry, column.graph
    if (parsed.namespace, parsed.epoch) != (registry.namespace, registry.epoch):
        return {"status": "out-of-scope"}
    try:
        # The row envelope was decoded once; every column reuses that value.
        identity = registry.expand_decoded(parsed)
    except RegistryError:
        return {"status": "absent"}
    try:
        record = graph.record(identity.canonical_id)
    except ProjectGraphError:
        return {
            "status": "registry-only",
            "canonical_id": identity.canonical_id,
            "callsign": identity.callsign,
        }
    return {"status": "typed", "callsign": record.callsign, **record.to_dict()}


def build_export(
    *,
    title: str,
    at: datetime,
    columns: Sequence[ExportColumn],
    rows: Sequence[ExportRow],
) -> PortfolioExport:
    """Render exact lookup results for a trusted, validated input selection.

    Construct snapshots with their expected digests before passing them here.
    The function checks their association and freshness using the explicit UTC
    instant. Row labels are annotations. A successful lookup is local evidence
    about the selected files, with no counterparty or access decision.
    """
    _label(title, MAX_TITLE_LENGTH, "title")
    time_error = "Portfolio freshness time must be UTC at exact second precision"
    if not isinstance(at, datetime):
        raise CallSignerError(time_error)
    try:
        offset = at.utcoffset()
    except (TypeError, ValueError):
        raise CallSignerError(time_error) from None
    if offset != timedelta(0) or at.microsecond:
        raise CallSignerError(time_error)
    at = at.replace(tzinfo=timezone.utc)
    if not isinstance(columns, Sequence) or not 1 <= len(columns) <= MAX_COLUMNS:
        raise CallSignerError(f"Portfolio requires 1–{MAX_COLUMNS} columns")
    if not isinstance(rows, Sequence) or not 1 <= len(rows) <= MAX_ROWS:
        raise CallSignerError(f"Portfolio requires 1–{MAX_ROWS} rows")
    columns = tuple(columns)
    rows = tuple(rows)
    column_data = [_column(column, at) for column in columns]
    if len({column.label for column in columns}) != len(columns):
        raise CallSignerError("Portfolio column labels must be distinct")

    row_data = []
    row_labels = set()
    for row in rows:
        if not isinstance(row, ExportRow):
            raise CallSignerError("Portfolio rows require ExportRow values")
        _label(row.label, MAX_ROW_LABEL_LENGTH, "row label")
        if row.label in row_labels:
            raise CallSignerError("Portfolio row labels must be distinct")
        row_labels.add(row.label)
        parsed = decode(row.code)
        cells = [_cell(parsed, column) for column in columns]
        row_data.append({
            "label": row.label,
            "code": row.code,
            "namespace": parsed.namespace,
            "epoch": parsed.epoch,
            "surface": parsed.surface,
            "cells": cells,
        })

    instant = at.isoformat(timespec="seconds").replace("+00:00", "Z")
    png, width, height = render_png(title, instant, column_data, row_data)
    png_sha256 = sha256(png).hexdigest()
    metadata = _canonical_bytes({
        "format": EXPORT_FORMAT,
        "title": title,
        "at": instant,
        "columns": column_data,
        "rows": row_data,
        "png": {"sha256": png_sha256, "width": width, "height": height, "profile": PROFILE},
    })
    return PortfolioExport(metadata, png, png_sha256, width, height)
