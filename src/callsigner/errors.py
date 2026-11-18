"""Public, data-safe errors for CallSigner reference operations."""


class CallSignerError(ValueError):
    """A CallSigner input violates the protocol contract."""


class CodeFormatError(CallSignerError):
    """A code or its explicit derivation context is not canonical."""


class ChecksumError(CodeFormatError):
    """A well-formed code fails its transcription checksum."""


class RegistryError(CallSignerError):
    """A registry violates its structural or semantic contract."""


class CollisionError(RegistryError):
    """A registry assigns an identity or value ambiguously."""


class ProjectGraphError(CallSignerError):
    """A project graph violates its shape, binding, or relationship contract."""
