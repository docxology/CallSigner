"""Bounded file admission shared by the CLI commands.

Two identifiers describe a snapshot file and they are never interchangeable.
The *raw digest* is SHA-256 over the bytes read from disk; it changes with
whitespace and key order and is used only to recognise that the same bytes were
supplied twice within one command. The *canonical digest* is SHA-256 over the
normalized snapshot and is the value a caller pins.
"""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path

from ._files import read_regular
from .limits import MAX_PROJECT_GRAPH_BYTES, MAX_REGISTRY_BYTES
from .project import ProjectGraph
from .registry import Registry


def load_registry(path: Path, pin: str | None = None) -> Registry:
    """Read one registry file within the raw limit and validate it against ``pin``."""
    # One byte over the limit is read so the loader reports the oversize input.
    return Registry.from_json(read_regular(path, MAX_REGISTRY_BYTES + 1, "Registry file"),
                              expected_sha256=pin)


def load_graph(path: Path, registry: Registry, pin: str | None = None) -> ProjectGraph:
    """Read one graph file within the raw limit and bind it to ``registry``."""
    payload = read_regular(path, MAX_PROJECT_GRAPH_BYTES + 1, "Project graph file")
    return ProjectGraph.from_json(payload, registry=registry, expected_sha256=pin)


class SnapshotLoader:
    """Admit each distinct (raw bytes, pin) selection once within one command.

    Every path is read again on each request, so a file replaced between two
    columns is seen as different bytes and validated independently. Reuse needs
    identical raw bytes *and* an identical declared pin; a column that declares
    a different pin for the same bytes is still checked against its own pin.
    """

    def __init__(self) -> None:
        self._registries: dict[tuple[str, str | None], Registry] = {}
        self._graphs: dict[tuple[str, str | None, str], ProjectGraph] = {}
        self.validations = 0
        self.reuses = 0

    def registry(self, path: Path, pin: str | None) -> Registry:
        raw = read_regular(path, MAX_REGISTRY_BYTES + 1, "Registry file")
        key = (sha256(raw).hexdigest(), pin)
        if key in self._registries:
            self.reuses += 1
            return self._registries[key]
        self.validations += 1
        self._registries[key] = Registry.from_json(raw, expected_sha256=pin)
        return self._registries[key]

    def graph(self, path: Path, registry: Registry, pin: str | None) -> ProjectGraph:
        raw = read_regular(path, MAX_PROJECT_GRAPH_BYTES + 1, "Project graph file")
        key = (sha256(raw).hexdigest(), pin, registry.sha256)
        if key in self._graphs:
            self.reuses += 1
            return self._graphs[key]
        self.validations += 1
        self._graphs[key] = ProjectGraph.from_json(raw, registry=registry, expected_sha256=pin)
        return self._graphs[key]
