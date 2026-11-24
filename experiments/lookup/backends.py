"""Exact lookup structures over one immutable sorted key table.

Every structure answers ``find(key) -> position | -1`` for an integer key,
where ``position`` indexes the ascending key order. A model may only narrow
the search. Each one records, at build time, the largest distance between its
prediction and the true position over *all* members; the search window uses
that verified error, so a member is always inside its window and a window
without the key proves the key is absent.
"""

from __future__ import annotations

from array import array
from bisect import bisect_left, bisect_right
import sys

KEY_BITS = 128


class BuildLimit(Exception):
    """A declared construction budget was exceeded; no structure was produced."""


def deep_size(value, seen=None) -> int:
    """Approximate resident bytes of a container graph (CPython ``getsizeof``)."""
    seen = set() if seen is None else seen
    if id(value) in seen:
        return 0
    seen.add(id(value))
    size = sys.getsizeof(value)
    if isinstance(value, dict):
        size += sum(deep_size(k, seen) + deep_size(v, seen) for k, v in value.items())
    elif isinstance(value, (list, tuple)):
        size += sum(deep_size(item, seen) for item in value)
    return size


class Backend:
    name = "backend"
    model_parameters = 0  # serialized bytes beyond the 16-byte keys themselves

    def __init__(self, keys: list[int]):
        if any(a >= b for a, b in zip(keys, keys[1:], strict=False)):
            raise ValueError("keys must be strictly increasing")
        self.keys = keys
        self.size = len(keys)

    def find(self, key: int) -> int:  # pragma: no cover - interface
        raise NotImplementedError

    def window(self, key: int) -> int:
        """Number of table slots the final exact search may touch for ``key``."""
        return self.size

    def resident_bytes(self) -> int:
        return deep_size(self.keys)

    def serialized_bytes(self) -> int:
        """Bytes of a compact sidecar: 16 per key plus model parameters."""
        return 16 * self.size + self.model_parameters


class DictHex(Backend):
    """The shipped resolver's shape: a hash map keyed by lowercase hexadecimal."""

    name = "dict-hex"

    def __init__(self, keys):
        super().__init__(keys)
        self.table = {f"{key:032x}": position for position, key in enumerate(keys)}

    def find(self, key):
        return self.table.get(f"{key:032x}", -1)

    def window(self, key):
        return 1

    def resident_bytes(self):
        return deep_size(self.table)

    def serialized_bytes(self):
        return self.resident_bytes()


class DictInt(Backend):
    """A hash map keyed by the integer value, avoiding the hexadecimal text."""

    name = "dict-int"

    def __init__(self, keys):
        super().__init__(keys)
        self.table = {key: position for position, key in enumerate(keys)}

    def find(self, key):
        return self.table.get(key, -1)

    def window(self, key):
        return 1

    def resident_bytes(self):
        return deep_size(self.table)

    def serialized_bytes(self):
        return self.resident_bytes()


class SortedSearch(Backend):
    """Binary search over the whole table."""

    name = "sorted-bisect"

    def find(self, key):
        position = bisect_left(self.keys, key)
        return position if position < self.size and self.keys[position] == key else -1


class PrefixDirectory(Backend):
    """Offsets by the top ``bits`` of the key, then binary search in one bucket."""

    name = "prefix-directory"

    def __init__(self, keys, bits: int | None = None):
        super().__init__(keys)
        self.bits = max(1, min(24, (len(keys) or 1).bit_length() - 2)) if bits is None else bits
        self.shift = KEY_BITS - self.bits
        offsets = array("I", [0]) * ((1 << self.bits) + 1)
        for key in keys:
            offsets[(key >> self.shift) + 1] += 1
        for bucket in range(1 << self.bits):
            offsets[bucket + 1] += offsets[bucket]
        self.offsets = offsets
        self.model_parameters = offsets.itemsize * len(offsets)
        self.largest_bucket = max((offsets[i + 1] - offsets[i] for i in range(1 << self.bits)),
                                  default=0)

    def find(self, key):
        bucket = key >> self.shift
        low, high = self.offsets[bucket], self.offsets[bucket + 1]
        position = bisect_left(self.keys, key, low, high)
        return position if position < high and self.keys[position] == key else -1

    def window(self, key):
        bucket = key >> self.shift
        return self.offsets[bucket + 1] - self.offsets[bucket]

    def resident_bytes(self):
        return super().resident_bytes() + sys.getsizeof(self.offsets)


