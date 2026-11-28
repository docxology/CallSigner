"""Deterministic derivation and canonical, reversible surface rendering.

The checksum detects input errors; it is not a MAC. A derived code is static
and replayable. HMAC verification requires the namespace seed and does not
authenticate a live sender. No registry, clock, storage, or network is consulted.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import hmac
import re
from typing import Iterable
from uuid import RFC_4122, UUID

from .errors import CallSignerError, ChecksumError, CodeFormatError
from .limits import SEED_BYTES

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
_BECH32_SYMBOLS = frozenset(BECH32_ALPHABET)

# Lookup tables for the three surfaces. Each is built from the alphabets above
# and covers every symbol group exactly once, so a table lookup accepts the
# same spellings as a symbol-by-symbol walk and nothing else.
# A proquint word is consonant-vowel, consonant-vowel, consonant: 6 + 6 + 4 bits.
_PROQUINT_PAIRS = tuple(consonant + vowel for consonant in CONSONANTS for vowel in VOWELS)
_PROQUINT_PAIR_VALUES = {pair: index for index, pair in enumerate(_PROQUINT_PAIRS)}
_CONSONANT_VALUES = {char: index for index, char in enumerate(CONSONANTS)}
# Two z-base-32 symbols carry ten bits; a 16-byte value is thirteen such pairs.
_ZBASE32_PAIRS = tuple(high + low for high in ZBASE32_ALPHABET for low in ZBASE32_ALPHABET)
_ZBASE32_PAIR_VALUES = {pair: index for index, pair in enumerate(_ZBASE32_PAIRS)}
# Two emoji16-v1 symbols carry one byte.
_EMOJI16_BYTES = tuple(high + low for high in EMOJI16_ALPHABET for low in EMOJI16_ALPHABET)
_EMOJI16_BYTE_VALUES = {pair: index for index, pair in enumerate(_EMOJI16_BYTES)}
_WORD_SHIFTS = tuple(range(112, -1, -16))
_TEN_BIT_SHIFTS = tuple(range(120, -1, -10))


def validate_namespace(namespace: str) -> str:
    """Return the exact ASCII namespace, or reject noncanonical input."""
    namespace_type = type(namespace)
    if namespace_type is str:
        if _NAMESPACE.fullmatch(namespace) is not None:
            return namespace
    elif issubclass(namespace_type, str) and _NAMESPACE.fullmatch(namespace) is not None:
        return str.__str__(namespace)
    raise CodeFormatError("namespace must be 1–32 canonical ASCII characters")


def validate_epoch(epoch: int) -> int:
    """Return a positive uint32 epoch. Booleans are not integers here."""
    if type(epoch) is not int or not 1 <= epoch <= MAX_EPOCH:
        raise CodeFormatError("epoch must be an integer from 1 through 4294967295")
    return epoch


def validate_identity(canonical_id: str) -> UUID:
    """Parse a canonical lowercase UUIDv7 with the RFC variant."""
    if not issubclass(type(canonical_id), str) or _UUID7.fullmatch(canonical_id) is None:
        raise CallSignerError("identity must be a canonical lowercase RFC UUIDv7")
    # The fixed grammar enforces representation; UUID independently checks bits.
    if type(canonical_id) is not str:
        canonical_id = str.__str__(canonical_id)
    identity = UUID(canonical_id)
    if identity.version != 7 or identity.variant != RFC_4122 or str(identity) != canonical_id:
        raise CallSignerError("identity must be a canonical lowercase RFC UUIDv7")
    return identity


def _validate_seed(seed: bytes) -> bytes:
    if type(seed) is not bytes or len(seed) != SEED_BYTES:
        raise CallSignerError(f"seed must be exactly {SEED_BYTES} bytes")
    return seed


def _validate_value(value: bytes) -> bytes:
    if type(value) is not bytes or len(value) != 16:
        raise CodeFormatError("code value must be exactly 16 bytes")
    if value in _RESERVED_VALUES:
        raise CodeFormatError("the all-zero and all-one code values are reserved")
    return value


def _validate_surface(surface: str) -> str:
    surface_type = type(surface)
    if surface_type is str:
        if surface in _SURFACES:
            return surface
    elif issubclass(surface_type, str) and str.__len__(surface) == 1:
        text = str.__str__(surface)
        if text in _SURFACES:
            return text
    raise CodeFormatError("surface must be one of v, b, or e")


@dataclass(frozen=True, slots=True)
class Code:
    """Validated public context and immutable 128-bit code value."""

    namespace: str
    epoch: int
    surface: str
    value: bytes

    def __post_init__(self) -> None:
        namespace, surface = self.namespace, self.surface
        validated_namespace = validate_namespace(namespace)
        validate_epoch(self.epoch)
        validated_surface = _validate_surface(surface)
        _validate_value(self.value)
        # Use the admitted characters even if a str subclass overrides formatting or comparison.
        if validated_namespace is not namespace:
            object.__setattr__(self, "namespace", validated_namespace)
        if validated_surface is not surface:
            object.__setattr__(self, "surface", validated_surface)

    @classmethod
    def _from_decoded(cls, namespace: str, epoch: int, surface: str, value: bytes) -> Code:
        """Construct a result from fields the envelope decoder has already validated."""
        code = object.__new__(cls)
        object.__setattr__(code, "namespace", namespace)
        object.__setattr__(code, "epoch", epoch)
        object.__setattr__(code, "surface", surface)
        object.__setattr__(code, "value", value)
        return code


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


# The single-word helpers, ``_convert_bits`` and ``_bech32m_checksum`` state
# each operation on its own. The envelope paths below use the tables directly;
# the tests and experiments/lookup/reference_codec.py compare the two.
def _encode_quintet(word: int) -> str:
    if type(word) is not int or not 0 <= word <= 0xFFFF:
        raise CodeFormatError("a proquint word must be an unsigned 16-bit integer")
    return _PROQUINT_PAIRS[word >> 10] + _PROQUINT_PAIRS[(word >> 4) & 63] + CONSONANTS[word & 15]


def _decode_quintet(word: str) -> int:
    if not isinstance(word, str) or len(word) != 5:
        raise CodeFormatError("proquints must contain canonical CVCVC words")
    try:
        return (
            _PROQUINT_PAIR_VALUES[word[:2]] << 10 | _PROQUINT_PAIR_VALUES[word[2:4]] << 4
            | _CONSONANT_VALUES[word[4]]
        )
    except KeyError as error:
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


def _polymod(values: Iterable[int], state: int = 1) -> int:
    # Bech32m's polynomial operation, independently expressed from BIP350's
    # mathematical description. The six checksum symbols are not a signature.
    # The state after a prefix is a function of that prefix alone, so a caller
    # may pass it back in and continue over the remaining symbols.
    fold = _POLYMOD_FOLD
    for value in values:
        state = (((state & 0x1FFFFFF) << 5) ^ value) ^ fold[state >> 25]
    return state


def _polymod_step(state: int) -> int:
    """One step of ``_polymod`` with a zero symbol."""
    return ((state & 0x1FFFFFF) << 5) ^ _POLYMOD_FOLD[state >> 25]


# Two steps at once. The step is linear over GF(2), so for symbols a then b the
# state becomes (low 20 bits << 10) ^ (a << 5 | b) ^ the two-step image of the
# high ten bits. That image depends on ten bits only and is tabulated here.
_POLYMOD_FOLD_PAIR = tuple(_polymod_step(_polymod_step(high << 20)) for high in range(1024))
_PAIR_SHIFTS = tuple(range(150, -1, -10))


def _hrp_expand(hrp: str) -> list[int]:
    return [ord(char) >> 5 for char in hrp] + [0] + [ord(char) & 31 for char in hrp]


def _bech32m_checksum(hrp: str, data: Iterable[int]) -> str:
    remainder = _polymod(_hrp_expand(hrp) + list(data) + [0] * 6) ^ BECH32M_CONSTANT
    return "".join(BECH32_ALPHABET[(remainder >> shift) & 31] for shift in (25, 20, 15, 10, 5, 0))


@lru_cache(maxsize=256)
def _prefix_state(hrp: str) -> int:
    """Checksum state after the expanded prefix; small, bounded, and public data only."""
    return _polymod(_hrp_expand(hrp))


def _checksum(value: bytes, *, namespace: str, epoch: int, surface: str) -> str:
    """``_bech32m_checksum`` of the envelope prefix and value, with the prefix state reused."""
    state = _prefix_state(f"cs1:{namespace}:{epoch}:{surface}")
    # 26 value symbols and six zero placeholders are sixteen ten-bit pairs.
    number = int.from_bytes(value, "big") << 32
    fold = _POLYMOD_FOLD_PAIR
    for shift in _PAIR_SHIFTS:
        state = ((state & 0xFFFFF) << 10) ^ ((number >> shift) & 1023) ^ fold[state >> 20]
    remainder = state ^ BECH32M_CONSTANT
    alphabet = BECH32_ALPHABET
    return (
        alphabet[remainder >> 25 & 31] + alphabet[remainder >> 20 & 31] + alphabet[remainder >> 15 & 31]
        + alphabet[remainder >> 10 & 31] + alphabet[remainder >> 5 & 31] + alphabet[remainder & 31]
    )


def _render(value: bytes, surface: str) -> str:
    if surface == "v":
        number = int.from_bytes(value, "big")
        pairs = _PROQUINT_PAIRS
        return "-".join([
            pairs[word >> 10] + pairs[(word >> 4) & 63] + CONSONANTS[word & 15]
            for word in [(number >> shift) & 0xFFFF for shift in _WORD_SHIFTS]
        ])
    if surface == "b":
        # 128 bits and two zero padding bits are thirteen ten-bit pairs.
        number = int.from_bytes(value, "big") << 2
        return "".join([_ZBASE32_PAIRS[(number >> shift) & 1023] for shift in _TEN_BIT_SHIFTS])
    return "".join(map(_EMOJI16_BYTES.__getitem__, value))


def _unrender(payload: str, surface: str) -> bytes:
    if surface == "v":
        if len(payload) != 47:
            raise CodeFormatError("a proquint payload must contain eight quintets")
        words = payload.split("-")
        if len(words) != 8:
            raise CodeFormatError("a proquint payload must contain eight quintets")
        number = 0
        pairs = _PROQUINT_PAIR_VALUES
        try:
            for word in words:
                # The last lookup takes the whole tail, so only five-letter words pass.
                number = (number << 16 | pairs[word[:2]] << 10 | pairs[word[2:4]] << 4
                          | _CONSONANT_VALUES[word[4:]])
        except KeyError as error:
            raise CodeFormatError("proquints must contain canonical CVCVC words") from error
        return number.to_bytes(16, "big")
    if surface == "b":
        if len(payload) != 26:
            raise CodeFormatError("a z-base-32 payload must contain 26 symbols")
        number = 0
        try:
            for start in range(0, 26, 2):
                number = number << 10 | _ZBASE32_PAIR_VALUES[payload[start:start + 2]]
        except KeyError as error:
            raise CodeFormatError("invalid z-base-32 symbol") from error
        # 26 symbols are 130 bits; the last two pad the 128-bit value and must be zero.
        if number & 3:
            raise CodeFormatError("noncanonical base32 padding")
        return (number >> 2).to_bytes(16, "big")
    if len(payload) != 32:
        raise CodeFormatError("an emoji16-v1 payload must contain 32 code points")
    try:
        return bytes([_EMOJI16_BYTE_VALUES[payload[start:start + 2]] for start in range(0, 32, 2)])
    except KeyError as error:
        raise CodeFormatError("invalid emoji16-v1 symbol") from error


def encode(value: bytes, *, namespace: str, epoch: int, surface: str) -> str:
    """Render a value into one exact, checksummed version 1 envelope."""
    parsed = Code(namespace, epoch, surface, value)
    namespace, surface = parsed.namespace, parsed.surface
    payload = _render(value, surface)
    checksum = _checksum(value, namespace=namespace, epoch=epoch, surface=surface)
    return f"cs1:{namespace}:{epoch}:{surface}:{payload}:{checksum}"


def _plain_envelope(code: str) -> str:
    """Read a bounded string subclass without invoking its methods."""
    if not issubclass(type(code), str) or str.__len__(code) > MAX_CODE_CHARACTERS:
        raise CodeFormatError("code must be a string of at most 256 characters")
    return str.__str__(code)


def decode(code: str) -> Code:
    """Parse without normalization, guessed alphabets, or error correction."""
    if type(code) is not str:
        code = _plain_envelope(code)
    length = len(code)
    if length > MAX_CODE_CHARACTERS:
        raise CodeFormatError("code must be a string of at most 256 characters")
    # ASCII code points occupy one UTF-8 byte each.
    if not code.isascii():
        try:
            length = len(code.encode("utf-8"))
        except UnicodeEncodeError as error:
            raise CodeFormatError("code must be valid Unicode") from error
    if length > MAX_CODE_UTF8_BYTES:
        raise CodeFormatError("code exceeds the 512-byte UTF-8 limit")
    fields = code.split(":")
    if len(fields) != 6:
        raise CodeFormatError("code must have exactly six envelope fields")
    prefix, namespace, epoch_text, surface, payload, supplied_checksum = fields
    if prefix != "cs1":
        raise CodeFormatError("unsupported envelope version")
    namespace = validate_namespace(namespace)
    if _EPOCH_TEXT.fullmatch(epoch_text) is None:
        raise CodeFormatError("epoch must have canonical positive decimal spelling")
    epoch = validate_epoch(int(epoch_text))
    surface = _validate_surface(surface)
    if len(supplied_checksum) != 6 or not _BECH32_SYMBOLS.issuperset(supplied_checksum):
        raise CodeFormatError("checksum must contain six lowercase Bech32m symbols")
    value = _validate_value(_unrender(payload, surface))
    expected_checksum = _checksum(value, namespace=namespace, epoch=epoch, surface=surface)
    if not hmac.compare_digest(supplied_checksum, expected_checksum):
        raise ChecksumError("checksum mismatch")
    # Explicitly preserve a single spelling even if a future renderer changes.
    if _render(value, surface) != payload:
        raise CodeFormatError("payload is not canonically rendered")
    return Code._from_decoded(namespace, epoch, surface, value)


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
    if parsed.namespace != str.__str__(namespace) or parsed.epoch != epoch:
        return False
    return hmac.compare_digest(parsed.value, expected_value)
