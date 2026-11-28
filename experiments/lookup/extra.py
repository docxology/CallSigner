"""Follow-up measurements kept apart from the main receipt.

    python -m experiments.lookup.extra --output build/experiments/extensions

Three studies: cascaded and counting-assisted filters, a file-resident exact
store with and without value separation, and the information a recipient gains
from the status pattern of each worked fixture. The disclosure study is exact
arithmetic over tracked fixtures and is recomputed by the generator's check.
"""

from __future__ import annotations

import argparse
from fractions import Fraction
import importlib.util
import json
import math
import os
from pathlib import Path
import platform
import sys
import tempfile
import time

from callsigner.registry import Registry

from . import corpus, diskstore, filters
from .measure import child, summarize, time_each
from .run import ROOT, _environment, source_binding, write_receipt

PAYLOADS = (0, 1024, 4096)
"""Bytes each record is padded to: the bare entry, a short note, a page of text."""


def filter_variants(count: int, probes: int, runs: int) -> list[dict]:
    rows = []
    for population in ("derived", "assigned-clustered"):
        keys = sorted(corpus.keys(population, count))
        members = set(keys)
        source = corpus.stream(f"variant-negatives/{population}")
        uniform = []
        while len(uniform) < probes:
            value = (next(source) << 64) | next(source)
            if value not in members and value not in corpus.RESERVED:
                uniform.append(value)
        near = [key + 1 for key in keys if key + 1 not in members][:probes]
        for name, negatives in (("uniform", uniform), ("near-member", near)):
            for bits in (10, 16):
                built = {"bloom": filters.Bloom(keys, bits),
                         "partitioned": filters.PrefixScoreFilter(keys, bits),
                         "cascade": filters.SandwichCascade(keys, bits),
                         "counting": filters.CountingBloom(keys, bits)}
                row = {"population": population, "keys": count, "negatives": name,
                       "held_out_negatives": len(negatives), "bits_per_key": bits, "filters": {}}
                for label, candidate in built.items():
                    assert all(key in candidate for key in keys)
                    row["filters"][label] = {
                        "bytes": candidate.nbytes,
                        "false_positive_rate": round(
                            sum(v in candidate for v in negatives) / len(negatives), 6),
                        "probe_nanoseconds": summarize(
                            time_each(candidate.__contains__, negatives, runs)),
                    }
                # Certainty signal: how often a positive with each minimum counter is a member,
                # with members and held-out negatives probed in equal numbers.
                counting = built["counting"]
                sample = keys[:len(negatives)]
                tally: dict[int, list[int]] = {}
                for value, member in [(k, 1) for k in sample] + [(v, 0) for v in negatives]:
                    level = min(counting.certainty(value), 3)
                    if level:
                        tally.setdefault(level, [0, 0])[member] += 1
                row["counting_certainty"] = {
                    ("3+" if level == 3 else str(level)): {
                        "positives": sum(pair),
                        "member_share": round(pair[1] / sum(pair), 4)}
                    for level, pair in sorted(tally.items())}
                rows.append(row)
    return rows


