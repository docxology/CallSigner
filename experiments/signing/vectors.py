"""Generate or check the signed-statement vectors.

    python -m experiments.signing.vectors --check

Keys come from SHA-256 of fixed public labels. They are test keys: anyone can
recompute them, so a signature made with them proves nothing.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

from . import ed25519, statement

TARGET = Path(__file__).with_name("vectors.json")
HARBOR = Path(__file__).resolve().parents[2] / "examples/project/codes.json"
NOW = "2026-11-25T00:00:00Z"


def _key(label: str) -> tuple[bytes, str, str]:
    secret = hashlib.sha256(b"CallSigner signing test key (public): " + label.encode()).digest()
    public = ed25519.public_key(secret)
    return secret, public.hex(), statement.key_id(public)


def build() -> dict:
    pins = json.loads(HARBOR.read_text(encoding="utf-8"))
    registry, graph = pins["registry_sha256"], pins["graph_sha256"]
    evidence = hashlib.sha256(b"harbor evidence manifest placeholder for vectors").hexdigest()
    first, first_public, first_id = _key("harbor publisher 1")
    second, second_public, second_id = _key("harbor publisher 2")
    other, other_public, other_id = _key("yard publisher")

    def make(secret, identifier, sequence, **changes):
        body = {"format": statement.FORMAT, "namespace": "harbor", "sequence": sequence,
                "issued": "2026-11-24T00:00:00Z", "expires": "2026-12-24T00:00:00Z",
                "registry_sha256": registry, "graph_sha256": graph,
                "evidence_manifest_sha256": evidence, "key_id": identifier}
        body.update(changes)
        return {"statement": body, "signature": statement.sign(secret, body)}

    valid = make(first, first_id, 12)
    tampered = json.loads(json.dumps(valid))
    tampered["statement"]["registry_sha256"] = "0" * 64
    rollover = make(first, first_id, 13, next_key={"key_id": second_id, "public": second_public,
                                                   "from_sequence": 14})
    steps = [
        ("valid signature by the namespace anchor", valid, NOW, "accepted"),
        ("replay of the same sequence number", valid, NOW, "rollback"),
        ("an anchor for another namespace signs for harbor", make(other, other_id, 20), NOW,
         "key-not-authorized-for-namespace"),
        ("statement altered after signing", tampered, NOW, "bad-signature"),
        ("correct key over digests the recipient did not compute",
         make(first, first_id, 21, registry_sha256="1" * 64), NOW, "digest-mismatch"),
        ("statement used after its expiry", make(first, first_id, 22), "2027-01-01T00:00:00Z",
         "expired"),
        ("statement used before it was issued", make(first, first_id, 23), "2026-11-01T00:00:00Z",
         "not-yet-valid"),
        ("evidence manifest digest differs from the bundle",
         make(first, first_id, 24, evidence_manifest_sha256="2" * 64), NOW, "evidence-mismatch"),
        ("rollover statement names the next key", rollover, NOW, "accepted"),
        ("the new key signs from its starting sequence", make(second, second_id, 14), NOW,
         "accepted"),
        ("the retired key signs at or after the handover", make(first, first_id, 15), NOW,
         "retired-key"),
        ("a lower sequence number after acceptance", make(second, second_id, 13), NOW, "rollback"),
    ]
    return {
        "format": "callsigner-signed-manifest-vectors-v1",
        "note": "Test keys derived from public labels. Signatures here authenticate nothing.",
        "signature_scheme": "Ed25519 (RFC 8032), over the canonical JSON of the statement",
        "anchors": {"harbor": {first_id: first_public}, "yard": {other_id: other_public}},
        "recomputed": {"registry_sha256": registry, "graph_sha256": graph,
                       "evidence_manifest_sha256": evidence},
        "steps": [{"case": case, **item, "now": now, "expected": expected}
                  for case, item, now, expected in steps],
    }


def replay(vectors: dict) -> list[str]:
    """Run the steps in order through one recipient and return each outcome."""
    recipient = statement.Recipient(vectors["anchors"])
    outcomes = []
    for step in vectors["steps"]:
        now = datetime.strptime(step["now"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        try:
            recipient.accept(step["statement"], step["signature"], now=now, **vectors["recomputed"])
            outcomes.append("accepted")
        except statement.Rejected as refusal:
            outcomes.append(refusal.code)
    return outcomes


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    arguments = parser.parse_args(argv)
    vectors = build()
    text = json.dumps(vectors, indent=1, sort_keys=True) + "\n"
    if replay(vectors) != [step["expected"] for step in vectors["steps"]]:
        parser.exit(1, "signed-statement vectors do not replay as expected\n")
    if arguments.check:
        if not TARGET.is_file() or TARGET.read_text(encoding="utf-8") != text:
            parser.exit(1, "signed-statement vectors differ from the generator\n")
        print("Verified the signed-statement vectors.")
    else:
        TARGET.write_text(text, encoding="utf-8")
        print("Wrote the signed-statement vectors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
