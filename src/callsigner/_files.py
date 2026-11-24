"""Bounded regular-file reads using only the standard library."""

from __future__ import annotations

import os
from pathlib import Path
import stat

from .errors import CallSignerError


def read_regular(path: Path, maximum: int, label: str) -> bytes:
    """Read at most ``maximum`` bytes from one regular file."""
    try:
        # O_NONBLOCK avoids waiting on a FIFO before fstat can reject it.
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        with os.fdopen(descriptor, "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise CallSignerError(f"{label} must be a regular file")
            return stream.read(maximum)
    except OSError as exc:
        raise CallSignerError(f"Cannot read {label.lower()}") from exc
