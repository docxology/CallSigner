"""The table-driven codec paths agree with symbol-by-symbol definitions.

The codec renders, parses, and checksums through lookup tables. Each test here
restates the operation one symbol at a time, from the public alphabets alone,
and requires the shipped path to agree on accepted and on rejected input.
"""

from __future__ import annotations

from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from callsigner import codec  # noqa: E402
from callsigner.errors import CodeFormatError  # noqa: E402
from experiments.lookup import reference_codec  # noqa: E402

SURFACES = ("v", "b", "e")
CONTEXTS = (("a", 1), ("harbor", 3), ("z" * 32, codec.MAX_EPOCH), ("n-9", 10), ("ab", 4294967))


def sample_values(count: int, seed: int) -> list[bytes]:
    generator = random.Random(seed)
    edges = [
        bytes(15) + b"\x01", b"\xff" * 15 + b"\xfe", b"\x80" + bytes(15), bytes(range(16)),
        b"\x00\x01" * 8, b"\xaa" * 16, b"\x55" * 16,
    ]
    return edges + [generator.randbytes(16) for _ in range(count)]


def reference_render(value: bytes, surface: str) -> str:
    return reference_codec.render_payload(value, surface)


def reference_checksum(value: bytes, namespace: str, epoch: int, surface: str) -> str:
    return reference_codec.checksum(value, namespace, epoch, surface)


def outcome(function, text):
    """The parsed code, or the exact error class and message."""
    try:
        return function(text)
    except CodeFormatError as error:
        return type(error), str(error)


class TableConstructionTests(unittest.TestCase):
    def test_every_table_is_a_bijection_over_its_symbol_groups(self):
        for table, values, size in (
            (codec._PROQUINT_PAIRS, codec._PROQUINT_PAIR_VALUES, 64),
            (codec._ZBASE32_PAIRS, codec._ZBASE32_PAIR_VALUES, 1024),
            (codec._EMOJI16_BYTES, codec._EMOJI16_BYTE_VALUES, 256),
        ):
            self.assertEqual(len(table), size)
            self.assertEqual(len(set(table)), size)
            self.assertEqual([values[entry] for entry in table], list(range(size)))

    def test_every_alphabet_symbol_is_one_code_point(self):
        # Slicing a payload two code points at a time relies on this.
        for alphabet in (codec.CONSONANTS, codec.VOWELS, codec.ZBASE32_ALPHABET,
                         codec.BECH32_ALPHABET, codec.EMOJI16_ALPHABET):
            self.assertTrue(all(len(symbol) == 1 for symbol in alphabet))
            self.assertEqual(len(set(alphabet)), len(alphabet))

    def test_pair_fold_equals_two_single_steps(self):
        generator = random.Random(20261125)
        self.assertEqual(len(codec._POLYMOD_FOLD_PAIR), 1024)
        # Every table entry, each with the extreme and several random low halves.
        for high in range(1024):
            lows = [0, 1, (1 << 20) - 1] + [generator.randrange(1 << 20) for _ in range(5)]
            for low in lows:
                state = high << 20 | low
                first, second = generator.randrange(32), generator.randrange(32)
                paired = (((state & 0xFFFFF) << 10) ^ (first << 5 | second)
                          ^ codec._POLYMOD_FOLD_PAIR[state >> 20])
                self.assertEqual(paired, codec._polymod([first, second], state))
        for first in range(32):
            for second in range(32):
                state = generator.randrange(1 << 30)
                paired = (((state & 0xFFFFF) << 10) ^ (first << 5 | second)
                          ^ codec._POLYMOD_FOLD_PAIR[state >> 20])
                self.assertEqual(paired, codec._polymod([first, second], state))

    def test_polymod_continues_from_a_prefix_state(self):
        generator = random.Random(7)
        for _ in range(200):
            symbols = [generator.randrange(32) for _ in range(generator.randrange(1, 60))]
            cut = generator.randrange(len(symbols) + 1)
            self.assertEqual(
                codec._polymod(symbols[cut:], codec._polymod(symbols[:cut])), codec._polymod(symbols))


