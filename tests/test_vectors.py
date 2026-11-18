"""Committed known answers checked against both implementation and oracle."""

from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path
import subprocess
import sys
import unittest
from uuid import UUID

from callsigner import codec

ROOT = Path(__file__).resolve().parents[1]


class DeterministicVectors(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads((ROOT / "vectors" / "codec-v1.json").read_text(encoding="utf-8"))

    def test_fixture_has_public_complete_contexts(self):
        self.assertEqual(self.fixture["format"], "callsigner-codec-vectors")
        self.assertEqual(self.fixture["version"], 1)
        self.assertIn("PUBLIC TEST SEEDS", self.fixture["warning"])
        self.assertEqual(len(self.fixture["cases"]), 5)
        self.assertEqual(len({case["name"] for case in self.fixture["cases"]}), 5)
        self.assertGreater(len({case["namespace"] for case in self.fixture["cases"]}), 1)
        self.assertGreater(len({case["epoch"] for case in self.fixture["cases"]}), 1)
        self.assertGreater(len({case["seed_hex"] for case in self.fixture["cases"]}), 1)

    def test_exact_derivation_bytes_and_envelopes(self):
        for case in self.fixture["cases"]:
            with self.subTest(case=case["name"]):
                seed = bytes.fromhex(case["seed_hex"])
                namespace = case["namespace"]
                epoch = case["epoch"]
                identity = case["canonical_id"]
                namespace_bytes = namespace.encode("ascii")
                message = (b"CallSigner\x00\x4d\x30\x00derive\x00" + len(namespace_bytes).to_bytes(1, "big")
                           + namespace_bytes + epoch.to_bytes(4, "big") + UUID(identity).bytes)
                self.assertEqual(message.hex(), case["message_hex"])
                digest = hmac.new(seed, message, hashlib.sha256).digest()
                self.assertEqual(digest.hex(), case["hmac_sha256_hex"])
                self.assertEqual(digest[:16].hex(), case["value_hex"])
                self.assertEqual(codec.derive_value(seed, identity, namespace=namespace, epoch=epoch), digest[:16])
                self.assertEqual(set(case["codes"]), {"v", "b", "e"})
                for surface, expected in case["codes"].items():
                    with self.subTest(surface=surface):
                        actual = codec.derive(seed, identity, namespace=namespace, epoch=epoch, surface=surface)
                        self.assertEqual(actual, expected)
                        self.assertEqual(actual.split(":")[4], case["payloads"][surface])
                        self.assertEqual(codec.decode(expected).value.hex(), case["value_hex"])
                        self.assertTrue(codec.verify(seed, identity, expected, namespace=namespace, epoch=epoch))

    def test_fixture_matches_separate_oracle_without_source_mutation(self):
        before = (ROOT / "vectors" / "codec-v1.json").read_bytes()
        process = subprocess.run(
            [sys.executable, "-B", str(ROOT / "scripts" / "generate_vectors.py"), "--check"],
            cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertEqual((ROOT / "vectors" / "codec-v1.json").read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
