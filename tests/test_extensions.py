"""Filter variants, the file-resident store, the evidence manifest, and signed statements."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "examples"))

from _common import manifest  # noqa: E402
from callsigner.registry import Registry  # noqa: E402
from experiments.lookup import corpus, diskstore, extra, filters  # noqa: E402
from experiments.signing import ed25519, statement, vectors  # noqa: E402


def _replay():
    spec = importlib.util.spec_from_file_location(
        "case_replay_ext", ROOT / "examples/case_portfolios/replay.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def registry(count=400, **options) -> Registry:
    return Registry.from_dict(corpus.registry_document(corpus.keys("derived", count), **options))


def test_filter_variants_admit_every_member_and_counters_signal_certainty():
    keys = sorted(corpus.keys("assigned-clustered", 3000))
    members = set(keys)
    negatives = [key + 1 for key in keys if key + 1 not in members]
    for candidate in (filters.SandwichCascade(keys, 10), filters.CountingBloom(keys, 16)):
        assert all(key in candidate for key in keys)
        assert candidate.nbytes > 0
    counting = filters.CountingBloom(keys, 16)
    assert all(counting.certainty(key) >= 1 for key in keys)
    assert any(counting.certainty(value) == 0 for value in negatives)
    # A counting cell costs four bits, so the same budget buys a quarter of the cells.
    assert counting.cells * 4 <= filters.Bloom(keys, 16).bits + 4
    cascade = filters.SandwichCascade(keys, 10)
    assert all((v in cascade) <= (v in cascade.pre) for v in negatives)


@pytest.mark.parametrize("inline", [False, True])
@pytest.mark.parametrize("payload", [0, 700])
def test_store_matches_the_registry_and_counts_its_reads(tmp_path, inline, payload):
    snapshot = registry(300)
    path = tmp_path / "store.csdb"
    data = diskstore.build(snapshot, inline=inline, payload_bytes=payload)
    assert data == diskstore.build(snapshot, inline=inline, payload_bytes=payload)
    diskstore.publish(path, data)
    store = diskstore.Store(path, snapshot.sha256)
    for entry in snapshot.entries:
        value = bytes.fromhex(entry.code_value)
        assert json.loads(store.get(value).rstrip()) == entry.to_dict()
        near = (int.from_bytes(value, "big") + 1).to_bytes(16, "big")
        if near.hex() not in {e.code_value for e in snapshot.entries}:
            assert store.get(near) is None
    store.reset()
    store.get(bytes.fromhex(snapshot.entries[0].code_value))
    assert 0 < store.bytes_read < 2000 + payload and store.pages
    store.reset()
    assert store.scan_keys() == 300
    assert store.bytes_read == 16 * 300
    store.close()


def test_store_refuses_incomplete_damaged_and_foreign_files(tmp_path):
    snapshot = registry(200)
    data = diskstore.build(snapshot, inline=False)
    path = tmp_path / "store.csdb"
    diskstore.publish(path, data)
    # An interrupted later write leaves the published file untouched.
    (tmp_path / "store.csdb.pending").write_bytes(data[:100])
    diskstore.Store(path, snapshot.sha256).close()
    for label, payload, reason in (("short", data[:20], "truncated"),
                                   ("cut", data[:-5], "damaged"),
                                   ("flip", data[:150] + bytes([data[150] ^ 1]) + data[151:], "damaged"),
                                   ("magic", b"XXXX" + data[4:], "unsupported-format")):
        target = tmp_path / label
        target.write_bytes(payload)
        with pytest.raises(diskstore.StoreError, match=reason):
            diskstore.Store(target, snapshot.sha256)
    with pytest.raises(diskstore.StoreError, match="stale-parent"):
        diskstore.Store(path, registry(201).sha256)
    inline = tmp_path / "inline"
    inline.write_bytes(diskstore.build(snapshot, inline=True)[:-1])
    with pytest.raises(diskstore.StoreError, match="truncated"):
        diskstore.Store(inline, snapshot.sha256)
    database = tmp_path / "store.sqlite"
    diskstore.build_sqlite(database, snapshot)
    entry = snapshot.entries[3]
    assert json.loads(diskstore.sqlite_get(database, bytes.fromhex(entry.code_value))) == entry.to_dict()
    assert diskstore.sqlite_get(database, b"\x01" * 16) is None


def test_extension_runner_and_exact_disclosure(tmp_path, capsys):
    assert extra.main(["--quick", "--allow-dirty", "--output", str(tmp_path)]) == 0
    report = json.loads(Path(json.loads(capsys.readouterr().out)["written"]).read_text("utf-8"))
    assert report["disk"]["interrupted_write_keeps_published_file"] is True
    assert report["disk"]["rejections"]["stale-parent"] == "stale-parent"
    assert {row["layout"] for row in report["disk"]["layouts"]} == {"separated", "inline", "sqlite"}
    rows = {(r["fixture"], r["selection"]): r for r in report["disclosure"]}
    assert report["disclosure"] == extra.disclosure()
    for (fixture, selection), row in rows.items():
        status = row["status_uniform_prior"]
        # A full view shows every row typed, so the pattern separates nothing.
        if selection == "FULL":
            assert status["classes"] == 1 and status["information_bits"] == 0
        assert status["information_bits"] <= status["prior_entropy_bits"] + 1e-9
        assert status["best_guess_after"] >= status["best_guess_before"]
        assert row["membership_uniform_prior"]["information_bits"] <= status["information_bits"] + 1e-9
        assert rows[(fixture, "all columns")]["status_uniform_prior"]["information_bits"] >= (
            status["information_bits"] - 1e-9)


def _bundle(tmp_path, case):
    replay = _replay()
    artifacts = replay.reproduce(ROOT / "examples/case_portfolios" / case)
    root = tmp_path / case
    for name, data in artifacts.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(data)
    document = manifest.from_receipt(json.loads(artifacts["receipt.json"]),
                                     json.loads(artifacts["portfolio.json"]))
    return root, document


@pytest.mark.parametrize("case", ["workshop", "archive", "seedbank"])
def test_manifest_verifies_a_complete_bundle(tmp_path, case):
    root, document = _bundle(tmp_path, case)
    payload = manifest.canonical(document)
    report = manifest.verify(root, payload)
    assert report["files"] == len(document["sha256"]) and report["pinned"] is False
    assert report["citation"][document["columns"][0]["label"]] == "verified"
    import hashlib
    assert manifest.verify(root, payload, expected_sha256=hashlib.sha256(payload).hexdigest())["pinned"]
    with pytest.raises(manifest.ManifestError, match="manifest-pin-mismatch"):
        manifest.verify(root, payload, expected_sha256="0" * 64)


def test_manifest_failure_vectors(tmp_path):
    root, document = _bundle(tmp_path, "workshop")

    def refuse(code, change=None, payload=None, prepare=None):
        candidate = json.loads(json.dumps(document))
        if change:
            change(candidate)
        if prepare:
            prepare()
        with pytest.raises(manifest.ManifestError) as caught:
            manifest.verify(root, manifest.canonical(candidate) if payload is None else payload)
        assert caught.value.code == code, code

    first = sorted(document["sha256"])[0]
    refuse("manifest-too-large", payload=b" " * (manifest.MAX_MANIFEST_BYTES + 1))
    refuse("not-json", payload=b"{")
    refuse("not-json", payload=b'{"title":NaN}')
    refuse("not-json", payload=json.dumps({**document, "title": "\ud800"}).encode())
    refuse("duplicate-key", payload=b'{"format":1,"format":2}')
    refuse("not-canonical", payload=json.dumps(document, indent=1).encode())
    refuse("schema", lambda m: m.update(format="callsigner-evidence-manifest-v2"))
    refuse("schema", lambda m: m["sha256"].update({"../outside.txt": "0" * 64}))
    refuse("schema", lambda m: m["sha256"].update({"/etc/hosts": "0" * 64}))
    refuse("schema", lambda m: m["sha256"].update({"a/./b": "0" * 64}))
    refuse("schema", lambda m: m["sha256"].update({"directory/": "0" * 64}))
    refuse("schema", lambda m: m["sha256"].update({"extra.txt\n": "0" * 64}))
    refuse("schema", lambda m: m["sha256"].update({f"extra/{i}.txt": "0" * 64 for i in range(70)}))
    refuse("lists-itself", lambda m: m["sha256"].update({manifest.NAME: "0" * 64}))
    refuse("inconsistent-inputs", lambda m: m["inputs"].update(columns=2))
    refuse("inconsistent-inputs", lambda m: m["columns"][1].update(label=m["columns"][0]["label"]))
    refuse("invalid-evaluation-time", lambda m: m.update(at="2026-02-30T00:00:00Z"))
    refuse("snapshot-not-fresh", lambda m: m.update(at="2030-01-01T00:00:00Z"))
    refuse("missing-file", lambda m: m["sha256"].update({"absent.txt": "0" * 64}))
    refuse("digest-mismatch", lambda m: m["sha256"].update({first: "0" * 64}))
    refuse("document-not-pinned", lambda m: m["citation"]["cited"].update(sha256="0" * 64))
    refuse("snapshot-pin-mismatch", lambda m: m["columns"][0].update(registry_sha256="0" * 64))
    refuse("snapshot-pin-mismatch",
           lambda m: m["columns"][1].update(graph=m["columns"][0]["graph"]))
    refuse("scope-mismatch", lambda m: m["scope"].update(namespace="elsewhere"))

    def link():
        (root / "link.txt").symlink_to(root / first)

    refuse("symlink", lambda m: m["sha256"].update({"link.txt": document["sha256"][first]}),
           prepare=link)
    certificate = root / "documents/certificate.md"
    certificate.write_bytes(certificate.read_bytes() + b" ")
    refuse("digest-mismatch")
    certificate.write_bytes(b" " * (manifest.MAX_DOCUMENT_BYTES + 1))
    refuse("file-too-large")


def test_ed25519_matches_rfc_8032_vectors():
    cases = [
        ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
         "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "",
         "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
         "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
        ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
         "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", "72",
         "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
         "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
    ]
    for secret, public, message, signature in cases:
        secret, message = bytes.fromhex(secret), bytes.fromhex(message)
        assert ed25519.public_key(secret).hex() == public
        assert ed25519.sign(secret, message).hex() == signature
        assert ed25519.verify(bytes.fromhex(public), message, bytes.fromhex(signature))
        assert not ed25519.verify(bytes.fromhex(public), message + b"x", bytes.fromhex(signature))
        tampered = bytearray(bytes.fromhex(signature))
        tampered[40] ^= 1
        assert not ed25519.verify(bytes.fromhex(public), message, bytes(tampered))
    assert not ed25519.verify(b"\x00" * 31, b"", b"\x00" * 64)
    assert not ed25519.verify(bytes.fromhex(cases[0][1]), b"", b"\xff" * 64)


@pytest.mark.parametrize("field", ["namespace", "key_id"])
@pytest.mark.parametrize("value", [{}, [], None, False, 1])
def test_signed_statement_rejects_non_string_identifiers(field, value):
    recipient = statement.Recipient({"sample": {}})
    digests = {"registry_sha256": "a" * 64, "graph_sha256": "b" * 64,
               "evidence_manifest_sha256": "c" * 64}
    document = {
        "format": statement.FORMAT, "namespace": "sample", "key_id": "unknown",
        "sequence": 1, "issued": "2026-01-01T00:00:00Z", "expires": "2027-01-01T00:00:00Z",
        **digests,
    }
    now = datetime(2026, 6, 1, tzinfo=timezone.utc)
    with pytest.raises(statement.Rejected) as refusal:
        recipient.accept({**document, field: value}, "", now=now, **digests)
    assert refusal.value.code == "malformed"
    assert recipient.highest == {}
    assert recipient.anchors == {"sample": {}}
    with pytest.raises(statement.Rejected, match="^key-not-authorized-for-namespace$"):
        recipient.accept(document, "", now=now, **digests)


def test_signed_statement_vectors_replay_and_stay_in_step_with_the_generator(capsys):
    assert vectors.main(["--check"]) == 0
    capsys.readouterr()
    data = json.loads(vectors.TARGET.read_text(encoding="utf-8"))
    expected = [step["expected"] for step in data["steps"]]
    assert vectors.replay(data) == expected
    assert {"accepted", "rollback", "key-not-authorized-for-namespace", "bad-signature",
            "digest-mismatch", "expired", "not-yet-valid", "evidence-mismatch",
            "retired-key"} == set(expected)
    # A refused statement leaves the recipient's rollback state unchanged.
    recipient = statement.Recipient(data["anchors"])
    first = data["steps"][0]
    with pytest.raises(statement.Rejected, match="malformed"):
        recipient.accept({**first["statement"], "surprise": 1}, first["signature"],
                         now=vectors.datetime(2026, 11, 25, tzinfo=vectors.timezone.utc),
                         **data["recomputed"])
    assert recipient.highest == {}
    # The publisher's signing key is unrelated to the fixture's derivation seed.
    harbor = json.loads((ROOT / "examples/project/codes.json").read_text(encoding="utf-8"))
    assert all(harbor["public_seed_hex"] not in json.dumps(step) for step in data["steps"])


@pytest.fixture
def signing_rollover():
    namespace = "rollover-test"
    keys = {role: vectors._key(f"rollover test {role}") for role in ("current", "successor")}
    _, public, identifier = keys["current"]
    recipient = statement.Recipient({namespace: {identifier: public}})
    now = vectors.datetime(2026, 11, 25, tzinfo=vectors.timezone.utc)
    digests = {
        "registry_sha256": "1" * 64,
        "graph_sha256": "2" * 64,
        "evidence_manifest_sha256": "3" * 64,
    }

    def accept(role, sequence, **changes):
        secret, _, signer_id = keys[role]
        body = {
            "format": statement.FORMAT,
            "namespace": namespace,
            "sequence": sequence,
            "issued": "2026-11-24T00:00:00Z",
            "expires": "2026-12-24T00:00:00Z",
            "key_id": signer_id,
            **digests,
            **changes,
        }
        return recipient.accept(body, statement.sign(secret, body), now=now, **digests)

    def next_key(role, sequence):
        _, public, identifier = keys[role]
        return {"key_id": identifier, "public": public, "from_sequence": sequence}

    return recipient, accept, next_key


@pytest.mark.parametrize(("role", "from_sequence"), [("successor", 11), ("current", 12)])
def test_signed_rollover_refusal_leaves_recipient_state_unchanged(
    signing_rollover, role, from_sequence
):
    recipient, accept, next_key = signing_rollover
    accept("current", 10)
    original_anchors = deepcopy(recipient.anchors)
    original_highest = recipient.highest.copy()

    with pytest.raises(statement.Rejected, match="^malformed$"):
        accept("current", 11, next_key=next_key(role, from_sequence))

    assert recipient.anchors == original_anchors
    assert recipient.highest == original_highest
    assert accept("current", 11)["sequence"] == 11


@pytest.mark.parametrize(
    "public", ["z" * 64, "a" * 62, "a" * 66, "A" * 64],
    ids=["non-hex", "too-short", "too-long", "uppercase"],
)
def test_signed_rollover_rejects_malformed_successor_public_key(signing_rollover, public):
    recipient, accept, next_key = signing_rollover
    accept("current", 10)
    original_anchors = deepcopy(recipient.anchors)
    original_highest = recipient.highest.copy()

    with pytest.raises(statement.Rejected, match="^malformed$"):
        accept("current", 11, next_key={**next_key("successor", 12), "public": public})

    assert recipient.anchors == original_anchors
    assert recipient.highest == original_highest
    assert accept("current", 11, next_key=next_key("successor", 12))["sequence"] == 11


def test_signed_rollover_activates_the_successor_at_the_handover(signing_rollover):
    recipient, accept, next_key = signing_rollover
    accept("current", 10, next_key=next_key("successor", 13))
    original_anchors = deepcopy(recipient.anchors)
    original_highest = recipient.highest.copy()

    with pytest.raises(statement.Rejected, match="^key-not-yet-active$"):
        accept("successor", 11)

    assert recipient.anchors == original_anchors
    assert recipient.highest == original_highest
    assert accept("current", 12)["sequence"] == 12
    with pytest.raises(statement.Rejected, match="^retired-key$"):
        accept("current", 13)
    assert accept("successor", 13)["sequence"] == 13
