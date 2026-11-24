"""Deterministic derivation and canonical, reversible surface rendering.

The checksum detects input errors; it is not a MAC. A derived code is static
and replayable. HMAC verification requires the namespace seed and does not
authenticate a live sender. No registry, clock, storage, or network is consulted.
"""

from __future__ import annotations

from dataclasses import dataclass
import hmac
import re
from typing import Iterable
from uuid import RFC_4122, UUID

from .errors import CallSignerError, ChecksumError, CodeFormatError

# Fixed domain separation for the version 1 derivation.
DERIVATION_DOMAIN = b"CallSigner\x00\x4d\x30\x00derive\x00"
CONSONANTS = "bdfghjklmnprstvz"
VOWELS = "aiou"
ZBASE32_ALPHABET = "ybndrfg8ejkmcpqxot1uwisza345h769"
EMOJI16_ALPHABET = (
    "🐝", "🐢", "🐬", "🦊", "🐙", "🦉", "🌵", "🌻",
    "🍎", "🍋", "🎈", "🎲", "🚀", "⚓", "🔑", "💡",
)
BECH32_ALPHABET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
BECH32M_CONSTANT = 0x2BC830A3
MAX_EPOCH = (1 << 32) - 1
MAX_CODE_CHARACTERS = 256
MAX_CODE_UTF8_BYTES = 512

_NAMESPACE = re.compile(r"[a-z][a-z0-9-]{0,31}", re.ASCII)
_EPOCH_TEXT = re.compile(r"[1-9][0-9]{0,9}", re.ASCII)
_UUID7 = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
    re.ASCII,
)
_SURFACES = frozenset(("v", "b", "e"))
_RESERVED_VALUES = frozenset((bytes(16), b"\xff" * 16))
_ZBASE32_VALUES = {char: index for index, char in enumerate(ZBASE32_ALPHABET)}
_EMOJI16_VALUES = {char: index for index, char in enumerate(EMOJI16_ALPHABET)}


def validate_namespace(namespace: str) -> str:
    """Return the exact ASCII namespace, or reject noncanonical input."""
    if not isinstance(namespace, str) or _NAMESPACE.fullmatch(namespace) is None:
        raise CodeFormatError("namespace must be 1–32 canonical ASCII characters")
    return namespace


def validate_epoch(epoch: int) -> int:
    """Return a positive uint32 epoch. Booleans are not integers here."""
    if type(epoch) is not int or not 1 <= epoch <= MAX_EPOCH:
        raise CodeFormatError("epoch must be an integer from 1 through 4294967295")
    return epoch


def validate_identity(canonical_id: str) -> UUID:
    """Parse a canonical lowercase UUIDv7 with the RFC variant."""
    if not isinstance(canonical_id, str) or _UUID7.fullmatch(canonical_id) is None:
        raise CallSignerError("identity must be a canonical lowercase RFC UUIDv7")
    # The fixed grammar enforces representation; UUID independently checks bits.
    identity = UUID(canonical_id)
    if identity.version != 7 or identity.variant != RFC_4122 or str(identity) != canonical_id:
        raise CallSignerError("identity must be a canonical lowercase RFC UUIDv7")
    return identity


def _validate_seed(seed: bytes) -> bytes:
    if type(seed) is not bytes or len(seed) != 32:
        raise CallSignerError("seed must be exactly 32 bytes")
    return seed


def _validate_value(value: bytes) -> bytes:
    if type(value) is not bytes or len(value) != 16:
        raise CodeFormatError("code value must be exactly 16 bytes")
    if value in _RESERVED_VALUES:
        raise CodeFormatError("the all-zero and all-one code values are reserved")
    return value


def _validate_surface(surface: str) -> str:
    if not isinstance(surface, str) or surface not in _SURFACES:
        raise CodeFormatError("surface must be one of v, b, or e")
    return surface


@dataclass(frozen=True, slots=True)
class Code:
    """Validated public context and immutable 128-bit code value."""

    namespace: str
    epoch: int
    surface: str
    value: bytes

    def __post_init__(self) -> None:
        validate_namespace(self.namespace)
        validate_epoch(self.epoch)
        _validate_surface(self.surface)
        _validate_value(self.value)


def _hmac_sha256(key: bytes, message: bytes) -> bytes:
    """A single named primitive, covered by a published known-answer vector."""
    return hmac.digest(key, message, "sha256")


