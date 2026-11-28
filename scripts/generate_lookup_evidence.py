"""Render the lookup measurement receipt into tables, figures, and a manuscript section.

Every measured number in the outputs comes from
``experiments/lookup/evidence/measurements.json``. ``--check`` regenerates the
outputs in memory and compares them with the tracked files, so a typed or
stale numeral fails the gate. Timings cannot be re-measured by a check; the
receipt records the commit, interpreter, and machine that produced them.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / "experiments/lookup/evidence/measurements.json"
TEMPLATE = ROOT / "scripts/templates/08_supplement_lookup.md.in"
LEDGER = ROOT / "docs/research/claim-ledger.json"
REPLICATES = ROOT / "experiments/lookup/evidence/replicates.json"
EXTENSIONS = ROOT / "experiments/lookup/evidence/extensions.json"
INK, MUTED, RULE, GRID, RED, PALE = "#232323", "#4f4f4f", "#7a7a7a", "#e5e5e5", "#b3261e", "#cfcfcf"
MODEL_EPSILON = 8


def read_receipt(path: Path, schema: str) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    if (not isinstance(data, dict) or data.get("schema") != schema
            or not isinstance(data.get("source_commit"), str)
            or not re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", data["source_commit"])
            or data.get("source_clean") is not True or data.get("source_unchanged") is not True):
        raise ValueError(f"{path.name} must describe a clean source commit unchanged during measurement")
    return data


def duration(nanoseconds: float) -> str:
    if nanoseconds < 1e3:
        return f"{nanoseconds:.0f} ns"
    if nanoseconds < 1e6:
        return f"{nanoseconds / 1e3:.1f} µs"
    if nanoseconds < 1e9:
        return f"{nanoseconds / 1e6:.1f} ms"
    return f"{nanoseconds / 1e9:.2f} s"


def size(count: float) -> str:
    if count < 1024:
        return f"{count:.0f} B"
    if count < 1024 ** 2:
        return f"{count / 1024:.1f} KiB"
    return f"{count / 1024 ** 2:.1f} MiB"


def number(value: float) -> str:
    return f"{value:,.0f}"


def table(header: list[str], rows: list[list[str]], align: str | None = None) -> str:
    # Pandoc sizes the columns of a wide pipe table from the dash counts, so each
    # rule is as long as its column's longest cell.
    widths = [max(3, len(header[i]), *(len(row[i]) for row in rows)) for i in range(len(header))]
    rule = ["-" * width + (":" if a == "r" else "")
            for width, a in zip(widths, align or "l" * len(header), strict=True)]
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(rule) + " |"]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join(lines)


class Evidence:
    """Typed access to the receipt, with the derived quantities the prose cites."""

    def __init__(self, data: dict):
        self.d = data
        self.phases = data["phases"]
        self.construction = {(c["entries"], c["label_width"], c["tags"]): c
                             for c in data["construction"]}
        self.capacity = {(c["label_width"], c["tags"]): c for c in data["capacity"]}
        self.largest = max(self.construction, key=lambda key: key[0])
        self.comparison = {(c["population"], c["keys"]): c for c in data["comparison"]}
        self.registry_size = self.phases["entries"]
        self.research_size = max(c["keys"] for c in data["comparison"])

    def backend(self, population: str, keys: int, name: str, epsilon: int | None = None) -> dict:
        for row in self.comparison[(population, keys)]["backends"]:
            if row["backend"] == name and row.get("epsilon") == epsilon:
                return row
        raise KeyError((population, keys, name, epsilon))

    def tokens(self) -> dict[str, str]:
        d, p = self.d, self.phases
        top = self.construction[self.largest]
        ms = top["milliseconds"]
        surface = p["surfaces"]["b"]
        hit = surface["exact_lookup_decoded_hit"]["p50"]
        decode = surface["decode"]["p50"]
        walk = surface["decode_symbol_walk"]["p50"]
        dictionary = self.backend("derived", self.registry_size, "dict-hex")
        integer = self.backend("derived", self.registry_size, "dict-int")
        ordered = self.backend("derived", self.registry_size, "sorted-bisect")
        linear = self.backend("derived", self.registry_size, "piecewise-linear", MODEL_EPSILON)
        research = self.backend("derived", self.research_size, "piecewise-linear", MODEL_EPSILON)
        geometry = {(g["population"], g["keys"]): g for g in d["geometry"]}
        derived = geometry[("derived", self.research_size)]
        clustered = geometry[("assigned-clustered", self.research_size)]
        sidecars = {row["algorithm"]: row for row in d["sidecar"]["algorithms"]}
        filters = [row for row in d["filters"]["rows"]
                   if row["population"] == "derived" and row["negatives"] == "uniform"
                   and row["bits_per_key"] == 10][0]
        learned = [row for row in d["filters"]["rows"]
                   if row["population"] == "assigned-clustered" and row["bits_per_key"] == 10]
        by_negatives = {row["negatives"]: row for row in learned}
        export = p["export"]
        grid = max(export, key=lambda key: export[key]["png_bytes"])
        # The prose states these comparisons; refuse to render it from a receipt that differs.
        replicates = json.loads(REPLICATES.read_text(encoding="utf-8"))["runs"]
        if replicates[-1]["source_commit"] != d["source_commit"]:
            raise ValueError("the last replicate must be the receipt")
        varied = set()
        for run in replicates:
            for group in run["comparison"]:
                rows = group["backends"]
                best = {q: min(r[q] for r in rows if r["backend"] == "dict-int")
                        for q in ("p50", "p99")}
                faster = {r["backend"] for r in rows if not r["backend"].startswith("dict")
                          and any(r[q] < best[q] for q in best)}
                if faster and group["corpus_class"] == "registry":
                    raise ValueError("a structure beats the integer-keyed dictionary at "
                                     "registry size in a replicate; revise the text")
                varied |= faster
        research_order = (
            "the integer-keyed dictionary was also fastest in every run" if not varied else
            "the ordering was not stable: in one of the runs the "
            + " and the ".join(sorted(name.replace("-", " ") for name in varied))
            + " beat the integer-keyed dictionary on median or tail latency, so no ordering "
              "is claimed at that size")
        if not (filters["miss_nanoseconds"]["bloom_then_mapped_file"]["p50"]
                < filters["miss_nanoseconds"]["mapped_file_sorted"]["p50"]
                and filters["bloom"]["probe_nanoseconds"]["p50"]
                > filters["miss_nanoseconds"]["in_memory_dictionary"]["p50"]
                and by_negatives["near-member"]["prefix_score_filter"]["observed_false_positive_rate"]
                >= by_negatives["near-member"]["bloom"]["observed_false_positive_rate"]
                and ordered["nanoseconds"]["uniform"]["p50"] <= self.backend(
                    "derived", self.registry_size, "prefix-directory")["nanoseconds"]["uniform"]["p50"]
                and decode > hit):
            raise ValueError("the receipt no longer supports the filter or phase text; revise it")
        if not (ms["schema_fast_acceptance"]["median"] * 2 < ms["schema_validation"]["median"]
                and ms["whole_from_json"]["median"] < ms["schema_validation"]["median"]):
            raise ValueError("the receipt no longer supports the admission text; revise it")
        if not all(item["decode"]["p50"] * 1.5 < item["decode_symbol_walk"]["p50"]
                   for item in p["surfaces"].values()):
            raise ValueError("the receipt no longer supports the decoding text; revise it")
        key_saving = (dictionary["nanoseconds"]["uniform"]["p50"]
                      - integer["nanoseconds"]["uniform"]["p50"])
        return {
            "source_commit": d["source_commit"][:12], "python": d["python"],
            "platform": d["platform"], "clock_resolution": f"{d['clock_resolution_nanoseconds']:.0f}",
            "runs": str(surface["decode"]["runs"]),
            "samples": number(surface["decode"]["samples_per_run"]),
            "registry_size": number(self.registry_size), "research_size": number(self.research_size),
            "capacity_entries": number(self.largest[0]),
            "capacity_min": number(min(c["admitted_entries"] for c in d["capacity"])),
            "capacity_max": number(max(c["admitted_entries"] for c in d["capacity"])),
            "entry_ceiling": number(d["limits"]["registry_entries"]),
            "load_at_capacity": duration(ms["whole_from_json"]["median"] * 1e6),
            "full_validation_at_capacity": duration(ms["schema_validation"]["median"] * 1e6),
            "fast_acceptance_at_capacity": duration(ms["schema_fast_acceptance"]["median"] * 1e6),
            "admission_ratio": f"{ms['schema_validation']['median'] / ms['schema_fast_acceptance']['median']:.0f}",
            "rss_at_capacity": size(top["peak_rss_bytes"]["load_increment"]),
            "decode": duration(decode), "exact_hit": duration(hit),
            "decode_reference": duration(walk), "decode_speedup": f"{walk / decode:.1f}",
            "exact_miss": duration(surface["exact_lookup_decoded_miss"]["p50"]),
            "decode_over_lookup": f"{decode / hit:.0f}",
            "cold_harbor": duration(p["cli_cold_process_harbor"]["p50"] * 1e6),
            "cold_synthetic": duration(p["cli_cold_process_synthetic"]["p50"] * 1e6),
            "interpreter_start": duration(p["interpreter_start_milliseconds_mean"] * 1e6),
            "export_small": duration(export["7x3"]["milliseconds"]["p50"] * 1e6),
            "export_large": duration(export[grid]["milliseconds"]["p50"] * 1e6),
            "export_grid": grid.replace("x", " by "),
            "redecode_share_small": f"{100 * export['7x3']['removed_redecode_share_of_export']:.1f}",
            "redecode_share_large": f"{100 * export[grid]['removed_redecode_share_of_export']:.1f}",
            "dict_hex_p50": duration(dictionary["nanoseconds"]["uniform"]["p50"]),
            "dict_int_p50": duration(integer["nanoseconds"]["uniform"]["p50"]),
            "sorted_p50": duration(ordered["nanoseconds"]["uniform"]["p50"]),
            "linear_p50": duration(linear["nanoseconds"]["uniform"]["p50"]),
            "dict_hex_bytes": size(dictionary["resident_bytes"]),
            "replicates": {2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}.get(len(replicates), str(len(replicates))),
            "research_order": research_order,
            "dict_key_saving": duration(key_saving),
            "dict_key_saving_share": f"{100 * key_saving / decode:.1f}",
            "rss_registry_size": size(self.construction[(self.registry_size, 11, 0)]
                                      ["peak_rss_bytes"]["load_increment"]),
            "sorted_bytes": size(ordered["serialized_bytes"]),
            "linear_segments": number(linear["segments"]),
            "research_segments": number(research["segments"]),
            "research_keys_per_segment": number(self.research_size / research["segments"]),
            "derived_residual": number(derived["uniform_rank_residual"]["max"]),
            "derived_expected": number(derived["uniform_model_expected_max_residual"]),
            "clustered_residual": number(clustered["uniform_rank_residual"]["max"]),
            "bloom_probe": duration(filters["bloom"]["probe_nanoseconds"]["p50"]),
            "dict_miss": duration(filters["miss_nanoseconds"]["in_memory_dictionary"]["p50"]),
            "mapped_miss": duration(filters["miss_nanoseconds"]["mapped_file_sorted"]["p50"]),
            "bloom_mapped_miss": duration(filters["miss_nanoseconds"]["bloom_then_mapped_file"]["p50"]),
            "bloom_fpr": f"{100 * filters['bloom']['observed_false_positive_rate']:.2f}",
            "auc_derived": f"{filters['prefix_score_auc_on_training_negatives']:.2f}",
            "auc_clustered_uniform":
                f"{by_negatives['uniform']['prefix_score_auc_on_training_negatives']:.2f}",
            "auc_clustered_near":
                f"{by_negatives['near-member']['prefix_score_auc_on_training_negatives']:.2f}",
            "learned_fpr_uniform":
                f"{100 * by_negatives['uniform']['prefix_score_filter']['observed_false_positive_rate']:.2f}",
            "learned_fpr_near":
                f"{100 * by_negatives['near-member']['prefix_score_filter']['observed_false_positive_rate']:.2f}",
            "bloom_fpr_clustered":
                f"{100 * by_negatives['near-member']['bloom']['observed_false_positive_rate']:.2f}",
            "sidecar_build": duration(sidecars["piecewise-linear"]["build_milliseconds"] * 1e6),
            "sidecar_admit": duration(sidecars["piecewise-linear"]["admit_milliseconds"] * 1e6),
            "sidecar_lookup": duration(sidecars["piecewise-linear"]["accelerated_nanoseconds"]["p50"]),
            "sidecar_exact": duration(sidecars["piecewise-linear"]["exact_nanoseconds"]["p50"]),
            "sidecar_break_even": "never" if all(
                row["break_even_lookups"] is None for row in d["sidecar"]["algorithms"]) else "finite",
        }

    # ----- tables -------------------------------------------------------------------------

    def phase_rows(self) -> list[tuple[str, float, str]]:
        """(label, nanoseconds, sample description) for the decode-to-result figure and table."""
        p = self.phases
        b = p["surfaces"]["b"]
        top = self.construction[self.largest]
        mid = self.construction[(self.registry_size, 11, 0)]
        grid = max(p["export"], key=lambda key: p["export"][key]["png_bytes"])

        def runs(item):
            return f"{item['runs']} runs of {number(item['samples_per_run'])}"

        return [
            ("Exact lookup, decoded hit", b["exact_lookup_decoded_hit"]["p50"],
             runs(b["exact_lookup_decoded_hit"])),
            ("Wrong-scope rejection", p["wrong_scope_rejection"]["p50"],
             runs(p["wrong_scope_rejection"])),
            ("Exact lookup, decoded miss", b["exact_lookup_decoded_miss"]["p50"],
             runs(b["exact_lookup_decoded_miss"])),
            ("Decode one envelope", b["decode"]["p50"], runs(b["decode"])),
            ("Graph resolve from an envelope", p["graph_resolve_harbor"]["p50"],
             runs(p["graph_resolve_harbor"])),
            ("CLI lookup, process reused", p["cli_reused_process_harbor"]["p50"] * 1e6,
             runs(p["cli_reused_process_harbor"])),
            ("Export 7 by 3 with PNG", p["export"]["7x3"]["milliseconds"]["p50"] * 1e6,
             f"{p['export']['7x3']['milliseconds']['samples_per_run']} exports"),
            ("CLI lookup, new process, 7 entries", p["cli_cold_process_harbor"]["p50"] * 1e6,
             f"{p['cli_cold_process_harbor']['samples_per_run']} processes"),
            (f"Export {grid.replace('x', ' by ')} with PNG",
             p["export"][grid]["milliseconds"]["p50"] * 1e6,
             f"{p['export'][grid]['milliseconds']['samples_per_run']} exports"),
            (f"Validate a {number(self.registry_size)}-entry registry",
             mid["milliseconds"]["whole_from_json"]["median"] * 1e6,
             f"{mid['milliseconds']['whole_from_json']['runs']} loads"),
            (f"CLI lookup, new process, {number(self.registry_size)} entries",
             p["cli_cold_process_synthetic"]["p50"] * 1e6,
             f"{p['cli_cold_process_synthetic']['samples_per_run']} processes"),
            (f"Validate a {number(self.largest[0])}-entry registry",
             top["milliseconds"]["whole_from_json"]["median"] * 1e6,
             f"{top['milliseconds']['whole_from_json']['runs']} loads"),
            (f"Full schema validation alone, {number(self.largest[0])} entries",
             top["milliseconds"]["schema_validation"]["median"] * 1e6,
             f"{top['milliseconds']['schema_validation']['runs']} passes"),
        ]

    def phase_table(self) -> str:
        return table(["Operation", "Median", "Samples"],
                     [[label, duration(value), samples] for label, value, samples in self.phase_rows()],
                     "lrl")

    def surface_table(self) -> str:
        rows = []
        for surface, name in (("v", "Voice"), ("b", "Base32"), ("e", "Emoji")):
            item = self.phases["surfaces"][surface]
            rows.append([name, str(item["envelope_utf8_bytes"]), duration(item["decode"]["p50"]),
                         duration(item["decode"]["p95"]), duration(item["decode"]["p99"]),
                         f"{duration(item['decode']['p50_run_min'])} to "
                         f"{duration(item['decode']['p50_run_max'])}",
                         duration(item["decode_symbol_walk"]["p50"]),
                         duration(item["envelope_lookup_mixed"]["p50"])])
        return table(["Surface", "Envelope bytes", "Decode p50", "p95", "p99",
                      "p50 across runs", "Symbol by symbol, p50", "Decode and look up, p50"],
                     rows, "lrrrrrrr")

    def capacity_table(self) -> str:
        rows = [[str(c["label_width"]), str(c["tags"]), str(c["canonical_bytes_per_entry"]),
                 number(c["admitted_entries"]), c["binding_limit"],
                 c["one_more_entry"]["observation"]] for c in self.d["capacity"]]
        return table(["Label characters", "Tags", "Canonical bytes per entry", "Entries admitted",
                      "Limit that binds", "One more entry"], rows, "rrrrll")

    def construction_table(self) -> str:
        names = (("json_parse_duplicate_free", "Parse"), ("plain_json_copy", "Copy"),
                 ("schema_validation", "Full schema"), ("schema_fast_acceptance", "Fast check"),
                 ("identity_and_uniqueness", "Uniqueness"),
                 ("sha256_of_canonical", "Digest"), ("whole_from_json", "Whole load"))
        rows = []
        for key in sorted(self.construction):
            item = self.construction[key]
            ms = item["milliseconds"]
            rows.append([number(key[0]), str(key[1]), str(key[2]), size(item["input_bytes"]),
                         *(duration(ms[name]["median"] * 1e6) for name, _ in names),
                         size(item["peak_rss_bytes"]["load_increment"])])
        return table(["Entries", "Label", "Tags", "Input", *(title for _, title in names),
                      "Peak memory added"], rows, "r" * 12)

    def geometry_table(self) -> str:
        rows = []
        for g in self.d["geometry"]:
            r = g["uniform_rank_residual"]
            rows.append([g["population"], number(g["keys"]), number(r["p50"]), number(r["max"]),
                         number(g["uniform_model_expected_max_residual"]),
                         f"{g['prefix_buckets_empty_fraction']:.3f}",
                         f"{g['uniform_model_empty_fraction']:.3f}", number(g["prefix_bucket_max_load"])])
        return table(["Population", "Keys", "Residual p50", "Residual max",
                      "Expected max, uniform model", "Empty prefixes", "Expected, uniform model",
                      "Largest prefix bucket"], rows, "lrrrrrrr")

    def backend_table(self, population: str, keys: int, epsilons=(MODEL_EPSILON,)) -> str:
        rows = []
        for row in self.comparison[(population, keys)]["backends"]:
            if row.get("epsilon") not in (None, *epsilons):
                continue
            ns = row["nanoseconds"]
            label = row["backend"] + (f", ε = {row['epsilon']}" if row.get("epsilon") else "")
            rows.append([label, duration(ns["uniform"]["p50"]), duration(ns["uniform"]["p99"]),
                         duration(ns["zipf"]["p50"]), duration(ns["misses_only"]["p50"]),
                         size(row["resident_bytes"]), size(row["serialized_bytes"]),
                         "" if row["segments"] is None else number(row["segments"]),
                         "" if row["proven_error"] is None else number(row["proven_error"]),
                         duration(row["build_milliseconds"] * 1e6)])
        return table(["Structure", "p50 uniform", "p99 uniform", "p50 skewed", "p50 miss",
                      "Resident", "Serialized", "Segments", "Proven error", "Build"],
                     rows, "lrrrrrrrrr")

    # Narrow variants for the manuscript page. The full tables are in lookup-evidence.md.

    def backend_table_compact(self, population: str, keys: int) -> str:
        rows = []
        for row in self.comparison[(population, keys)]["backends"]:
            if row.get("epsilon") not in (None, MODEL_EPSILON):
                continue
            ns = row["nanoseconds"]
            # Spaces let a long structure name wrap inside its table cell.
            label = row["backend"].replace("-", " ") + (
                f", ε = {row['epsilon']}" if row.get("epsilon") else "")
            rows.append([label, duration(ns["uniform"]["p50"]), duration(ns["uniform"]["p99"]),
                         duration(ns["misses_only"]["p50"]), size(row["serialized_bytes"]),
                         "" if row["segments"] is None else number(row["segments"]),
                         "" if row["proven_error"] is None else number(row["proven_error"])])
        return table(["Structure", "p50", "p99", "p50 miss", "Serialized", "Segments",
                      "Proven error"], rows, "lrrrrrr")

    def geometry_table_compact(self) -> str:
        rows = [[g["population"], number(g["keys"]), number(g["uniform_rank_residual"]["max"]),
                 number(g["uniform_model_expected_max_residual"]),
                 f"{g['prefix_buckets_empty_fraction']:.3f}",
                 f"{g['uniform_model_empty_fraction']:.3f}"] for g in self.d["geometry"]]
        return table(["Population", "Keys", "Residual max", "Expected max", "Empty prefixes",
                      "Expected empty"], rows, "lrrrrr")

    def filter_table_compact(self) -> str:
        rows = [[row["population"], row["negatives"],
                 f"{row['prefix_score_auc_on_training_negatives']:.2f}",
                 f"{100 * row['bloom']['observed_false_positive_rate']:.2f}%",
                 f"{100 * row['prefix_score_filter']['observed_false_positive_rate']:.2f}%",
                 duration(row["bloom"]["probe_nanoseconds"]["p50"]),
                 duration(row["miss_nanoseconds"]["in_memory_dictionary"]["p50"])]
                for row in self.d["filters"]["rows"] if row["bits_per_key"] == 10]
        return table(["Population", "Negatives", "AUC", "Bloom rate",
                      "Prefix-score rate", "Bloom probe", "Dictionary miss"],
                     rows, "llrrrrr")

    def sidecar_table_compact(self) -> str:
        rows = [[row["algorithm"], size(row["sidecar_bytes"]),
                 duration(row["build_milliseconds"] * 1e6), duration(row["admit_milliseconds"] * 1e6),
                 duration(row["accelerated_nanoseconds"]["p50"]),
                 duration(row["exact_nanoseconds"]["p50"]),
                 "never" if row["break_even_lookups"] is None else number(row["break_even_lookups"])]
                for row in self.d["sidecar"]["algorithms"]]
        return table(["Sidecar", "Bytes", "Build", "Admit", "Via sidecar", "Exact",
                      "Break-even"], rows, "lrrrrrr")

    def capacity_table_compact(self) -> str:
        rows = [[str(c["label_width"]), str(c["tags"]), str(c["canonical_bytes_per_entry"]),
                 number(c["admitted_entries"]), c["binding_limit"],
                 c["one_more_entry"]["observation"]] for c in self.d["capacity"]]
        return table(["Label length", "Tags", "Bytes per entry", "Entries admitted",
                      "Binding limit", "One more entry"], rows, "rrrrll")

    def epsilon_table(self) -> str:
        rows = []
        for population, keys in sorted(self.comparison, key=lambda key: (key[1], key[0])):
            for epsilon in self.d["epsilons"]:
                row = self.backend(population, keys, "piecewise-linear", epsilon)
                rows.append([population, number(keys), str(epsilon), number(row["segments"]),
                             number(row["proven_error"]), str(row["search_window"]["uniform"]["max"]),
                             duration(row["nanoseconds"]["uniform"]["p50"])])
        return table(["Population", "Keys", "Declared ε", "Segments", "Proven error",
                      "Largest window", "p50"], rows, "lrrrrrr")

    def filter_table(self) -> str:
        rows = []
        for row in self.d["filters"]["rows"]:
            miss = row["miss_nanoseconds"]
            rows.append([row["population"], row["negatives"], str(row["bits_per_key"]),
                         f"{row['prefix_score_auc_on_training_negatives']:.2f}",
                         f"{100 * row['bloom']['target_false_positive_rate']:.2f}%",
                         f"{100 * row['bloom']['observed_false_positive_rate']:.2f}%",
                         f"{100 * row['prefix_score_filter']['observed_false_positive_rate']:.2f}%",
                         duration(row["bloom"]["probe_nanoseconds"]["p50"]),
                         duration(miss["in_memory_dictionary"]["p50"]),
                         duration(miss["mapped_file_sorted"]["p50"]),
                         duration(miss["bloom_then_mapped_file"]["p50"])])
        return table(["Population", "Negatives", "Bits per key", "Score AUC", "Bloom target",
                      "Bloom observed", "Prefix-score observed", "Bloom probe", "Dictionary miss",
                      "Mapped-file miss", "Bloom then mapped file"], rows, "llrrrrrrrrr")

    def sidecar_table(self) -> str:
        rows = [[row["algorithm"], size(row["sidecar_bytes"]), number(row["segments"]),
                 number(row["proven_error"]), duration(row["build_milliseconds"] * 1e6),
                 duration(row["admit_milliseconds"] * 1e6),
                 duration(row["accelerated_nanoseconds"]["p50"]),
                 duration(row["exact_nanoseconds"]["p50"]),
                 "never" if row["break_even_lookups"] is None else number(row["break_even_lookups"])]
                for row in self.d["sidecar"]["algorithms"]]
        return table(["Sidecar", "Bytes", "Segments", "Proven error", "Build", "Admit",
                      "Lookup through sidecar", "Exact lookup", "Break-even lookups"],
                     rows, "lrrrrrrrr")

    def lifecycle_table(self) -> str:
        rows = [[event["event"], ", ".join(f"{key.replace('_', ' ')} {value}"
                                           for key, value in event.items() if key != "event")]
                for event in self.d["sidecar"]["lifecycle"]]
        return table(["Step", "Observed"], rows)

    def discovery_table(self) -> str:
        item = self.d["discovery"]
        return table(["Labels per scope", "Scopes", "Labels in both scopes", "Sorted search p50",
                      "Linear scan p50"],
                     [[number(item["labels"]), str(item["scopes"]),
                       number(item["labels_present_in_both_scopes"]),
                       duration(item["sorted_search_microseconds"]["p50"] * 1e3),
                       duration(item["linear_scan_microseconds"]["p50"] * 1e3)]], "rrrrr")

    def workload_table(self) -> str:
        rows = [[w["population"], number(w["keys"]), w["corpus_class"], w["key_sha256"][:12],
                 w["traces"]["zipf/test"]["probe_sha256"][:12],
                 f"{w['traces']['zipf/test']['members']} / {w['traces']['zipf/test']['misses']}"]
                for w in self.d["workloads"]]
        return table(["Population", "Keys", "Class", "Key digest", "Held-out skewed trace digest",
                      "Members / misses"], rows, "lrllll")


# ----- figures ----------------------------------------------------------------------------

def _svg(width, height, title, description, body) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc">\n'
            f'  <title id="title">{title}</title>\n  <desc id="desc">{description}</desc>\n'
            f'  <rect width="{width}" height="{height}" fill="#ffffff"/>\n'
            f'  <g font-family="DejaVu Sans,Arial,sans-serif">\n{body}  </g>\n</svg>\n')


def _text(x, y, value, px=22, fill=INK, anchor="start", weight=None) -> str:
    bold = f' font-weight="{weight}"' if weight else ""
    value = value.replace("&", "&amp;").replace("<", "&lt;")
    return (f'    <text x="{x:.1f}" y="{y:.1f}" font-size="{px}" fill="{fill}" '
            f'text-anchor="{anchor}"{bold}>{value}</text>\n')


def phases_figure(e: Evidence) -> str:
    rows = e.phase_rows()
    left, right, top, step = 470, 900, 120, 40
    ticks = {2: "100 ns", 3: "1 µs", 4: "10 µs", 5: "100 µs", 6: "1 ms", 7: "10 ms",
             8: "100 ms", 9: "1 s", 10: "10 s"}
    low, high = 2.0, 10.0  # log10 nanoseconds: 100 ns to 10 s
    scale = lambda ns: left + (math.log10(ns) - low) / (high - low) * (right - left)  # noqa: E731
    height = top + step * len(rows) + 120
    body = _text(24, 46, "Lookup is the smallest cost from envelope to result", 31, weight=700)
    body += _text(24, 82, "Median time per operation · log scale · one machine, CPython "
                  + e.d["python"], 22, MUTED)
    for power in range(2, 11):
        x = scale(10 ** power)
        body += f'    <path d="M{x:.1f} {top - 8} V{top + step * len(rows)}" stroke="{GRID}" stroke-width="2"/>\n'
        body += _text(x, top + step * len(rows) + 28 + 20 * (power % 2), ticks[power], 16, MUTED,
                      "middle")
    for index, (label, value, _) in enumerate(rows):
        y = top + step * index
        color = (RED if index == 0 else PALE if label.startswith("Full schema")
                 else INK if "Decode" in label or "Validate" in label else RULE)
        body += _text(left - 14, y + 21, label, 20, INK, "end")
        body += (f'    <rect x="{left}" y="{y + 4}" width="{max(2.0, scale(value) - left):.1f}" '
                 f'height="24" fill="{color}"/>\n')
        body += _text(scale(value) + 8, y + 22, duration(value), 18, MUTED)
    body += _text(24, height - 28, "Red: the exact dictionary lookup. Black: decoding and "
                  "snapshot admission.", 18, MUTED)
    body += _text(24, height - 4, "Pale: full schema validation, now skipped for clearly "
                  "valid input.", 18, MUTED)
    return _svg(960, height, "Median cost of each step from envelope to result",
                "Horizontal bars on a logarithmic time axis. " + "; ".join(
                    f"{label}: {duration(value)}" for label, value, _ in rows) + ".", body)


def residuals_figure(e: Evidence) -> str:
    left, right, top, bottom = 120, 900, 120, 500
    points = {}
    for g in e.d["geometry"]:
        points.setdefault(g["population"], []).append((g["keys"], g["uniform_rank_residual"]["max"]))
    sizes = sorted({g["keys"] for g in e.d["geometry"]})
    lo_x, hi_x = math.log10(sizes[0]) - .3, math.log10(sizes[-1]) + .3
    lo_y, hi_y = 0.5, math.log10(sizes[-1]) + .3
    sx = lambda n: left + (math.log10(n) - lo_x) / (hi_x - lo_x) * (right - left)  # noqa: E731
    sy = lambda v: bottom - (math.log10(max(v, 1)) - lo_y) / (hi_y - lo_y) * (bottom - top)  # noqa: E731
    body = _text(24, 46, "A uniform rank guess fits derived values only", 31, weight=700)
    body += _text(24, 82, "Largest rank error of position ≈ key × n / 2^128 · log scales", 22, MUTED)
    for power in range(1, int(hi_y) + 1):
        y = sy(10 ** power)
        body += f'    <path d="M{left} {y:.1f} H{right}" stroke="{GRID}" stroke-width="2"/>\n'
        body += _text(left - 12, y + 6, number(10 ** power), 18, MUTED, "end")
    for n in sizes:
        body += _text(sx(n), bottom + 30, number(n), 18, MUTED, "middle")
    body += f'    <path d="M{left} {top} V{bottom} H{right}" fill="none" stroke="{RULE}" stroke-width="2.5"/>\n'
    body += _text((left + right) / 2, bottom + 62, "Keys in the population (n)", 20, MUTED, "middle")
    ends = (10 ** lo_x, 10 ** hi_x)
    k = math.sqrt(math.pi / 2) * math.log(2)
    body += (f'    <path d="M{sx(ends[0]):.1f} {sy(k * math.sqrt(ends[0])):.1f} '
             f'L{sx(ends[1]):.1f} {sy(k * math.sqrt(ends[1])):.1f}" stroke="{RED}" '
             f'stroke-width="3" stroke-dasharray="10 7"/>\n')
    body += (f'    <path d="M{sx(ends[0]):.1f} {sy(ends[0]):.1f} L{sx(ends[1]):.1f} '
             f'{sy(ends[1]):.1f}" stroke="{PALE}" stroke-width="3"/>\n')
    styles = {"derived": (RED, "circle"), "assigned-clustered": (INK, "square"),
              "assigned-dense": (RULE, "square"), "assigned-timestamped": (RULE, "circle")}
    legend_x, legend_y = left + 18, top + 20  # the empty region above the upper reference line
    for population, series in sorted(points.items()):
        color, shape = styles[population]
        for n, value in series:
            x, y = sx(n), sy(value)
            if shape == "circle":
                body += f'    <circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="{color}"/>\n'
            else:
                body += f'    <rect x="{x - 7:.1f}" y="{y - 7:.1f}" width="14" height="14" fill="{color}"/>\n'
        if shape == "circle":
            body += f'    <circle cx="{legend_x + 12}" cy="{legend_y - 6}" r="7" fill="{color}"/>\n'
        else:
            body += f'    <rect x="{legend_x + 5}" y="{legend_y - 13}" width="14" height="14" fill="{color}"/>\n'
        body += _text(legend_x + 30, legend_y, population + " (measured)", 16, INK)
        legend_y += 22
    body += f'    <path d="M{legend_x} {legend_y - 6} h24" stroke="{RED}" stroke-width="3" stroke-dasharray="10 7"/>\n'
    body += _text(legend_x + 30, legend_y, "0.87 √n: uniform model (theory)", 16, INK)
    body += f'    <path d="M{legend_x} {legend_y + 16} h24" stroke="{PALE}" stroke-width="3"/>\n'
    body += _text(legend_x + 30, legend_y + 22, "n: no information", 16, INK)
    listing = "; ".join(f"{population} " + ", ".join(f"n {number(n)} error {number(v)}"
                                                    for n, v in series)
                        for population, series in sorted(points.items()))
    return _svg(960, 590, "Largest rank error of a uniform predictor by population",
                "Log-log plot of the largest rank residual against population size. " + listing
                + ". The dashed line is the theoretical expectation for independent uniform values.",
                body)


def tradeoff_figure(e: Evidence) -> str:
    panels = [("derived", e.registry_size), ("derived", e.research_size)]
    body = _text(24, 46, "Compact structures save bytes, not time", 31, weight=700)
    body += _text(24, 82, "Serialized bytes per key against p99 lookup time · held-out uniform trace",
                  22, MUTED)
    width, top, bottom = 360, 130, 470
    for index, (population, keys) in enumerate(panels):
        left = 100 + index * 460
        rows = [row for row in e.comparison[(population, keys)]["backends"]
                if row.get("epsilon") in (None, MODEL_EPSILON)]
        xs = [row["serialized_bytes"] / keys for row in rows]
        ys = [row["nanoseconds"]["uniform"]["p99"] for row in rows]
        hi_x, hi_y = max(xs) * 1.1, max(ys) * 1.15
        sx = lambda v, left=left, hi_x=hi_x: left + v / hi_x * width  # noqa: E731
        sy = lambda v, hi_y=hi_y: bottom - v / hi_y * (bottom - top)  # noqa: E731
        body += f'    <path d="M{left} {top} V{bottom} H{left + width}" fill="none" stroke="{RULE}" stroke-width="2.5"/>\n'
        body += _text(left + width / 2, top - 14, f"{number(keys)} {population} keys", 20, INK,
                      "middle", 700)
        for fraction in (0.5, 1.0):
            body += _text(left - 8, sy(max(ys) * fraction) + 6, duration(max(ys) * fraction), 16,
                          MUTED, "end")
            body += _text(sx(max(xs) * fraction), bottom + 24, f"{max(xs) * fraction:.0f} B", 16,
                          MUTED, "middle")
        for row, x, y in zip(rows, xs, ys, strict=True):
            color = RED if row["backend"].startswith("dict") else INK
            body += f'    <circle cx="{sx(x):.1f}" cy="{sy(y):.1f}" r="7" fill="{color}"/>\n'
        # Labels are listed beside the panel in latency order to avoid overlap.
        order = sorted(zip(rows, ys, strict=True), key=lambda pair: pair[1])
        for rank, (row, y) in enumerate(order):
            body += _text(left + 8, bottom + 56 + 22 * rank,
                          f"{rank + 1}. {row['backend']}: {duration(y)}, "
                          f"{row['serialized_bytes'] / keys:.0f} B per key", 16,
                          RED if row["backend"].startswith("dict") else MUTED)
    return _svg(960, 720, "Bytes per key against tail lookup latency for each structure",
                "Two scatter panels. Each point is one exact structure built on the same keys. "
                "Dictionaries are red. Rank models use a declared error of "
                f"{MODEL_EPSILON} positions.", body)


def authority_figure() -> str:
    body = _text(24, 46, "The registry decides. An index may only shorten the search.", 31, weight=700)
    body += _text(24, 82, "Authority and fallback for one lookup · proposed experiment, not shipped", 22, MUTED)

    def box(x, y, w, h, lines, color=INK, fill="#ffffff", dash=False):
        style = ' stroke-dasharray="9 6"' if dash else ""
        out = (f'    <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="{fill}" '
               f'stroke="{color}" stroke-width="2.5"{style}/>\n')
        for index, line in enumerate(lines):
            out += _text(x + w / 2, y + 30 + 24 * index, line, 18 if index else 20,
                         INK if index == 0 else MUTED, "middle", 700 if index == 0 else None)
        return out

    def arrow(path, color=RULE, dash=False):
        style = ' stroke-dasharray="9 6"' if dash else ""
        return (f'    <path d="{path}" fill="none" stroke="{color}" stroke-width="2.5"{style} '
                f'marker-end="url(#head-{"red" if color == RED else "gray"})"/>\n')

    body += ('    <defs><marker id="head-gray" markerWidth="10" markerHeight="8" refX="9" refY="4" '
             f'orient="auto"><path d="M0 0 L10 4 L0 8 z" fill="{RULE}"/></marker>'
             '<marker id="head-red" markerWidth="10" markerHeight="8" refX="9" refY="4" '
             f'orient="auto"><path d="M0 0 L10 4 L0 8 z" fill="{RED}"/></marker></defs>\n')
    body += box(30, 130, 200, 84, ["Envelope", "decode, checksum"])
    body += box(280, 130, 200, 84, ["Scope", "namespace, epoch"])
    body += box(530, 130, 400, 84, ["Validated registry snapshot", "pinned canonical SHA-256"], INK, "#f3f3f3")
    body += box(280, 290, 300, 110, ["Optional sidecar", "bound to the registry digest", "window proven for all members"], RULE, "#ffffff", True)
    body += box(650, 290, 280, 110, ["Exact dictionary", "full 128-bit equality", "the only authority"], RED)
    body += box(650, 470, 280, 84, ["Identity or exact miss", "same result on every path"])
    body += box(280, 470, 300, 84, ["Graph join by UUID", "graph pinned separately"])
    body += arrow("M230 172 H278") + arrow("M480 172 H528")
    body += arrow("M380 214 V288", RULE, True) + arrow("M790 214 V288", RED)
    body += arrow("M580 330 H648", RULE, True)
    body += arrow("M580 372 H648", RED, True)
    body += _text(614, 316, "narrowed", 15, MUTED, "middle")
    body += _text(614, 392, "fallback", 15, RED, "middle")
    body += arrow("M790 400 V468", RED) + arrow("M650 512 H582")
    body += _text(30, 300, "Stale, damaged, over", 17, MUTED)
    body += _text(30, 322, "budget, or absent:", 17, MUTED)
    body += _text(30, 344, "a reason code, then", 17, MUTED)
    body += _text(30, 366, "the exact path.", 17, RED)
    return _svg(960, 590, "Authority and fallback for one lookup",
                "Flow diagram. An envelope is decoded and its scope compared. The validated "
                "registry snapshot feeds the exact dictionary, which is the only authority. An "
                "optional sidecar bound to the registry digest may narrow the search. When the "
                "sidecar is unavailable the exact path answers. The identity then joins the "
                "separately pinned graph by UUID.", body)


# ----- outputs ----------------------------------------------------------------------------

def evidence_document(e: Evidence) -> str:
    t = e.tokens()
    d = e.d
    return f"""# Lookup measurements

