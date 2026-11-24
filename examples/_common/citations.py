"""Citation checks shared by the Harbor sidecar and the standalone case receipts.

Two failure classes stay distinct. `TypedEvidenceMissing` means the selected graph
lacks a record or an edge the citation needs (a narrower view may legitimately
lack it). `DocumentEvidenceFailure` means exact bytes, a locator or the quotation
do not match. Each fixture passes its own document conventions explicitly.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import re

from callsigner import ProjectGraphError, RegistryError


class CitationError(ValueError):
    """Base class; also raised when a resolved record has the wrong identity or kind."""


class TypedEvidenceMissing(CitationError):
    """A record or typed edge the citation relies on is absent from the selected graph."""

    def __init__(self, message: str, *, missing_records=(), missing_edges=()):
        super().__init__(message)
        self.missing_records = sorted(missing_records)
        self.missing_edges = sorted(missing_edges)


class DocumentEvidenceFailure(CitationError):
    """Document bytes, a locator or the exact quotation do not match."""


@dataclass(frozen=True)
class Selection:
    """A named registry and graph pin under which a citation is checked."""

    name: str
    registry_sha256: str
    graph_sha256: str

    def bind(self, registry, graph) -> None:
        if (registry.sha256, graph.sha256) != (self.registry_sha256, self.graph_sha256):
            raise CitationError(f"selection {self.name} does not match its pinned registry and graph")


def bind_document(data: bytes, path: str, expected_sha256: str | None = None) -> str:
    """Return the SHA-256 of exact bytes, rejecting a mismatch with a pinned digest."""
    digest = sha256(data).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise DocumentEvidenceFailure(f"document digest differs for {path}")
    return digest


def section_lines(data: bytes, locator: str, *, heading: str = r"## (.*)", matches=None) -> list[str]:
    """Lines of the one section whose heading satisfies `matches(heading_text, locator)`.

    `heading` is a regex with one group; any line matching it ends the previous
    section. `matches` defaults to equality of heading text and locator.
    """
    matches = matches or (lambda text, wanted: text == wanted)
    lines = data.decode("utf-8").splitlines()
    starts = [(i, m.group(1)) for i, line in enumerate(lines) if (m := re.fullmatch(heading, line))]
    chosen = [
        lines[i + 1:(starts[n + 1][0] if n + 1 < len(starts) else len(lines))]
        for n, (i, text) in enumerate(starts) if matches(text, locator)
    ]
    if len(chosen) != 1:
        raise DocumentEvidenceFailure(f"expected exactly one section for {locator}")
    return chosen[0]


def check_quotation(source, citing, quote: str, *, prefix: str = "> ", unique: bool = False) -> None:
    """The quote is a whole line of the cited section and a prefixed line of the citing one."""
    found = (source.count(quote), citing.count(prefix + quote))
    if found != (1, 1) if unique else not all(found):
        raise DocumentEvidenceFailure("exact quotation is missing or ambiguous at the pinned locators")


def check_link(citing, link: str, is_link_line, *, unique: bool = False) -> None:
    """The citing section carries the source link; `is_link_line(line, link)` is the fixture's rule."""
    count = sum(bool(is_link_line(line, link)) for line in citing)
    if count != 1 if unique else count == 0:
        raise DocumentEvidenceFailure("citing passage lacks the exact source link")


def resolve_roles(graph, roles) -> dict:
    """Resolve `{name: (kind, code[, canonical_id])}`; collect every absent record before failing."""
    resolved, missing = {}, []
    for name, (kind, code, *identity) in roles.items():
        try:
            record = graph.resolve(code)
        except (RegistryError, ProjectGraphError):
            missing.append(name)
            continue
        if (record.callsign, record.kind) != (name, kind) or identity and record.canonical_id != identity[0]:
            raise CitationError(f"wrong identity or kind for {name}")
        resolved[name] = record
    if missing:
        raise TypedEvidenceMissing(f"selected graph lacks {', '.join(sorted(missing))}", missing_records=missing)
    return resolved


def require_edges(resolved, edges) -> None:
    """Each `(source, relation, target)` of role names must be an edge of the selected graph."""
    absent = [
        f"{source} {relation} {target}" for source, relation, target in edges
        if (relation, resolved[target].canonical_id)
        not in {(e.relation, e.target) for e in resolved[source].relations}
    ]
    if absent:
        raise TypedEvidenceMissing(f"missing edge: {absent[0]}", missing_edges=absent)


def check_endpoints(selection: Selection, registry, graph, roles, edges) -> dict:
    """Check the citing and cited endpoints (and their task, authors and project) under one pin."""
    selection.bind(registry, graph)
    resolved = resolve_roles(graph, roles)
    require_edges(resolved, edges)
    return resolved
