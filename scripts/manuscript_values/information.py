"""Values for the information section: envelope byte budgets, length disclosure, and collision bounds."""

from __future__ import annotations

from math import comb, log2

from manuscript_values import Sources
from manuscript_values import spec as protocol

PROJECT_CODES = "examples/project/codes.json"
PROJECT_REGISTRY = "examples/project/registry.json"
VECTORS = "vectors/codec-v1.json"
REGISTRY_SCHEMA = "src/callsigner/schemas/registry-v1.schema.json"


def values(src: Sources) -> dict[str, object]:
    fact = protocol.values(src)
    baseline = next(case for case in src.json(VECTORS)["cases"] if case["name"] == "baseline")
    space = 1 << fact["spec.value_bits"]
    reserved = fact["spec.reserved_values"]
    admitted = space - reserved

    fields = baseline["codes"]["b"].split(":")
    version, checksum = fields[0], fields[-1]
    surface_bytes = max(len(tag) for tag in src.const("callsigner.codec:_SURFACES"))
    separators = len(fields) - 1
    overhead = len(version) + surface_bytes + separators + len(checksum)

    schema = src.json(REGISTRY_SCHEMA)
    epoch, namespace = schema["properties"]["epoch"], schema["$defs"]["namespace"]
    fixed_min = overhead + namespace["minLength"] + len(str(epoch["minimum"]))
    fixed_max = overhead + namespace["maxLength"] + len(str(epoch["maximum"]))

    code_points = {"proquint": fact["spec.proquint_length"], "zbase": fact["spec.zbase_symbols"],
                   "emoji": fact["spec.emoji_symbols"]}
    payload_min = {**code_points, "emoji": fact["spec.emoji_min_bytes"]}
    payload_max = {**code_points, "emoji": fact["spec.emoji_max_bytes"]}

    project = src.json(PROJECT_CODES)
    shown_namespace, shown_epoch = project["namespace"], project["epoch"]

    symbols, others = fact["spec.emoji_symbols"], fact["spec.other_emoji"]
    classes = [comb(symbols, anchors) * others ** (symbols - anchors) - (reserved if anchors == 0 else 0)
               for anchors in range(symbols + 1)]
    occurring = [count for count in classes if count > 0]
    length_entropy = -sum(count / admitted * log2(count / admitted) for count in occurring)

    inputs = src.inputs("information")
    scopes, per_scope = inputs["scopes"], inputs["per_scope"]
    population = scopes * per_scope
    split_pairs = scopes * comb(per_scope, 2)
    roster = len(src.json(PROJECT_REGISTRY)["entries"])

    result: dict[str, object] = {
        "info.zbase_alphabet": len(fact["spec.zbase"]),
        "info.zbase_full_symbols": fact["spec.zbase_symbols"] - 1,
        "info.version_bytes": len(version),
        "info.surface_bytes": surface_bytes,
        "info.separators": separators,
        "info.checksum_bytes": len(checksum),
        "info.overhead": overhead,
        "info.shown_namespace": shown_namespace,
        "info.shown_epoch": shown_epoch,
        "info.shown_n": len(shown_namespace),
        "info.shown_d": len(str(shown_epoch)),
        "info.shown_fixed": overhead + len(shown_namespace) + len(str(shown_epoch)),
        "info.emoji_extra": fact["spec.emoji_max_bytes"] - fact["spec.emoji_min_bytes"],
        "info.epoch_digits_min": len(str(epoch["minimum"])),
        "info.fixed_min": fixed_min,
        "info.fixed_max": fixed_max,
        "info.max_code_points": max(fixed_max + count for count in code_points.values()),
        "info.length_classes": len(occurring),
        "info.length_entropy": length_entropy,
        "info.bech32_alphabet": len(fact["spec.bech32"]),
        "info.digest_bits": len(bytes.fromhex(baseline["hmac_sha256_hex"])) * protocol.BITS_PER_BYTE,
        "info.population": population,
        "info.population_pairs": comb(population, 2),
        "info.population_pair_bound": comb(population, 2) / space,
        "info.population_reserve_bound": reserved * population / space,
        "info.split_scopes": scopes,
        "info.split_per_scope": per_scope,
        "info.split_pairs": split_pairs,
        "info.split_pair_bound": split_pairs / space,
        "info.roster": roster,
        "info.roster_hit": roster / admitted,
        "info.roster_index_bits": (roster - 1).bit_length(),
    }
    for surface in code_points:
        result[f"info.complete_min.{surface}"] = fixed_min + payload_min[surface]
        result[f"info.complete_max.{surface}"] = fixed_max + payload_max[surface]
    return result