Generated by `scripts/generate_lookup_evidence.py` from `experiments/lookup/evidence/measurements.json`. Do not edit this file by hand.

| Field | Value |
| --- | --- |
| Source commit | `{d['source_commit']}` (clean tree: {str(d['source_clean']).lower()}, unchanged during the run: {str(d['source_unchanged']).lower()}) |
| Interpreter | {d['implementation']} {d['python']} |
| Platform | {d['platform']}, {d['logical_cpus']} logical CPUs, {d['threads_used']} thread used |
| Clock | `perf_counter_ns`, resolution {t['clock_resolution']} ns; the timing loop alone costs {duration(d['timer_overhead_nanoseconds']['p50'])} |
| Cache policy | {d['cache_policy']} |
| Wall time | {d['wall_seconds']} s |

These are unprofiled observations from one machine and one interpreter. Each timed probe's result is asserted against the dictionary oracle. Sub-microsecond values are quantized by the clock resolution. Nothing here is a service-level claim. Rerun with `python -m experiments.lookup.run --profile full` from a clean checkout.

## Workloads

{e.workload_table()}

Keys and traces come from SHA-256 counter streams under the public fixture seed. The `registry` class fits the package limits. The `research` class is an isolated key array that no registry could hold. Each trace has train, tune, and test splits; structures are checked on the tune split and timed on the test split. One fifth of each trace is misses, half of them adjacent to a member.

