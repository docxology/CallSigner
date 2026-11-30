"""Run the lookup measurements and write one source-bound result document.

Usage, from the repository root with the package importable::

    python -m experiments.lookup.run --profile full --output build/experiments/lookup

Lookup results are checked against the dictionary oracle before timing.
The Harbor graph workload checks the resolved record kinds before timing,
and the reused CLI workload checks the exit status during each timed
invocation. Timings are unprofiled local observations from one interpreter
on one machine and support the decision record in ``docs/research/``.
"""

from __future__ import annotations

import argparse
from contextlib import redirect_stdout
from datetime import datetime, timezone
import hashlib
import io
import json
import math
import mmap
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time

from callsigner import cli, limits
from callsigner import registry as registry_module
from callsigner._loading import load_graph, load_registry
from callsigner.codec import Code, decode, encode
from callsigner.errors import RegistryError
from callsigner.portfolio import ExportColumn, ExportRow, build_export
from callsigner.registry import Registry

from . import backends, corpus, discovery, filters, reference_codec, sidecar
from .measure import PEAK_RSS, child, summarize, time_each, timer_overhead

ROOT = Path(__file__).resolve().parents[2]
HARBOR = ROOT / "examples/project"
PROFILES = {
    # registry sizes, research-array size, probes per trace, timing runs, cold CLI samples
    "smoke": {"sizes": (200,), "research": 2000, "probes": 300, "runs": 2, "cold": 2},
    "full": {"sizes": (1000, 10000), "research": 1_000_000, "probes": 5000, "runs": 7, "cold": 15},
}
EPSILONS = (4, 8, 32, 128)
"""Declared rank-error targets. Eight is the setting Bourbon reports using."""


def canonical_size(count: int, **shape) -> int:
    """Bytes of the normalized snapshot, which is what the canonical limit bounds."""
    document = corpus.registry_document(corpus.keys("assigned-dense", count), **shape)
    return len(Registry.from_dict(document).to_json())


def capacity(label_width: int, tags: int) -> dict:
    """Largest population admitted for one entry shape, with both rejections observed."""
    shape = {"label_width": label_width, "tags": tags}
    one, two = canonical_size(1, **shape), canonical_size(2, **shape)
    per_entry = two - one
    by_bytes = (limits.MAX_REGISTRY_BYTES - (one - per_entry)) // per_entry
    admitted = min(by_bytes, limits.MAX_REGISTRY_ENTRIES)
    document = corpus.registry_document(corpus.keys("assigned-dense", admitted + 1), **shape)
    over = None
    try:
        Registry.from_dict(document)
    except RegistryError as exc:
        over = str(exc)
    document["entries"].pop()
    accepted = Registry.from_dict(document)
    assert over is not None and len(accepted.entries) == admitted
    return {"label_width": label_width, "tags": tags, "canonical_bytes_per_entry": per_entry,
            "admitted_entries": admitted, "canonical_bytes": len(accepted.to_json()),
            "binding_limit": "bytes" if by_bytes < limits.MAX_REGISTRY_ENTRIES else "entries",
            "one_more_entry": {"observation": "rejected", "diagnostic": over}}


