"""Values for the registry, security, and evaluation sections: schema facts, the codec surfaces, and the benchmark."""

from __future__ import annotations

from manuscript_values import Sources

REGISTRY_SCHEMA = "src/callsigner/schemas/registry-v1.schema.json"
GRAPH_SCHEMA = "src/callsigner/schemas/project-graph-v1.schema.json"
MEASUREMENTS = "experiments/lookup/evidence/measurements.json"
BENCHMARK = "scripts/benchmark_reference.py"
DIALECT_PREFIX = "https://json-schema.org/draft/"
DIALECT_SUFFIX = "/schema"


def values(src: Sources) -> dict[str, object]:
    registry = src.json(REGISTRY_SCHEMA)
    graph = src.json(GRAPH_SCHEMA)
    measurements = src.json(MEASUREMENTS)
    populations = {row["population"] for row in measurements["geometry"]}
    export = measurements["phases"]["export"]
    # The lookup-phases table reports the largest measured export, chosen as its generator does.
    rows, columns = map(int, max(export, key=lambda grid: export[grid]["png_bytes"]).split("x"))
    quantiles = src.const(f"{BENCHMARK}:QUANTILES")
    return {
        "evaluation.dialect": registry["$schema"].removeprefix(DIALECT_PREFIX).removesuffix(DIALECT_SUFFIX),
        "evaluation.graph_major": graph["properties"]["schema_version"]["const"].split(".")[0],
        "evaluation.record_kinds": len(graph["$defs"]["record"]["properties"]["kind"]["enum"]),
        "evaluation.surfaces": len(src.const("callsigner.codec:_SURFACES")),
        "evaluation.populations": len(populations),
        "evaluation.export_rows": rows,
        "evaluation.export_columns": columns,
        "evaluation.export_probes": rows * columns,
        "evaluation.default_entries": src.const(f"{BENCHMARK}:DEFAULT_ENTRIES"),
        "evaluation.default_samples": src.const(f"{BENCHMARK}:DEFAULT_SAMPLES"),
        "evaluation.warmup_lookups": src.const(f"{BENCHMARK}:WARMUP_LOOKUPS"),
        "evaluation.quantile_low": str(quantiles[0]),
        "evaluation.quantile_high": str(quantiles[1]),
        "evaluation.nanoseconds_per_microsecond": src.const(f"{BENCHMARK}:NANOSECONDS_PER_MICROSECOND"),
    }
