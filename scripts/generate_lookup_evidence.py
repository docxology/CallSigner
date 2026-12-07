"""Render the lookup measurement receipt into tables, figures, and a manuscript section.

Every measured number in the outputs comes from
``experiments/lookup/evidence/measurements.json``. ``--check`` regenerates the
outputs in memory and compares them with the tracked files, so a typed or
stale numeral fails the gate. Timings cannot be re-measured by a check; the
receipt records the commit, interpreter, and machine that produced them.
"""

from __future__ import annotations

import argparse
import ast
import inspect
import json
import math
from pathlib import Path
import re
import runpy
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from manuscript_values import FILTERS, Sources, collect  # noqa: E402
RECEIPT = ROOT / "experiments/lookup/evidence/measurements.json"
TEMPLATE = ROOT / "scripts/templates/08_supplement_lookup.md.in"
LEDGER = ROOT / "docs/research/claim-ledger.json"
REPLICATES = ROOT / "experiments/lookup/evidence/replicates.json"
EXTENSIONS = ROOT / "experiments/lookup/evidence/extensions.json"
ADMISSION_TEST = ROOT / "tests/test_fast_admission.py"
INK, MUTED, GRID = "#172639", "#485260", "#a6b8b5"
TEAL, PALE, PAPER, BOUND = "#155c56", "#e6f3ef", "#f8f4ea", "#8c2231"
MODEL_EPSILON = 8
FILTER_BITS_PER_KEY = 10
"""Filter budget the manuscript tables and prose report."""
RESIDUAL_POPULATIONS = (("derived", "Derived"), ("assigned-clustered", "Assigned clustered"),
                        ("assigned-dense", "Assigned dense"), ("assigned-timestamped", "Assigned timestamped"))
RESIDUAL_CONSTANT = math.sqrt(math.pi / 2) * math.log(2)
"""Expected largest rank error of the uniform predictor, in units of the square root of n."""
SECTION_VALUES = ("spec", "literature")
"""Value modules whose ``<<key>>`` tokens the lookup section uses."""


def lookup_filters() -> dict:
    return runpy.run_path(str(ROOT / "experiments/lookup/filters.py"))


def lookup_corpus() -> dict:
    return runpy.run_path(str(ROOT / "experiments/lookup/corpus.py"))


def prefix_score_bits() -> int:
    """Prefix width the experiment's prefix-score filter uses by default."""
    return inspect.signature(lookup_filters()["PrefixScoreFilter"]).parameters["prefix_bits"].default


def admission_search() -> dict[str, int]:
    """Sizes of the fast-admission counterexample search, read from its test module without running it."""
    found = {}
    for node in ast.parse(ADMISSION_TEST.read_text(encoding="utf-8")).body:
        if not (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)):
            continue
        if node.targets[0].id == "HOSTILE" and isinstance(node.value, ast.List):
            found["hostile_values"] = len(node.value.elts)
        elif node.targets[0].id == "COMPOUND_MUTATIONS" and isinstance(node.value, ast.Constant):
            found["compound_mutations"] = node.value.value
    if set(found) != {"hostile_values", "compound_mutations"}:
        raise ValueError(f"{ADMISSION_TEST.name} no longer defines HOSTILE and COMPOUND_MUTATIONS")
    return found