class _Windowed(Backend):
    """Shared verified-window search for the rank models."""

    error = 0

    def predict(self, key: int) -> int:  # pragma: no cover - interface
        raise NotImplementedError

    def verify(self) -> None:
        """Measure the exact maximum error over every member, then fix the window."""
        self.error = max((abs(self.predict(key) - position)
                          for position, key in enumerate(self.keys)), default=0)

    def find(self, key):
        guess = self.predict(key)
        # A value far outside a segment can extrapolate past the table. Clamping
        # is monotone, so it cannot move a member outside its verified window.
        if guess > self.size:
            guess = self.size
        elif guess < 0:
            guess = 0
        low = guess - self.error
        high = guess + self.error + 1
        if low < 0:
            low = 0
        if high > self.size:
            high = self.size
        position = bisect_left(self.keys, key, low, high)
        return position if position < high and self.keys[position] == key else -1

    def window(self, key):
        guess = min(self.size, max(0, self.predict(key)))
        return max(0, min(self.size, guess + self.error + 1) - max(0, guess - self.error))


class UniformInterpolation(_Windowed):
    """One line through the whole value space: position ≈ floor(key * n / 2**128)."""

    name = "uniform-interpolation"

    def __init__(self, keys):
        super().__init__(keys)
        self.model_parameters = 8
        self.verify()

    def predict(self, key):
        return (key * self.size) >> KEY_BITS


def _cone_segments(keys: list[int], epsilon: int, max_segments: int | None):
    """Greedy shrinking-cone segmentation with exact integer slope bounds.

    Each segment starts at a key and keeps the interval of slopes for which
    every later key in the segment is predicted within ``epsilon`` positions.
    Slopes are compared as integer fractions by cross-multiplication.
    """
    segments = []  # (first_key, first_position, slope_numerator, slope_denominator)
    index, size = 0, len(keys)
    while index < size:
        origin_key, origin = keys[index], index
        low_n, low_d, high_n, high_d = 0, 1, 1, 0  # slope in [0, +infinity)
        cursor = index + 1
        while cursor < size:
            dx = keys[cursor] - origin_key
            dy = cursor - origin
            need_low, need_high = max(0, dy - epsilon), dy + epsilon
            # Intersect [low, high] with [need_low/dx, need_high/dx].
            new_low_n, new_low_d = (need_low, dx) if need_low * low_d > low_n * dx else (low_n, low_d)
            if high_d == 0 or need_high * high_d < high_n * dx:
                new_high_n, new_high_d = need_high, dx
            else:
                new_high_n, new_high_d = high_n, high_d
            if new_low_n * new_high_d > new_high_n * new_low_d:
                break
            low_n, low_d, high_n, high_d = new_low_n, new_low_d, new_high_n, new_high_d
            cursor += 1
        if high_d == 0:
            numerator, denominator = 0, 1
        else:
            numerator = low_n * high_d + high_n * low_d
            denominator = 2 * low_d * high_d
        segments.append((origin_key, origin, numerator, denominator))
        if max_segments is not None and len(segments) > max_segments:
            raise BuildLimit("segment budget exceeded")
        index = cursor
    return segments


