"""Reproduce and resolve the public CallSigner manuscript heading fixture."""

from __future__ import annotations

import argparse
import json
import runpy
import sys
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from uuid import UUID

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))  # examples/, so the shared helpers import from any directory

from _common.projection import graph_from_records  # noqa: E402
from callsigner import decode, derive, derive_value, encode  # noqa: E402
from callsigner.project import ProjectGraph  # noqa: E402
from callsigner.registry import Registry  # noqa: E402

ROOT = HERE.parents[1]
NAMESPACE = "manuscript"
EPOCH = 1
REGISTRY_VERSION = "1.2.0"
GENERATED = "2026-11-20T00:00:00Z"
AT = "2026-11-20T12:00:00Z"
EXPIRES = "2027-11-20T00:00:00Z"
SEED = sha256(b"CallSigner manuscript heading fixture v1 (public)").digest()
DOMAIN = b"CallSigner manuscript heading identity v1\0"
MANIFEST = "heading-index.json"
FORMS = "heading-forms.json"


def json_bytes(document: object) -> bytes:
    return (json.dumps(document, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def fixture_identity(source_key: str) -> str:
    """Derive a demo UUIDv7 from the stable source key and a fixed instant."""
    ms = int(datetime.fromisoformat(GENERATED).timestamp()) * 1000
    suffix = int.from_bytes(sha256(DOMAIN + source_key.encode("ascii")).digest(), "big") % (1 << 74)
    return str(UUID(int=(
        (ms << 80) | (7 << 76) | ((suffix >> 62) << 64) | (2 << 62) | (suffix & ((1 << 62) - 1))
    )))


def build_fixture() -> dict[str, bytes]:
    source = runpy.run_path(str(ROOT / "scripts/section_callsigns.py"))
    headings = {}
    entries = []
    records = []
    for spec in source["CATALOG"]:
        path = f"manuscript/{spec.name}"
        source_key = f"{path}#{spec.anchor}" if spec.level == 2 else path
        canonical_id = fixture_identity(source_key)
        title = spec.title or spec.previous
        headings[spec.callsign] = {
            "source": path, "anchor": spec.anchor, "canonical_id": canonical_id,
            "title": title, "level": spec.level, "parent": spec.parent,
            "envelope": derive(SEED, canonical_id, namespace=NAMESPACE, epoch=EPOCH, surface="b"),
        }
        entries.append({
            "canonical_id": canonical_id, "callsign": spec.callsign,
            "code_value": derive_value(SEED, canonical_id, namespace=NAMESPACE, epoch=EPOCH).hex(),
            "tags": ["heading"],
        })
        records.append({
            "canonical_id": canonical_id, "kind": "document", "title": title, "relations": [],
        })
    owner_id = fixture_identity("manuscript")
    project = {
        "canonical_id": owner_id, "callsign": "MANUSCRIPT", "title": "CallSigner manuscript",
        "envelope": derive(SEED, owner_id, namespace=NAMESPACE, epoch=EPOCH, surface="b"),
    }
    entries.append({
        "canonical_id": owner_id, "callsign": project["callsign"],
        "code_value": derive_value(SEED, owner_id, namespace=NAMESPACE, epoch=EPOCH).hex(),
        "tags": ["heading"],
    })
    records.append({
        "canonical_id": owner_id, "kind": "project", "title": project["title"],
        "relations": [
            {"relation": "contains", "target": child["canonical_id"]} for child in headings.values()
        ],
    })
    registry = Registry.from_dict({
        "format": "callsigner-registry", "schema_version": "1.0.0", "version": REGISTRY_VERSION,
        "namespace": NAMESPACE, "epoch": EPOCH, "generated": GENERATED, "expires": EXPIRES,
        "entries": sorted(entries, key=lambda item: item["canonical_id"]),
    })
    registry.check_freshness(datetime.fromisoformat(AT))
    graph = graph_from_records(registry, records)
    manifest = {
        "format": "callsigner-manuscript-heading-index", "namespace": NAMESPACE, "epoch": EPOCH,
        "at": AT, "registry_sha256": registry.sha256, "graph_sha256": graph.sha256,
        "public_seed_hex": SEED.hex(), "project": project, "headings": headings,
    }
    manifest_bytes = json_bytes(manifest)
    numbers = source["heading_numbers"]()
    forms = {}
    for label, entry in headings.items():
        code = decode(entry["envelope"])
        envelopes = {"b": entry["envelope"]}
        for surface in ("v", "e"):
            envelopes[surface] = encode(code.value, namespace=code.namespace, epoch=code.epoch, surface=surface)
        forms[label] = {
            "number": numbers[label],
            "emoji_prefix": envelopes["e"].split(":")[4][:2],
            "envelopes": envelopes,
        }
    source["reconcile_headings"](ROOT, forms=forms)
    return {
        "registry.json": registry.to_json(), "graph.json": graph.to_json(), MANIFEST: manifest_bytes,
        FORMS: json_bytes({
            "format": "callsigner-heading-forms-v1",
            "heading_index_sha256": sha256(manifest_bytes).hexdigest(),
            "headings": forms,
        }),
    }


def load_selected_fixture() -> tuple[dict, ProjectGraph]:
    manifest = json.loads((HERE / MANIFEST).read_bytes())
    registry = Registry.from_json(
        (HERE / "registry.json").read_bytes(), expected_sha256=manifest["registry_sha256"],
    )
    registry.check_freshness(datetime.fromisoformat(manifest["at"]))
    graph = ProjectGraph.from_json(
        (HERE / "graph.json").read_bytes(), registry=registry, expected_sha256=manifest["graph_sha256"],
    )
    return manifest, graph


def resolve_in_fixture(envelope: str, manifest: dict, graph: ProjectGraph) -> dict:
    record = graph.resolve(envelope)
    if record.kind == "project":
        return {
            "callsign": record.callsign, "canonical_id": record.canonical_id,
            "kind": record.kind, "title": record.title,
            "members": [member.callsign for member in graph.members(record.canonical_id)],
        }
    entry = manifest["headings"][record.callsign]
    if record.canonical_id != entry["canonical_id"] or record.title != entry["title"]:
        raise ValueError("heading crosswalk does not match the selected graph record")
    return {"callsign": record.callsign, "kind": record.kind, **entry}


def resolve(envelope: str) -> dict:
    return resolve_in_fixture(envelope, *load_selected_fixture())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="Verify every checked fixture byte and heading lookup")
    emit = commands.add_parser("emit", help="Write the reproducible fixture to a new directory")
    emit.add_argument("directory", type=Path)
    lookup = commands.add_parser("resolve", help="Resolve one full envelope against the checked pins")
    lookup.add_argument("envelope")
    options = parser.parse_args()
    try:
        if options.command == "resolve":
            if not options.envelope.startswith("cs1:"):
                raise ValueError("supply a full CallSigner envelope, such as the INFO example")
            sys.stdout.buffer.write(json_bytes(resolve(options.envelope)))
            return 0
        expected = build_fixture()
        if options.command == "emit":
            options.directory.mkdir()
            for name, payload in expected.items():
                (options.directory / name).write_bytes(payload)
            return 0
        for name, payload in expected.items():
            if (HERE / name).read_bytes() != payload:
                raise ValueError(f"{name} does not match the reproducible heading fixture")
        manifest, graph = load_selected_fixture()
        forms = json.loads(expected[FORMS])["headings"]
        for callsign, entry in manifest["headings"].items():
            for envelope in forms[callsign]["envelopes"].values():
                record = resolve_in_fixture(envelope, manifest, graph)
                if record != {"callsign": callsign, "kind": "document", **entry}:
                    raise ValueError(f"{callsign} does not resolve to its declared manuscript heading")
        owner = resolve_in_fixture(manifest["project"]["envelope"], manifest, graph)
        if set(owner["members"]) != set(manifest["headings"]):
            raise ValueError("the manuscript project roster differs from the heading inventory")
        print(f"Verified {len(manifest['headings'])} pinned manuscript headings on all three surfaces.")
    except (KeyError, OSError, ValueError) as failure:
        parser.exit(1, f"Heading fixture: {failure}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