def first_release() -> str:
    """Oldest release named in the release notes; the receipt predates it."""
    releases = re.findall(r"^## (\d+\.\d+\.\d+)$", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M)
    return releases[-1]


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
                   and row["bits_per_key"] == FILTER_BITS_PER_KEY][0]
        learned = [row for row in d["filters"]["rows"]
                   if row["population"] == "assigned-clustered" and row["bits_per_key"] == FILTER_BITS_PER_KEY]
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
            "replicates": FILTERS["word"](len(replicates)),
            "replicate_commits": ", ".join(f"`{run['source_commit'][:8]}`" for run in replicates),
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
            "residual_constant": f"{RESIDUAL_CONSTANT:.2f}",
            "residual_panels": FILTERS["Word"](len(RESIDUAL_POPULATIONS)),
            "geometry_populations": FILTERS["word"](len({g["population"] for g in d["geometry"]})),
            "clustered_issuers": FILTERS["word"](lookup_corpus()["CLUSTERED_ISSUERS"]),
            "model_epsilon": FILTERS["word"](MODEL_EPSILON),
            **{name: number(count) for name, count in admission_search().items()},
            "filter_bits_per_key": FILTERS["word"](FILTER_BITS_PER_KEY),
            "prefix_score_bits": str(prefix_score_bits()),
            "no_signal_auc": f"{lookup_filters()['NO_SIGNAL_AUC']:.1f}",
            "first_release": first_release(),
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
            rows.append(
                [
                    label,
                    duration(ns["uniform"]["p50"]),
                    duration(ns["uniform"]["p99"]),
                    duration(ns["zipf"]["p50"]),
                    duration(ns["misses_only"]["p50"]),
                    size(row["resident_bytes"]),
                    "—" if row["backend"].startswith("dict-") else size(row["serialized_bytes"]),
                    "" if row["segments"] is None else number(row["segments"]),
                    "" if row["proven_error"] is None else number(row["proven_error"]),
                    duration(row["build_milliseconds"] * 1e6),
                ]
            )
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
            size_field = (
                "resident_bytes" if row["backend"].startswith("dict-") else "serialized_bytes"
            )
            rows.append(
                [
                    label,
                    duration(ns["uniform"]["p50"]),
                    duration(ns["uniform"]["p99"]),
                    duration(ns["misses_only"]["p50"]),
                    size(row[size_field]),
                    "" if row["segments"] is None else number(row["segments"]),
                    "" if row["proven_error"] is None else number(row["proven_error"]),
                ]
            )
        return table(
            ["Structure", "p50", "p99", "p50 miss", "Index size", "Segments", "Proven error"],
            rows,
            "lrrrrrr",
        )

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
                for row in self.d["filters"]["rows"] if row["bits_per_key"] == FILTER_BITS_PER_KEY]
        return table(
            [
                "Population",
                "Negatives",
                "Train AUC",
                "Bloom rate",
                "Prefix-score rate",
                "Bloom probe",
                "Dictionary miss",
            ],
            rows,
            "llrrrrr",
        )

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
        return table(
            [
                "Population",
                "Negatives",
                "Bits per key",
                "Train AUC",
                "Bloom target",
                "Bloom observed",
                "Prefix-score observed",
                "Bloom probe",
                "Dictionary miss",
                "Mapped-file miss",
                "Bloom then mapped file",
            ],
            rows,
            "llrrrrrrrrr",
        )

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


def _text(x, y, value, px=22, fill=INK, anchor="start", weight=None, *, mono=False, halo=False) -> str:
    bold = f' font-weight="{weight}"' if weight else ""
    font = ' font-family="DejaVu Sans Mono,monospace"' if mono else ""
    outline = ' stroke="#ffffff" stroke-width="3" paint-order="stroke"' if halo else ""
    value = value.replace("&", "&amp;").replace("<", "&lt;")
    return (f'    <text x="{x:.1f}" y="{y:.1f}" font-size="{px}" fill="{fill}" '
            f'text-anchor="{anchor}"{bold}{font}{outline}>{value}</text>\n')


def _figure_heading(title, subtitle) -> str:
    return (_text(36, 47, title, 35, weight=700) + _text(36, 82, subtitle, 22, MUTED)
            + _line(36, 104, 1084, 104, GRID, 1.5))


def _line(x1, y1, x2, y2, fill, width=1, dash=None) -> str:
    pattern = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'    <path d="M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}" fill="none" '
            f'stroke="{fill}" stroke-width="{width}"{pattern}/>\n')


def _rect(x, y, width, height, fill) -> str:
    return (f'    <rect x="{x:.2f}" y="{y:.2f}" width="{width:.2f}" height="{height:.2f}" '
            f'rx="3" fill="{fill}"/>\n')


def _dot(x, y, fill, radius=6, stroke="#ffffff") -> str:
    return (f'    <circle cx="{x:.2f}" cy="{y:.2f}" r="{radius}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="2"/>\n')


