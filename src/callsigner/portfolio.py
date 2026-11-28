"""Ordered, digest-bound local lookup reports as canonical JSON and PNG."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import hmac

from ._portfolio_png import FONT, PROFILE, render_png
from .codec import Code, decode
from .errors import CallSignerError, ProjectGraphError, RegistryError
from .limits import MAX_PORTFOLIO_COLUMNS as MAX_COLUMNS
from .limits import MAX_PORTFOLIO_ROWS as MAX_ROWS
from .project import ProjectGraph
from .registry import Registry, _canonical_bytes

INPUT_FORMAT = "callsigner-portfolio-export-input-v1"
EXPORT_FORMAT = "callsigner-portfolio-export-v1"
MAX_TITLE_LENGTH = 42
MAX_ROW_LABEL_LENGTH = 20
MAX_COLUMN_LABEL_LENGTH = 16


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
