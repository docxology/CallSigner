"""Envelope decoding restated one symbol at a time.

The package parses and checksums an envelope through lookup tables. This module
states the same decoding from the public alphabets alone: one lookup per
symbol, a general bit-stream conversion, a checksum recomputed from the envelope
prefix, and one checksum step per symbol. It is the comparison for the shipped
decoder, in tests for agreement and in the measurement suite for cost. It is
not part of the installed package.
"""

from __future__ import annotations

import hmac

from callsigner import codec
from callsigner.codec import Code
from callsigner.errors import ChecksumError, CodeFormatError

_ZBASE32 = {char: index for index, char in enumerate(codec.ZBASE32_ALPHABET)}
_EMOJI16 = {char: index for index, char in enumerate(codec.EMOJI16_ALPHABET)}


def _word(text: str) -> int:
    if len(text) != 5:
        raise CodeFormatError("proquints must contain canonical CVCVC words")
    try:
        return (
            codec.CONSONANTS.index(text[0]) << 12 | codec.VOWELS.index(text[1]) << 10
            | codec.CONSONANTS.index(text[2]) << 6 | codec.VOWELS.index(text[3]) << 4
            | codec.CONSONANTS.index(text[4])
        )
    except ValueError as error:
        raise CodeFormatError("proquints must contain canonical CVCVC words") from error


def parse_payload(payload: str, surface: str) -> bytes:
    """The 16-byte value spelled by ``payload`` on ``surface``."""
    if surface == "v":
        words = payload.split("-")
        if len(payload) != 47 or len(words) != 8:
            raise CodeFormatError("a proquint payload must contain eight quintets")
        return b"".join(_word(word).to_bytes(2, "big") for word in words)
    if surface == "b":
        if len(payload) != 26:
            raise CodeFormatError("a z-base-32 payload must contain 26 symbols")
        try:
            symbols = [_ZBASE32[char] for char in payload]
        except KeyError as error:
            raise CodeFormatError("invalid z-base-32 symbol") from error
        return bytes(codec._convert_bits(symbols, 5, 8, pad=False))
    if len(payload) != 32:
        raise CodeFormatError("an emoji16-v1 payload must contain 32 code points")
    try:
        nibbles = [_EMOJI16[char] for char in payload]
    except KeyError as error:
        raise CodeFormatError("invalid emoji16-v1 symbol") from error
    return bytes((nibbles[index] << 4) | nibbles[index + 1] for index in range(0, 32, 2))


def render_payload(value: bytes, surface: str) -> str:
    """The one spelling of ``value`` on ``surface``."""
    if surface == "v":
        words = []
        for start in range(0, 16, 2):
            word = value[start] << 8 | value[start + 1]
            words.append(
                codec.CONSONANTS[word >> 12 & 15] + codec.VOWELS[word >> 10 & 3]
                + codec.CONSONANTS[word >> 6 & 15] + codec.VOWELS[word >> 4 & 3]
                + codec.CONSONANTS[word & 15])
        return "-".join(words)
    if surface == "b":
        return "".join(codec.ZBASE32_ALPHABET[symbol]
                       for symbol in codec._convert_bits(value, 8, 5, pad=True))
    return "".join(codec.EMOJI16_ALPHABET[nibble] for byte in value for nibble in (byte >> 4, byte & 15))


def checksum(value: bytes, namespace: str, epoch: int, surface: str) -> str:
    """Six checksum symbols over the envelope prefix and the value."""
    return codec._bech32m_checksum(
        f"cs1:{namespace}:{epoch}:{surface}", codec._convert_bits(value, 8, 5, pad=True))


def decode(code: str) -> Code:
    """Same grammar, order of checks, and result as ``callsigner.codec.decode``."""
    if type(code) is not str:
        code = codec._plain_envelope(code)
    elif len(code) > codec.MAX_CODE_CHARACTERS:
        raise CodeFormatError("code must be a string of at most 256 characters")
    try:
        encoded = code.encode("utf-8")
    except UnicodeEncodeError as error:
        raise CodeFormatError("code must be valid Unicode") from error
    if len(encoded) > codec.MAX_CODE_UTF8_BYTES:
        raise CodeFormatError("code exceeds the 512-byte UTF-8 limit")
    fields = code.split(":")
    if len(fields) != 6:
        raise CodeFormatError("code must have exactly six envelope fields")
    prefix, namespace, epoch_text, surface, payload, supplied = fields
    if prefix != "cs1":
        raise CodeFormatError("unsupported envelope version")
    codec.validate_namespace(namespace)
    if codec._EPOCH_TEXT.fullmatch(epoch_text) is None:
        raise CodeFormatError("epoch must have canonical positive decimal spelling")
    epoch = codec.validate_epoch(int(epoch_text))
    codec._validate_surface(surface)
    if len(supplied) != 6 or any(char not in codec.BECH32_ALPHABET for char in supplied):
        raise CodeFormatError("checksum must contain six lowercase Bech32m symbols")
    value = codec._validate_value(parse_payload(payload, surface))
    if not hmac.compare_digest(supplied, checksum(value, namespace, epoch, surface)):
        raise ChecksumError("checksum mismatch")
    if render_payload(value, surface) != payload:
        raise CodeFormatError("payload is not canonically rendered")
    return Code(namespace, epoch, surface, value)