def phases_figure(e: Evidence) -> str:
    rows = e.phase_rows()
    left, right, top, step = 470, 950, 155, 31
    bottom = top + step * len(rows)
    ticks = ((2, "100 ns"), (3, "1 µs"), (4, "10 µs"), (5, "100 µs"), (6, "1 ms"),
             (7, "10 ms"), (8, "100 ms"), (9, "1 s"), (10, "10 s"))

    def scale(ns):
        return left + (math.log10(ns) - 2) / 8 * (right - left)

    title = "Loading and decoding cost more than lookup"
    body = _figure_heading(title, "Median duration by operation · log scale · one machine")
    body += _text(36, 140, "Operation", 19, weight=700)
    body += _text(1084, 140, "Median", 19, INK, "end", 700)
    body += _rect(29, top, 1062, step, PALE)
    body += _rect(29, bottom - step, 1062, step, PAPER)
    for exponent, tick in ticks:
        x = scale(10 ** exponent)
        body += _line(x, top - 4, x, bottom, GRID)
        body += _text(x, bottom + 25, tick, 16, MUTED, "middle")
    for index, (label, value, _) in enumerate(rows):
        y = top + index * step + 15
        x = scale(value)
        body += _text(36, y + 6, label, 19, weight=700 if index == 0 else None)
        body += _dot(x, y, TEAL, 8 if index == 0 else 6)
        body += _text(1084, y + 6, duration(value), 18, INK, "end", mono=True)
    body += _text(36, bottom + 52,
                  f'CPython {e.d["python"]} · Rows are separate measurements, including full schema validation.',
                  18, MUTED)
    return _svg(1120, bottom + 70, title,
                "Each dot is a measured operation median on a logarithmic time axis. " + "; ".join(
                    f"{label}: {duration(value)}" for label, value, _ in rows)
                + ". The full schema validation row measures that component in isolation.", body)


