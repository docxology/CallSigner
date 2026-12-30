"""Signed distribution statements: what a recipient accepts and why it refuses.

A statement names the canonical digests a publisher vouches for in one
namespace at one sequence number. A signature says the holder of the signing
key named those digests. It says nothing about whether any record is true.
The recipient configures trust anchors per namespace and remembers the highest
sequence number it accepted. Derivation seeds are never signing keys.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
import re

from . import ed25519

FORMAT = "callsigner-signed-manifest-v1"
FIELDS = {"format", "namespace", "sequence", "issued", "expires", "registry_sha256",
          "graph_sha256", "evidence_manifest_sha256", "key_id", "next_key"}
_HEX_32_BYTES = re.compile(r"[0-9a-f]{64}")
_TIME = "%Y-%m-%dT%H:%M:%SZ"


class Rejected(Exception):
    """The statement is refused. ``code`` is one of a fixed list."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def canonical(statement: dict) -> bytes:
    return json.dumps(statement, sort_keys=True, separators=(",", ":")).encode()


def key_id(public: bytes) -> str:
    import hashlib
    return hashlib.sha256(public).hexdigest()[:16]


def sign(secret: bytes, statement: dict) -> str:
    return ed25519.sign(secret, canonical(statement)).hex()


def _instant(text) -> datetime:
    return datetime.strptime(text, _TIME).replace(tzinfo=timezone.utc)


class Recipient:
    """Trust anchors and rollback state for one recipient."""

    def __init__(self, anchors: dict[str, dict[str, str]]):
        # namespace -> key id -> public key and inclusive activation/retirement bounds
        self.anchors = {namespace: {identifier: {"public": public, "active_from": 1,
                                                  "retired_from": None}
                                    for identifier, public in keys.items()}
                        for namespace, keys in anchors.items()}
        self.highest: dict[str, int] = {}

    def accept(self, statement: dict, signature: str, *, now: datetime,
               registry_sha256: str, graph_sha256: str,
               evidence_manifest_sha256: str | None = None) -> dict:
        """Verify one statement against the digests the recipient recomputed itself."""
        if (not isinstance(statement, dict) or not set(statement) <= FIELDS
                or not FIELDS - {"next_key"} <= set(statement) or statement["format"] != FORMAT
                or not isinstance(statement["namespace"], str)
                or not isinstance(statement["key_id"], str)
                or type(statement["sequence"]) is not int or statement["sequence"] < 1
                or any(_HEX_32_BYTES.fullmatch(str(statement[k])) is None
                       for k in ("registry_sha256", "graph_sha256", "evidence_manifest_sha256"))):
            raise Rejected("malformed")
        try:
            issued, expires = _instant(statement["issued"]), _instant(statement["expires"])
        except (TypeError, ValueError) as error:
            raise Rejected("malformed") from error
        namespace = statement["namespace"]
        sequence = statement["sequence"]
        keys = self.anchors.get(namespace)
        anchor = None if keys is None else keys.get(statement["key_id"])
        if anchor is None:
            # Includes a valid key that is an anchor for some other namespace.
            raise Rejected("key-not-authorized-for-namespace")
        try:
            raw = bytes.fromhex(signature)
        except (TypeError, ValueError) as error:
            raise Rejected("bad-signature") from error
        if not ed25519.verify(bytes.fromhex(anchor["public"]), canonical(statement), raw):
            raise Rejected("bad-signature")
        if anchor["retired_from"] is not None and sequence >= anchor["retired_from"]:
            raise Rejected("retired-key")
        if not issued <= now < expires:
            raise Rejected("expired" if now >= expires else "not-yet-valid")
        if sequence <= self.highest.get(namespace, 0):
            raise Rejected("rollback")
        if sequence < anchor["active_from"]:
            raise Rejected("key-not-yet-active")
        if (statement["registry_sha256"] != registry_sha256
                or statement["graph_sha256"] != graph_sha256):
            raise Rejected("digest-mismatch")
        if (evidence_manifest_sha256 is not None
                and statement["evidence_manifest_sha256"] != evidence_manifest_sha256):
            raise Rejected("evidence-mismatch")
        successor = statement.get("next_key")
        if successor is not None:
            if (not isinstance(successor, dict)
                    or set(successor) != {"key_id", "public", "from_sequence"}
                    or not isinstance(successor["key_id"], str)
                    or not isinstance(successor["public"], str)
                    or _HEX_32_BYTES.fullmatch(successor["public"]) is None
                    or successor["key_id"] in keys
                    or type(successor["from_sequence"]) is not int
                    or successor["from_sequence"] <= sequence):
                raise Rejected("malformed")
            # Both keys change authority at the same inclusive sequence.
            handover = successor["from_sequence"]
            keys[successor["key_id"]] = {"public": successor["public"], "active_from": handover,
                                         "retired_from": None}
            anchor["retired_from"] = handover
        self.highest[namespace] = sequence
        return {"namespace": namespace, "sequence": sequence,
                "vouched": ["registry_sha256", "graph_sha256", "evidence_manifest_sha256"],
                "authenticates_records": False}