## Capacity

{e.capacity_table()}

The byte limit binds before the {t['entry_ceiling']}-entry ceiling for every entry shape measured. The admitted population ranges from {t['capacity_min']} to {t['capacity_max']} entries.

## Registry construction

{e.construction_table()}

Columns are medians over repeated loads of the same bytes. "Peak memory added" is the growth in peak resident memory of a fresh process between importing the package and finishing the load.

## Phases

{e.phase_table()}

{e.surface_table()}

Removing the repeated decode per column saves {t['redecode_share_small']}% of a 7 by 3 export and {t['redecode_share_large']}% of a {t['export_grid']} export.

## Key geometry

{e.geometry_table()}

The residual is the distance between a key's true rank and `floor(key * n / 2^128)`. The expected maximum under the uniform model is `sqrt(pi/2) * ln 2 * sqrt(n)`.

## Structures on {t['registry_size']} keys

Across {t['replicates']} full runs (`experiments/lookup/evidence/replicates.json`), no structure beat the integer-keyed dictionary on median or p99 latency for any registry-size population. At {t['research_size']} keys {t['research_order']}. The tables below are the last run.

### Derived values

{e.backend_table('derived', e.registry_size)}

### Clustered assigned values

{e.backend_table('assigned-clustered', e.registry_size)}