def derive_value(seed: bytes, canonical_id: str, *, namespace: str, epoch: int) -> bytes:
    """Derive an opaque value; this does not reversibly encode the identity.

    The domain separator, namespace length, uint32 epoch, and UUID network bytes
    make every input boundary explicit. A reserved result fails without retry.
    """
    _validate_seed(seed)
    identity = validate_identity(canonical_id)
    namespace_bytes = validate_namespace(namespace).encode("ascii")
    validate_epoch(epoch)
    message = (
        DERIVATION_DOMAIN
        + bytes((len(namespace_bytes),))
        + namespace_bytes
        + epoch.to_bytes(4, "big")
        + identity.bytes
    )
    return _validate_value(_hmac_sha256(seed, message)[:16])


def _encode_quintet(word: int) -> str:
    if type(word) is not int or not 0 <= word <= 0xFFFF:
        raise CodeFormatError("a proquint word must be an unsigned 16-bit integer")
    return "".join((
        CONSONANTS[(word >> 12) & 15], VOWELS[(word >> 10) & 3],
        CONSONANTS[(word >> 6) & 15], VOWELS[(word >> 4) & 3],
        CONSONANTS[word & 15],
    ))


def _decode_quintet(word: str) -> int:
    if not isinstance(word, str) or len(word) != 5:
        raise CodeFormatError("proquints must contain canonical CVCVC words")
    try:
        return (
            CONSONANTS.index(word[0]) << 12 | VOWELS.index(word[1]) << 10
            | CONSONANTS.index(word[2]) << 6 | VOWELS.index(word[3]) << 4
            | CONSONANTS.index(word[4])
        )
    except ValueError as error:
        raise CodeFormatError("proquints must contain canonical CVCVC words") from error


def _convert_bits(values: Iterable[int], from_bits: int, to_bits: int, *, pad: bool) -> list[int]:
    """Convert a bit stream, rejecting nonzero or excessive trailing padding."""
    accumulator = 0
    bits = 0
    output = []
    mask = (1 << to_bits) - 1
    accumulator_mask = (1 << (from_bits + to_bits - 1)) - 1
    for value in values:
        if type(value) is not int or value < 0 or value >= 1 << from_bits:
            raise CodeFormatError("invalid bit-stream symbol")
        accumulator = ((accumulator << from_bits) | value) & accumulator_mask
        bits += from_bits
        while bits >= to_bits:
            bits -= to_bits
            output.append((accumulator >> bits) & mask)
    if pad:
        if bits:
            output.append((accumulator << (to_bits - bits)) & mask)
    elif bits >= from_bits or ((accumulator << (to_bits - bits)) & mask):
        raise CodeFormatError("noncanonical base32 padding")
    return output


_POLYMOD_GENERATORS = (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)


def _polymod_fold(high: int) -> int:
    """XOR of the generators selected by the five bits shifted out of the state."""
    result = 0
    for bit, generator in enumerate(_POLYMOD_GENERATORS):
        if high & (1 << bit):
            result ^= generator
    return result


# The fold depends only on five bits, so all 32 outcomes are tabulated once.
_POLYMOD_FOLD = tuple(_polymod_fold(high) for high in range(32))


def _polymod(values: Iterable[int]) -> int:
    # Bech32m's polynomial operation, independently expressed from BIP350's
    # mathematical description. The six checksum symbols are not a signature.
    state = 1
    fold = _POLYMOD_FOLD
    for value in values:
        state = (((state & 0x1FFFFFF) << 5) ^ value) ^ fold[state >> 25]
    return state


def _hrp_expand(hrp: str) -> list[int]:
    return [ord(char) >> 5 for char in hrp] + [0] + [ord(char) & 31 for char in hrp]


def _bech32m_checksum(hrp: str, data: Iterable[int]) -> str:
    remainder = _polymod(_hrp_expand(hrp) + list(data) + [0] * 6) ^ BECH32M_CONSTANT
    return "".join(BECH32_ALPHABET[(remainder >> shift) & 31] for shift in (25, 20, 15, 10, 5, 0))


def _checksum(value: bytes, *, namespace: str, epoch: int, surface: str) -> str:
    hrp = f"cs1:{namespace}:{epoch}:{surface}"
    return _bech32m_checksum(hrp, _convert_bits(value, 8, 5, pad=True))


def _render(value: bytes, surface: str) -> str:
    if surface == "v":
        return "-".join(_encode_quintet(int.from_bytes(value[start:start + 2], "big"))
                        for start in range(0, 16, 2))
    if surface == "b":
        return "".join(ZBASE32_ALPHABET[index] for index in _convert_bits(value, 8, 5, pad=True))
    return "".join(EMOJI16_ALPHABET[nibble] for byte in value for nibble in (byte >> 4, byte & 15))


