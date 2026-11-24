"""Prefix discovery over human labels, kept apart from exact identity lookup.

Discovery returns *candidates*. A candidate is turned into an identity only by
the existing exact path, in a scope the caller names. Labels are matched
byte-for-byte: no case folding, trimming, or guessed spelling.
"""

from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass

from callsigner.registry import Registry

MAX_RESULTS = 50
MIN_PREFIX = 3


@dataclass(frozen=True, slots=True)
class Candidate:
    namespace: str
    epoch: int
    callsign: str
    canonical_id: str


class LabelDirectory:
    """Sorted (label, scope) pairs for the registries a caller chose to include."""

    def __init__(self, registries):
        rows = []
        for registry in registries:
            if not isinstance(registry, Registry):
                raise TypeError("label directory requires validated registries")
            rows.extend((entry.callsign, registry.namespace, registry.epoch, entry.canonical_id)
                        for entry in registry.entries)
        self.rows = sorted(rows)
        self.labels = [row[0] for row in self.rows]

    def search(self, prefix: str, *, scope: tuple[str, int] | None = None,
               limit: int = MAX_RESULTS, after: tuple[str, str, int] | None = None):
        """Return up to ``limit`` candidates and a cursor for the next page.

        ``after`` is the ``(label, namespace, epoch)`` of the last row already
        seen, so pages are stable for one directory. A short prefix is refused:
        it would enumerate the directory.
        """
        if type(prefix) is not str or len(prefix) < MIN_PREFIX:
            raise ValueError(f"prefix must have at least {MIN_PREFIX} characters")
        if not 1 <= limit <= MAX_RESULTS:
            raise ValueError(f"limit must be from 1 to {MAX_RESULTS}")
        start = bisect_left(self.labels, prefix)
        if after is not None:
            start = max(start, bisect_left(self.rows, (*after, "￿")))
        results, cursor = [], None
        for index in range(start, len(self.rows)):
            label, namespace, epoch, canonical_id = self.rows[index]
            if not label.startswith(prefix):
                break
            if scope is not None and (namespace, epoch) != scope:
                continue
            if len(results) == limit:
                last = results[-1]
                cursor = (last.callsign, last.namespace, last.epoch)
                break
            results.append(Candidate(namespace, epoch, label, canonical_id))
        return results, cursor

    def linear(self, prefix: str, *, scope=None):
        """Reference scan used to check :meth:`search`."""
        return [Candidate(namespace, epoch, label, canonical_id)
                for label, namespace, epoch, canonical_id in self.rows
                if label.startswith(prefix) and (scope is None or (namespace, epoch) == scope)]