def construction(count: int, label_width: int, tags: int, runs: int, directory: Path) -> dict:
    """Time each validation phase and observe peak memory in a fresh process."""
    document = corpus.registry_document(corpus.keys("derived", count),
                                        label_width=label_width, tags=tags)
    # Compact input: indentation alone can push a near-capacity registry past the raw limit.
    raw = json.dumps(document, separators=(",", ":")).encode()
    path = directory / f"registry-{count}-{label_width}-{tags}.json"
    path.write_bytes(raw)
    phases: dict[str, list[int]] = {}

    def lap(name, action):
        start = time.perf_counter_ns()
        value = action()
        phases.setdefault(name, []).append(time.perf_counter_ns() - start)
        return value

    for _ in range(runs):
        text = lap("read_and_decode", lambda: path.read_bytes().decode("utf-8"))
        parsed = lap("json_parse_duplicate_free", lambda: json.loads(
            text, object_pairs_hook=registry_module._duplicate_free_object,
            parse_constant=registry_module._reject_constant))
        data = lap("plain_json_copy", lambda: registry_module._plain_json(parsed))
        lap("input_canonical_size", lambda: len(registry_module._canonical_bytes(data)))
        # The package first tries its fast acceptance check and runs the full
        # validator only when that check does not confirm the data. Both are
        # timed on the same data in the same pass.
        lap("schema_validation", lambda: registry_module._validator().validate(data))
        assert lap("schema_fast_acceptance", lambda: registry_module._acceptor()(data))

        def unique():
            ids, values, names = set(), set(), set()
            for item in data["entries"]:
                registry_module.validate_identity(item["canonical_id"])
                ids.add(item["canonical_id"])
                values.add(item["code_value"])
                names.add(item["callsign"])
            return len(ids) == len(values) == len(names) == len(data["entries"])

        assert lap("identity_and_uniqueness", unique)
        whole = lap("whole_from_json", lambda: Registry.from_json(raw))
        lap("sha256_of_canonical", lambda: hashlib.sha256(whole.to_json()).hexdigest())
        lap("maps_by_integer_key", lambda: {int(e.code_value, 16): e for e in whole.entries})
    code = (PEAK_RSS + "import sys\nfrom pathlib import Path\nbase = peak()\n"
            "from callsigner.registry import Registry\nimported = peak()\n"
            "r = Registry.from_json(Path(sys.argv[1]).read_bytes())\n"
            "print(base, imported, peak(), len(r.entries))\n")
    base, imported, peak, entries = map(int, child(code, str(path), env=_environment()).split())
    assert entries == count
    return {
        "entries": count, "label_width": label_width, "tags": tags, "input_bytes": len(raw),
        "canonical_bytes": len(whole.to_json()), "registry_sha256": whole.sha256,
        "milliseconds": {name: {"median": round(statistics.median(values) / 1e6, 3),
                                "min": round(min(values) / 1e6, 3),
                                "max": round(max(values) / 1e6, 3), "runs": len(values)}
                         for name, values in phases.items()},
        "peak_rss_bytes": {"interpreter": base, "after_import": imported, "after_load": peak,
                           "load_increment": peak - imported},
    }