def residuals_figure(e: Evidence) -> str:
    points = {}
    for row in e.d["geometry"]:
        points.setdefault(row["population"], []).append(
            (row["keys"], row["uniform_rank_residual"]["max"]))
    sizes = sorted({n for series in points.values() for n, _ in series})
    lo_x, hi_x = math.log10(sizes[0]), math.log10(sizes[-1])
    lo_y, hi_y = 1, math.ceil(hi_x)
    k = RESIDUAL_CONSTANT
    title = "Uniform prediction is closest on derived keys"
    body = _figure_heading(title, "Largest absolute rank error (positions) · shared logarithmic scales")
    populations = RESIDUAL_POPULATIONS

    for index, (population, label) in enumerate(populations):
        left = 110 + (index % 2) * 551
        right = left + 399
        top = 160 + (index // 2) * 202
        bottom = top + 133

        def sx(n, left=left, right=right):
            return left + (math.log10(n) - lo_x) / (hi_x - lo_x) * (right - left)

        def sy(value, top=top, bottom=bottom):
            return bottom - (math.log10(value) - lo_y) / (hi_y - lo_y) * (bottom - top)

        body += _text(left, top - 18, label, 22, weight=740)
        for power in range(lo_y, hi_y + 1):
            y = sy(10 ** power)
            body += _line(left, y, right, y, GRID)
            if power in (lo_y, 3, hi_y):
                body += _text(left - 11, y + 6, number(10 ** power), 16, MUTED, "end")
        for n in sizes:
            x = sx(n)
            body += _line(x, top, x, bottom, GRID)
            body += _text(x, bottom + 23, number(n), 16, MUTED, "middle")
        body += _line(left, top, left, bottom, MUTED, 1.5) + _line(left, bottom, right, bottom, MUTED, 1.5)
        body += _line(left, sy(sizes[0]), right, sy(sizes[-1]), BOUND, 2)
        body += _line(left, sy(k * math.sqrt(sizes[0])), right, sy(k * math.sqrt(sizes[-1])),
                      MUTED, 2, "7 5")
        for n, value in sorted(points[population]):
            x, y = sx(n), sy(value)
            high = y - top < 21
            if n == sizes[-1]:
                x_label, align = x - 10, "end"
            else:
                x_label, align = x + 10, "start"
            body += _dot(x, y, TEAL, 7)
            body += _text(x_label, y + (-9 if not high else 19), number(value), 17, TEAL, align, 700,
                          mono=True, halo=True)

    body += _text(560, 553, "Keys in the population (n)", 19, MUTED, "middle")
    body += _dot(47, 580, TEAL) + _text(61, 586, "Measured maximum", 18, MUTED)
    body += _line(300, 580, 329, 580, MUTED, 2, "7 5")
    body += _text(339, 586, f"{RESIDUAL_CONSTANT:.2f} √n: uniform-model expectation", 18, MUTED)
    body += _line(779, 580, 808, 580, BOUND, 2)
    body += _text(818, 586, "n: full rank scale", 18, MUTED)
    listing = "; ".join(f"{population} " + ", ".join(f"n {number(n)} error {number(value)}"
                                                    for n, value in series)
                        for population, series in sorted(points.items()))
    return _svg(1120, 606, title, f"{FILTERS['Word'](len(populations))} log-log panels use identical scales. The dashed curve is the "
                "theoretical expectation for independent uniform values. " + listing + ".", body)


def tradeoff_figure(e: Evidence) -> str:
    sizes = (e.registry_size, e.research_size)
    values = []
    for keys in sizes:
        values.append(
            {
                row["backend"]: (
                    row[
                        "resident_bytes"
                        if row["backend"].startswith("dict-")
                        else "serialized_bytes"
                    ]
                    / keys,
                    row["nanoseconds"]["uniform"]["p99"],
                )
                for row in e.comparison[("derived", keys)]["backends"]
                if row.get("epsilon") in (None, MODEL_EPSILON)
            }
        )
    names = list(dict.fromkeys(name for panel in values for name in panel))
    size_max = math.ceil(max(size for panel in values for size, _ in panel.values()) / 32) * 32
    time_max = math.ceil(max(ns for panel in values for _, ns in panel.values()) / 500) * 500
    title = "Size and tail latency favor different indexes"
    body = _figure_heading(title, "Derived keys · held-out uniform trace · one machine · shared scales")
    top, row_height = 207, 41
    bottom = top + len(names) * row_height
    body += _text(36, 187, "Exact structure", 19, weight=700)
    starts = ((271, 465), (681, 875))
    track = 109
    labels = {
        "dict-hex": "Hex dictionary", "dict-int": "Integer dictionary",
        "sorted-bisect": "Sorted binary search", "prefix-directory": "Prefix directory",
        "uniform-interpolation": "Uniform interpolation", "piecewise-linear": "Piecewise linear",
        "recursive-linear": "Recursive linear", "radix-spline": "Radix spline",
    }
    body += _rect(29, top, 1062, row_height, PALE)
    for (size_x, time_x), keys, size_label in zip(starts, sizes, ("registry-sized", "research array"), strict=True):
        body += _text(size_x, 141, f"{number(keys)} keys", 23, weight=700)
        body += _text(648 if keys == sizes[0] else 1084, 142, size_label, 17, MUTED, "end")
        body += _text(size_x, 173, "Bytes per key", 18, weight=700)
        body += _text(time_x, 173, "p99 latency (ns)", 18, weight=700)
        for x, high in ((size_x, size_max), (time_x, time_max)):
            body += _text(x, 196, "0", 15, MUTED, "middle")
            body += _text(x + track, 196, number(high), 15, MUTED, "middle")
            for offset in (0, track / 2, track):
                body += _line(x + offset, top, x + offset, bottom, GRID)
    body += _line(656, 121, 656, bottom, GRID, 1.5)
    for index, name in enumerate(names):
        y = top + index * row_height + 22
        body += _line(36, y + 19, 1084, y + 19, GRID)
        body += _text(36, y + 6, labels[name], 19, weight=700 if name == "dict-hex" else None)
        for (size_x, time_x), panel in zip(starts, values, strict=True):
            if name not in panel:
                for x in (size_x, time_x):
                    body += _text(x + 178, y + 6, "—", 18, MUTED, "end", mono=True)
                continue
            size, ns = panel[name]
            for x, value, max_value, label in (
                (size_x, size, size_max, f"{size:.2f}"),
                (time_x, ns, time_max, number(ns)),
            ):
                end = x + track * value / max_value
                body += _line(x, y, end, y, TEAL, 3)
                body += _dot(end, y, TEAL, 6)
                body += _text(x + 178, y + 6, label, 17, INK, "end", mono=True)
    body += _text(36, bottom + 32, f"Shaded: installed hex dictionary. Rank models: ε = {MODEL_EPSILON} positions. "
                  "Dash: unmeasured.", 18, MUTED)
    body += _text(
        36,
        bottom + 60,
        "Dictionary size is resident memory. Other sizes are serialized representations.",
        18,
        MUTED,
    )
    body += _text(36, bottom + 86, "Latencies are medians of the runs’ p99 values.", 18, MUTED)
    listing = "; ".join(f"{number(keys)} keys: " + ", ".join(
        f"{name}, {size:.2f} bytes per key and {number(ns)} nanoseconds"
        for name, (size, ns) in panel.items()) for keys, panel in zip(sizes, values, strict=True))
    return _svg(
        1120,
        bottom + 108,
        title,
        "Two panels on common scales compare bytes per key "
        "and tail latency for exact lookup structures. Dictionary sizes are resident bytes "
        "per key. Other sizes are serialized bytes per key. " + listing + ".",
        body,
    )


def authority_figure() -> str:
    title = "The validated registry determines the result"
    body = _figure_heading(title, "One exact answer for the selected namespace, epoch and registry")
    body += _rect(36, 127, 1048, 93, PAPER)
    body += _text(55, 160, "Admit inputs and match scope", 24, weight=700)
    body += _text(55, 193, "Decode the envelope, select a pinned registry and compare namespace and epoch.", 21, MUTED)
    body += _line(560, 220, 560, 246, MUTED, 2)
    body += _line(278, 246, 842, 246, MUTED, 2)

    def arrow_down(x, start, end):
        return (_line(x, start, x, end, MUTED, 2.5) + _line(x - 5, end - 7, x, end, MUTED, 2.5)
                + _line(x + 5, end - 7, x, end, MUTED, 2.5))

    body += arrow_down(278, 246, 267) + arrow_down(842, 246, 267)
    for x, label, heading, first, second, fill in (
        (36, "Installed package", "Exact dictionary", "Compare the complete 128-bit value.",
         "Return the binding in the validated snapshot.", PALE),
        (600, "Research prototype", "Optional sidecar", "Check its parent digest and window coverage.",
         "Compare the full value in the admitted window.", PAPER),
    ):
        body += _rect(x, 274, 484, 139, fill)
        body += _text(x + 18, 303, label, 18, TEAL, weight=700)
        body += _text(x + 18, 335, heading, 28, weight=700)
        body += _text(x + 18, 365, first, 19)
        body += _text(x + 18, 390, second, 19, MUTED)
    body += _line(595, 352, 526, 352, MUTED, 2, "6 4")
    body += _line(526, 352, 534, 347, MUTED, 2) + _line(526, 352, 534, 357, MUTED, 2)
    body += _text(560, 437, "Dashed arrow: sidecar unavailable → record a reason and use the dictionary.",
                  18, MUTED, "middle")
    body += _line(104, 413, 104, 467, MUTED, 2) + _line(1016, 413, 1016, 467, MUTED, 2)
    body += _line(104, 467, 1016, 467, MUTED, 2) + arrow_down(560, 467, 487)
    body += _rect(36, 494, 1048, 82, PAPER)
    body += _text(54, 527, "Return the registry binding or an exact miss", 25, weight=700)
    body += _text(54, 555, "A resolved UUID can join a separately pinned graph.", 20, MUTED)
    return _svg(1120, 601, title, "A scope match precedes the shipped exact dictionary or the "
                "experimental sidecar. An admitted sidecar checks coverage and the full value. "
                "If unavailable, the resolver records a reason and uses the dictionary. A registry "
                "hit can join a separately pinned graph by UUID.", body)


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

These are unprofiled observations from one machine and one interpreter. Lookup probes with a dictionary oracle are checked against that oracle. Harbor graph and reused CLI timings use operation-specific checks. Sub-microsecond values are quantized by the clock resolution. Nothing here is a service-level claim. Rerun with `python -m experiments.lookup.run --profile full` from a clean checkout.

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

The {t["replicates"]} full runs recorded in `experiments/lookup/evidence/replicates.json` span the historical commits {t["replicate_commits"]} on macOS with CPython {t["python"]}. This series is a pre-1.0.0 baseline. The tables below use the final run at `{t["source_commit"]}`. Across the series, no structure beat the integer-keyed dictionary on median or p99 latency for any registry-size population. At {t["research_size"]} keys {t["research_order"]}.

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

"Train AUC" is the area under the ROC curve of the prefix-density score on the training-negative split. Values at or below 0.5 indicate no useful discrimination in the intended score direction. Observed false-positive rates, probe latency, and miss latency use held-out negatives.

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
    section_values = collect(Sources(), SECTION_VALUES)
    if section_values["literature.bourbon_error_bound"] != MODEL_EPSILON:
        raise ValueError("the section calls the declared error Bourbon's setting; the claim ledger no longer agrees")
    from generate_manuscript import render
    return render(result, section_values, set(), TEMPLATE.name)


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
