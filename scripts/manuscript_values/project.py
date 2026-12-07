"""Values for the Harbor worked example, read from the committed project fixtures."""

from __future__ import annotations

from collections import Counter

from manuscript_values import Sources

FOLDER = "examples/project"


def values(src: Sources) -> dict[str, object]:
    codes = src.json(f"{FOLDER}/codes.json")
    graph = src.json(f"{FOLDER}/graph.json")
    registry = src.json(f"{FOLDER}/registry.json")
    evidence = src.json(f"{FOLDER}/citation-evidence.json")
    characters = src.inputs("project")["suffix_characters"]

    def suffix(identity: str) -> str:
        return identity.rsplit("-", 1)[1][-characters:]

    callsigns = {entry["canonical_id"]: entry["callsign"].lower() for entry in registry["entries"]}
    records = {record["canonical_id"]: record for record in graph["records"]}
    project = next(record for record in records.values() if record["kind"] == "project")
    citation = evidence["citation"]
    citing, cited = citation["citing"], citation["source"]
    publication = records[evidence["publication_task"]["canonical_id"]]
    uses = Counter(edge["relation"] for edge in publication["relations"])
    seed = bytes.fromhex(codes["public_seed_hex"])
    edges = [edge for record in records.values() for edge in record["relations"]]
    actor = records[cited["canonical_id"]]["relations"][0]["target"]

    found = {
        "project.scope": f"{codes['namespace']}/{codes['epoch']}",
        "project.epoch": codes["epoch"],
        "project.at": codes["at"],
        "project.registry_sha256": codes["registry_sha256"],
        "project.graph_sha256": codes["graph_sha256"],
        "project.records": len(records),
        "project.members": sum(edge["relation"] == "contains" for edge in project["relations"]),
        "project.edges": len(edges),
        "project.relation_kinds": len({edge["relation"] for edge in edges}),
        "project.documents": sum(isinstance(part, dict) and "sha256" in part for part in citation.values()),
        "project.surfaces": len(next(iter(codes["codes"].values()))["surfaces"]),
        "project.publish_uses": uses["uses"],
        "project.publish_assignments": uses["assigned-to"],
        "project.seed_first": seed[0],
        "project.seed_last": seed[-1],
        "project.citing_section": citing["heading"].split(". ", 1)[0],
        "project.cited_section": cited["heading"].split(". ", 1)[0],
        "project.citing_suffix": suffix(citing["canonical_id"]),
        "project.cited_suffix": suffix(cited["canonical_id"]),
        "project.actor_suffix": suffix(actor),
        "project.cited_id": cited["canonical_id"],
        "project.actor_id": actor,
        "project.cited_code": cited["envelope"],
    }
    for identity in records:
        found[f"project.suffix.{callsigns[identity]}"] = suffix(identity)
    for callsign, entry in codes["codes"].items():
        for surface, code in entry["surfaces"].items():
            found[f"project.code.{callsign.lower()}.{surface}"] = code
    return found
