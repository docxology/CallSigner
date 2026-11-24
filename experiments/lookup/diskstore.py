"""A compact file-resident exact store for one validated snapshot, for measurement.

Layout (big-endian)::

    magic "CSDB" | version u16 | slot bytes u16 | registry sha256 (32) | entries u32
    | key region | value region | sha256 of everything above (32)

Two layouts share the format. *Separated* keeps all 16-byte keys together and
each key's value elsewhere, reached through an 8-byte (offset, length) pair.
*Inline* stores each value in a fixed-size slot directly after its key, the
shape of a sorted run. Reads go through ``os.pread`` so every byte and every
4 KiB page a lookup touches can be counted.

This is acceleration data like the sidecar: it is built from an admitted
registry and never replaces one. ``verify=True`` checks the trailer, which
reads the whole file; skipping it trusts the local cache directory.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sqlite3
import struct

from callsigner.registry import Registry

MAGIC = b"CSDB"
HEADER = struct.Struct(">4sHH32sI")
PAGE = 4096


class StoreError(Exception):
    """The file is not a complete store for this use."""


def _records(registry: Registry, payload_bytes: int):
    rows = []
    for entry in registry.entries:
        record = json.dumps(entry.to_dict(), sort_keys=True, separators=(",", ":")).encode()
        # Padding stands in for a larger attached record or document.
        rows.append((bytes.fromhex(entry.code_value), record + b" " * max(0, payload_bytes - len(record))))
    return sorted(rows)


def build(registry: Registry, *, inline: bool, payload_bytes: int = 0) -> bytes:
    rows = _records(registry, payload_bytes)
    if inline:
        slot = max(len(value) for _, value in rows) + 4 if rows else 4
        region = b"".join(key + struct.pack(">I", len(value)) + value.ljust(slot - 4, b"\0")
                          for key, value in rows)
        body = HEADER.pack(MAGIC, 1, slot, bytes.fromhex(registry.sha256), len(rows)) + region
    else:
        offset, index, values = 0, [], []
        for _, value in rows:
            index.append(struct.pack(">II", offset, len(value)))
            values.append(value)
            offset += len(value)
        body = (HEADER.pack(MAGIC, 1, 0, bytes.fromhex(registry.sha256), len(rows))
                + b"".join(key for key, _ in rows) + b"".join(index) + b"".join(values))
    return body + hashlib.sha256(body).digest()


def publish(path: Path, payload: bytes) -> None:
    """Write, flush, sync, then rename: a reader sees the old file or the new one."""
    pending = path.with_name(path.name + ".pending")
    with open(pending, "wb") as stream:
        stream.write(payload)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(pending, path)


class Store:
    def __init__(self, path: Path, registry_sha256: str, *, verify: bool = True):
        self.fd = os.open(path, os.O_RDONLY)
        self.bytes_read = 0
        self.pages: set[int] = set()
        size = os.fstat(self.fd).st_size
        if size < HEADER.size + 32:
            self.close()
            raise StoreError("truncated")
        magic, version, self.slot, parent, self.entries = HEADER.unpack(self._read(0, HEADER.size))
        if magic != MAGIC or version != 1:
            self.close()
            raise StoreError("unsupported-format")
        if parent.hex() != registry_sha256:
            self.close()
            raise StoreError("stale-parent")
        self.keys_at = HEADER.size
        if self.slot:
            expected = self.keys_at + self.entries * (16 + self.slot) + 32
        else:
            self.index_at = self.keys_at + 16 * self.entries
            self.values_at = self.index_at + 8 * self.entries
            expected = None
        if expected is not None and size != expected:
            self.close()
            raise StoreError("truncated")
        if verify:
            body = self._read(0, size - 32)
            if hashlib.sha256(body).digest() != self._read(size - 32, 32):
                self.close()
                raise StoreError("damaged")
        self.reset()

    def _read(self, offset: int, length: int) -> bytes:
        data = os.pread(self.fd, length, offset)
        self.bytes_read += len(data)
        self.pages.update(range(offset // PAGE, (offset + max(length, 1) - 1) // PAGE + 1))
        return data

    def reset(self) -> None:
        self.bytes_read = 0
        self.pages = set()

    def _key(self, position: int) -> bytes:
        stride = 16 + self.slot if self.slot else 16
        return self._read(self.keys_at + stride * position, 16)

    def get(self, key: bytes) -> bytes | None:
        low, high = 0, self.entries
        while low < high:
            middle = (low + high) // 2
            if self._key(middle) < key:
                low = middle + 1
            else:
                high = middle
        if low == self.entries or self._key(low) != key:
            return None
        if self.slot:
            at = self.keys_at + (16 + self.slot) * low + 16
            (length,) = struct.unpack(">I", self._read(at, 4))
            return self._read(at + 4, length)
        offset, length = struct.unpack(">II", self._read(self.index_at + 8 * low, 8))
        return self._read(self.values_at + offset, length)

    def scan_keys(self) -> int:
        """Read every key in order, as a range scan over keys alone would."""
        return sum(1 for position in range(self.entries) if self._key(position))

    def close(self) -> None:
        os.close(self.fd)


def build_sqlite(path: Path, registry: Registry, payload_bytes: int = 0) -> None:
    """A conventional embedded exact baseline: one indexed table in SQLite."""
    connection = sqlite3.connect(path)
    with connection:
        connection.execute("CREATE TABLE entries (value BLOB PRIMARY KEY, record BLOB NOT NULL) "
                           "WITHOUT ROWID")
        connection.executemany("INSERT INTO entries VALUES (?, ?)", _records(registry, payload_bytes))
    connection.close()


def sqlite_get(path: Path, key: bytes) -> bytes | None:
    connection = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        row = connection.execute("SELECT record FROM entries WHERE value = ?", (key,)).fetchone()
    finally:
        connection.close()
    return None if row is None else row[0]