## Structures on {t['research_size']} keys

### Derived values

{e.backend_table('derived', e.research_size)}

### Timestamp-shaped assigned values

{e.backend_table('assigned-timestamped', e.research_size)}

## Declared error against segments

{e.epsilon_table()}

## Filters

{e.filter_table()}

"Score AUC" is the area under the ROC curve of the prefix-density score on training negatives. Values at or below 0.5 mean the score carries no signal. False-positive rates are observed on held-out negatives.

## Sidecar

{e.sidecar_table()}

{e.lifecycle_table()}

## Label discovery

{e.discovery_table()}
"""


def manuscript_section(e: Evidence) -> str:
    text = TEMPLATE.read_text(encoding="utf-8")
    values = {**e.tokens(), "table_phases": e.phase_table(), "table_capacity": e.capacity_table_compact(),
              "table_geometry": e.geometry_table_compact(),
              "table_backends": e.backend_table_compact("derived", e.registry_size),
              "table_research": e.backend_table_compact("derived", e.research_size),
              "table_filters": e.filter_table_compact(), "table_sidecar": e.sidecar_table_compact()}

    def fill(match):
        return values[match.group(1)]

    result = re.sub(r"\{\{([a-z0-9_]+)\}\}", fill, text)
    if "{{" in result or "}}" in result:
        raise ValueError("unresolved token in the lookup section template")
    return result


def claim_ledger() -> str:
    """Render the audited source ledger. Text fields come from the tracked JSON unchanged."""
    data = json.loads(LEDGER.read_text(encoding="utf-8"))
    sources = data["sources"]

    def cell(value) -> str:
        return "" if value is None else str(value).replace("|", "/").replace("\n", " ")

    def who(source) -> str:
        authors = source.get("authors") or []
        if not authors:
            return ""
        family = authors[0].split()[-1]
        return family if len(authors) == 1 else f"{family} et al."

    def link(source) -> str:
        if source.get("doi"):
            return f"[doi:{source['doi']}](https://doi.org/{source['doi']})"
        return f"[link]({source['authoritative_url']})" if source.get("authoritative_url") else ""

    status = {"peer-reviewed": "Peer-reviewed", "preprint": "Preprint",
              "workshop-talk": "Workshop paper or talk",
              "requires-verification": "Requires verification"}
    roster = table(
        ["Key", "Source", "Venue and year", "Status", "Supplied link", "Authoritative record"],
        [[f"`{s['id']}`", f"{who(s)}, *{cell(s.get('fetched_title'))}*",
          f"{cell(s.get('venue'))}, {cell(s.get('year'))}", status[s["status"]],
          cell(s["link_verdict"]), link(s)] for s in sources])
    repairs = "\n".join(
        f"- `{s['id']}`: supplied as \"{cell(s.get('supplied_label'))}\". {cell(s['mismatch_note'])}"
        for s in sources if s["link_verdict"] == "mismatch")
    notes = "\n".join(f"- `{s['id']}`: {cell(s['mismatch_note'])}" for s in sources
                      if s.get("mismatch_note") and s["link_verdict"] != "mismatch")
    systems = table(
        ["Key", "System", "Keys", "Workloads", "Baselines"],
        [[f"`{s['id']}`", cell(s.get("system_kind")), cell(s.get("key_type")),
          cell(s.get("datasets")), cell(s.get("baselines"))]
         for s in sources if s["group"] == "systems" and s.get("system_kind")])
    claims = []
    for s in sources:
        if not s.get("claims"):
            continue
        claims.append(f"### `{s['id']}`\n")
        if s.get("setting"):
            claims.append(f"Setting: {cell(s['setting'])}\n")
        claims.append(table(["Claim as the source supports it", "Where", "Scope and limits"],
                            [[cell(c.get("claim")), cell(c.get("pointer")), cell(c.get("scope"))]
                             for c in s["claims"]]) + "\n")
    return f"""# Claim ledger for the lookup literature

