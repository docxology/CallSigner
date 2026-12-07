"""Protocol facts the paper states, read from the codec, its limits, its schemas, and its vectors."""

from __future__ import annotations

from math import ceil

from manuscript_values import BITS_PER_BYTE, Sources

VECTORS = "vectors/codec-v1.json"
REGISTRY_SCHEMA = "src/callsigner/schemas/registry-v1.schema.json"
GRAPH_SCHEMA = "src/callsigner/schemas/project-graph-v1.schema.json"


def width(alphabet) -> int:
    """Bits addressed by one symbol of a power-of-two alphabet (the codec tests hold the sizes)."""
    return (len(alphabet) - 1).bit_length()


def values(src: Sources) -> dict[str, object]:
    codec = "callsigner.codec"
    limits = "callsigner.limits"
    baseline = next(case for case in src.json(VECTORS)["cases"] if case["name"] == "baseline")
    value = bytes.fromhex(baseline["value_hex"])
    message = bytes.fromhex(baseline["message_hex"])
    domain = src.const(f"{codec}:DERIVATION_DOMAIN")
    max_epoch = src.const(f"{limits}:MAX_EPOCH")
    seed_bytes = src.const(f"{limits}:SEED_BYTES")
    registry = src.json(REGISTRY_SCHEMA)
    graph = src.json(GRAPH_SCHEMA)
    namespace = registry["$defs"]["namespace"]

    value_bits = len(value) * BITS_PER_BYTE
    epoch_bytes = max_epoch.bit_length() // BITS_PER_BYTE
    length_byte = len(bytes([len(baseline["namespace"])]))
    uuid_bytes = len(message) - len(domain) - length_byte - len(baseline["namespace"]) - epoch_bytes
    fixed_frame = len(domain) + length_byte + epoch_bytes + uuid_bytes

    consonants, vowels = src.const(f"{codec}:CONSONANTS"), src.const(f"{codec}:VOWELS")
    consonant_bits, vowel_bits = width(consonants), width(vowels)
    word_fields = (consonant_bits, vowel_bits, consonant_bits, vowel_bits, consonant_bits)
    word_bits = sum(word_fields)
    words = value_bits // word_bits
    shifts = [sum(word_fields[index + 1:]) for index in range(len(word_fields))]

    zbase = src.const(f"{codec}:ZBASE32_ALPHABET")
    zbase_bits = width(zbase)
    zbase_symbols = ceil(value_bits / zbase_bits)
    pad_bits = zbase_symbols * zbase_bits - value_bits

    emoji = src.const(f"{codec}:EMOJI16_ALPHABET")
    nibble_bits = width(emoji)
    emoji_symbols = value_bits // nibble_bits
    emoji_bytes = sorted(len(symbol.encode()) for symbol in emoji)
    anchors = [symbol for symbol in emoji if len(symbol.encode()) == emoji_bytes[0]]

    bech32 = src.const(f"{codec}:BECH32_ALPHABET")
    checksum = baseline["codes"]["b"].rsplit(":", 1)[1]
    fields = baseline["codes"]["b"].split(":")
    polymod_start = src.const(f"{codec}:_polymod.__defaults__")[0]
    reserved = len(src.const(f"{codec}:_RESERVED_VALUES"))
    checksum_bits = len(checksum) * width(bech32)
    fold_pair = src.const(f"{codec}:_POLYMOD_FOLD_PAIR")
    block = src.const("hmac:HMAC.blocksize")

    surfaces = src.const(f"{codec}:_SURFACES")
    alphabets = {"v": consonants + vowels, "b": zbase, "e": "".join(emoji)}

    epoch_start = len(domain) + length_byte + len(baseline["namespace"])
    return {
        "spec.seed_bytes": seed_bytes,
        "spec.value_bytes": len(value),
        "spec.value_bits": value_bits,
        "spec.value_hex_digits": len(value.hex()),
        "spec.reserve_hit_exponent": value_bits - (reserved.bit_length() - 1),
        "spec.reserved_values": reserved,
        "spec.max_epoch_bits": max_epoch.bit_length(),
        "spec.max_epoch_digits": len(str(max_epoch)),
        "spec.namespace_max": namespace["maxLength"],
        "spec.namespace_min": namespace["minLength"],
        "spec.namespace_pattern": src.const(f"{codec}:_NAMESPACE.pattern"),
        "spec.max_code_characters": src.const(f"{limits}:MAX_CODE_CHARACTERS"),
        "spec.max_code_bytes": src.const(f"{limits}:MAX_CODE_UTF8_BYTES"),
        "spec.fields": len(fields),
        "spec.version_tag": fields[0],
        "spec.version": int(fields[0].lstrip("abcdefghijklmnopqrstuvwxyz")),
        "spec.surfaces": len(surfaces),
        "spec.ascii_surfaces": sum(alphabet.isascii() for surface, alphabet in alphabets.items()
                                   if surface in surfaces),
        "spec.vector_codes": len(baseline["codes"]),
        "spec.domain_octets": len(domain),
        "spec.domain_hex": domain.hex(" "),
        "spec.epoch_bytes": epoch_bytes,
        "spec.uuid_bytes": uuid_bytes,
        "spec.fixed_frame": fixed_frame,
        "spec.vector_namespace": baseline["namespace"],
        "spec.vector_epoch": baseline["epoch"],
        "spec.vector_length_byte": message[len(domain):len(domain) + length_byte].hex(),
        "spec.vector_epoch_bytes": message[epoch_start:epoch_start + epoch_bytes].hex(),
        "spec.vector_message_bytes": len(message),
        "spec.vector_value": baseline["value_hex"],
        "spec.consonants": consonants,
        "spec.vowels": vowels,
        "spec.consonant_bits": consonant_bits,
        "spec.vowel_bits": vowel_bits,
        "spec.word_bits": word_bits,
        "spec.words": words,
        **{f"spec.word_shift.{field}": shift
           for field, shift in zip(("c0", "a0", "c1", "a1"), shifts[:-1], strict=True)},
        "spec.proquint_hyphens": words - 1,
        "spec.proquint_length": words * len(word_fields) + words - 1,
        "spec.zbase": zbase,
        "spec.zbase_bits": zbase_bits,
        "spec.zbase_symbols": zbase_symbols,
        "spec.pad_bits": pad_bits,
        "spec.last_symbol_positions": 1 << (zbase_bits - pad_bits),
        "spec.emoji_alphabet": len(emoji),
        "spec.nibble_bits": nibble_bits,
        "spec.emoji_symbols": emoji_symbols,
        "spec.emoji_min_bytes": emoji_symbols * emoji_bytes[0],
        "spec.emoji_max_bytes": emoji_symbols * emoji_bytes[-1],
        "spec.anchor_bytes": emoji_bytes[0],
        "spec.other_emoji": len(emoji) - len(anchors),
        "spec.other_emoji_bytes": emoji_bytes[-1],
        "spec.bech32": bech32,
        "spec.checksum_symbols": len(checksum),
        "spec.checksum_bits": checksum_bits,
        "spec.symbol_bits": width(bech32),
        "spec.checksum_fold_shift": checksum_bits - width(bech32),
        "spec.pair_table_entries": len(fold_pair),
        "spec.pair_table_bits": width(fold_pair),
        "spec.pair_table_shift": checksum_bits - width(fold_pair),
        "spec.bech32m_constant": f"{src.const(f'{codec}:BECH32M_CONSTANT'):#x}",
        "spec.polymod_start": polymod_start,
        "spec.hmac_block": block,
        "spec.hmac_pad": block - seed_bytes,
        "spec.ipad": src.const("hmac:trans_36")[:1].hex(),
        "spec.opad": src.const("hmac:trans_5C")[:1].hex(),
        "spec.registry_format": registry["properties"]["format"]["const"],
        "spec.registry_schema": registry["properties"]["schema_version"]["const"],
        "spec.registry_max_entries": src.const(f"{limits}:MAX_REGISTRY_ENTRIES"),
        "spec.registry_max_bytes": src.const(f"{limits}:MAX_REGISTRY_BYTES"),
        "spec.json_depth": src.const(f"{limits}:MAX_JSON_DEPTH"),
        "spec.graph_format": graph["properties"]["format"]["const"],
        "spec.graph_max_records": graph["properties"]["records"]["maxItems"],
        "spec.graph_min_records": graph["properties"]["records"]["minItems"],
        "spec.graph_max_relations": graph["$defs"]["record"]["properties"]["relations"]["maxItems"],
        "spec.graph_max_bytes": src.const(f"{limits}:MAX_PROJECT_GRAPH_BYTES"),
        "spec.title_min": graph["$defs"]["record"]["properties"]["title"]["minLength"],
        "spec.title_max": graph["$defs"]["record"]["properties"]["title"]["maxLength"],
    }
