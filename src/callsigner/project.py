"""Optional local association data bound to one validated registry snapshot."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import lru_cache, partial
import hashlib
import hmac
from importlib.resources import files
import json
import re
from types import MappingProxyType
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError, ValidationError

from ._fastschema import Check, UnsupportedSchema, compile_acceptor
from .codec import Code
from .errors import ProjectGraphError
from .limits import MAX_PROJECT_GRAPH_BYTES
from .registry import Registry, _canonical_bytes, _duplicate_free_object, _plain_json

_DIGEST = re.compile(r"[0-9a-f]{64}")
_NUMBER_ERROR = "project graph JSON does not use numeric fields or nonfinite extensions"
_EDGE_KINDS = {
    "contains": {("project", "task"), ("project", "document"), ("project", "entity")},
    "uses": {("task", "document")},
    "assigned-to": {("task", "entity")},
    "authored-by": {("document", "entity")},
}


def project_graph_schema() -> dict[str, Any]:
    """Return an independent copy of the bundled structural schema."""
    return json.loads(
        files("callsigner").joinpath("schemas", "project-graph-v1.schema.json").read_bytes()
    )


@lru_cache(maxsize=1)
def _validator() -> Draft202012Validator:
    schema = project_graph_schema()
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        raise ProjectGraphError("the packaged project graph schema is invalid") from exc
    return Draft202012Validator(schema)


@lru_cache(maxsize=1)
def _acceptor() -> Check | None:
    """Fast acceptance compiled from the packaged schema, or ``None`` to always validate fully."""
    try:
        # The full validator asserts no formats for graphs, so none is declared here.
        return compile_acceptor(_validator().schema)
    except UnsupportedSchema:
        return None


def _refuse_number(_: str) -> Any:
    raise ProjectGraphError(_NUMBER_ERROR)


def _parse(payload: str | bytes) -> Any:
    if type(payload) not in (str, bytes):
        raise ProjectGraphError("project graph input must be UTF-8 bytes or text")
    if len(payload) > MAX_PROJECT_GRAPH_BYTES:
        raise ProjectGraphError("project graph exceeds the 2 MiB input limit")
    try:
        if type(payload) is str:
            text = payload
            if not text.isascii() and len(text.encode("utf-8")) > MAX_PROJECT_GRAPH_BYTES:
                raise ProjectGraphError("project graph exceeds the 2 MiB input limit")
        else:
            text = payload.decode("utf-8")
        if text.startswith("\ufeff"):
            raise ProjectGraphError("a UTF-8 BOM is not part of the project graph format")
        return json.loads(
            text,
            object_pairs_hook=partial(_duplicate_free_object, error_type=ProjectGraphError),
            parse_constant=_refuse_number,
            parse_int=_refuse_number,
            parse_float=_refuse_number,
        )
    except ProjectGraphError:
        raise
    except (ValueError, RecursionError):
        raise ProjectGraphError("project graph input is not valid bounded UTF-8 JSON data") from None


def _validate_load_options(registry: Registry, expected_sha256: str | None) -> None:
    if not isinstance(registry, Registry):
        raise ProjectGraphError("project graph requires a validated registry snapshot")
    if expected_sha256 is not None and (
        type(expected_sha256) is not str or _DIGEST.fullmatch(expected_sha256) is None
    ):
        raise ProjectGraphError("expected graph digest must be 64 lowercase hexadecimal characters")


@dataclass(frozen=True, slots=True, order=True)
class ProjectRelation:
    """One typed, directed relation to a canonical UUIDv7."""

    relation: str
    target: str

    def to_dict(self) -> dict[str, str]:
        return {"relation": self.relation, "target": self.target}


@dataclass(frozen=True, slots=True)
class ProjectRecord:
    """An association record and its callsign from the pinned registry."""

    canonical_id: str
    kind: str
    title: str
    callsign: str
    relations: tuple[ProjectRelation, ...]

    def to_dict(self) -> dict[str, Any]:
        """Return a detached copy of the record fields in the graph wire format."""
        return {
            "canonical_id": self.canonical_id,
            "kind": self.kind,
            "title": self.title,
            "relations": [edge.to_dict() for edge in self.relations],
        }


def _validate_relations(by_id: Mapping[str, ProjectRecord]) -> None:
    projects: dict[str, set[str]] = {key: set() for key in by_id}
    for origin in by_id.values():
        for edge in origin.relations:
            target = by_id.get(edge.target)
            if target is None:
                raise ProjectGraphError("project relation target is missing from the graph")
            if (origin.kind, target.kind) not in _EDGE_KINDS[edge.relation]:
                raise ProjectGraphError("project relation has incompatible endpoint kinds")
            if edge.relation == "contains":
                projects[target.canonical_id].add(origin.canonical_id)
    for origin in by_id.values():
        if origin.kind == "project":
            continue
        owners = projects[origin.canonical_id]
        if not owners:
            raise ProjectGraphError("each non-project record must belong to at least one project")
        for edge in origin.relations:
            if not owners.issubset(projects[edge.target]):
                raise ProjectGraphError("a dependency leaves one of its source's containing projects")


@dataclass(frozen=True, slots=True)
class ProjectGraph:
    """An immutable sidecar bound to a registry. Construct with from_json or from_dict."""

    registry_sha256: str
    sha256: str
    records: tuple[ProjectRecord, ...]
    _registry: Registry = field(repr=False, compare=False)
    _by_id: Mapping[str, ProjectRecord] = field(repr=False, compare=False)
    _canonical: bytes = field(repr=False, compare=False)

    @classmethod
    def from_json(
        cls,
        payload: str | bytes,
        *,
        registry: Registry,
        expected_sha256: str | None = None,
    ) -> ProjectGraph:
        """Validate a bounded graph and optionally compare its canonical digest to a pin."""
        _validate_load_options(registry, expected_sha256)
        return cls._from_document(_parse(payload), registry, expected_sha256)

    @classmethod
    def from_dict(
        cls,
        mapping: Mapping[str, Any],
        *,
        registry: Registry,
        expected_sha256: str | None = None,
    ) -> ProjectGraph:
        """Validate and isolate an in-memory graph with the same canonical form as JSON."""
        _validate_load_options(registry, expected_sha256)
        if not isinstance(mapping, Mapping):
            raise ProjectGraphError("project graph root must be an object")
        try:
            data = _plain_json(
                mapping, max_bytes=MAX_PROJECT_GRAPH_BYTES, error_type=ProjectGraphError,
                label="project graph", numeric_error=_NUMBER_ERROR,
            )
        except ProjectGraphError:
            raise
        except (ValueError, TypeError, RecursionError):
            raise ProjectGraphError("project graph input is not valid bounded UTF-8 JSON data") from None
        return cls._from_document(data, registry, expected_sha256)

    @classmethod
    def _from_document(
        cls, data: Any, registry: Registry, expected_sha256: str | None,
    ) -> ProjectGraph:
        accept = _acceptor()
        if accept is None or not accept(data):
            try:
                _validator().validate(data)
            except ValidationError:
                # Keep raw document content out of operator-facing diagnostics.
                raise ProjectGraphError("project graph does not conform to its schema") from None
        if not hmac.compare_digest(data["registry_sha256"], registry.sha256):
            raise ProjectGraphError("project graph does not identify the supplied registry snapshot")
        by_id: dict[str, ProjectRecord] = {}
        for item in data["records"]:
            key, title = item["canonical_id"], item["title"]
            if key in by_id:
                raise ProjectGraphError("duplicate canonical identity in project graph")
            identity = registry._identity(key)
            if identity is None:
                raise ProjectGraphError("project record is missing from the supplied registry")
            if not title.isprintable() or title.strip() != title:
                raise ProjectGraphError("project titles must use printable text without surrounding space")
            edges = tuple(sorted(ProjectRelation(**edge) for edge in item["relations"]))
            if len(edges) != len(set(edges)):
                raise ProjectGraphError("duplicate relation in project record")
            by_id[key] = ProjectRecord(key, item["kind"], title, identity.callsign, edges)
        _validate_relations(by_id)
        records = tuple(by_id[key] for key in sorted(by_id))
        canonical = _canonical_bytes({
            "format": "callsigner-project-graph",
            "schema_version": "1.0.0",
            "registry_sha256": registry.sha256,
            "records": [record.to_dict() for record in records],
        })
        if len(canonical) > MAX_PROJECT_GRAPH_BYTES:
            raise ProjectGraphError("project graph exceeds the 2 MiB canonical-data limit")
        digest = hashlib.sha256(canonical).hexdigest()
        if expected_sha256 is not None and not hmac.compare_digest(digest, expected_sha256):
            raise ProjectGraphError("project graph canonical digest does not match the trusted pin")
        return cls(registry.sha256, digest, records, registry, MappingProxyType(by_id), canonical)

    def to_json(self) -> bytes:
        """Return canonical UTF-8 bytes without a trailing newline."""
        return self._canonical

    def record(self, canonical_id: str) -> ProjectRecord:
        """Look up one graph record by its canonical identity."""
        if type(canonical_id) is str:
            record = self._by_id.get(canonical_id)
            if record is not None:
                return record
        raise ProjectGraphError("identity is not present in this project graph")

    def resolve(self, code: str) -> ProjectRecord:
        """Resolve registry membership, then find the record in this exact graph."""
        return self.record(self._registry.expand(code).canonical_id)

    def resolve_decoded(self, parsed: Code) -> ProjectRecord:
        """Resolve an already decoded envelope through the same exact lookup."""
        return self.record(self._registry.expand_decoded(parsed).canonical_id)

    def members(self, project_id: str) -> tuple[ProjectRecord, ...]:
        """Return a project's directly contained records in canonical UUID order."""
        project = self.record(project_id)
        if project.kind != "project":
            raise ProjectGraphError("project member lookup requires a project record")
        return tuple(self._by_id[edge.target] for edge in project.relations)
