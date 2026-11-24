"""Timing and memory helpers. Observations are local and carry no SLA."""

from __future__ import annotations

import math
import statistics
import subprocess
import sys
import time


def quantile(ordered: list[int], q: float) -> int:
    """Nearest-rank quantile of an ascending sample."""
    return ordered[max(0, math.ceil(len(ordered) * q) - 1)]


def summarize(runs: list[list[int]], unit_ns: float = 1.0) -> dict:
    """Summarize independent runs of nanosecond samples.

    Quantiles are taken per run and the median across runs is reported; the
    spread of the per-run medians is the reported variation.
    """
    per_run = []
    for samples in runs:
        ordered = sorted(samples)
        per_run.append((statistics.median(ordered), quantile(ordered, .95), quantile(ordered, .99)))
    medians = [item[0] for item in per_run]
    scale = 1 / unit_ns
    return {
        "runs": len(runs), "samples_per_run": len(runs[0]) if runs else 0,
        "p50": round(statistics.median(medians) * scale, 3),
        "p95": round(statistics.median(item[1] for item in per_run) * scale, 3),
        "p99": round(statistics.median(item[2] for item in per_run) * scale, 3),
        "p50_run_min": round(min(medians) * scale, 3),
        "p50_run_max": round(max(medians) * scale, 3),
    }


def time_each(operation, arguments, runs: int = 5) -> list[list[int]]:
    """Time ``operation(argument)`` once per argument, for several runs."""
    clock = time.perf_counter_ns
    results = []
    for _ in range(runs):
        samples = []
        for argument in arguments:
            start = clock()
            operation(argument)
            samples.append(clock() - start)
        results.append(samples)
    return results


def timer_overhead(runs: int = 5, count: int = 2000) -> dict:
    """Cost of the measurement loop around an empty call, in nanoseconds."""
    return summarize(time_each(lambda _: None, range(count), runs))


def child(code: str, *arguments: str, env: dict | None = None, timeout: int = 300) -> str:
    """Run ``code`` in a fresh interpreter and return its standard output."""
    return subprocess.run([sys.executable, "-B", "-c", code, *arguments], stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, check=True, timeout=timeout,
                          env=env).stdout


PEAK_RSS = (
    "import resource, sys\n"
    "def peak():\n"
    "    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss\n"
    "    return value if sys.platform == 'darwin' else value * 1024\n"
)
"""``ru_maxrss`` is bytes on macOS and kibibytes on Linux; ``peak()`` returns bytes."""