class AgreementTests(unittest.TestCase):
    def test_render_and_parse_agree_with_the_symbol_walk(self):
        for value in sample_values(3000, 1):
            for surface in SURFACES:
                payload = reference_render(value, surface)
                self.assertEqual(codec._render(value, surface), payload)
                self.assertEqual(codec._unrender(payload, surface), value)

    def test_checksum_agrees_with_the_reference_in_every_context(self):
        for namespace, epoch in CONTEXTS:
            for surface in SURFACES:
                for value in sample_values(300, epoch):
                    self.assertEqual(
                        codec._checksum(value, namespace=namespace, epoch=epoch, surface=surface),
                        reference_checksum(value, namespace, epoch, surface))

    def test_prefix_cache_eviction_does_not_change_a_checksum(self):
        value = bytes(range(1, 17))
        before = codec._checksum(value, namespace="first", epoch=1, surface="v")
        capacity = codec._prefix_state.cache_info().maxsize
        for epoch in range(2, capacity + 50):
            codec._checksum(value, namespace="other", epoch=epoch, surface="b")
        self.assertEqual(codec._checksum(value, namespace="first", epoch=1, surface="v"), before)
        self.assertLessEqual(codec._prefix_state.cache_info().currsize, capacity)


class ReferenceDefinitionTests(unittest.TestCase):
    """The symbol-by-symbol definitions stay usable as the comparison."""

    def test_bit_stream_conversion_inverts_and_agrees_with_the_zbase32_parse(self):
        for value in sample_values(300, 3):
            symbols = codec._convert_bits(value, 8, 5, pad=True)
            self.assertEqual(len(symbols), 26)
            self.assertEqual(bytes(codec._convert_bits(symbols, 5, 8, pad=False)), value)
            payload = "".join(codec.ZBASE32_ALPHABET[symbol] for symbol in symbols)
            self.assertEqual(codec._unrender(payload, "b"), value)

    def test_bit_stream_conversion_rejects_bad_symbols_and_padding(self):
        for symbols in ([32], [-1], [True], [1.0]):
            with self.assertRaisesRegex(CodeFormatError, "invalid bit-stream symbol"):
                codec._convert_bits(symbols, 5, 8, pad=False)
        with self.assertRaisesRegex(CodeFormatError, "noncanonical base32 padding"):
            codec._convert_bits([0, 1], 5, 8, pad=False)
        with self.assertRaisesRegex(CodeFormatError, "noncanonical base32 padding"):
            codec._convert_bits([0] * 3, 5, 8, pad=False)

    def test_proquint_word_helpers_reject_out_of_range_input(self):
        for word in (-1, 65536, True, "0"):
            with self.assertRaisesRegex(CodeFormatError, "unsigned 16-bit"):
                codec._encode_quintet(word)
        for word in ("baba", "bababa", b"babab", "bAbab", "aabab", "babaa", "ba-ab"):
            with self.assertRaisesRegex(CodeFormatError, "canonical CVCVC"):
                codec._decode_quintet(word)


HOSTILE = (
    "", " ", "-", ":", "_", "0", "1", "A", "B", "Z", "a", "e", "l", "v", "y", "q",
    "\t", "\n", "\x00", "é", "́", "‍", "️", "🐝", "🐢", "😀", "ｂ", "bb", "🐝🐝",
)


