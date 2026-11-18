"""CallSigner M0: deterministic identifier derivation and lossless surfaces.

Registry validation is available from :mod:`callsigner.registry`. Importing
this module or :mod:`callsigner.codec` needs only the Python standard library.
"""

from .codec import Code, decode, derive, derive_value, encode, verify
from .errors import (
    CallSignerError,
    ChecksumError,
    CodeFormatError,
    CollisionError,
    ProjectGraphError,
    RegistryError,
)

__version__ = "0.1.0"
__all__ = [
    "Code", "decode", "derive", "derive_value", "encode", "verify", "CallSignerError",
    "ChecksumError", "CodeFormatError", "CollisionError", "RegistryError", "ProjectGraphError",
]