Generated by `scripts/generate_lookup_evidence.py` from `docs/research/claim-ledger.json`. Do not edit this file by hand.

Audited {data['audited']}. {data['method']} Figures in this ledger are the sources' own results in the sources' own settings. None is a CallSigner measurement; those are in [the lookup measurements](lookup-evidence.md).

## Sources

{roster}

"Supplied link" compares the link in the project's research notes with what it resolves to. `no-link-supplied` marks a source added during the audit.

## Repaired links

{repairs}

## Audit notes

{notes}

## Comparability of the systems papers

{systems}

In-memory index results, I/O-bound store results, and firmware results are not comparable with one another. An empty cell means the audit did not read that detail in a primary source.

## Claims by source

{chr(10).join(claims)}"""


def extensions_document(d: dict) -> str:
    disk = d["disk"]
    cold = disk["cold_process_milliseconds"]
    names = {"registry_json_validate_then_lookup": "Validate the registry JSON, then look up",
             "compact_store_verified": "Open the compact store, check its trailer, look up",
             "compact_store_unverified": "Open the compact store without the trailer check",
             "sqlite": "Open the SQLite file and select"}
    cold_table = table(["Cold process, one lookup", "Median", "Samples"],
                       [[names[key], duration(cold[key]["p50"] * 1e6), str(cold[key]["samples_per_run"])]
                        for key in names], "lrr")
    layout_rows = []
    for row in disk["layouts"]:
        layout_rows.append([
            row["layout"], size(row["payload_bytes"]) if row["payload_bytes"] else "entry only",
            size(row["file_bytes"]), duration(row["lookup_nanoseconds"]["p50"]),
            f"{row['bytes_read_per_lookup']:,.0f}" if "bytes_read_per_lookup" in row else "",
            str(row.get("pages_touched_per_hit_median", "")),
            number(row["key_scan_pages"]) if "key_scan_pages" in row else ""])
    layout_table = table(["Layout", "Record padded to", "File", "Warm lookup p50",
                          "Bytes read per lookup", "Pages per hit", "Pages for a key scan"],
                         layout_rows, "llrrrrr")
    rejection_table = table(["File offered", "Result"],
                            [[key, f"`{value}`"] for key, value in sorted(disk["rejections"].items())])
    labels = (("bloom", "Bloom"), ("partitioned", "Partitioned"), ("cascade", "Cascade"),
              ("counting", "Counting"))
    # The memos state these comparisons; refuse to render from a receipt that differs.
    for row in d["filter_variants"]:
        rate = {key: row["filters"][key]["false_positive_rate"] for key, _ in labels}
        others = [rate[key] for key in ("partitioned", "cascade", "counting")]
        if row["population"] == "derived" and min(others) <= rate["bloom"]:
            raise ValueError("a filter variant beats the Bloom filter for derived values")
        if (row["population"] != "derived" and row["negatives"] == "uniform"
                and min(rate["partitioned"], rate["cascade"]) >= rate["bloom"]):
            raise ValueError("the learned variants no longer win on clustered values")
    if not (cold["registry_json_validate_then_lookup"]["p50"]
            > cold["compact_store_verified"]["p50"]
            and all(value != "admitted" for value in disk["rejections"].values())
            and disk["interrupted_write_keeps_published_file"]):
        raise ValueError("the receipt no longer supports the file-store text")
    variant_rows = []
    for row in d["filter_variants"]:
        cells = [row["population"], row["negatives"], str(row["bits_per_key"])]
        for key, _ in labels:
            item = row["filters"][key]
            cells.append(f"{100 * item['false_positive_rate']:.2f}% in {size(item['bytes'])}")
        variant_rows.append(cells)
    variant_table = table(["Population", "Negatives", "Bits per key",
                           *(f"{title} false positives" for _, title in labels)], variant_rows,
                          "llrrrrr")
    certainty_rows = []
    for row in d["filter_variants"]:
        if row["bits_per_key"] != 16:
            continue
        levels = row["counting_certainty"]
        certainty_rows.append([row["population"], row["negatives"],
                               *(f"{100 * levels[k]['member_share']:.0f}% of {number(levels[k]['positives'])}"
                                 if k in levels else "" for k in ("1", "2", "3+"))])
    certainty_table = table(["Population", "Negatives", "Smallest counter 1", "Smallest counter 2",
                             "Smallest counter 3 or more"], certainty_rows, "llrrr")
    disclosure_rows = []
    for row in d["disclosure"]:
        status, skew, member = (row["status_uniform_prior"], row["status_skewed_prior"],
                                row["membership_uniform_prior"])
        disclosure_rows.append([
            row["fixture"], row["selection"], str(row["candidates"]), str(status["classes"]),
            f"{status['information_bits']:.3f} of {status['prior_entropy_bits']:.3f}",
            f"{status['best_guess_before']:.3f} to {status['best_guess_after']:.3f}",
            f"{member['information_bits']:.3f}",
            f"{skew['information_bits']:.3f} of {skew['prior_entropy_bits']:.3f}"])
    disclosure_table = table(["Fixture", "Columns seen", "Candidates", "Status classes",
                              "Bits learned, uniform prior", "Best one guess, uniform prior",
                              "Bits from membership alone", "Bits learned, 1/rank prior"],
                             disclosure_rows, "llrrrrrr")
    return f"""# Lookup follow-up measurements