class RejectionTests(unittest.TestCase):
    """Any single-position edit either fails or is the one canonical spelling."""

    def assert_exact_or_rejected(self, text: str) -> None:
        try:
            parsed = codec.decode(text)
        except CodeFormatError:
            return
        self.assertEqual(
            codec.encode(parsed.value, namespace=parsed.namespace, epoch=parsed.epoch,
                         surface=parsed.surface), text)

    def test_payload_edits_never_produce_a_second_spelling(self):
        value = bytes.fromhex("0123456789abcdeffedcba9876543210")
        for surface in SURFACES:
            head = f"cs1:harbor:3:{surface}:"
            payload = codec._render(value, surface)
            for position in range(len(payload) + 1):
                for symbol in HOSTILE:
                    for width in (0, 1):
                        edited = payload[:position] + symbol + payload[position + width:]
                        if edited == payload:
                            continue
                        try:
                            other = codec._unrender(edited, surface)
                        except CodeFormatError:
                            pass
                        else:
                            # A parse that succeeds is the one spelling of another value.
                            self.assertEqual(reference_render(other, surface), edited)
                            self.assertNotEqual(other, value)
                        check = codec._checksum(value, namespace="harbor", epoch=3, surface=surface)
                        self.assert_exact_or_rejected(f"{head}{edited}:{check}")

    def test_same_alphabet_substitutions_change_the_value_and_fail_the_checksum(self):
        value = bytes.fromhex("0123456789abcdeffedcba9876543210")
        alphabets = {"v": codec.CONSONANTS + codec.VOWELS, "b": codec.ZBASE32_ALPHABET,
                     "e": "".join(codec.EMOJI16_ALPHABET)}
        for surface in SURFACES:
            code = codec.encode(value, namespace="harbor", epoch=3, surface=surface)
            fields = code.split(":")
            payload = fields[4]
            for position, original in enumerate(payload):
                for symbol in alphabets[surface]:
                    if symbol == original:
                        continue
                    fields[4] = payload[:position] + symbol + payload[position + 1:]
                    with self.assertRaises(CodeFormatError):
                        codec.decode(":".join(fields))

    def test_whole_envelope_edits_have_the_reference_outcome(self):
        """Same result, or the same error class and message, as the symbol walk."""
        generator = random.Random(11)
        compared = 0
        for surface in SURFACES:
            for value in sample_values(12, 5):
                code = codec.encode(value, namespace="harbor", epoch=3, surface=surface)
                self.assertEqual(outcome(codec.decode, code), outcome(reference_codec.decode, code))
                for position in range(len(code) + 1):
                    for symbol in generator.sample(HOSTILE, 6):
                        for width in (0, 1):
                            edited = code[:position] + symbol + code[position + width:]
                            self.assertEqual(
                                outcome(codec.decode, edited), outcome(reference_codec.decode, edited),
                                msg=repr(edited))
                            compared += 1
        for text in ("", "cs1", "cs1:::::", "cs2:a:1:v:x:qqqqqq", "cs1:a:01:v:x:qqqqqq",
                     "cs1:a:1:x:x:qqqqqq", "cs1:a:1:b:" + "y" * 26 + ":qqqqqq",
                     "cs1:a:1:b:" + "9" * 26 + ":qqqqqq", "cs1:a:1:e:" + "🐝" * 32 + ":qqqqqq",
                     "cs1:a:1:e:" + "💡" * 32 + ":qqqqqq", "\ud800", "x" * 257, "é" * 256, None, b"cs1"):
            self.assertEqual(outcome(codec.decode, text), outcome(reference_codec.decode, text))
        self.assertGreater(compared, 20000)

    def test_proquint_word_boundaries_are_fixed(self):
        # Eight words and 47 characters, but the hyphens are in the wrong places.
        shifted = "baba-bababb-babab-babab-babab-babab-babab-babad"
        self.assertEqual(len(shifted), 47)
        self.assertEqual(len(shifted.split("-")), 8)
        with self.assertRaisesRegex(CodeFormatError, "canonical CVCVC"):
            codec._unrender(shifted, "v")
        with self.assertRaisesRegex(CodeFormatError, "eight quintets"):
            codec._unrender("babab" * 9 + "ba", "v")

    def test_zbase32_padding_bits_must_be_zero(self):
        payload = codec._render(bytes(range(1, 17)), "b")
        final = codec.ZBASE32_ALPHABET.index(payload[-1])
        self.assertEqual(final & 3, 0)
        for padding in (1, 2, 3):
            with self.assertRaisesRegex(CodeFormatError, "noncanonical base32 padding"):
                codec._unrender(payload[:-1] + codec.ZBASE32_ALPHABET[final | padding], "b")

    def test_checksum_field_accepts_only_six_bech32_symbols(self):
        code = codec.encode(bytes(range(1, 17)), namespace="harbor", epoch=3, surface="b")
        head, check = code.rsplit(":", 1)
        for position in range(6):
            for symbol in ("b", "i", "o", "1", "Q", " ", "é", ""):
                with self.assertRaisesRegex(CodeFormatError, "six lowercase Bech32m symbols"):
                    codec.decode(f"{head}:{check[:position]}{symbol}{check[position + 1:]}")


if __name__ == "__main__":
    unittest.main()
