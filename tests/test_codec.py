"""Primitive known answers and adversarial canonical-format tests."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from enum import Enum
import random
import unittest
from unittest.mock import patch
from uuid import UUID

from callsigner import codec
from callsigner.errors import CallSignerError, ChecksumError, CodeFormatError

SEED = bytes(range(32))  # Public test seed only.
IDENTITY = "01890f3e-2a10-7cc0-98c4-dc0c0c07398f"
VALUE = bytes.fromhex("00112233445566778899aabbccddeeff")


class PrimitiveKnownAnswers(unittest.TestCase):
    def test_rfc4231_hmac_sha256_test_case_one(self):
        # RFC 4231 `4.2, HMAC-SHA-256. This covers the primitive actually used.
        self.assertEqual(
            codec._hmac_sha256(b"\x0b" * 20, b"Hi There").hex(),
            "b0344c61d8db38535ca8afceaf0bf12b881dc200c9833da726e9376c2e32cff7",
        )

    def test_bip350_empty_data_checksum(self):
        # BIP350's A1LQFN3A/a1lqfn3a valid checksum vector.
        self.assertEqual(codec._bech32m_checksum("a", []), "lqfn3a")
        values = [codec.BECH32_ALPHABET.index(char) for char in "lqfn3a"]
        self.assertEqual(codec._polymod(codec._hrp_expand("a") + values), codec.BECH32M_CONSTANT)

    def test_published_proquint_ipv4_example(self):
        value = bytes((127, 0, 0, 1)) * 4
        code = codec.encode(value, namespace="test", epoch=1, surface="v")
        self.assertEqual(code.split(":")[4], "-".join(("lusab", "babad") * 4))
        self.assertEqual(codec.decode(code).value, value)

    def test_exact_one_value_payloads_and_padding(self):
        value = (1).to_bytes(16, "big")
        expected = {
            "v": "-".join(["babab"] * 7 + ["babad"]),
            "b": "y" * 25 + "r",
            "e": "🐝" * 31 + "🐢",
        }
        for surface, payload in expected.items():
            with self.subTest(surface=surface):
                self.assertEqual(codec.encode(value, namespace="a", epoch=1, surface=surface).split(":")[4], payload)

    def test_all_65536_proquint_words_are_distinct_and_reversible(self):
        words = set()
        for value in range(65536):
            word = codec._encode_quintet(value)
            self.assertEqual(codec._decode_quintet(word), value)
            words.add(word)
        self.assertEqual(len(words), 65536)
        self.assertEqual(codec._encode_quintet(0), "babab")
        self.assertEqual(codec._encode_quintet(65535), "zuzuz")


class ExplicitContextValidation(unittest.TestCase):
    def test_namespace_boundaries_and_rejections(self):
        for value in ("a", "a" * 32, "a-09"):
            self.assertEqual(codec.validate_namespace(value), value)
        for value in (None, 1, "", "a" * 33, "A", "0a", " a", "a ", "a\n", "a_b", "а", "a:b"):
            with self.subTest(value=value), self.assertRaises(CodeFormatError):
                codec.validate_namespace(value)

    def test_epoch_boundaries_and_exact_integer_type(self):
        self.assertEqual(codec.validate_epoch(1), 1)
        self.assertEqual(codec.validate_epoch(4294967295), 4294967295)
        for value in (0, -1, 4294967296, True, False, 1.0, "1", None):
            with self.subTest(value=value), self.assertRaises(CodeFormatError):
                codec.validate_epoch(value)

    def test_uuid7_has_one_representation_and_correct_variant(self):
        self.assertEqual(codec.validate_identity(IDENTITY), UUID(IDENTITY))
        for value in (
            IDENTITY.upper(), "{" + IDENTITY + "}", IDENTITY.replace("-", ""),
            IDENTITY.replace("7cc0", "4cc0"), IDENTITY.replace("98c4", "58c4"),
            UUID(IDENTITY), "00000000-0000-0000-0000-000000000000", None,
        ):
            with self.subTest(value=value), self.assertRaises(CallSignerError):
                codec.validate_identity(value)

    def test_seed_and_value_shapes_are_strict(self):
        for seed in (b"", b"a" * 31, b"a" * 33, bytearray(SEED), "00" * 32, None):
            with self.subTest(seed_type=type(seed).__name__), self.assertRaises(CallSignerError):
                codec.derive_value(seed, IDENTITY, namespace="a", epoch=1)
        for value in (b"", bytes(15), bytes(17), bytes(16), b"\xff" * 16, bytearray(VALUE), None):
            with self.subTest(value_type=type(value).__name__), self.assertRaises(CodeFormatError):
                codec.encode(value, namespace="a", epoch=1, surface="v")

    def test_reserved_derivation_fails_without_retry(self):
        for digest in (bytes(32), b"\xff" * 32):
            with patch("callsigner.codec._hmac_sha256", return_value=digest) as primitive:
                with self.assertRaises(CodeFormatError):
                    codec.derive_value(SEED, IDENTITY, namespace="a", epoch=1)
                primitive.assert_called_once()

    def test_code_is_immutable_and_cannot_hold_invalid_context(self):
        code = codec.Code("a", 1, "v", VALUE)
        with self.assertRaises(FrozenInstanceError):
            code.epoch = 2
        with self.assertRaises(CodeFormatError):
            codec.Code("a", True, "v", VALUE)
        with self.assertRaises(CodeFormatError):
            codec.Code("a", 1, "unknown", VALUE)
        with self.assertRaises(CodeFormatError):
            codec.Code("a", 1, "v", bytes(16))

    def test_string_enums_serialize_as_their_canonical_text(self):
        class Context(str, Enum):
            NAMESPACE = "a"
            SURFACE = "b"
            IDENTITY = IDENTITY

        expected = codec.encode(VALUE, namespace="a", epoch=1, surface="b")
        encoded = codec.encode(VALUE, namespace=Context.NAMESPACE, epoch=1, surface=Context.SURFACE)
        self.assertEqual(encoded, expected)
        parsed = codec.Code(Context.NAMESPACE, 1, Context.SURFACE, VALUE)
        self.assertIs(type(parsed.namespace), str)
        self.assertIs(type(parsed.surface), str)

        derived = codec.derive(SEED, Context.IDENTITY, namespace=Context.NAMESPACE, epoch=1,
                               surface=Context.SURFACE)
        self.assertEqual(derived, codec.derive(SEED, IDENTITY, namespace="a", epoch=1, surface="b"))
        self.assertTrue(codec.verify(SEED, Context.IDENTITY, derived, namespace=Context.NAMESPACE,
                                     epoch=1))


class CanonicalEnvelopes(unittest.TestCase):
    def setUp(self):
        self.valid = {surface: codec.encode(VALUE, namespace="cogsec", epoch=7, surface=surface)
                      for surface in ("v", "b", "e")}

    def assert_invalid(self, text):
        with self.assertRaises(CodeFormatError):
            codec.decode(text)

    def test_surface_lengths_and_roundtrip(self):
        for surface, code in self.valid.items():
            with self.subTest(surface=surface):
                fields = code.split(":")
                self.assertEqual(len(fields), 6)
                self.assertEqual(len(fields[4]), {"v": 47, "b": 26, "e": 32}[surface])
                self.assertEqual(len(fields[5]), 6)
                self.assertLessEqual(len(code), 256)
                self.assertLessEqual(len(code.encode("utf-8")), 512)
                parsed = codec.decode(code)
                self.assertEqual(parsed, codec.Code("cogsec", 7, surface, VALUE))
                self.assertIs(type(parsed.namespace), str)
                self.assertIs(type(parsed.epoch), int)
                self.assertIs(type(parsed.surface), str)
                self.assertIs(type(parsed.value), bytes)
                with self.assertRaises(FrozenInstanceError):
                    parsed.epoch = 8
                self.assertEqual(codec.encode(parsed.value, namespace=parsed.namespace, epoch=parsed.epoch,
                                              surface=parsed.surface), code)

    def test_deterministic_public_corpus_and_context_extremes(self):
        random_source = random.Random(892337)
        values = [random_source.getrandbits(128).to_bytes(16, "big") for _ in range(128)]
        values.extend((1 << bit).to_bytes(16, "big") for bit in range(128))
        for epoch, namespace in ((1, "a"), (4294967295, "a" * 32)):
            for value in values:
                for surface in ("v", "b", "e"):
                    encoded = codec.encode(value, namespace=namespace, epoch=epoch, surface=surface)
                    self.assertEqual(codec.decode(encoded).value, value)

    def test_fields_and_metadata_are_bound(self):
        for surface, code in self.valid.items():
            with self.subTest(surface=surface):
                for before, after in (("cs1:", "cs2:"), (":cogsec:", ":mesh:"), (":7:", ":8:")):
                    self.assert_invalid(code.replace(before, after, 1))
                replacement = codec.BECH32_ALPHABET[(codec.BECH32_ALPHABET.index(code[-1]) + 1) % 32]
                with self.assertRaises(ChecksumError):
                    codec.decode(code[:-1] + replacement)

    def test_checksum_depends_on_surface(self):
        self.assertEqual(len({code.rsplit(":", 1)[1] for code in self.valid.values()}), 3)
        for source, target in (("v", "b"), ("b", "e"), ("e", "v")):
            fields = self.valid[target].split(":")
            fields[-1] = self.valid[source].rsplit(":", 1)[1]
            self.assert_invalid(":".join(fields))

    def test_no_case_whitespace_unicode_or_epoch_aliases(self):
        code = self.valid["v"]
        invalid = (
            code.upper(), " " + code, code + " ", code + "\n", code + "\x00", code + ":extra",
            code.replace(":7:", ":07:"), code.replace(":7:", ":+7:"),
            code.replace(":7:", ":７:"), code.replace(":7:", ":0:"),
            code.replace(":7:", ":4294967296:"), code.replace("cogsec", "cоgsec"),
            code.replace(":v:", ":V:"), code.replace(":v:", ":q:"),
            code.rsplit(":", 1)[0], code[:-6] + "ABCDEF", code[:-6] + "aaaaa!",
        )
        for text in invalid:
            with self.subTest(text=text):
                self.assert_invalid(text)

    def test_payload_errors_and_nonzero_base32_padding(self):
        for surface in ("v", "b", "e"):
            fields = self.valid[surface].split(":")
            for bad in (fields[4][:-1], fields[4] + fields[4][-1], "?" + fields[4][1:]):
                altered = fields.copy()
                altered[4] = bad
                self.assert_invalid(":".join(altered))
        fields = self.valid["b"].split(":")
        index = codec.ZBASE32_ALPHABET.index(fields[4][-1])
        self.assertEqual(index & 3, 0)
        for low_bits in (1, 2, 3):
            fields[4] = fields[4][:-1] + codec.ZBASE32_ALPHABET[index | low_bits]
            self.assert_invalid(":".join(fields))
        emoji_fields = self.valid["e"].split(":")
        emoji_fields[4] = emoji_fields[4].replace("🐝", "🐝\ufe0f", 1)
        self.assert_invalid(":".join(emoji_fields))

    def test_reserved_values_are_rejected_even_with_recomputed_checksum(self):
        for value in (bytes(16), b"\xff" * 16):
            for surface in ("v", "b", "e"):
                payload = codec._render(value, surface)
                check = codec._checksum(value, namespace="a", epoch=1, surface=surface)
                self.assert_invalid(f"cs1:a:1:{surface}:{payload}:{check}")

    def test_size_limits_invalid_unicode_and_wrong_types(self):
        for text in ("a" * 257, "😀" * 256, "\ud800", None, b"cs1:a:1:v:", 42):
            with self.subTest(input_type=type(text).__name__):
                self.assert_invalid(text)

    def test_decode_reads_string_subclass_characters_directly(self):
        class Envelope(str):
            def __len__(self):
                raise AssertionError("decode must measure the actual characters")

            def encode(self, *args, **kwargs):
                raise AssertionError("decode must encode the actual characters")

            def split(self, *args, **kwargs):
                raise AssertionError("decode must split the actual characters")

        self.assertEqual(codec.decode(Envelope(self.valid["v"])), codec.decode(self.valid["v"]))
        self.assert_invalid(Envelope("a" * 257))

    def test_encode_surface_is_explicit(self):
        for surface in ("proquint", "z-base-32", "emoji", "V", "", None, ["v"]):
            with self.subTest(surface=surface), self.assertRaises(CodeFormatError):
                codec.encode(VALUE, namespace="a", epoch=1, surface=surface)


class DerivationVerification(unittest.TestCase):
    def test_message_boundaries_network_byte_order_and_truncation(self):
        digest = bytes(range(32))
        with patch("callsigner.codec._hmac_sha256", return_value=digest) as primitive:
            result = codec.derive_value(SEED, IDENTITY, namespace="mesh", epoch=0x01020304)
        expected = (b"CallSigner\x00\x4d\x30\x00derive\x00\x04mesh\x01\x02\x03\x04" + UUID(IDENTITY).bytes)
        primitive.assert_called_once_with(SEED, expected)
        self.assertEqual(result, digest[:16])

    def test_correct_seed_and_context_verify_all_surfaces(self):
        for surface in ("v", "b", "e"):
            code = codec.derive(SEED, IDENTITY, namespace="cogsec", epoch=7, surface=surface)
            self.assertTrue(codec.verify(SEED, IDENTITY, code, namespace="cogsec", epoch=7))
            self.assertFalse(codec.verify(SEED, IDENTITY, code, namespace="mesh", epoch=7))
            self.assertFalse(codec.verify(SEED, IDENTITY, code, namespace="cogsec", epoch=8))
            self.assertFalse(codec.verify(bytes(reversed(range(32))), IDENTITY, code, namespace="cogsec", epoch=7))
            other = "01890f3e-2a10-7cc0-98c4-dc0c0c07398e"
            self.assertFalse(codec.verify(SEED, other, code, namespace="cogsec", epoch=7))

    def test_untrusted_code_fails_but_invalid_trusted_parameters_raise(self):
        for code in (None, "malformed", self.valid_code() + " "):
            self.assertFalse(codec.verify(SEED, IDENTITY, code, namespace="cogsec", epoch=7))
        with self.assertRaises(CallSignerError):
            codec.verify(b"bad", IDENTITY, "malformed", namespace="cogsec", epoch=7)
        with self.assertRaises(CallSignerError):
            codec.verify(SEED, IDENTITY, "malformed", namespace="Bad", epoch=7)
        with self.assertRaises(CallSignerError):
            codec.verify(SEED, IDENTITY, "malformed", namespace="cogsec", epoch=True)

    def test_verification_uses_constant_time_value_comparison(self):
        code = self.valid_code()
        original = codec.hmac.compare_digest
        with patch("callsigner.codec.hmac.compare_digest", wraps=original) as comparison:
            self.assertTrue(codec.verify(SEED, IDENTITY, code, namespace="cogsec", epoch=7))
        self.assertTrue(any(type(call.args[0]) is bytes and type(call.args[1]) is bytes
                            for call in comparison.call_args_list))

    @staticmethod
    def valid_code():
        return codec.derive(SEED, IDENTITY, namespace="cogsec", epoch=7)


if __name__ == "__main__":
    unittest.main()
