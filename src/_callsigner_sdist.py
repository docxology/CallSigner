"""Honor SOURCE_DATE_EPOCH when building a setuptools gzip source archive."""

import gzip
import os
from pathlib import Path
import re
import tarfile

from setuptools.command.sdist import sdist


class ReproducibleSdist(sdist):
    """Archive the release tree with deterministic gzip and tar metadata."""

    def make_archive(self, base_name, format, root_dir=None, base_dir=None, owner=None, group=None):
        epoch = os.environ.get("SOURCE_DATE_EPOCH")
        if epoch is None or format != "gztar":
            return super().make_archive(base_name, format, root_dir, base_dir, owner, group)
        if re.fullmatch(r"[0-9]{1,10}", epoch) is None or int(epoch) > 0xFFFFFFFF:
            raise ValueError("SOURCE_DATE_EPOCH must be a Unix timestamp in the gzip header range")
        timestamp = int(epoch)

        def normalize(member: tarfile.TarInfo) -> tarfile.TarInfo:
            member.mtime = timestamp
            member.uid = member.gid = 0
            member.uname = member.gname = ""
            member.mode = 0o755 if member.isdir() or member.mode & 0o111 else 0o644
            return member

        release_dir = Path(base_dir or ".")
        archive_path = Path(f"{base_name}.tar.gz")
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        with (
            archive_path.open("wb") as output,
            gzip.GzipFile(
                filename="", mode="wb", fileobj=output, compresslevel=9, mtime=timestamp
            ) as compressed,
            tarfile.open(fileobj=compressed, mode="w|", format=tarfile.PAX_FORMAT) as archive,
        ):
            archive.add(
                Path(root_dir or ".") / release_dir, arcname=str(release_dir), filter=normalize
            )
        return str(archive_path)
