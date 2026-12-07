"""Bounded unprofiled measurements; no timing assertions or production SLA claims."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from callsigner.codec import decode, derive, derive_value, encode  # noqa: E402
from callsigner.limits import MAX_REGISTRY_BYTES, MAX_REGISTRY_ENTRIES  # noqa: E402
from callsigner.registry import Registry  # noqa: E402


DEFAULT_ENTRIES = 10000
DEFAULT_SAMPLES = 1000
WARMUP_LOOKUPS = 200
QUANTILES = (.95, .99)
NANOSECONDS_PER_MICROSECOND = 1000


def distribution(values):
    ordered = sorted(values)
    return {"samples": len(values), "unit": "microseconds", "median": statistics.median(values) / NANOSECONDS_PER_MICROSECOND,
            "p95": ordered[math.ceil(len(ordered) * QUANTILES[0]) - 1] / NANOSECONDS_PER_MICROSECOND,
            "p99": ordered[math.ceil(len(ordered) * QUANTILES[1]) - 1] / NANOSECONDS_PER_MICROSECOND,
            "maximum": ordered[-1] / NANOSECONDS_PER_MICROSECOND}


def measure(operation, count):
    samples = []
    for i in range(count):
        start = time.perf_counter_ns()
        operation(i)
        samples.append(time.perf_counter_ns() - start)
    return distribution(samples)


def benchmark(entries=DEFAULT_ENTRIES, samples=DEFAULT_SAMPLES):
    if type(samples) is not int or not 1 <= samples <= 10000:
        raise ValueError("samples must be an integer from 1 to 10000")
    seed = bytes(range(32))
    base = UUID("01890f3e-7c00-7000-8000-000000000000").int

    def entry(index):
        identity = str(UUID(int=base + index + 1))
        return {"canonical_id": identity, "callsign": f"BENCH-{index:05d}",
                "code_value": derive_value(seed, identity, namespace="bench", epoch=1).hex()}

    value = {"format": "callsigner-registry", "schema_version": "1.0.0", "namespace": "bench",
             "version": "1.0.0", "epoch": 1, "generated": "2026-01-01T00:00:00Z",
             "expires": "2027-01-01T00:00:00Z", "entries": []}
    first = entry(0)
    # The fixture entries are fixed-width ASCII and canonical entries include empty tags.
    header_bytes = len(json.dumps(value, separators=(",", ":")))
    entry_bytes = len(json.dumps({**first, "tags": []}, separators=(",", ":")))
    capacity = min(MAX_REGISTRY_ENTRIES, (MAX_REGISTRY_BYTES - header_bytes + 1) // (entry_bytes + 1))
    if type(entries) is not int or not 1 <= entries <= capacity:
        raise ValueError(f"entries must be an integer from 1 to {capacity} for this benchmark fixture")
    records = [first] + [entry(index) for index in range(1, entries)]
    identities = [record["canonical_id"] for record in records]
    value["entries"] = records
    start = time.perf_counter_ns()
    registry = Registry.from_dict(value)
    validation_ns = time.perf_counter_ns() - start
    raw = bytes.fromhex(records[0]["code_value"])
    per_surface = {}
    for surface in ("v", "b", "e"):
        codes = [encode(bytes.fromhex(record["code_value"]), namespace="bench", epoch=1,
                        surface=surface) for record in records]
        def lookup(i, codes=codes):
            index = (i * 7919) % entries
            assert registry.expand(codes[index]).canonical_id == identities[index]
        for i in range(WARMUP_LOOKUPS):
            lookup(i)
        per_surface[surface] = {
            "lookup": measure(lookup, samples),
            "decode": measure(lambda i, codes=codes: decode(codes[(i * 7919) % entries]), samples),
            "encode": measure(lambda i, surface=surface: encode(raw, namespace="bench", epoch=1, surface=surface), samples),
            "derive": measure(lambda i, surface=surface: derive(seed, identities[i % entries], namespace="bench", epoch=1,
                                                surface=surface), samples),
            "payload_codepoints": len(codes[0].split(":")[4]),
            "envelope_utf8_bytes": len(codes[0].encode("utf-8")),
        }
    return {"schema_version": 1, "entries": entries, "samples": samples, "warmup_lookups": WARMUP_LOOKUPS,
            "quantiles": "nearest-rank; timings are unprofiled perf_counter_ns observations",
            "public_fixture_seed": True, "registry_bytes": len(registry.to_json()),
            "registry_sha256": registry.sha256, "validation_milliseconds": validation_ns / 1_000_000,
            "surfaces": per_surface, "python": sys.version.split()[0], "platform": platform.platform(),
            "interpretation": "One local workload; no comparative improvement, human-factor, or production SLA claim"}


def source_binding():
    def git(*args):
        return subprocess.run(["git", "-C", str(ROOT), *args], stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, check=True, timeout=10).stdout
    if Path(git("rev-parse", "--show-toplevel").rstrip("\n")).resolve() != ROOT.resolve():
        raise ValueError("benchmark requires its own Git checkout")
    commit = git("rev-parse", "--verify", "HEAD").strip()
    if git("status", "--porcelain", "--untracked-files=all").strip():
        raise ValueError("benchmark requires a clean committed source tree")
    hashes = {}
    for name in filter(None, git("ls-files", "-z").split("\0")):
        path = ROOT / name
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(ROOT.resolve()):
            raise ValueError("benchmark source must contain only ordinary contained files")
        hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    return commit, hashes


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--entries", type=int, default=DEFAULT_ENTRIES)
    p.add_argument("--samples", type=int, default=DEFAULT_SAMPLES)
    p.add_argument("--output", type=Path, default=ROOT / "build/benchmark")
    args = p.parse_args(argv)
    output = args.output.resolve()
    if not output.is_relative_to((ROOT / "build").resolve()):
        p.error("output must be below this checkout's ignored build directory")
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        p.error("output must be new or empty")
    before = source_binding()
    try:
        report = benchmark(args.entries, args.samples)
    except ValueError as error:
        p.error(str(error))
    if source_binding() != before:
        raise ValueError("benchmark source changed during measurement")
    report["source_commit"], report["source_sha256"] = before
    report["source_unchanged"] = True
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", prefix=".benchmark-", dir=output, delete=False) as f:
        temporary = Path(f.name)
        json.dump(report, f, indent=2, sort_keys=True)
        f.write("\n")
    temporary.replace(output / "benchmark.json")
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