class PiecewiseLinear(_Windowed):
    """Bounded piecewise-linear rank prediction with checked fixed-point slopes.

    A slope is stored as ``floor(slope * 2**SHIFT)``; the prediction is
    ``first_position + ((key - first_key) * slope) >> SHIFT`` in full-width
    integer arithmetic. Flooring can move a prediction, so the declared
    ``epsilon`` is a construction target and :attr:`error` is the proven bound.
    """

    name = "piecewise-linear"
    SHIFT = 160
    SEGMENT_BYTES = 16 + 4 + 24  # first key, first position, fixed-point slope

    def __init__(self, keys, epsilon: int = 8, max_segments: int | None = None):
        super().__init__(keys)
        self.epsilon = epsilon
        raw = _cone_segments(keys, epsilon, max_segments)
        self.starts = [item[0] for item in raw]
        self.bases = [item[1] for item in raw]
        self.slopes = [(item[2] << self.SHIFT) // item[3] for item in raw]
        self.segments = len(raw)
        self.model_parameters = self.SEGMENT_BYTES * self.segments
        self.verify()

    def predict(self, key):
        segment = bisect_right(self.starts, key) - 1
        if segment < 0:
            return 0
        return self.bases[segment] + (((key - self.starts[segment]) * self.slopes[segment])
                                      >> self.SHIFT)

    def resident_bytes(self):
        return (super().resident_bytes() + deep_size(self.starts) + deep_size(self.bases)
                + deep_size(self.slopes))


class RecursiveLinear(PiecewiseLinear):
    """A PGM-style index: the segment table is itself indexed by segments.

    The leaf level is the greedy segmentation above, not the optimal
    segmentation of the reference PGM-index, so its segment count is an upper
    bound on what that construction would need for the same ``epsilon``.
    """

    name = "recursive-linear"

    def __init__(self, keys, epsilon: int = 8, max_segments: int | None = None):
        self.upper = []
        super().__init__(keys, epsilon, max_segments)
        level = self.starts
        upper = []
        while len(level) > 32:
            model = PiecewiseLinear(level, epsilon)
            upper.append(model)
            self.model_parameters += model.model_parameters
            level = model.starts
        self.upper = upper[::-1]
        self.verify()

    def predict(self, key):
        # Each upper level narrows the search for the last start key <= key in
        # the level below it; the leaf segment then predicts the position.
        levels = [*self.upper, self]
        slot = bisect_right(levels[0].starts, key) - 1
        for model, below in zip(levels, levels[1:], strict=False):
            if slot < 0:
                return 0
            guess = model.bases[slot] + (((key - model.starts[slot]) * model.slopes[slot])
                                         >> self.SHIFT)
            guess = min(len(below.starts), max(0, guess))
            low = max(0, guess - model.error - 1)
            high = min(len(below.starts), guess + model.error + 2)
            slot = bisect_right(below.starts, key, low, high) - 1
        if slot < 0:
            return 0
        return self.bases[slot] + (((key - self.starts[slot]) * self.slopes[slot]) >> self.SHIFT)


class RadixSpline(_Windowed):
    """An error-bounded linear spline over the keys, entered through a radix table."""

    name = "radix-spline"

    def __init__(self, keys, epsilon: int = 8, radix_bits: int = 12,
                 max_segments: int | None = None):
        super().__init__(keys)
        self.epsilon = epsilon
        knots = self._corridor(keys, epsilon, max_segments)
        self.knot_keys = [keys[i] for i in knots]
        self.knot_positions = knots
        self.radix_bits = radix_bits
        self.shift = KEY_BITS - radix_bits
        table = array("I", [0]) * ((1 << radix_bits) + 1)
        for key in self.knot_keys:
            table[(key >> self.shift) + 1] += 1
        for bucket in range(1 << radix_bits):
            table[bucket + 1] += table[bucket]
        self.table = table
        self.segments = max(0, len(knots) - 1)
        self.model_parameters = 20 * len(knots) + table.itemsize * len(table)
        self.verify()

    @staticmethod
    def _corridor(keys, epsilon, max_segments):
        size = len(keys)
        if size <= 2:
            return list(range(size))
        knots = [0]
        base = 0
        up_n, up_d = 1 + epsilon, keys[1] - keys[0]
        low_n, low_d = max(0, 1 - epsilon), keys[1] - keys[0]
        for index in range(2, size):
            dx, dy = keys[index] - keys[base], index - base
            # Outside the corridor: the previous point becomes a knot.
            if dy * up_d > up_n * dx or dy * low_d < low_n * dx:
                base = index - 1
                knots.append(base)
                if max_segments is not None and len(knots) > max_segments:
                    raise BuildLimit("segment budget exceeded")
                dx, dy = keys[index] - keys[base], index - base
                up_n, up_d, low_n, low_d = dy + epsilon, dx, max(0, dy - epsilon), dx
                continue
            if (dy + epsilon) * up_d < up_n * dx:
                up_n, up_d = dy + epsilon, dx
            if max(0, dy - epsilon) * low_d > low_n * dx:
                low_n, low_d = max(0, dy - epsilon), dx
        knots.append(size - 1)
        return knots

    def predict(self, key):
        if self.size == 0:
            return 0
        if len(self.knot_keys) == 1:
            return 0
        bucket = key >> self.shift
        low, high = self.table[bucket], self.table[bucket + 1]
        right = bisect_right(self.knot_keys, key, low, high)
        if right <= 0:
            return 0
        if right >= len(self.knot_keys):
            return self.size - 1
        x0, x1 = self.knot_keys[right - 1], self.knot_keys[right]
        y0, y1 = self.knot_positions[right - 1], self.knot_positions[right]
        return y0 + ((key - x0) * (y1 - y0)) // (x1 - x0)

    def resident_bytes(self):
        return (super().resident_bytes() + deep_size(self.knot_keys)
                + deep_size(self.knot_positions) + sys.getsizeof(self.table))


EXACT = (DictHex, DictInt, SortedSearch, PrefixDirectory)
MODELS = (UniformInterpolation, PiecewiseLinear, RecursiveLinear, RadixSpline)
ALL = EXACT + MODELS