Generated by `scripts/generate_lookup_evidence.py` from `experiments/lookup/evidence/extensions.json`. Do not edit this file by hand.

Source commit `{d['source_commit']}` (clean tree: {str(d['source_clean']).lower()}), CPython {d['python']}, {d['platform']}. Timings are unprofiled observations from one machine. The disclosure table is exact arithmetic over tracked fixtures, and the generator's `--check` recomputes it.

## Disclosure from the status pattern of each fixture

{disclosure_table}

A recipient who knows the fixture's rows and sees one envelope's statuses across the named columns learns which class of rows it belongs to. "Bits learned" is the entropy of that class under the stated prior, out of the prior's entropy. "Best one guess" is the chance of naming the exact row before and after seeing the statuses. Membership alone reduces each cell to whether the registry bound the value, which is what a recipient without the graph sees. The 1/rank prior weights the i-th row by 1/i. A full view types every row, so its pattern separates nothing. These are properties of small fixtures under two stated priors and do not transfer to another population or prior.

## File-resident store on {number(disk['entries'])} entries

{cold_table}

A new process that opens a locally built store instead of admitting the registry JSON skips what remains of the admission cost, which is the difference between the first row and the others. That difference was several times larger before admission gained its fast acceptance check. The store is trustworthy only as a cache built locally from a snapshot that was admitted once: it is bound to the registry digest and its trailer detects damage, but it is not validated against the schema again.

