#!/usr/bin/env python3
"""Emit or check the synthetic project fixture without importing CallSigner."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import hmac
import json
from pathlib import Path
import struct
import sys
from uuid import UUID

from generate_vectors import oracle_checksum, oracle_payloads

NAMESPACE = "harbor"
EPOCH = 7
SEED = bytes(range(32))  # Public fixture only.
AT = "2026-11-17T12:00:00Z"
GENERATED = "2026-11-17T00:00:00Z"
EXPIRES = "2027-11-17T00:00:00Z"
RECORDS = {
    "HARBOR": ("project", "Harbor Access Survey"),
    "INSPECT": ("task", "Inspect the landing"),
    "PUBLISH": ("task", "Publish the access guide"),
    "CHECKLIST": ("document", "Field checklist"),
    "GUIDE": ("document", "Access guide"),
    "FIELD": ("entity", "Field team"),
    "REVIEW": ("entity", "Review desk"),
}
RELATIONS = {
    "HARBOR": tuple(("contains", member) for member in RECORDS if member != "HARBOR"),
    "INSPECT": (("uses", "CHECKLIST"), ("assigned-to", "FIELD")),
    "PUBLISH": (("uses", "CHECKLIST"), ("uses", "GUIDE"), ("assigned-to", "REVIEW")),
    "CHECKLIST": (("authored-by", "FIELD"),),
    "GUIDE": (("authored-by", "REVIEW"),),
}


def canonical_digest(document: dict) -> str:
    canonical = json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(canonical.encode("utf-8")).hexdigest()


def example() -> dict[str, dict]:
    timestamp_ms = int(datetime(2026, 11, 17, tzinfo=timezone.utc).timestamp()) * 1000
    uuid_floor = (timestamp_ms << 80) | (7 << 76) | (2 << 62)
    identities = {name: UUID(int=uuid_floor + n) for n, name in enumerate(RECORDS, 1)}
    registry = {
        "format": "callsigner-registry", "schema_version": "1.0.0",
        "namespace": NAMESPACE, "version": "1.0.0", "epoch": EPOCH,
        "generated": GENERATED, "expires": EXPIRES, "entries": [],
    }
    graph = {
        "format": "callsigner-project-graph", "schema_version": "1.0.0",
        "registry_sha256": "", "records": [],
    }
    codes = {}
    namespace_bytes = NAMESPACE.encode("ascii")
    context = (b"CallSigner\x00\x4d\x30\x00derive\x00" + struct.pack(">B", len(namespace_bytes))
               + namespace_bytes + struct.pack(">I", EPOCH))
    for name, (kind, title) in RECORDS.items():
        identity = identities[name]
        value = hmac.new(SEED, context + identity.bytes, sha256).digest()[:16]
        if value in (bytes(16), b"\xff" * 16):
            raise ValueError("public example produced a reserved value")
        registry["entries"].append({
            "canonical_id": str(identity), "callsign": name,
            "code_value": value.hex(), "tags": ["example"],
        })
        relations = sorted((relation, str(identities[target]))
                           for relation, target in RELATIONS.get(name, ()))
        graph["records"].append({
            "canonical_id": str(identity), "kind": kind, "title": title,
            "relations": [{"relation": relation, "target": target} for relation, target in relations],
        })
        surfaces = {}
        for tag, payload in oracle_payloads(value).items():
            header = f"cs1:{NAMESPACE}:{EPOCH}:{tag}"
            surfaces[tag] = f"{header}:{payload}:{oracle_checksum(header, value)}"
        codes[name] = {"canonical_id": str(identity), "surfaces": surfaces}
    registry["entries"].sort(key=lambda row: row["canonical_id"])
    graph["records"].sort(key=lambda row: row["canonical_id"])
    graph["registry_sha256"] = canonical_digest(registry)
    manifest = {
        "format": "callsigner-project-example", "namespace": NAMESPACE, "epoch": EPOCH,
        "registry_sha256": graph["registry_sha256"], "graph_sha256": canonical_digest(graph),
        "at": AT, "public_seed_hex": SEED.hex(), "codes": codes,
    }
    return {"registry": registry, "graph": graph, "codes": manifest}


def encoded(document: dict) -> bytes:
    return (json.dumps(document, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--show", choices=("registry", "graph", "codes"))
    action.add_argument("--check", action="store_true", help="compare the three committed fixture files")
    args = parser.parse_args()
    documents = example()
    if args.show:
        sys.stdout.buffer.write(encoded(documents[args.show]))
        return 0
    target = Path(__file__).resolve().parents[1] / "examples/project"
    for name, document in documents.items():
        try:
            actual = (target / f"{name}.json").read_bytes()
        except OSError:
            print(f"The project {name} fixture is missing or unreadable.", file=sys.stderr)
            return 1
        if actual != encoded(document):
            print(f"The project {name} fixture differs from the independent oracle.", file=sys.stderr)
            return 1
    print("Project registry, sidecar and envelopes match the independent oracle.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