def _environment() -> dict:
    return {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONDONTWRITEBYTECODE": "1"}


def geometry(population: str, count: int) -> dict:
    """Ranks, gaps, prefix occupancy, and the uniform predictor's residuals."""
    keys = sorted(corpus.keys(population, count))
    residuals = sorted(abs(((key * count) >> 128) - position) for position, key in enumerate(keys))
    gaps = sorted(math.log2(b - a) for a, b in zip(keys, keys[1:], strict=False))
    bits = max(1, count.bit_length() - 2)
    loads: dict[int, int] = {}
    for key in keys:
        loads[key >> (128 - bits)] = loads.get(key >> (128 - bits), 0) + 1
    buckets = 1 << bits
    pick = lambda values, q: values[max(0, math.ceil(len(values) * q) - 1)]  # noqa: E731
    return {
        "population": population, "keys": count, "key_sha256": corpus.digest_ints(keys),
        "uniform_rank_residual": {"p50": pick(residuals, .5), "p99": pick(residuals, .99),
                                  "max": residuals[-1]},
        # Expected largest deviation of an empirical distribution of n independent
        # uniform draws: sqrt(pi/2) * ln 2 * sqrt(n), the mean of Kolmogorov's limit.
        "uniform_model_expected_max_residual": round(
            math.sqrt(math.pi / 2) * math.log(2) * math.sqrt(count), 1),
        "log2_gap": {"p01": round(pick(gaps, .01), 2), "p50": round(pick(gaps, .5), 2),
                     "p99": round(pick(gaps, .99), 2)},
        "prefix_bits": bits,
        "prefix_buckets_empty_fraction": round(1 - len(loads) / buckets, 4),
        "uniform_model_empty_fraction": round(math.exp(-count / buckets), 4),
        "prefix_bucket_max_load": max(loads.values()),
    }


def compare(population: str, count: int, probes: int, runs: int, corpus_class: str) -> dict:
    """Build every structure on one key set and time it on the held-out trace."""
    keys = sorted(corpus.keys(population, count))
    tune = corpus.trace(keys, split="tune", popularity="zipf", count=probes)
    tests = {name: corpus.trace(keys, split="test", popularity=name, count=probes)
             for name in ("uniform", "zipf")}
    rows = []
    candidates = [(cls, {}) for cls in backends.EXACT] + [(backends.UniformInterpolation, {})]
    for epsilon in EPSILONS:
        candidates += [(cls, {"epsilon": epsilon})
                       for cls in (backends.PiecewiseLinear, backends.RecursiveLinear,
                                   backends.RadixSpline)]
    for cls, options in candidates:
        if corpus_class == "research" and cls is backends.DictHex and count > 200_000:
            continue  # a million hexadecimal strings is outside the research-array budget
        start = time.perf_counter_ns()
        structure = cls(keys, **options)
        build_ms = (time.perf_counter_ns() - start) / 1e6
        # Exactness on the tuning split and on both ends of the sorted range.
        assert all(structure.find(p) == t for p, t in zip(tune.probes, tune.truth, strict=False))
        assert structure.find(keys[0]) == 0 and structure.find(keys[-1]) == count - 1
        assert structure.find(keys[0] - 1) == -1 and structure.find(keys[-1] + 1) == -1
        row = {"backend": structure.name, **options, "build_milliseconds": round(build_ms, 2),
               "resident_bytes": structure.resident_bytes(),
               "serialized_bytes": structure.serialized_bytes(),
               "segments": getattr(structure, "segments", None),
               "proven_error": getattr(structure, "error", None), "nanoseconds": {}}
        for name, item in tests.items():
            assert all(structure.find(p) == t for p, t in zip(item.probes, item.truth, strict=False))
            row["nanoseconds"][name] = summarize(time_each(structure.find, item.probes, runs))
            windows = sorted(structure.window(p) for p in item.probes)
            row.setdefault("search_window", {})[name] = {
                "p50": windows[len(windows) // 2], "max": windows[-1]}
        hits = [p for p, t in zip(tests["uniform"].probes, tests["uniform"].truth, strict=False) if t >= 0]
        misses = [p for p, t in zip(tests["uniform"].probes, tests["uniform"].truth, strict=False) if t < 0]
        row["nanoseconds"]["hits_only"] = summarize(time_each(structure.find, hits, runs))
        row["nanoseconds"]["misses_only"] = summarize(time_each(structure.find, misses, runs))
        rows.append(row)
    return {"population": population, "keys": count, "corpus_class": corpus_class,
            "key_sha256": corpus.digest_ints(keys), "probes": probes, "backends": rows}


def lookup_phases(count: int, probes: int, runs: int, cold: int, directory: Path) -> dict:
    """Separate decode, exact lookup, graph, CLI, and export costs."""
    values = corpus.keys("derived", count)
    registry = Registry.from_dict(corpus.registry_document(values))
    path = directory / "phases-registry.json"
    path.write_bytes(registry.to_json())
    ordered = sorted(values)
    item = corpus.trace(ordered, split="test", popularity="uniform", count=probes)
    by_value = {int(entry.code_value, 16): entry for entry in registry.entries}
    result: dict = {"entries": count, "registry_sha256": registry.sha256, "surfaces": {}}
    for surface in ("v", "b", "e"):
        start = time.perf_counter_ns()
        codes = [encode(value.to_bytes(16, "big"), namespace="bench", epoch=1, surface=surface)
                 for value in item.probes]
        prepare = (time.perf_counter_ns() - start) / len(codes)
        decoded = [decode(code) for code in codes]
        truth = [by_value.get(value) for value in item.probes]

        def exact(parsed):
            try:
                return registry.expand_decoded(parsed)
            except RegistryError:
                return None

        def whole(code):
            try:
                return registry.expand(code)
            except RegistryError:
                return None

        assert [exact(parsed) for parsed in decoded] == truth
        assert [whole(code) for code in codes] == truth
        assert [reference_codec.decode(code) for code in codes] == decoded
        hit = [parsed for parsed, expected in zip(decoded, truth, strict=False) if expected is not None]
        miss = [parsed for parsed, expected in zip(decoded, truth, strict=False) if expected is None]
        result["surfaces"][surface] = {
            "envelope_utf8_bytes": len(codes[0].encode()),
            "input_preparation_nanoseconds_mean": round(prepare, 1),
            "decode": summarize(time_each(decode, codes, runs)),
            # The same decoding stated one symbol at a time, for comparison.
            "decode_symbol_walk": summarize(time_each(reference_codec.decode, codes, runs)),
            "exact_lookup_decoded_hit": summarize(time_each(exact, hit, runs)),
            "exact_lookup_decoded_miss": summarize(time_each(exact, miss, runs)),
            "envelope_lookup_mixed": summarize(time_each(whole, codes, runs)),
        }
    foreign = [Code("other", 1, "b", value.to_bytes(16, "big")) for value in item.probes[:500]]

    def scoped(parsed):
        try:
            registry.expand_decoded(parsed)
        except RegistryError as exc:
            return "does not match" in str(exc)

    assert all(scoped(parsed) for parsed in foreign)
    result["wrong_scope_rejection"] = summarize(time_each(scoped, foreign, runs))

    # Graph lookup on the pinned Harbor pair.
    harbor_codes = json.loads((HARBOR / "codes.json").read_text(encoding="utf-8"))
    start = time.perf_counter_ns()
    snapshot = load_registry(HARBOR / "registry.json", harbor_codes["registry_sha256"])
    graph = load_graph(HARBOR / "graph.json", snapshot, harbor_codes["graph_sha256"])
    result["harbor_pair_load_milliseconds"] = round((time.perf_counter_ns() - start) / 1e6, 3)
    envelopes = [entry["surfaces"]["b"] for entry in harbor_codes["codes"].values()] * 60
    assert {graph.resolve(code).kind for code in envelopes} == {"project", "task", "document", "entity"}
    result["graph_resolve_harbor"] = summarize(time_each(graph.resolve, envelopes, runs))

    # Process reuse: the CLI entry point called again inside one interpreter.
    arguments = ["expand", envelopes[0], "--registry", str(HARBOR / "registry.json"),
                 "--sha256", harbor_codes["registry_sha256"], "--at", harbor_codes["at"]]

    def reused(_):
        with redirect_stdout(io.StringIO()):
            assert cli.main(arguments) == 0

    result["cli_reused_process_harbor"] = summarize(time_each(reused, range(60), runs), 1e6)

    # Cold invocation: a new interpreter per lookup. The operating system's file
    # cache is left as found, so this is cold-process, warm-file-cache.
    def cold_run(registry_path, pin, code, at):
        samples = []
        for _ in range(cold):
            start = time.perf_counter_ns()
            done = subprocess.run(
                [sys.executable, "-B", "-m", "callsigner", "expand", code, "--registry",
                 str(registry_path), "--sha256", pin, "--at", at],
                stdin=subprocess.DEVNULL, capture_output=True, env=_environment(), timeout=120)
            samples.append(time.perf_counter_ns() - start)
            assert done.returncode == 0 and b"canonical_id" in done.stdout
        return summarize([samples], 1e6)

    start = time.perf_counter_ns()
    for _ in range(cold):
        subprocess.run([sys.executable, "-B", "-c", "pass"], stdin=subprocess.DEVNULL, check=True)
    result["interpreter_start_milliseconds_mean"] = round(
        (time.perf_counter_ns() - start) / cold / 1e6, 2)
    result["cli_cold_process_harbor"] = cold_run(
        HARBOR / "registry.json", harbor_codes["registry_sha256"], envelopes[0], harbor_codes["at"])
    member = encode(ordered[0].to_bytes(16, "big"), namespace="bench", epoch=1, surface="b")
    result["cli_cold_process_synthetic"] = cold_run(path, registry.sha256, member,
                                                    "2026-06-01T00:00:00Z")

    # Ordered export with PNG generation: the worked 7-by-3 shape and the largest grid.
    at = datetime.strptime(harbor_codes["at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    names = list(harbor_codes["codes"])
    shapes = {"7x3": (7, 3), f"{limits.MAX_PORTFOLIO_ROWS}x{limits.MAX_PORTFOLIO_COLUMNS}":
              (limits.MAX_PORTFOLIO_ROWS, limits.MAX_PORTFOLIO_COLUMNS)}
    result["export"] = {}
    for label, (row_count, column_count) in shapes.items():
        rows = [ExportRow(f"ROW {i:02d}", harbor_codes["codes"][names[i % len(names)]]["surfaces"]
                          [("v", "b", "e")[i // len(names) % 3]]) for i in range(row_count)]
        columns = [ExportColumn(f"VIEW {i}", snapshot, graph) for i in range(column_count)]
        samples, digests = [], set()
        for _ in range(max(3, runs)):
            start = time.perf_counter_ns()
            artifact = build_export(title="MEASURED EXPORT", at=at, columns=columns, rows=rows)
            samples.append(time.perf_counter_ns() - start)
            digests.add(artifact.png_sha256)
        assert len(digests) == 1
        decode_ns = statistics.median(
            sum(time_each(decode, [row.code for row in rows], 1)[0]) for _ in range(5))
        export_ns = statistics.median(samples)
        result["export"][label] = {
            "milliseconds": summarize([samples], 1e6), "png_bytes": len(artifact.png),
            "png_sha256": artifact.png_sha256,
            "decode_all_rows_once_milliseconds": round(decode_ns / 1e6, 4),
            # Decoding every row again for each extra column is what the shared
            # decoded value removed; this is its share of one export.
            "removed_redecode_share_of_export": round(
                decode_ns * (column_count - 1) / (export_ns + decode_ns * (column_count - 1)), 5),
        }
    return result


def filter_study(count: int, probes: int, runs: int, directory: Path) -> dict:
    """Bloom filters ahead of an exact operation, and a prefix-score learned variant."""
    rows = []
    for population in ("derived", "assigned-clustered"):
        keys = sorted(corpus.keys(population, count))
        members = set(keys)
        source = corpus.stream(f"negatives/{population}")
        uniform, near = [], []
        while len(uniform) < 2 * probes:
            value = (next(source) << 64) | next(source)
            if value not in members and value not in corpus.RESERVED:
                uniform.append(value)
        for key in keys:
            if key + 1 not in members and len(near) < 2 * probes:
                near.append(key + 1)
        exact = backends.DictInt(keys)
        table = backends.SortedSearch(keys)
        # A file-resident exact table: fixed-width keys searched through a memory map.
        path = directory / f"table-{population}.bin"
        path.write_bytes(b"".join(key.to_bytes(16, "big") for key in keys))
        with open(path, "rb") as stream, mmap.mmap(stream.fileno(), 0, access=mmap.ACCESS_READ) as view:

            def mapped(key):
                target = key.to_bytes(16, "big")
                low, high = 0, count
                while low < high:
                    middle = (low + high) // 2
                    if view[16 * middle:16 * middle + 16] < target:
                        low = middle + 1
                    else:
                        high = middle
                return low if low < count and view[16 * low:16 * low + 16] == target else -1

            assert all(mapped(key) == position for position, key in enumerate(keys[:2000]))
            for negatives_name, pool in (("uniform", uniform), ("near-member", near)):
                train, held_out = pool[:len(pool) // 2], pool[len(pool) // 2:]
                signal = filters.prefix_signal(keys, train)
                for bits in (8, 10, 16):
                    bloom = filters.Bloom(keys, bits)
                    learned = filters.PrefixScoreFilter(keys, bits)

                    def filtered(key, bloom=bloom):
                        return mapped(key) if key in bloom else -1

                    assert all(filtered(key) == -1 for key in held_out)
                    assert all(exact.find(key) == -1 for key in held_out)
                    rows.append({
                        "population": population, "keys": count, "negatives": negatives_name,
                        "held_out_negatives": len(held_out), "bits_per_key": bits,
                        "prefix_score_auc_on_training_negatives": round(signal, 4),
                        "bloom": {
                            "bytes": bloom.nbytes, "hashes": bloom.hashes,
                            "target_false_positive_rate": round(
                                bloom.expected_false_positive_rate(), 6),
                            "observed_false_positive_rate": round(
                                sum(key in bloom for key in held_out) / len(held_out), 6),
                            "probe_nanoseconds": summarize(
                                time_each(bloom.__contains__, held_out, runs)),
                        },
                        "prefix_score_filter": {
                            "bytes": learned.nbytes, "model_bytes": learned.model_bytes,
                            "occupied_prefix_fraction": round(learned.occupied_fraction, 4),
                            "observed_false_positive_rate": round(
                                sum(key in learned for key in held_out) / len(held_out), 6),
                            "probe_nanoseconds": summarize(
                                time_each(learned.__contains__, held_out, runs)),
                        },
                        "miss_nanoseconds": {
                            "in_memory_dictionary": summarize(time_each(exact.find, held_out, runs)),
                            "in_memory_sorted": summarize(time_each(table.find, held_out, runs)),
                            "mapped_file_sorted": summarize(time_each(mapped, held_out, runs)),
                            "bloom_then_mapped_file": summarize(time_each(filtered, held_out, runs)),
                        },
                    })
    return {"rows": rows, "exact_table_bytes_per_key": 16}


def sidecar_study(count: int, probes: int, runs: int, directory: Path) -> dict:
    """Build, admit, reuse, invalidate, and recover sidecars; price the break-even."""
    values = corpus.keys("derived", count)
    first = Registry.from_dict(corpus.registry_document(values))
    document = corpus.registry_document(values + corpus.keys("assigned-dense", 5))
    document["version"] = "1.1.0"
    second = Registry.from_dict(document)
    rotated = Registry.from_dict(corpus.registry_document(values, epoch=2))
    item = corpus.trace(sorted(values), split="test", popularity="uniform", count=probes)
    decoded = [decode(encode(v.to_bytes(16, "big"), namespace="bench", epoch=1, surface="b"))
               for v in item.probes]

    def run(resolver):
        def one(parsed):
            try:
                return resolver.expand_decoded(parsed)
            except RegistryError:
                return None
        return one

    exact = run(first)
    expected = [exact(parsed) for parsed in decoded]
    rows = []
    for algorithm, name in ((sidecar.ALGORITHM_SORTED, "sorted"),
                            (sidecar.ALGORITHM_PIECEWISE, "piecewise-linear")):
        builds, admits = [], []
        for _ in range(max(3, runs)):
            start = time.perf_counter_ns()
            payload = sidecar.build(first, algorithm=algorithm)
            builds.append(time.perf_counter_ns() - start)
            start = time.perf_counter_ns()
            admitted = sidecar.admit(payload, first)
            admits.append(time.perf_counter_ns() - start)
        resolver = sidecar.Resolver(first, payload, audit=True)
        assert [run(resolver)(parsed) for parsed in decoded] == expected
        assert resolver.counts["mismatch"] == 0 and resolver.counts["fallback"] == 0
        fast = sidecar.Resolver(first, payload)
        accelerated = summarize(time_each(run(fast), decoded, runs))
        baseline = summarize(time_each(exact, decoded, runs))
        even = sidecar.break_even(statistics.median(builds) / 1e9, statistics.median(admits) / 1e9,
                                  baseline["p50"] / 1e9, accelerated["p50"] / 1e9)
        rows.append({
            "algorithm": name, "sidecar_bytes": len(payload), "segments": len(admitted.segments),
            "proven_error": admitted.error,
            "build_milliseconds": round(statistics.median(builds) / 1e6, 3),
            "admit_milliseconds": round(statistics.median(admits) / 1e6, 3),
            "accelerated_nanoseconds": accelerated, "exact_nanoseconds": baseline,
            "break_even_lookups": None if even is None else math.ceil(even),
        })
    cache = sidecar.Cache(directory / "sidecars")
    events = []
    cache.load(first)
    cache.load(first)
    events.append({"event": "second load of the same digest", **cache.stats})
    cache.load(second)
    cache.load(rotated)
    events.append({"event": "new version and new epoch each build their own", **cache.stats,
                   "files": len(cache.files())})
    # Two readers pinned to two snapshots each resolve through their own sidecar.
    readers = [sidecar.Resolver(first, cache.path(first, 1, 8).read_bytes()),
               sidecar.Resolver(second, cache.path(second, 1, 8).read_bytes())]
    assert all(reader.sidecar is not None for reader in readers)
    # A sidecar offered to the wrong snapshot is refused and the exact path answers.
    crossed = sidecar.Resolver(second, cache.path(first, 1, 8).read_bytes())
    assert crossed.unavailable == "stale-parent"
    assert [run(crossed)(parsed) for parsed in decoded[:200]] == [
        run(second)(parsed) for parsed in decoded[:200]]
    events.append({"event": "first snapshot's sidecar offered to the second",
                   "diagnostic": crossed.unavailable, "fallback_lookups": crossed.counts["fallback"]})
    # An interrupted build leaves a pending file that no reader opens.
    pending = cache.directory / f"{'0' * 64}.v1.a1.e8.csix.999.pending"
    pending.write_bytes(b"CSIX partial")
    damaged = cache.path(first, 1, 8)
    damaged.write_bytes(damaged.read_bytes()[:-7])
    cache.load(first)
    events.append({"event": "truncated file rebuilt from the registry", **cache.stats})
    removed = cache.clean(keep={first.sha256, second.sha256})
    events.append({"event": "explicit cleanup", "removed_files": len(removed),
                   "remaining_files": len(cache.files())})
    return {"entries": count, "algorithms": rows, "lifecycle": events,
            "budgets": {"sidecar_bytes": sidecar.MAX_SIDECAR_BYTES, "segments": sidecar.MAX_SEGMENTS,
                        "epsilon": sidecar.MAX_EPSILON, "build_seconds": sidecar.MAX_BUILD_SECONDS,
                        "cache_files": sidecar.MAX_CACHE_FILES}}


def discovery_study(count: int, runs: int) -> dict:
    """Prefix search over fictional labels in two scopes that share label text."""
    names = corpus.labels(count)
    registries = []
    for namespace, offset in (("north", 0), ("south", count // 2)):
        document = corpus.registry_document(corpus.keys("derived", count), namespace=namespace)
        for index, entry in enumerate(document["entries"]):
            entry["callsign"] = names[(index + offset) % count]
        registries.append(Registry.from_dict(document))
    directory = discovery.LabelDirectory(registries)
    prefixes = sorted({name[:9] for name in names})[:200]
    for prefix in prefixes[:40]:
        seen, cursor = [], None
        while True:
            page, cursor = directory.search(prefix, limit=7, after=cursor)
            seen.extend(page)
            if cursor is None:
                break
        assert seen == directory.linear(prefix)
    collisions = sum(1 for a, b in zip(directory.rows, directory.rows[1:], strict=False) if a[0] == b[0])
    return {
        "labels": count, "scopes": 2, "labels_present_in_both_scopes": collisions,
        "max_results_per_page": discovery.MAX_RESULTS, "min_prefix": discovery.MIN_PREFIX,
        "sorted_search_microseconds": summarize(
            time_each(lambda p: directory.search(p, limit=20), prefixes, runs), 1e3),
        "linear_scan_microseconds": summarize(
            time_each(lambda p: directory.linear(p)[:20], prefixes, max(2, runs // 2)), 1e3),
    }


def source_binding() -> tuple[str, bool]:
    def git(*arguments):
        return subprocess.run(["git", "-C", str(ROOT), *arguments], stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, check=True, timeout=30).stdout
    try:
        if Path(git("rev-parse", "--show-toplevel").rstrip("\n")).resolve() == ROOT.resolve():
            return (git("rev-parse", "--verify", "HEAD").strip(),
                    not git("status", "--porcelain", "--untracked-files=all").strip())
    except (OSError, subprocess.SubprocessError):
        pass
    # An unpacked source distribution has no commit of its own, even under another repository.
    return "not-a-git-checkout", False


def write_receipt(target: Path, report: dict) -> None:
    with tempfile.TemporaryDirectory(prefix=".receipt-", dir=target.parent) as directory:
        pending = Path(directory) / target.name
        pending.write_text(json.dumps(report, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        pending.replace(target)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=sorted(PROFILES), default="full")
    parser.add_argument("--output", type=Path, default=ROOT / "build/experiments/lookup")
    parser.add_argument("--allow-dirty", action="store_true",
                        help="record an uncommitted tree as unbound instead of refusing")
    arguments = parser.parse_args(argv)
    profile = PROFILES[arguments.profile]
    commit, clean = source_binding()
    if not clean and not arguments.allow_dirty:
        parser.error("measurements require a clean committed source tree")
    output = arguments.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    probes, runs = profile["probes"], profile["runs"]
    started = time.time()
    with tempfile.TemporaryDirectory(dir=output) as scratch:
        scratch = Path(scratch)
        largest = profile["sizes"][-1]
        shapes = ((5, 0), (11, 0), (32, 2), (32, 8)) if arguments.profile == "full" else ((11, 0),)
        capacities = [capacity(*shape) for shape in shapes] if arguments.profile == "full" else []
        sizes = list(profile["sizes"])
        if capacities:
            sizes.append(next(c for c in capacities if (c["label_width"], c["tags"]) == (11, 0))
                         ["admitted_entries"])
        report = {
            "schema": "callsigner-lookup-measurements-v1", "profile": arguments.profile,
            "source_commit": commit, "source_clean": clean,
            "python": sys.version.split()[0], "implementation": platform.python_implementation(),
            "platform": platform.platform(), "machine": platform.machine(),
            "logical_cpus": os.cpu_count(), "threads_used": 1,
            "cache_policy": "warm: structures built and one full pass made before timing; "
                            "cold: new interpreter per sample with the file cache left as found",
            "timer_overhead_nanoseconds": timer_overhead(runs),
            "clock_resolution_nanoseconds": round(
                time.get_clock_info("perf_counter").resolution * 1e9, 2),
            "limits": {"registry_bytes": limits.MAX_REGISTRY_BYTES,
                       "registry_entries": limits.MAX_REGISTRY_ENTRIES,
                       "graph_bytes": limits.MAX_PROJECT_GRAPH_BYTES},
            "epsilons": list(EPSILONS),
            "workloads": [corpus.manifest(population, size, probes=probes, corpus_class="registry")
                          for population in corpus.POPULATIONS for size in profile["sizes"]]
                         + [corpus.manifest("derived", profile["research"], probes=probes,
                                            corpus_class="research")],
            "capacity": capacities,
            "construction": [construction(size, width, tags, max(3, runs // 2), scratch)
                             for size in sizes for width, tags in shapes[:2] + shapes[-1:]
                             if (width, tags) == (11, 0) or size == profile["sizes"][0]],
            "geometry": [geometry(population, size) for population in corpus.POPULATIONS
                         for size in (*profile["sizes"], profile["research"])],
            "phases": lookup_phases(largest, probes, runs, profile["cold"], scratch),
            "comparison": [compare(population, size, probes, runs, "registry")
                           for population in corpus.POPULATIONS for size in profile["sizes"]]
                          + [compare(population, profile["research"], probes, runs, "research")
                             for population in ("derived", "assigned-timestamped")],
            "filters": filter_study(largest, probes, runs, scratch),
            "sidecar": sidecar_study(largest, probes, runs, scratch),
            "discovery": discovery_study(min(largest, 5000), runs),
        }
    report["wall_seconds"] = round(time.time() - started, 1)
    report["source_unchanged"] = clean and source_binding() == (commit, True)
    if not report["source_unchanged"] and not arguments.allow_dirty:
        parser.error("source changed during measurements")
    target = output / "measurements.json"
    write_receipt(target, report)
    print(json.dumps({"written": str(target), "wall_seconds": report["wall_seconds"],
                      "source_commit": commit, "source_clean": clean}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
