"""Values for the callsign-portfolio section.

The replay summary records the five file pairs and the report classes of each view. The
information and guessing figures follow from those classes, and the witness export is built
from the Harbor fixture with the package's own export builder.
"""

from __future__ import annotations

from datetime import datetime
from itertools import chain
import json
from math import log2

from callsigner.portfolio import ExportColumn, ExportRow, build_export
from callsigner.project import ProjectGraph
from callsigner.registry import Registry
from manuscript_values import Sources

RESULTS = "examples/portfolios/results.json"
CODES = "examples/project/codes.json"
REGISTRY = "examples/project/registry.json"
GRAPH = "examples/project/graph.json"
VIEWS = {"full": "full", "field": "field", "review": "review", "both": "field+review"}  # report rows, by summary key


def entropy(masses) -> float:
    """Shannon entropy in bits of a deterministic report whose classes have these masses."""
    total = sum(masses)
    return sum(mass / total * log2(total / mass) for mass in masses)


def flag_key(flags) -> str:
    return "_".join(flags)


def report_values(model: dict, weights: dict, default: int, prefix: str) -> dict[str, object]:
    """Information and one-guess figures of every report row under one prior over the catalogue."""
    universe = [record for group in model["full"]["groups"] for record in group["records"]]
    weight = {record: weights.get(record, default) for record in universe}
    total = sum(weight.values())
    out: dict[str, object] = {f"{prefix}.total": total} if prefix == "prior" else {}
    information = {}
    for key, view in VIEWS.items():
        classes = [group["records"] for group in model[view]["groups"]]
        information[key] = entropy([sum(weight[record] for record in members) for members in classes])
        out[f"{prefix}.bits.{key}"] = information[key]
        out[f"{prefix}.guess.{key}"] = sum(max(weight[record] for record in members) for members in classes)
    out[f"{prefix}.bits.after.review"] = information["both"] - information["field"]
    out[f"{prefix}.bits.after.field"] = information["both"] - information["review"]
    out[f"{prefix}.bits.overlap"] = information["field"] + information["review"] - information["both"]
    return out


def png_size(src: Sources, columns: int, rows: int) -> tuple[int, int]:
    """Export PNG size from the renderer's layout constants; a test holds it to ``dimensions``."""
    def layout(name: str) -> int:
        return src.const(f"callsigner._portfolio_png:{name}")

    table = 2 * layout("_MARGIN") + layout("_LABEL_WIDTH") + layout("_COLUMN_WIDTH") * columns
    height = layout("_TABLE_TOP") + layout("_ROW_PITCH") * rows + layout("_FOOTER_HEIGHT")
    return max(layout("_MIN_WIDTH"), table), height


def dependency_depth(edge_kinds: dict) -> int:
    """Edges on the longest path of member relations between record kinds; containment is excluded."""
    steps = {pair for relation, pairs in edge_kinds.items() if relation != "contains" for pair in pairs}

    def depth(kind: str) -> int:
        return max((1 + depth(target) for source, target in steps if source == kind), default=0)

    return max(depth(source) for source, _ in steps)


def witness_values(src: Sources, codes: dict, given: dict) -> dict[str, object]:
    registry = Registry.from_json(src.bytes(REGISTRY))
    graph_bytes = src.bytes(GRAPH)
    original = ProjectGraph.from_json(graph_bytes, registry=registry)
    target = codes["codes"][given["record"]]["canonical_id"]
    revision = json.loads(graph_bytes)
    record, = [item for item in revision["records"] if item["canonical_id"] == target]
    original_title = record["title"]
    record["title"] = given["revised_title"]
    revised = ProjectGraph.from_json(json.dumps(revision), registry=registry)
    selection = {
        "title": given["title"],
        "at": datetime.fromisoformat(codes["at"]),
        "rows": [ExportRow(row["label"], codes["codes"][row["record"]]["surfaces"][row["surface"]])
                 for row in given["rows"]],
    }
    columns = [ExportColumn(given["column"], registry, original)]
    baseline = build_export(**selection, columns=columns)
    width, height = png_size(src, len(columns), len(selection["rows"]))
    changed = build_export(**selection, columns=[ExportColumn(given["column"], registry, revised)])
    return {
        "witness.title": given["title"],
        "witness.column": given["column"],
        "witness.row": given["rows"][0]["label"],
        "witness.title_original": original_title,
        "witness.title_revised": given["revised_title"],
        "witness.graph_original": original.sha256,
        "witness.graph_revised": revised.sha256,
        "witness.json_original": baseline.metadata_sha256,
        "witness.json_revised": changed.metadata_sha256,
        "witness.png": baseline.png_sha256,
        "png_width": width,
        "png_height": height,
    }


