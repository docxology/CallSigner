"""Figures the paper quotes from cited works, read from the audited claim ledger."""

from __future__ import annotations

import re

from manuscript_values import Sources

LEDGER = "docs/research/claim-ledger.json"


def _found(pattern: str, text: str) -> tuple[str, ...]:
    match = re.search(pattern, text)
    if match is None:
        raise ValueError(f"the claim ledger no longer states {pattern!r}")
    return match.groups()


def values(src: Sources) -> dict[str, object]:
    sources = {source["id"]: source for source in src.json(LEDGER)["sources"]}
    bourbon = sources["dai2020bourbon"]
    claims = " ".join(claim["claim"] for claim in bourbon["claims"])
    fastest, slowest = _found(r"(\d+\.\d+)x-(\d+\.\d+)x faster", claims)
    (delta,) = _found(r"[Ee]rror bound delta = (\d+)", claims)
    (key_bytes,) = _found(r"(\d+)-byte integer keys", bourbon["key_type"])
    (spline_bits,) = _found(r"(\d+)-bit keys", sources["kipf2020radixspline"]["key_type"])
    benchmark = sources["liu2026evaluating"]
    (letindex_pages,) = _found(r"\((\d+) pages\)", sources["cao2025letindex"]["venue"])
    return {
        "literature.bourbon_speedup_low": fastest,
        "literature.bourbon_speedup_high": slowest,
        "literature.bourbon_error_bound": int(delta),
        "literature.bourbon_key_bytes": int(key_bytes),
        "literature.radixspline_key_bits": int(spline_bits),
        "literature.lsm_benchmark_venue": benchmark["venue"].split(" (")[0],
        "literature.letindex_pages": int(letindex_pages),
    }