{layout_table}

`separated` keeps the 16-byte keys together and reaches each value through an offset. `inline` stores each value in a fixed slot after its key. A page is {disk['page_bytes']} bytes. A point lookup reads about the same bytes either way. A scan over keys alone touches every value's pages in the inline layout and only the key block when values are separated, and the gap grows with record size. The SQLite table is declared `WITHOUT ROWID`, so a padded record spills to an overflow page and its file grows in page-size steps.

{rejection_table}

An interrupted write left a `.pending` file beside the published store and the published store still opened: {str(disk['interrupted_write_keeps_published_file']).lower()}.

## Filter variants on {number(d['filter_variants'][0]['keys'])} keys

{variant_table}

Each cell is the observed false-positive rate on held-out negatives and the filter's size. The cascade is a pre-filter followed by the partitioned score filter, the smallest instance of the cascaded design, without its optimizer. The counting filter spends four bits per cell, so an equal byte budget buys a quarter of the cells.

{certainty_table}

The counting filter's smallest counter is a certainty signal. Each cell gives the share of positives at that counter value that were members, with members and negatives probed in equal numbers, at sixteen bits per key.
"""


def outputs() -> dict[Path, str]:
    measurements = read_receipt(RECEIPT, "callsigner-lookup-measurements-v1")
    extensions = read_receipt(EXTENSIONS, "callsigner-lookup-extensions-v1")
    if measurements.get("profile") != "full" or extensions.get("quick") is not False:
        raise ValueError("published lookup evidence requires full measurement runs")
    e = Evidence(measurements)
    return {
        ROOT / "docs/research/claim-ledger.md": claim_ledger(),
        ROOT / "docs/research/lookup-extensions.md": extensions_document(extensions),
        ROOT / "docs/research/lookup-evidence.md": evidence_document(e),
        ROOT / "manuscript/08_supplement_lookup.md": manuscript_section(e),
        ROOT / "docs/figures/lookup-phases.svg": phases_figure(e),
        ROOT / "docs/figures/lookup-residuals.svg": residuals_figure(e),
        ROOT / "docs/figures/lookup-tradeoff.svg": tradeoff_figure(e),
        ROOT / "docs/figures/lookup-authority.svg": authority_figure(),
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare the tracked outputs")
    arguments = parser.parse_args(argv)
    try:
        generated = outputs()
    except ValueError as error:
        parser.error(str(error))
    stale = []
    if arguments.check:
        import sys
        sys.path.insert(0, str(ROOT))
        from experiments.lookup.extra import disclosure
        if disclosure() != json.loads(EXTENSIONS.read_text(encoding="utf-8"))["disclosure"]:
            stale.append("experiments/lookup/evidence/extensions.json (disclosure)")
    for path, content in generated.items():
        if arguments.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != content:
                stale.append(str(path.relative_to(ROOT)))
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
    if stale:
        parser.exit(1, "lookup evidence output differs from the receipt: " + ", ".join(stale) + "\n")
    print("Verified the lookup evidence outputs." if arguments.check
          else "Wrote the lookup evidence outputs.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