def disk_study(count: int, probes: int, runs: int, cold: int, scratch: Path) -> dict:
    values = corpus.keys("derived", count)
    registry = Registry.from_dict(corpus.registry_document(values))
    registry_path = scratch / "registry.json"
    registry_path.write_bytes(registry.to_json())
    trace = corpus.trace(sorted(values), split="test", popularity="uniform", count=probes)
    wanted = [value.to_bytes(16, "big") for value in trace.probes]
    truth = {bytes.fromhex(e.code_value): e.to_dict() for e in registry.entries}
    layouts = []
    for payload in PAYLOADS:
        sqlite_path = scratch / f"store-{payload}.sqlite"
        diskstore.build_sqlite(sqlite_path, registry, payload)
        for inline in (False, True):
            path = scratch / f"store-{payload}-{'inline' if inline else 'separated'}.csdb"
            start = time.perf_counter_ns()
            diskstore.publish(path, diskstore.build(registry, inline=inline, payload_bytes=payload))
            build_ms = (time.perf_counter_ns() - start) / 1e6
            store = diskstore.Store(path, registry.sha256)
            store.reset()
            for key in wanted:
                got = store.get(key)
                assert (got is None) == (key not in truth)
                assert got is None or json.loads(got.rstrip()) == truth[key]
            per_lookup = (store.bytes_read / len(wanted), len(store.pages))
            hits = [key for key in wanted if key in truth]
            pages = []
            for key in hits[:200]:
                store.reset()
                store.get(key)
                pages.append(len(store.pages))
            store.reset()
            assert store.scan_keys() == count
            scan = (store.bytes_read, len(store.pages))
            timing = summarize(time_each(store.get, wanted, runs))
            store.close()
            layouts.append({
                "layout": "inline" if inline else "separated", "payload_bytes": payload,
                "file_bytes": path.stat().st_size, "build_milliseconds": round(build_ms, 2),
                "bytes_read_per_lookup": round(per_lookup[0], 1),
                "pages_touched_per_hit_median": sorted(pages)[len(pages) // 2],
                "key_scan_bytes": scan[0], "key_scan_pages": scan[1],
                "lookup_nanoseconds": timing,
            })
        layouts.append({
            "layout": "sqlite", "payload_bytes": payload,
            "file_bytes": sqlite_path.stat().st_size,
            "lookup_nanoseconds": summarize(time_each(
                lambda key, p=sqlite_path: diskstore.sqlite_get(p, key), wanted[:400], max(2, runs // 2))),
        })
        for key in wanted[:300]:
            got = diskstore.sqlite_get(sqlite_path, key)
            assert (got is None) == (key not in truth)

    # Interrupted write and damage: a reader sees the old complete file or none.
    safe = scratch / "safety.csdb"
    first = diskstore.build(registry, inline=False)
    diskstore.publish(safe, first)
    Path(str(safe) + ".pending").write_bytes(first[: len(first) // 2])
    reopened = diskstore.Store(safe, registry.sha256)
    survived = reopened.get(wanted[0]) is not None or wanted[0] not in truth
    reopened.close()
    outcomes = {}
    for label, payload in (("truncated", first[:-40]), ("damaged", first[:200] + b"\x00" + first[201:]),
                           ("stale-parent", first)):
        target = scratch / f"bad-{label}.csdb"
        target.write_bytes(payload)
        try:
            diskstore.Store(target, "0" * 64 if label == "stale-parent" else registry.sha256).close()
            outcomes[label] = "admitted"
        except diskstore.StoreError as error:
            outcomes[label] = str(error)

    # Cold process: interpreter start, open, one lookup. File cache left as found.
    member = sorted(values)[0].to_bytes(16, "big").hex()
    separated = scratch / "store-0-separated.csdb"
    programs = {
        "registry_json_validate_then_lookup": (
            "import sys\nfrom pathlib import Path\nfrom callsigner.registry import Registry\n"
            "r = Registry.from_json(Path(sys.argv[1]).read_bytes())\n"
            "print(r._by_value[sys.argv[2]].canonical_id)\n", str(registry_path)),
        "compact_store_verified": (
            "import sys\nfrom experiments.lookup.diskstore import Store\n"
            "s = Store(sys.argv[1], sys.argv[3])\nprint(len(s.get(bytes.fromhex(sys.argv[2]))))\n",
            str(separated)),
        "compact_store_unverified": (
            "import sys\nfrom experiments.lookup.diskstore import Store\n"
            "s = Store(sys.argv[1], sys.argv[3], verify=False)\n"
            "print(len(s.get(bytes.fromhex(sys.argv[2]))))\n", str(separated)),
        "sqlite": (
            "import sys\nfrom experiments.lookup.diskstore import sqlite_get\n"
            "print(len(sqlite_get(sys.argv[1], bytes.fromhex(sys.argv[2]))))\n",
            str(scratch / "store-0.sqlite")),
    }
    environment = {**_environment(), "PYTHONPATH": f"{ROOT / 'src'}{os.pathsep}{ROOT}"}
    cold_runs = {}
    for label, (code, path) in programs.items():
        samples = []
        for _ in range(cold):
            start = time.perf_counter_ns()
            assert child(code, path, member, registry.sha256, env=environment).strip()
            samples.append(time.perf_counter_ns() - start)
        cold_runs[label] = summarize([samples], 1e6)
    return {"entries": count, "registry_sha256": registry.sha256, "page_bytes": diskstore.PAGE,
            "layouts": layouts, "cold_process_milliseconds": cold_runs,
            "interrupted_write_keeps_published_file": survived, "rejections": outcomes}


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _information(patterns: list[tuple], weights: list[Fraction]) -> dict:
    """Entropy of the observed pattern and best one-guess success, for a deterministic report."""
    total = sum(weights)
    classes: dict[tuple, list[Fraction]] = {}
    for pattern, weight in zip(patterns, weights, strict=True):
        classes.setdefault(pattern, []).append(weight / total)
    prior_entropy = -sum(float(w / total) * math.log2(float(w / total)) for w in weights)
    information = -sum(float(sum(group)) * math.log2(float(sum(group))) for group in classes.values())
    information = abs(information)  # a single class gives -0.0
    return {"classes": len(classes), "prior_entropy_bits": round(prior_entropy, 4),
            "information_bits": round(information, 4),
            "remaining_entropy_bits": round(prior_entropy - information, 4),
            "best_guess_before": round(float(max(weights) / total), 4),
            "best_guess_after": round(float(sum(max(group) for group in classes.values())), 4)}


def disclosure() -> list[dict]:
    """What the status pattern of each fixture tells a recipient about which record was asked for.

    The candidates are the fixture's own rows. Two priors are reported: uniform,
    and one that weights the i-th row by 1/i. Membership-only reduces each cell
    to whether the registry bound the value, which is all a recipient learns
    without the graph.
    """
    replay = _load(ROOT / "examples/case_portfolios/replay.py", "case_replay_for_disclosure")
    results = []
    for case in replay.CASES:
        artifacts = replay.reproduce(ROOT / "examples/case_portfolios" / case)
        export = json.loads(artifacts["portfolio.json"])
        labels = [column["label"] for column in export["columns"]]
        rows = export["rows"]
        skew = [Fraction(1, rank) for rank in range(1, len(rows) + 1)]
        uniform = [Fraction(1)] * len(rows)

        def view(indexes, membership_only=False, rows=rows):
            def cell(row, index):
                status = row["cells"][index]["status"]
                return status in ("typed", "registry-only") if membership_only else status
            return [tuple(cell(row, index) for index in indexes) for row in rows]

        selections = {label: [index] for index, label in enumerate(labels)}
        selections["all columns"] = list(range(len(labels)))
        for name, indexes in selections.items():
            results.append({
                "fixture": case, "candidates": len(rows), "selection": name,
                "status_uniform_prior": _information(view(indexes), uniform),
                "status_skewed_prior": _information(view(indexes), skew),
                "membership_uniform_prior": _information(view(indexes, True), uniform),
            })
    return results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build/experiments/extensions")
    parser.add_argument("--quick", action="store_true", help="small sizes for tests")
    parser.add_argument("--allow-dirty", action="store_true")
    arguments = parser.parse_args(argv)
    commit, clean = source_binding()
    if not clean and not arguments.allow_dirty:
        parser.error("measurements require a clean committed source tree")
    count, probes, runs, cold = (300, 200, 2, 2) if arguments.quick else (10000, 5000, 7, 9)
    output = arguments.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as scratch:
        report = {
            "schema": "callsigner-lookup-extensions-v1", "quick": arguments.quick,
            "source_commit": commit, "source_clean": clean,
            "python": sys.version.split()[0], "platform": platform.platform(),
            "filter_variants": filter_variants(count, probes, runs),
            "disk": disk_study(count, probes, runs, cold, Path(scratch)),
            "disclosure": disclosure(),
        }
    report["source_unchanged"] = clean and source_binding() == (commit, True)
    if not report["source_unchanged"] and not arguments.allow_dirty:
        parser.error("source changed during measurements")
    target = output / "extensions.json"
    write_receipt(target, report)
    print(json.dumps({"written": str(target), "source_commit": commit, "source_clean": clean}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
