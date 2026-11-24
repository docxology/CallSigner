"""An optional, verifiable index sidecar for one immutable registry snapshot.

The sidecar is acceleration data, never an authority. It is admitted only
after (1) structural checks under fixed budgets, (2) a binding check against
the validated parent registry's canonical digest and scope, and (3) a semantic
check that rebuilds every key, reference, and model window from the registry
itself. Step 3 is what makes a lookup through the sidecar equal to the exact
lookup; the trailer digest only detects accidental damage. Any failure yields
a named diagnostic and the caller keeps using the registry's exact path.

Layout (big-endian), version 1::

    magic "CSIX" | version u16 | algorithm u8 | flags u8 | epsilon u32
    | registry sha256 (32) | namespace length u8 | namespace | epoch u32
    | entries u32 | segments u32 | proven error u32
    | keys: entries * 16 bytes, strictly increasing
    | references: entries * u32, position in the registry's canonical UUID order
    | segments: each first key (16) | first position u32 | slope (24, fixed point 2**-160)
    | sha256 of everything above (32)
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import dataclass
import hashlib
import os
from pathlib import Path
import struct
import time

from callsigner.codec import Code
from callsigner.errors import RegistryError
from callsigner.registry import Identity, Registry

from .backends import BuildLimit, _cone_segments

MAGIC = b"CSIX"
VERSION = 1
ALGORITHM_SORTED = 0      # binary search over the whole table
ALGORITHM_PIECEWISE = 1   # bounded piecewise-linear window, then binary search
SHIFT = 160
SEGMENT_BYTES = 16 + 4 + 24

MAX_SIDECAR_BYTES = 4 * 1024 * 1024
MAX_SEGMENTS = 16_384
MAX_EPSILON = 4_096
MAX_BUILD_SECONDS = 30.0
MAX_CACHE_FILES = 16


class SidecarUnavailable(Exception):
    """The optional accelerator cannot be used. ``reason`` is a stable code.

    The message never includes key material, labels, or record content.
    """

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def build(registry: Registry, *, algorithm: int = ALGORITHM_PIECEWISE, epsilon: int = 8,
          max_segments: int = MAX_SEGMENTS, max_seconds: float = MAX_BUILD_SECONDS) -> bytes:
    """Construct the sidecar deterministically from an admitted snapshot."""
    if not isinstance(registry, Registry):
        raise SidecarUnavailable("parent-not-validated")
    if algorithm not in (ALGORITHM_SORTED, ALGORITHM_PIECEWISE) or not 0 <= epsilon <= MAX_EPSILON:
        raise SidecarUnavailable("unsupported-parameters")
    started = time.monotonic()
    pairs = sorted((int(entry.code_value, 16), position)
                   for position, entry in enumerate(registry.entries))
    keys = [key for key, _ in pairs]
    segments, error = [], 0
    if algorithm == ALGORITHM_PIECEWISE:
        try:
            raw = _cone_segments(keys, epsilon, max_segments)
        except BuildLimit as exc:
            raise SidecarUnavailable("segment-budget-exceeded") from exc
        segments = [(first, base, (numerator << SHIFT) // denominator)
                    for first, base, numerator, denominator in raw]
        if any(slope >= 1 << 192 for _, _, slope in segments):
            raise SidecarUnavailable("slope-out-of-range")
        error = _proven_error(keys, segments)
    if time.monotonic() - started > max_seconds:
        raise SidecarUnavailable("build-time-budget-exceeded")
    namespace = registry.namespace.encode("ascii")
    body = b"".join((
        MAGIC, struct.pack(">HBBI", VERSION, algorithm, 0, epsilon),
        bytes.fromhex(registry.sha256), bytes([len(namespace)]), namespace,
        struct.pack(">IIII", registry.epoch, len(keys), len(segments), error),
        b"".join(key.to_bytes(16, "big") for key in keys),
        b"".join(struct.pack(">I", position) for _, position in pairs),
        b"".join(first.to_bytes(16, "big") + struct.pack(">I", base) + slope.to_bytes(24, "big")
                 for first, base, slope in segments),
    ))
    if len(body) + 32 > MAX_SIDECAR_BYTES:
        raise SidecarUnavailable("sidecar-byte-budget-exceeded")
    return body + hashlib.sha256(body).digest()


def _predict(segments, starts, key: int, size: int) -> int:
    slot = bisect_right(starts, key) - 1
    if slot < 0:
        return 0
    first, base, slope = segments[slot]
    return min(size, base + (((key - first) * slope) >> SHIFT))


def _proven_error(keys, segments) -> int:
    starts = [first for first, _, _ in segments]
    return max((abs(_predict(segments, starts, key, len(keys)) - position)
                for position, key in enumerate(keys)), default=0)


@dataclass(frozen=True, slots=True)
class Sidecar:
    """An admitted sidecar. Construct only with :func:`admit`."""

    registry_sha256: str
    algorithm: int
    epsilon: int
    error: int
    keys: tuple[int, ...]
    references: tuple[int, ...]
    segments: tuple[tuple[int, int, int], ...]
    starts: tuple[int, ...]

    def position(self, key: int) -> int:
        """Return the table position of ``key`` or -1. A miss here is exact."""
        size = len(self.keys)
        if self.algorithm == ALGORITHM_SORTED:
            low, high = 0, size
        else:
            guess = _predict(self.segments, self.starts, key, size)
            low, high = max(0, guess - self.error), min(size, guess + self.error + 1)
        position = bisect_left(self.keys, key, low, high)
        return position if position < high and self.keys[position] == key else -1


def admit(payload: bytes, registry: Registry) -> Sidecar:
    """Validate ``payload`` against ``registry`` or raise :class:`SidecarUnavailable`."""
    if not isinstance(registry, Registry):
        raise SidecarUnavailable("parent-not-validated")
    if type(payload) is not bytes or len(payload) > MAX_SIDECAR_BYTES:
        raise SidecarUnavailable("sidecar-byte-budget-exceeded")
    if len(payload) < 4 + 8 + 32 + 1 + 16 + 32:
        raise SidecarUnavailable("truncated")
    if payload[:4] != MAGIC:
        raise SidecarUnavailable("not-a-sidecar")
    version, algorithm, flags, epsilon = struct.unpack_from(">HBBI", payload, 4)
    if version != VERSION or flags != 0 or algorithm not in (ALGORITHM_SORTED, ALGORITHM_PIECEWISE):
        raise SidecarUnavailable("unsupported-format")
    if epsilon > MAX_EPSILON:
        raise SidecarUnavailable("unsupported-parameters")
    cursor = 12
    parent = payload[cursor:cursor + 32].hex()
    cursor += 32
    length = payload[cursor]
    cursor += 1
    if len(payload) < cursor + length + 16 + 32:
        raise SidecarUnavailable("truncated")
    namespace = payload[cursor:cursor + length]
    cursor += length
    epoch, entries, segment_count, error = struct.unpack_from(">IIII", payload, cursor)
    cursor += 16
    if segment_count > MAX_SEGMENTS or (algorithm == ALGORITHM_SORTED and segment_count):
        raise SidecarUnavailable("segment-budget-exceeded")
    expected = cursor + entries * 20 + segment_count * SEGMENT_BYTES + 32
    if len(payload) < expected:
        raise SidecarUnavailable("truncated")
    if len(payload) > expected:
        raise SidecarUnavailable("trailing-bytes")
    if hashlib.sha256(payload[:-32]).digest() != payload[-32:]:
        raise SidecarUnavailable("damaged")
    # Binding: a well-formed sidecar for another snapshot or scope is stale here.
    if (parent != registry.sha256 or namespace != registry.namespace.encode("ascii")
            or epoch != registry.epoch):
        raise SidecarUnavailable("stale-parent")
    if entries != len(registry.entries):
        raise SidecarUnavailable("inconsistent-with-parent")
    keys = tuple(int.from_bytes(payload[cursor + 16 * i:cursor + 16 * i + 16], "big")
                 for i in range(entries))
    cursor += 16 * entries
    references = struct.unpack_from(f">{entries}I", payload, cursor)
    cursor += 4 * entries
    segments = []
    for _ in range(segment_count):
        first = int.from_bytes(payload[cursor:cursor + 16], "big")
        base = struct.unpack_from(">I", payload, cursor + 16)[0]
        segments.append((first, base, int.from_bytes(payload[cursor + 20:cursor + 44], "big")))
        cursor += SEGMENT_BYTES
    # Semantic validation, independent of the trailer digest.
    if any(a >= b for a, b in zip(keys, keys[1:], strict=False)):
        raise SidecarUnavailable("keys-not-strictly-increasing")
    if sorted(references) != list(range(entries)):
        raise SidecarUnavailable("references-not-a-permutation")
    for key, reference in zip(keys, references, strict=False):
        if int(registry.entries[reference].code_value, 16) != key:
            raise SidecarUnavailable("inconsistent-with-parent")
    starts = tuple(first for first, _, _ in segments)
    if any(a >= b for a, b in zip(starts, starts[1:], strict=False)) or any(base > entries for _, base, _ in segments):
        raise SidecarUnavailable("segments-malformed")
    if algorithm == ALGORITHM_PIECEWISE and _proven_error(keys, segments) > error:
        raise SidecarUnavailable("window-does-not-cover-members")
    return Sidecar(parent, algorithm, epsilon, error, keys, tuple(references), tuple(segments), starts)


class Resolver:
    """Exact lookup with an optional sidecar and counted, content-free diagnostics.

    The result and every error are those of ``Registry.expand_decoded``. The
    counters record how often the accelerator was used, why it was unavailable,
    and how many times its answer disagreed with the exact path during an
    audited lookup. They hold no key, label, or identity.
    """

    def __init__(self, registry: Registry, payload: bytes | None = None, *, audit: bool = False):
        self.registry = registry
        self.sidecar: Sidecar | None = None
        self.unavailable: str | None = "not-supplied" if payload is None else None
        self.audit = audit
        self.counts = {"accelerated": 0, "fallback": 0, "mismatch": 0}
        if payload is not None:
            try:
                self.sidecar = admit(payload, registry)
            except SidecarUnavailable as exc:
                self.unavailable = exc.reason

    def expand_decoded(self, parsed: Code) -> Identity:
        if self.sidecar is None or type(parsed) is not Code:
            self.counts["fallback"] += 1
            return self.registry.expand_decoded(parsed)
        if parsed.namespace != self.registry.namespace or parsed.epoch != self.registry.epoch:
            raise RegistryError("code namespace or epoch does not match this registry")
        position = self.sidecar.position(int.from_bytes(parsed.value, "big"))
        self.counts["accelerated"] += 1
        found = None if position < 0 else self.registry.entries[self.sidecar.references[position]]
        if self.audit:
            try:
                exact = self.registry.expand_decoded(parsed)
            except RegistryError:
                exact = None
            if exact is not found:
                self.counts["mismatch"] += 1
                found = exact
        if found is None:
            raise RegistryError("code is not present in this registry snapshot")
        return found


class Cache:
    """Per-snapshot sidecar files with atomic publication and bounded size.

    A file name is the parent digest plus format, algorithm, and epsilon, so a
    new registry version or epoch (a new digest) never reuses an old sidecar.
    Readers open a complete file or none: publication is write, flush, fsync,
    then rename. An interrupted build leaves only a ``.pending`` file, which no
    reader opens and which :meth:`clean` removes.
    """

    def __init__(self, directory: Path, *, max_files: int = MAX_CACHE_FILES):
        self.directory = Path(directory)
        self.max_files = max_files
        self.stats = {"built": 0, "reused": 0, "rejected": 0}

    def path(self, registry: Registry, algorithm: int, epsilon: int) -> Path:
        return self.directory / f"{registry.sha256}.v{VERSION}.a{algorithm}.e{epsilon}.csix"

    def publish(self, registry: Registry, payload: bytes, algorithm: int, epsilon: int) -> Path:
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        target = self.path(registry, algorithm, epsilon)
        pending = target.with_name(f"{target.name}.{os.getpid()}.pending")
        with open(pending, "xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(pending, target)
        return target

    def load(self, registry: Registry, *, algorithm: int = ALGORITHM_PIECEWISE,
             epsilon: int = 8) -> Sidecar:
        """Return an admitted sidecar, building and publishing it when needed."""
        target = self.path(registry, algorithm, epsilon)
        try:
            with open(target, "rb") as stream:
                payload = stream.read(MAX_SIDECAR_BYTES + 1)
        except FileNotFoundError:
            payload = None
        if payload is not None:
            try:
                sidecar = admit(payload, registry)
                self.stats["reused"] += 1
                return sidecar
            except SidecarUnavailable:
                # A damaged or foreign file is rebuilt from the registry, never trusted.
                self.stats["rejected"] += 1
        payload = build(registry, algorithm=algorithm, epsilon=epsilon)
        if len(self.files()) >= self.max_files:
            raise SidecarUnavailable("cache-full")
        self.publish(registry, payload, algorithm, epsilon)
        self.stats["built"] += 1
        return admit(payload, registry)

    def files(self) -> list[Path]:
        return sorted(self.directory.glob("*.csix")) if self.directory.is_dir() else []

    def clean(self, keep: set[str] = frozenset()) -> list[str]:
        """Remove interrupted builds and sidecars whose parent digest is not kept."""
        removed = []
        if not self.directory.is_dir():
            return removed
        for path in sorted(self.directory.iterdir()):
            stale = path.name.endswith(".pending") or (
                path.suffix == ".csix" and path.name.split(".")[0] not in keep)
            if stale and path.is_file() and not path.is_symlink():
                path.unlink()
                removed.append(path.name)
        return removed


def break_even(build_seconds: float, admit_seconds: float, exact_seconds: float,
               accelerated_seconds: float, processes: int = 1) -> float | None:
    """Lookups needed before a sidecar repays its cost, or ``None`` if it never does.

    The build is paid once per snapshot. Admission is paid once per process
    that loads the sidecar. Both are in seconds, as are the per-lookup costs.
    """
    saving = exact_seconds - accelerated_seconds
    if saving <= 0:
        return None
    return (build_seconds + processes * admit_seconds) / saving