def _unrender(payload: str, surface: str) -> bytes:
    if surface == "v":
        if len(payload) != 47:
            raise CodeFormatError("a proquint payload must contain eight quintets")
        words = payload.split("-")
        if len(words) != 8:
            raise CodeFormatError("a proquint payload must contain eight quintets")
        return b"".join(_decode_quintet(word).to_bytes(2, "big") for word in words)
    if surface == "b":
        if len(payload) != 26:
            raise CodeFormatError("a z-base-32 payload must contain 26 symbols")
        try:
            symbols = [_ZBASE32_VALUES[char] for char in payload]
        except KeyError as error:
            raise CodeFormatError("invalid z-base-32 symbol") from error
        return bytes(_convert_bits(symbols, 5, 8, pad=False))
    if len(payload) != 32:
        raise CodeFormatError("an emoji16-v1 payload must contain 32 code points")
    try:
        nibbles = [_EMOJI16_VALUES[char] for char in payload]
    except KeyError as error:
        raise CodeFormatError("invalid emoji16-v1 symbol") from error
    return bytes((nibbles[index] << 4) | nibbles[index + 1] for index in range(0, 32, 2))


def encode(value: bytes, *, namespace: str, epoch: int, surface: str) -> str:
    """Render a value into one exact, checksummed version 1 envelope."""
    parsed = Code(namespace, epoch, surface, value)
    payload = _render(parsed.value, parsed.surface)
    checksum = _checksum(value, namespace=namespace, epoch=epoch, surface=surface)
    return f"cs1:{namespace}:{epoch}:{surface}:{payload}:{checksum}"


def decode(code: str) -> Code:
    """Parse without normalization, guessed alphabets, or error correction."""
    if not isinstance(code, str) or len(code) > MAX_CODE_CHARACTERS:
        raise CodeFormatError("code must be a string of at most 256 characters")
    try:
        encoded = code.encode("utf-8")
    except UnicodeEncodeError as error:
        raise CodeFormatError("code must be valid Unicode") from error
    if len(encoded) > MAX_CODE_UTF8_BYTES:
        raise CodeFormatError("code exceeds the 512-byte UTF-8 limit")
    fields = code.split(":")
    if len(fields) != 6:
        raise CodeFormatError("code must have exactly six envelope fields")
    prefix, namespace, epoch_text, surface, payload, supplied_checksum = fields
    if prefix != "cs1":
        raise CodeFormatError("unsupported envelope version")
    validate_namespace(namespace)
    if _EPOCH_TEXT.fullmatch(epoch_text) is None:
        raise CodeFormatError("epoch must have canonical positive decimal spelling")
    epoch = validate_epoch(int(epoch_text))
    _validate_surface(surface)
    if len(supplied_checksum) != 6 or any(char not in BECH32_ALPHABET for char in supplied_checksum):
        raise CodeFormatError("checksum must contain six lowercase Bech32m symbols")
    value = _validate_value(_unrender(payload, surface))
    expected_checksum = _checksum(value, namespace=namespace, epoch=epoch, surface=surface)
    if not hmac.compare_digest(supplied_checksum, expected_checksum):
        raise ChecksumError("checksum mismatch")
    # Explicitly preserve a single spelling even if a future renderer changes.
    if _render(value, surface) != payload:
        raise CodeFormatError("payload is not canonically rendered")
    return Code(namespace, epoch, surface, value)


def derive(seed: bytes, canonical_id: str, *, namespace: str, epoch: int, surface: str = "v") -> str:
    """Derive and render; no secret or mutable state is retained."""
    value = derive_value(seed, canonical_id, namespace=namespace, epoch=epoch)
    return encode(value, namespace=namespace, epoch=epoch, surface=surface)


def verify(seed: bytes, canonical_id: str, code: str, *, namespace: str, epoch: int) -> bool:
    """Verify a derivation in an explicit expected context.

    Invalid trusted parameters raise; malformed or mismatched untrusted codes
    return false. A successful result proves a static derivation match only.
    """
    expected_value = derive_value(seed, canonical_id, namespace=namespace, epoch=epoch)
    try:
        parsed = decode(code)
    except CodeFormatError:
        return False
    if parsed.namespace != namespace or parsed.epoch != epoch:
        return False
    return hmac.compare_digest(parsed.value, expected_value)
