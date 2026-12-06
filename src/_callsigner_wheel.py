"""Normalize the setuptools wheel staging tree for reproducible builds."""

import os
from pathlib import Path
import re

from setuptools.command.bdist_wheel import bdist_wheel


class ReproducibleWheel(bdist_wheel):
    """Give staged files the same permission policy as the source archive."""

    def write_wheelfile(self, wheelfile_base, *args, **kwargs):
        epoch = os.environ.get("SOURCE_DATE_EPOCH")
        if epoch is not None and (
            re.fullmatch(r"[0-9]{1,10}", epoch) is None or int(epoch) > 0xFFFFFFFF
        ):
            raise ValueError("SOURCE_DATE_EPOCH must be a Unix timestamp in the gzip header range")
        super().write_wheelfile(wheelfile_base, *args, **kwargs)
        if epoch is None:
            return

        # Setuptools has finished staging the payload, including WHEEL, and
        # will read each file's mode when it writes the ZIP member.
        for path in Path(self.bdist_dir).rglob("*"):
            if not path.is_symlink() and path.is_file():
                mode = 0o755 if path.stat().st_mode & 0o111 else 0o644
                path.chmod(mode)
