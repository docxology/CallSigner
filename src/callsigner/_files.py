"""Bounded regular-file reads using only the standard library."""

from __future__ import annotations

import os
from pathlib import Path
import stat

from .errors import CallSignerError


def _open_nonblocking(path: str, flags: int) -> int:
    # A FIFO must open without waiting for a writer so fstat can reject it.
    return os.open(path, flags | getattr(os, "O_NONBLOCK", 0))


def read_regular(path: Path, maximum: int, label: str) -> bytes:
    """Read at most ``maximum`` bytes from one regular file."""
    try:
        with open(path, "rb", opener=_open_nonblocking) as stream:
            if stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                return stream.read(maximum)
    except (OSError, ValueError) as exc:
        raise CallSignerError(f"Cannot read {label.lower()}") from exc
    raise CallSignerError(f"{label} must be a regular file")