def values(src: Sources) -> dict[str, object]:
    results, codes, given = src.json(RESULTS), src.json(CODES), src.inputs("portfolios")
    portfolios, model = results["portfolios"], results["status_model"]
    full = portfolios["full"]["bundles"]["full"]
    bundles = {name if mode == "full" else f"{name}_{mode.replace('-', '_')}": bundle
               for name, portfolio in portfolios.items() for mode, bundle in portfolio["bundles"].items()}
    records = {name: portfolio["visible_records"] for name, portfolio in portfolios.items()}
    edges = {name: {tuple(edge) for edge in portfolio["edges"]} for name, portfolio in portfolios.items()}

    out: dict[str, object] = {
        "scope": f"{results['namespace']}/{results['epoch']}",
        "at": results["as_of"],
        "callsigns": len(results["kinds"]),
        "surfaces": len(results["surfaces"]),
        "pairs": len(bundles),
        "reduced": len(portfolios) - 1,
        "members": len(portfolios["full"]["requested"]),
        "envelopes": sum(full["envelopes"].values()),
        "omitted.field": len(set(records["full"]) - set(records["field"])),
        "closure.field": len(portfolios["field"]["closure_added"]),
        "fewer": len(records["full"]) - len(records["review"]),
        "shared.records": len(set(records["field"]) & set(records["review"])),
        "shared.edges": len(edges["field"] & edges["review"]),
        "uses.review": sum(relation == "uses" and source in portfolios["review"]["requested"]
                           for source, relation, _ in edges["full"]),
        "entries.full": full["registry_entries"],
        "entries.field_paired": bundles["field_paired"]["registry_entries"],
        "catalogue": sum(len(group["records"]) for group in model["full"]["groups"]),
        "typed.full": full["envelopes"]["typed"],
        "typed.field": bundles["field_graph_only"]["envelopes"]["typed"],
        "typed.review": bundles["review_graph_only"]["envelopes"]["typed"],
        "views.both": len(model[VIEWS["both"]]["observed_views"]),
        "classes.both": len(model[VIEWS["both"]]["groups"]),
    }
    for name, members in records.items():
        out[f"records.{name}"] = len(members)
        out[f"edges.{name}"] = len(portfolios[name]["edges"])
    for name, bundle in bundles.items():
        out[f"registry_bytes.{name}"] = bundle["registry_bytes"]
        out[f"graph_bytes.{name}"] = bundle["graph_bytes"]
        out[f"bytes.{name}"] = bundle["registry_bytes"] + bundle["graph_bytes"]
    for key in ("full", "field", "review"):
        groups = model[VIEWS[key]]["groups"]
        hit = [record for group in groups if group["flags"] == ["typed"] for record in group["records"]]
        miss = [record for group in groups if group["flags"] == ["miss"] for record in group["records"]]
        out[f"hits.{key}"] = len(hit)
        if key != "full":
            out[f"misses.{key}"] = len(miss)
        out[f"classes.{key}"] = len(groups)
        identity = [[record] for record in hit] + ([miss] if miss else [])
        out[f"singletons.{key}"] = sum(len(members) == 1 for members in identity)
        out[f"identity.bits.{key}"] = entropy([len(members) for members in identity])
        out[f"identity.guess.{key}"] = len(identity)
    for group in model[VIEWS["both"]]["groups"]:
        out[f"size.{flag_key(group['flags'])}"] = len(group["records"])

    prior = given["prior"]
    weights, default = prior["weights"], prior["default_weight"]
    out.update(report_values(model, {}, 1, "uniform"))
    out.update(report_values(model, weights, default, "prior"))
    universe = list(chain.from_iterable(group["records"] for group in model["full"]["groups"]))
    out["prior.others"] = len([record for record in universe if record not in weights])
    out["prior.weight_other"] = default
    for name, weight in weights.items():
        out[f"prior.weight_{name.lower()}"] = weight
    for key in ("field", "review"):
        hit = {record for group in model[key]["groups"] if group["flags"] == ["typed"]
               for record in group["records"]}
        out[f"prior.hit.{key}"] = sum(weights.get(record, default) for record in hit)
    for group in model[VIEWS["both"]]["groups"]:
        out[f"prior.mass.{flag_key(group['flags'])}"] = sum(
            weights.get(record, default) for record in group["records"])
    out["plain.full"] = f"{entropy([len(group['records']) for group in model['full']['groups']]):g}"

    out.update({
        "renderer_version": src.const("callsigner._portfolio_png:PROFILE").rsplit("-", 1)[1],
        "dependency_depth": dependency_depth(src.const("callsigner.project:_EDGE_KINDS")),
    })
    out.update(witness_values(src, codes, given["witness"]))
    return {f"portfolios.{key}": value for key, value in out.items()}
