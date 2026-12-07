"""Approximate-membership filters placed ahead of an exact lookup.

A filter may only say "definitely absent" or "possibly present". It is built
from the complete key set and checked to admit every member, so a negative is
trustworthy for that exact set and a positive always proceeds to exact
verification. Nothing here is keyed: a party who can read the filter can find
its false positives.
"""

from __future__ import annotations

from bisect import bisect_right
import hashlib
import math


def _hashes(key: int):
    digest = hashlib.blake2b(key.to_bytes(16, "big"), digest_size=16).digest()
    return int.from_bytes(digest[:8], "big"), int.from_bytes(digest[8:], "big") | 1


class Bloom:
    """A classic Bloom filter with double hashing over a BLAKE2b digest."""

    def __init__(self, keys, bits_per_key: float):
        self.bits = max(8, math.ceil(len(keys) * bits_per_key))
        self.hashes = max(1, round(bits_per_key * math.log(2)))
        self.table = bytearray((self.bits + 7) // 8)
        self.count = len(keys)
        for key in keys:
            first, step = _hashes(key)
            for i in range(self.hashes):
                bit = (first + i * step) % self.bits
                self.table[bit >> 3] |= 1 << (bit & 7)
        if not all(key in self for key in keys):
            raise AssertionError("filter does not admit every member")

    def __contains__(self, key: int) -> bool:
        first, step = _hashes(key)
        table, bits = self.table, self.bits
        for i in range(self.hashes):
            bit = (first + i * step) % bits
            if not table[bit >> 3] & (1 << (bit & 7)):
                return False
        return True

    @property
    def nbytes(self) -> int:
        return len(self.table)

    def expected_false_positive_rate(self) -> float:
        if not self.count:
            return 0.0
        return (1 - math.exp(-self.hashes * self.count / self.bits)) ** self.hashes


class PrefixScoreFilter:
    """A learned-filter stand-in: a density score per value prefix, then backups.

    The "model" is the member count of each ``prefix_bits`` bucket, learned from
    the keys. Buckets are split into score regions; each region gets its own
    backup Bloom filter, sized so that sparse regions (few members) spend few
    bits. A region with no members rejects without any filter. This is the
    partitioned design reduced to a feature that is cheap to evaluate exactly.
    With keys that carry no prefix structure every bucket scores alike and the
    design collapses to one Bloom filter plus the model's overhead.
    """

    def __init__(self, keys, total_bits_per_key: float, prefix_bits: int = 12, regions: int = 4):
        self.shift = 128 - prefix_bits
        counts: dict[int, int] = {}
        for key in keys:
            counts[key >> self.shift] = counts.get(key >> self.shift, 0) + 1
        # Occupied buckets are ranked by density and cut into equal-population regions.
        ranked = sorted(counts, key=lambda bucket: (counts[bucket], bucket))
        self.region_of: dict[int, int] = {}
        groups: list[list[int]] = [[] for _ in range(regions)]
        running, total = 0, len(keys) or 1
        for bucket in ranked:
            region = min(regions - 1, running * regions // total)
            self.region_of[bucket] = region
            running += counts[bucket]
        for key in keys:
            groups[self.region_of[key >> self.shift]].append(key)
        self.model_bytes = 3 * len(counts)  # bucket id and region per occupied bucket
        budget = max(1.0, total_bits_per_key - 8 * self.model_bytes / total)
        self.backups = [Bloom(group, budget) if group else None for group in groups]
        self.buckets = sorted(counts)
        self.occupied_fraction = len(counts) / (1 << prefix_bits)
        if not all(key in self for key in keys):
            raise AssertionError("filter does not admit every member")

    def __contains__(self, key: int) -> bool:
        region = self.region_of.get(key >> self.shift)
        if region is None:
            return False
        return key in self.backups[region]

    @property
    def nbytes(self) -> int:
        return self.model_bytes + sum(b.nbytes for b in self.backups if b is not None)


NO_SIGNAL_AUC = 0.5
"""Area under the ROC curve of a score that cannot tell a member from a non-member."""


def prefix_signal(keys, negatives, prefix_bits: int = 12) -> float:
    """Area under the ROC curve of the bucket-density score, members vs negatives.

    0.5 means the score cannot tell a member from a non-member. Members are
    scored leave-one-out, so a negative placed next to a member shares its
    bucket and scores one higher: values at or below 0.5 all mean "no signal".
    """
    shift = 128 - prefix_bits
    counts: dict[int, int] = {}
    for key in keys:
        counts[key >> shift] = counts.get(key >> shift, 0) + 1
    # Leave-one-out for members so a key does not vote for itself.
    positive = sorted(counts[key >> shift] - 1 for key in keys)
    negative = sorted(counts.get(value >> shift, 0) for value in negatives)
    if not positive or not negative:
        return NO_SIGNAL_AUC
    wins = 0.0
    for score in positive:
        below = bisect_right(negative, score - 1)
        ties = bisect_right(negative, score) - below
        wins += below + ties / 2
    return wins / (len(positive) * len(negative))


class SandwichCascade:
    """The smallest cascade: a pre-filter, then the score model and its backups.

    The cascaded design chains models and filters and optimizes their sizes
    jointly. This is its two-stage instance with a fixed split of the byte
    budget, so it bounds what a cascade can do here without the optimizer.
    A value must pass the pre-filter and then the partitioned score filter.
    """

    def __init__(self, keys, total_bits_per_key: float, pre_share: float = 0.3):
        self.pre = Bloom(keys, max(1.0, total_bits_per_key * pre_share))
        self.rest = PrefixScoreFilter(keys, max(1.0, total_bits_per_key * (1 - pre_share)))
        if not all(key in self for key in keys):
            raise AssertionError("filter does not admit every member")

    def __contains__(self, key: int) -> bool:
        return key in self.pre and key in self.rest

    @property
    def nbytes(self) -> int:
        return self.pre.nbytes + self.rest.nbytes


class CountingBloom:
    """A counting Bloom filter with four-bit saturating counters.

    The smallest counter among a value's cells is a certainty signal that a
    plain bit filter cannot give: a member raises every one of its cells, so a
    larger minimum is likelier to be a true member. Each cell costs four bits,
    so at an equal byte budget it has a quarter of the cells.
    """

    def __init__(self, keys, bits_per_key: float):
        self.cells = max(8, math.ceil(len(keys) * bits_per_key / 4))
        self.hashes = max(1, round(bits_per_key / 4 * math.log(2)))
        self.table = bytearray(self.cells)
        for key in keys:
            first, step = _hashes(key)
            for i in range(self.hashes):
                cell = (first + i * step) % self.cells
                if self.table[cell] < 15:
                    self.table[cell] += 1
        if not all(key in self for key in keys):
            raise AssertionError("filter does not admit every member")

    def certainty(self, key: int) -> int:
        """Smallest counter over the value's cells; zero proves absence."""
        first, step = _hashes(key)
        return min(self.table[(first + i * step) % self.cells] for i in range(self.hashes))

    def __contains__(self, key: int) -> bool:
        return self.certainty(key) > 0

    @property
    def nbytes(self) -> int:
        return (self.cells + 1) // 2
