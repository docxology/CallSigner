"""Deterministic public workloads: key populations, query traces, and their digests.

Three distributions are kept apart on purpose. *Key geometry* is where the
128-bit values sit. *Query popularity* is which members are asked for and how
often. *Labels* are human text used only for optional discovery. A population
of HMAC-derived values is close to uniform even when labels and demand are
highly clustered, so each is generated from its own stream.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import hmac
import json
from uuid import UUID

PUBLIC_SEED = bytes(range(32))
"""The published fixture seed. It protects nothing and must never be reused."""

KEY_BITS = 128
KEY_SPACE = 1 << KEY_BITS
RESERVED = (0, KEY_SPACE - 1)
DOMAIN = b"CallSigner\x00\x4d\x30\x00derive\x00"
UUID_BASE = UUID("01890f3e-7c00-7000-8000-000000000000").int
POPULATIONS = ("derived", "assigned-dense", "assigned-clustered", "assigned-timestamped")
CLUSTERED_ISSUER_BITS = 4
CLUSTERED_ISSUERS = 1 << CLUSTERED_ISSUER_BITS
"""Issuers in the clustered population; each owns one prefix and a narrow suffix range."""
SPLITS = ("train", "tune", "test")


def stream(label: str, seed: bytes = PUBLIC_SEED):
    """Yield 64-bit integers from SHA-256 in counter mode under a public seed."""
    counter = 0
    prefix = hashlib.sha256(seed + b"\x00corpus\x00" + label.encode()).digest()
    while True:
        block = hashlib.sha256(prefix + counter.to_bytes(8, "big")).digest()
        for offset in range(0, 32, 8):
            yield int.from_bytes(block[offset:offset + 8], "big")
        counter += 1


def identity(index: int) -> str:
    """Return the ``index``-th synthetic canonical UUIDv7 (one-based)."""
    return str(UUID(int=UUID_BASE + index))


def derived_value(index: int, namespace: str = "bench", epoch: int = 1) -> int:
    """Recompute the version 1 derivation without importing the package."""
    name = namespace.encode("ascii")
    message = (DOMAIN + len(name).to_bytes(1, "big") + name + epoch.to_bytes(4, "big")
               + UUID(identity(index)).bytes)
    return int.from_bytes(hmac.new(PUBLIC_SEED, message, hashlib.sha256).digest()[:16], "big")


def keys(population: str, count: int) -> list[int]:
    """Return ``count`` distinct admissible values in generation (not sorted) order."""
    if population not in POPULATIONS or type(count) is not int or count < 0:
        raise ValueError("unknown population or invalid count")
    seen: set[int] = set()
    result: list[int] = []

    def admit(value: int) -> None:
        if value not in RESERVED and value not in seen:
            seen.add(value)
            result.append(value)

    if population == "derived":
        index = 0
        while len(result) < count:
            index += 1
            admit(derived_value(index))
    elif population == "assigned-dense":
        # A counter issued from one arbitrary starting point.
        start = (0x5EED << 96) + 1
        for offset in range(count):
            admit(start + offset)
    elif population == "assigned-clustered":
        # Each issuer has its own 32-bit prefix and a narrow suffix range.
        source = stream("clustered")
        prefixes = [next(source) >> 32 for _ in range(CLUSTERED_ISSUERS)]
        while len(result) < count:
            draw = next(source)
            admit((prefixes[draw & (CLUSTERED_ISSUERS - 1)] << 96)
                  | ((draw >> CLUSTERED_ISSUER_BITS) & 0xFFFFFF))
    else:
        # Values shaped like UUIDv7: a millisecond clock, then 80 unpredictable bits.
        source = stream("timestamped")
        clock = 0x01890F3E7C00
        while len(result) < count:
            clock += 1 + (next(source) % 2000)
            admit((clock << 80) | (next(source) << 16) | (next(source) & 0xFFFF))
    return result


@dataclass(frozen=True, slots=True)
class Trace:
    """One query split: probe values and the member position each must resolve to."""

    split: str
    popularity: str
    probes: tuple[int, ...]
    truth: tuple[int, ...]  # position in the sorted key order, or -1 for a miss


def trace(sorted_keys: list[int], *, split: str, popularity: str, count: int,
          miss_fraction: float = 0.2) -> Trace:
    """Draw a query trace whose popularity is independent of key order.

    Half of the misses are *near* misses adjacent to a member, which defeat any
    structure that only works for values far from the stored set. The other
    half are uniform over the value space.
    """
    if split not in SPLITS or popularity not in ("uniform", "zipf") or not sorted_keys:
        raise ValueError("invalid trace request")
    members = set(sorted_keys)
    size = len(sorted_keys)
    source = stream(f"trace/{split}/{popularity}/{size}")
    # Popularity ranks are assigned by a fixed shuffle so that the most requested
    # member is unrelated to the smallest or largest value.
    order = list(range(size))
    shuffle = stream(f"popularity/{size}")
    for i in range(size - 1, 0, -1):
        j = next(shuffle) % (i + 1)
        order[i], order[j] = order[j], order[i]
    if popularity == "zipf":
        weights, total = [], 0.0
        for rank in range(1, size + 1):
            total += rank ** -1.1
            weights.append(total)
    threshold = int(miss_fraction * (1 << 32))
    probes, truth = [], []
    while len(probes) < count:
        draw = next(source)
        if (draw & 0xFFFFFFFF) < threshold:
            if draw >> 63:
                value = (next(source) << 64) | next(source)
            else:
                value = sorted_keys[next(source) % size] + (1 if (draw >> 62) & 1 else -1)
            if value in members or value in RESERVED or not 0 < value < KEY_SPACE:
                continue
            probes.append(value)
            truth.append(-1)
            continue
        if popularity == "uniform":
            position = order[next(source) % size]
        else:
            target = (next(source) / (1 << 64)) * total
            low, high = 0, size - 1
            while low < high:
                middle = (low + high) // 2
                if weights[middle] < target:
                    low = middle + 1
                else:
                    high = middle
            position = order[low]
        probes.append(sorted_keys[position])
        truth.append(position)
    return Trace(split, popularity, tuple(probes), tuple(truth))


def labels(count: int) -> list[str]:
    """Fictional prefix/suffix labels for the discovery experiments only."""
    areas = ("HARBOR", "ORCHARD", "FOUNDRY", "LANTERN", "MEADOW", "QUARRY", "TIDEPOOL", "WILLOW")
    kinds = ("TASK", "DOC", "TEAM", "NOTE", "PLAN", "LOG")
    source = stream("labels")
    seen, result = set(), []
    while len(result) < count:
        draw = next(source)
        label = f"{areas[draw % 8]}-{kinds[(draw >> 3) % 6]}-{(draw >> 8) % 100000:05d}"
        if label not in seen:
            seen.add(label)
            result.append(label)
    return result


def registry_document(values: list[int], *, namespace: str = "bench", epoch: int = 1,
                      label_width: int = 11, tags: int = 0) -> dict:
    """Build a registry-v1 document for the given values in generation order."""
    if not 5 <= label_width <= 64 or not 0 <= tags <= 16:
        raise ValueError("label width or tag count is outside the registry schema")
    digits = max(5, len(str(len(values))))
    pad = max(0, label_width - digits - 1)
    entries = []
    for index, value in enumerate(values, 1):
        entry = {"canonical_id": identity(index),
                 "callsign": f"{'B' * pad}-{index:0{digits}d}" if pad else f"B{index:0{digits}d}",
                 "code_value": f"{value:032x}"}
        if tags:
            entry["tags"] = [f"tag-{slot:02d}" for slot in range(tags)]
        entries.append(entry)
    return {"format": "callsigner-registry", "schema_version": "1.0.0", "namespace": namespace,
            "version": "1.0.0", "epoch": epoch, "generated": "2026-01-01T00:00:00Z",
            "expires": "2027-01-01T00:00:00Z", "entries": entries}


def digest_ints(values) -> str:
    """SHA-256 over the 16-byte big-endian encoding of each value, in order."""
    state = hashlib.sha256()
    for value in values:
        state.update((value & (KEY_SPACE - 1)).to_bytes(16, "big"))
    return state.hexdigest()


def manifest(population: str, count: int, *, probes: int, corpus_class: str) -> dict:
    """Pin one workload: configuration, ordered keys, traces, truth, and split sizes."""
    ordered = sorted(keys(population, count))
    traces = {}
    for popularity in ("uniform", "zipf"):
        for split in SPLITS:
            item = trace(ordered, split=split, popularity=popularity, count=probes)
            traces[f"{popularity}/{split}"] = {
                "probes": len(item.probes),
                "probe_sha256": digest_ints(item.probes),
                "truth_sha256": hashlib.sha256(
                    json.dumps(item.truth, separators=(",", ":")).encode()).hexdigest(),
                "members": sum(1 for position in item.truth if position >= 0),
                "misses": sum(1 for position in item.truth if position < 0),
            }
    return {"population": population, "keys": count, "corpus_class": corpus_class,
            "seed": "public fixture seed 00..1f; SHA-256 counter streams",
            "key_order": "ascending unsigned 128-bit integer",
            "key_sha256": digest_ints(ordered), "traces": traces}
