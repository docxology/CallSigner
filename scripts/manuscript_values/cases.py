"""Values for the three standalone case supplements, read from each case's committed fixtures."""

from __future__ import annotations

from collections import Counter

from manuscript_values import Sources

CASES = ("workshop", "archive", "seedbank")


def key(label: str) -> str:
    return label.lower().replace(" ", "_")


def case_values(src: Sources, case: str) -> dict[str, object]:
    folder = f"examples/case_portfolios/{case}"
    config = src.json(f"{folder}/case.json")
    receipt = src.json(f"{folder}/receipt.json")
    portfolio = src.json(f"{folder}/portfolio.json")
    records = config["records"]
    citation = receipt["citation"]
    kinds = Counter(record["kind"] for record in records.values())
    used = {target for record in records.values() if record["kind"] == "task"
            for relation, target in record["relations"] if relation == "uses"}
    unused = sorted(name for name, record in records.items()
                    if record["kind"] == "document" and name not in used)
    probe = [row["code"] for row in portfolio["rows"] if row["cells"][0]["callsign"] == citation["task"]]
    if len(probe) != 1:
        raise ValueError(f"{case} has no single row for its citing task")
    values: dict[str, object] = {
        "scope": f"{receipt['scope']['namespace']}/{receipt['scope']['epoch']}",
        "project_label": receipt["project_label"],
        "records": len(records),
        "rows": len(portfolio["rows"]),
        "other_rows": len(portfolio["rows"]) - 1,
        "columns": len(receipt["columns"]),
        "tasks": kinds["task"],
        "documents": kinds["document"],
        "entities": kinds["entity"],
        "at": portfolio["at"],
        "png_width": portfolio["png"]["width"],
        "png_height": portfolio["png"]["height"],
        "png_digest": portfolio["png"]["sha256"],
        "citing_digest": citation["citing"]["sha256"],
        "cited_digest": citation["cited"]["sha256"],
        "quote": citation["quote"],
        "probe": probe[0],
        "cited_title": records[citation["cited"]["record"]]["title"],
    }
    for name in unused:
        values[f"unused_title.{key(name)}"] = records[name]["title"]
        values[f"unused_revision.{key(name)}"] = records[name]["title"].rsplit(", ", 1)[-1]
    values["cited_revision"] = values["cited_title"].rsplit(", ", 1)[-1]
    series = values["cited_title"].rsplit(", ", 1)[0]
    values["revisions"] = sum(record["kind"] == "document" and record["title"].rsplit(", ", 1)[0] == series
                              for record in records.values())
    values["typed_everywhere"] = sum(all(cell["status"] == "typed" for cell in row["cells"])
                                     for row in portfolio["rows"])
    if src.exists(f"{folder}/lookup-comparison.json"):
        comparison = src.json(f"{folder}/lookup-comparison.json")
        sidecars = {name for column in comparison["columns"] for name in column["paths"]}
        admitted = {name for column in comparison["columns"] for name, path in column["paths"].items()
                    if path["admitted"]}
        values["lookup_paths"] = 1 + len(sidecars)
        values["admitted_sidecars"] = len(admitted)
    for index, column in enumerate(receipt["columns"]):
        status = Counter(row["cells"][index]["status"] for row in portfolio["rows"])
        label = key(column["label"])
        values[f"typed.{label}"] = status["typed"]
        values[f"registry_only.{label}"] = status["registry-only"]
        values[f"absent.{label}"] = status["absent"]
        values[f"bindings.{label}"] = column["bindings"]
        values[f"missing.{label}"] = len(column["citation"]["missing_typed"])
    return {f"{case}.{name}": value for name, value in values.items()}


def values(src: Sources) -> dict[str, object]:
    merged: dict[str, object] = {}
    for case in CASES:
        merged.update(case_values(src, case))
    return merged
