"""Values for the Harbor and Yard supplement, read from its replay receipt and exported outcomes."""

from __future__ import annotations

from collections import Counter

from manuscript_values import Sources

FOLDER = "examples/supplement"
RESULTS = "examples/portfolios/results.json"


def key(label: str) -> str:
    return label.lower().replace(" ", "_").replace("-", "_")


def values(src: Sources) -> dict[str, object]:
    receipt = src.json(f"{FOLDER}/receipt.json")
    results = src.json(RESULTS)
    found: dict[str, object] = {
        "supplement.at": receipt["at"],
        "supplement.exports": len(receipt["cases"]),
        "supplement.digest_characters": len(receipt["cases"][0]["input_sha256"]),
    }
    cases = {}
    cells = 0
    for entry in receipt["cases"]:
        name = entry["case"]
        case = cases[name] = src.json(f"{FOLDER}/{name}.json")
        cells += sum(len(row["cells"]) for row in case["rows"])
        for field in ("rows", "columns", "width", "height"):
            found[f"supplement.{name}.{field}"] = entry[field]
        found[f"supplement.{name}.png_digest"] = entry["png_sha256"]
        statuses = Counter(cell["status"] for row in case["rows"] for cell in row["cells"])
        for status, count in statuses.items():
            found[f"supplement.{name}.{key(status)}"] = count
        for index, column in enumerate(case["columns"]):
            found[f"supplement.{name}.typed_{key(column['label'])}"] = sum(
                row["cells"][index]["status"] == "typed" for row in case["rows"])
    found["supplement.cells"] = cells

    harbor = cases["closure"]["columns"][0]
    composition = cases["composition"]
    yard = next(column for column in composition["columns"] if column["namespace"] != harbor["namespace"])
    found["supplement.harbor_scope"] = f"{harbor['namespace']}/{harbor['epoch']}"
    found["supplement.harbor_epoch"] = harbor["epoch"]
    found["supplement.yard_epoch"] = yard["epoch"]
    found["supplement.scopes"] = len({(column["namespace"], column["epoch"]) for column in composition["columns"]})
    found["supplement.harbor_probes"] = sum(row["namespace"] == harbor["namespace"] for row in composition["rows"])

    kinds = results["kinds"]
    for portfolio, view in results["portfolios"].items():
        edges = view["edges"]
        found[f"supplement.{portfolio}.records"] = len(view["visible_records"])
        found[f"supplement.{portfolio}.edges"] = len(edges)
        found[f"supplement.{portfolio}.contains"] = sum(relation == "contains" for _, relation, _ in edges)
        found[f"supplement.{portfolio}.task_links"] = sum(kinds[source] == "task" for source, _, _ in edges)
        found[f"supplement.{portfolio}.document_links"] = sum(kinds[source] == "document" for source, _, _ in edges)
    return found
