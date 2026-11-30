"""Strict, immutable local registry snapshots.

Membership is a fact about these selected snapshot bytes. It is neither a
seedless HMAC verification nor proof that the publisher or speaker is trusted.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import hashlib
import hmac
from importlib.resources import files
import json
import math
import re
from types import MappingProxyType
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError, ValidationError

from ._fastschema import Check, UnsupportedSchema, compile_acceptor
from .codec import Code, decode, validate_epoch, validate_identity, validate_namespace
from .errors import CallSignerError, CollisionError, RegistryError
from .limits import MAX_JSON_DEPTH, MAX_REGISTRY_BYTES
from .limits import MAX_REGISTRY_ENTRIES as MAX_ENTRIES

_DIGEST = re.compile(r"[0-9a-f]{64}")


def _duplicate_free_object(
    pairs: list[tuple[str, Any]], *, error_type: type[ValueError] = RegistryError
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise error_type("duplicate JSON object key")
        result[key] = value
    return result


def _reject_constant(_value: str) -> Any:
    raise RegistryError("non-finite JSON number")


def _plain_json(
    value: Any,
    *,
    max_bytes: int | None = None,
    error_type: type[CallSignerError] = RegistryError,
    label: str = "registry",
    numeric_error: str | None = None,
) -> Any:
    """Isolate JSON values while bounding the size of the copied tree."""
    byte_limit = MAX_REGISTRY_BYTES if max_bytes is None else max_bytes
    remaining = byte_limit

    def charge(minimum_bytes: int) -> None:
        nonlocal remaining
        remaining -= minimum_bytes
        if remaining < 0:
            mebibytes = byte_limit // (1024 * 1024)
            raise error_type(f"{label} exceeds the {mebibytes} MiB canonical-data limit")

    def copy(item: Any, depth: int) -> Any:
        if depth > MAX_JSON_DEPTH:
            raise error_type(f"{label} JSON nesting limit exceeded")
        if isinstance(item, Mapping):
            charge(2)  # Braces. Each key also needs quotes and a colon.
            result = {}
            for key, child in item.items():
                if type(key) is not str:
                    raise error_type("JSON object keys must be strings")
                if key in result:
                    raise error_type("duplicate JSON object key")
                charge(len(key) + 3)
                if not key.isascii():
                    key.encode("utf-8", errors="strict")
                result[key] = copy(child, depth + 1)
            return result
        if type(item) is list:
            charge(2 + max(0, len(item) - 1))  # Brackets and commas.
            return [copy(child, depth + 1) for child in item]
        if type(item) is str:
            charge(len(item) + 2)  # UTF-8 encoding and JSON escaping can only add bytes.
            if not item.isascii():
                item.encode("utf-8", errors="strict")
            return item
        if item is None or type(item) is bool:
            charge(4)
            return item
        if numeric_error is not None and type(item) in (int, float):
            raise error_type(numeric_error)
        if type(item) is int:
            # log10(2) is greater than 0.3. Ignore a possible minus sign.
            charge(1 + max(0, item.bit_length() - 1) * 3 // 10)
            return item
        if type(item) is float and math.isfinite(item):
            charge(1)
            return item
        raise error_type(f"{label} contains a value outside the JSON data model")

    # The exact byte check follows the copy. This lower bound stops early even
    # when a caller-owned mapping repeats the same object many times.
    return copy(value, 0)


def _canonical_bytes(value: dict[str, Any]) -> bytes:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def _timestamp(value: str) -> datetime:
    try:
        result = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    except (TypeError, ValueError) as exc:
        raise RegistryError("registry timestamp is not a real whole-second UTC timestamp") from exc
    if result.isoformat(timespec="seconds").replace("+00:00", "Z") != value:
        raise RegistryError("registry timestamp is not canonical")
    return result


@lru_cache(maxsize=1)
def _validator() -> Draft202012Validator:
    # Only this packaged schema is trusted. Its references are all local $defs;
    # untrusted registry data cannot supply or select a resolver or schema.
    schema = registry_schema()
    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        raise RegistryError("the packaged registry schema is invalid") from exc
    return Draft202012Validator(schema, format_checker=registry_format_checker())


def _format_names(node: Any) -> set[str]:
    names: set[str] = set()
    if isinstance(node, dict):
        if isinstance(node.get("format"), str):
            names.add(node["format"])
        for value in node.values():
            names |= _format_names(value)
    elif isinstance(node, list):
        for value in node:
            names |= _format_names(value)
    return names


@lru_cache(maxsize=1)
def _acceptor() -> Check | None:
    """Fast acceptance compiled from the packaged schema, or ``None`` to always validate fully.

    It can only confirm that data is clearly valid. Anything else, including
    every invalid registry, goes to the full validator, which decides.
    """
    validator = _validator()
    schema = validator.schema
    checker = validator.format_checker
    # Each format is judged by the same checker object the full validator uses.
    formats = {name: (lambda value, name=name: checker.conforms(value, name))
               for name in _format_names(schema)}
    try:
        return compile_acceptor(schema, formats)
    except UnsupportedSchema:
        return None


def registry_format_checker() -> FormatChecker:
    """Return schema format assertions that do not need optional dependencies.

    A plain ``jsonschema.FormatChecker`` may omit its RFC 3339 assertion when
    an optional dependency is absent. The CallSigner whole-second UTC grammar
    is implemented unconditionally with the standard library.
    """
    checker = FormatChecker()

    @checker.checks("date-time")
    def is_canonical_utc_timestamp(value: Any) -> bool:
        if not isinstance(value, str):
            return True  # The schema's type assertion rejects non-string data.
        try:
            _timestamp(value)
            return True
        except RegistryError:
            return False

    return checker


def registry_schema() -> dict[str, Any]:
    """Return an independent copy of the bundled schema for inspection."""
    return json.loads(
        files("callsigner").joinpath("schemas", "registry-v1.schema.json").read_text(encoding="utf-8")
    )


@dataclass(frozen=True, slots=True)
class Identity:
    """One local registry binding, without an authentication assertion."""

    canonical_id: str
    callsign: str
    code_value: str
    tags: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "canonical_id": self.canonical_id,
            "callsign": self.callsign,
            "code_value": self.code_value,
            "tags": list(self.tags),
        }


@dataclass(frozen=True, slots=True)
class Registry:
    """An immutable validated snapshot; construct with ``from_json/from_dict``."""

    namespace: str
    epoch: int
    version: str
    generated: str
    expires: str
    entries: tuple[Identity, ...]
    sha256: str
    _canonical: bytes = field(repr=False, compare=False)
    _by_value: Mapping[str, Identity] = field(repr=False, compare=False)
    _by_id: Mapping[str, Identity] = field(repr=False, compare=False)
    _generated_at: datetime = field(repr=False, compare=False)
    _expires_at: datetime = field(repr=False, compare=False)

    @classmethod
    def from_json(cls, payload: str | bytes, *, expected_sha256: str | None = None) -> Registry:
        """Load bounded UTF-8 JSON, rejecting duplicate keys and non-JSON values.

        ``expected_sha256`` pins the normalized canonical snapshot, rather than
        input whitespace or object order. Obtain that digest through a trusted
        channel; a digest supplied by the same attacker is not authentication.
        """
        try:
            if type(payload) not in (str, bytes):
                raise RegistryError("registry input must be UTF-8 bytes or text")
            # Every valid code point needs at least one UTF-8 byte.
            if len(payload) > MAX_REGISTRY_BYTES:
                raise RegistryError("registry exceeds the 5 MiB input limit")
            if type(payload) is str:
                if not payload.isascii() and len(payload.encode("utf-8")) > MAX_REGISTRY_BYTES:
                    raise RegistryError("registry exceeds the 5 MiB input limit")
                text = payload
            else:
                text = payload.decode("utf-8")
            if text.startswith("\ufeff"):
                raise RegistryError("a UTF-8 BOM is not part of the registry format")
            document = json.loads(
                text,
                object_pairs_hook=_duplicate_free_object,
                parse_constant=_reject_constant,
            )
            return cls.from_dict(document, expected_sha256=expected_sha256)
        except RegistryError:
            raise
        except (UnicodeError, ValueError, TypeError, RecursionError, OverflowError) as exc:
            raise RegistryError("registry input is not valid bounded UTF-8 JSON") from exc

    @classmethod
    def from_dict(cls, mapping: Mapping[str, Any], *, expected_sha256: str | None = None) -> Registry:
        """Validate and deep-isolate JSON values from a caller-owned mapping."""
        if expected_sha256 is not None and (
            type(expected_sha256) is not str or _DIGEST.fullmatch(expected_sha256) is None
        ):
            raise RegistryError("expected registry digest must be 64 lowercase hexadecimal characters")
        try:
            if not isinstance(mapping, Mapping):
                raise RegistryError("registry root must be an object")
            # A known oversized list cannot become valid through normalization;
            # avoid traversing/copying its members before rejecting it. Keep the
            # post-copy guard as well for arbitrary caller-provided mappings.
            supplied_entries = mapping.get("entries")
            if type(supplied_entries) is list and len(supplied_entries) > MAX_ENTRIES:
                raise RegistryError("registry has more than 100000 entries")
            data = _plain_json(mapping)
            if type(data.get("entries")) is list and len(data["entries"]) > MAX_ENTRIES:
                raise RegistryError("registry has more than 100000 entries")
            if len(_canonical_bytes(data)) > MAX_REGISTRY_BYTES:
                raise RegistryError("registry exceeds the 5 MiB canonical-data limit")
            accept = _acceptor()
            if accept is None or not accept(data):
                try:
                    _validator().validate(data)
                except ValidationError:
                    # Never interpolate arbitrary registry strings, object keys or
                    # values into diagnostics; they may be secret-bearing or hostile.
                    raise RegistryError("registry does not conform to registry-v1 schema") from None
            validate_namespace(data["namespace"])
            validate_epoch(data["epoch"])
            generated = _timestamp(data["generated"])
            expires = _timestamp(data["expires"])
            if generated >= expires:
                raise RegistryError("registry generated time must precede expires time")
            by_id: dict[str, Identity] = {}
            by_value: dict[str, Identity] = {}
            callsigns: set[str] = set()
            for item in data["entries"]:
                validate_identity(item["canonical_id"])
                identity = Identity(
                    canonical_id=item["canonical_id"],
                    callsign=item["callsign"],
                    code_value=item["code_value"],
                    tags=tuple(sorted(item.get("tags", []))),
                )
                if identity.canonical_id in by_id:
                    raise CollisionError("duplicate canonical identity in registry")
                if identity.code_value in by_value:
                    raise CollisionError("duplicate code value in registry")
                if identity.callsign in callsigns:
                    raise CollisionError("duplicate callsign in registry")
                by_id[identity.canonical_id] = identity
                by_value[identity.code_value] = identity
                callsigns.add(identity.callsign)
            entries = tuple(by_id[key] for key in sorted(by_id))
            normalized = {
                "format": "callsigner-registry",
                "schema_version": "1.0.0",
                "namespace": data["namespace"],
                "version": data["version"],
                "epoch": data["epoch"],
                "generated": data["generated"],
                "expires": data["expires"],
                "entries": [entry.to_dict() for entry in entries],
            }
            canonical = _canonical_bytes(normalized)
            if len(canonical) > MAX_REGISTRY_BYTES:
                raise RegistryError("registry exceeds the 5 MiB canonical-data limit")
            digest = hashlib.sha256(canonical).hexdigest()
            if expected_sha256 is not None and not hmac.compare_digest(digest, expected_sha256):
                raise RegistryError("registry canonical snapshot digest does not match the trusted pin")
            return cls(
                namespace=data["namespace"], epoch=data["epoch"], version=data["version"],
                generated=data["generated"], expires=data["expires"], entries=entries,
                sha256=digest, _canonical=canonical,
                _by_value=MappingProxyType(by_value), _by_id=MappingProxyType(by_id),
                _generated_at=generated, _expires_at=expires,
            )
        except RegistryError:
            raise
        except (CallSignerError, UnicodeError, ValueError, TypeError, RecursionError, OverflowError) as exc:
            raise RegistryError("registry contains invalid canonical data") from exc

    def to_json(self) -> bytes:
        """Return immutable canonical UTF-8 bytes, without a final newline."""
        return self._canonical

    def _identity(self, canonical_id: str) -> Identity | None:
        """Join the graph's validated UUID against the existing registry index."""
        return self._by_id.get(canonical_id)

    def expand(self, code: str) -> Identity:
        """Resolve one exact code in this snapshot, without clock or I/O reads."""
        try:
            parsed = decode(code)
        except (CallSignerError, TypeError, ValueError) as exc:
            raise RegistryError("code is not a valid canonical CallSigner envelope") from exc
        return self.expand_decoded(parsed)

    def expand_decoded(self, parsed: Code) -> Identity:
        """Resolve a value that :func:`callsigner.decode` already admitted.

        This is the single exact lookup behind :meth:`expand`, graph resolution
        and portfolio cells. Scope is compared before membership, so a value
        held by a registry in another namespace or epoch cannot resolve here.
        ``Code`` validates its own scope and value fields. Only a ``Code``
        returned by ``decode`` has also passed the transcription checksum.
        """
        if type(parsed) is not Code:
            raise RegistryError("exact lookup requires a decoded CallSigner envelope")
        if parsed.namespace != self.namespace or parsed.epoch != self.epoch:
            raise RegistryError("code namespace or epoch does not match this registry")
        try:
            return self._by_value[parsed.value.hex()]
        except KeyError as exc:
            raise RegistryError("code is not present in this registry snapshot") from exc

    def verify_mapping(self, canonical_id: str, code: str) -> bool:
        """Check public snapshot membership only, never HMAC or live identity."""
        try:
            validated_id = str(validate_identity(canonical_id))
            return self.expand(code).canonical_id == validated_id
        except (CallSignerError, TypeError, ValueError):
            return False

    def check_freshness(self, now: datetime) -> None:
        """Require ``generated <= now < expires`` using an explicit UTC clock."""
        if not isinstance(now, datetime) or now.tzinfo is None:
            raise RegistryError("freshness requires an explicitly timezone-aware UTC time")
        try:
            offset = now.utcoffset()
        except (TypeError, ValueError):
            raise RegistryError("freshness requires an explicitly timezone-aware UTC time") from None
        if offset != timedelta(0):
            raise RegistryError("freshness requires an explicitly timezone-aware UTC time")
        now = now.replace(tzinfo=timezone.utc)
        if now < self._generated_at:
            raise RegistryError("registry is not valid yet at the supplied time")
        if now >= self._expires_at:
            raise RegistryError("registry has expired at the supplied time")


def diff_registries(old: Registry, new: Registry) -> dict[str, Any]:
    """Describe a deterministic difference without authorizing an update."""
    if not isinstance(old, Registry) or not isinstance(new, Registry):
        raise RegistryError("registry comparison requires two validated snapshots")
    if old.namespace != new.namespace:
        raise RegistryError("registries from different namespaces are not comparable updates")
    # Entries already follow canonical UUID order, so every list can retain
    # that order while using the admitted indexes to classify each binding.
    added = [entry.to_dict() for entry in new.entries if entry.canonical_id not in old._by_id]
    removed = []
    changed = []
    for before in old.entries:
        after = new._by_id.get(before.canonical_id)
        if after is None:
            removed.append(before.to_dict())
        elif after != before:
            changed.append({
                "canonical_id": before.canonical_id,
                "before": before.to_dict(),
                "after": after.to_dict(),
            })
    return {
        "namespace": old.namespace,
        "from": {"version": old.version, "epoch": old.epoch, "sha256": old.sha256},
        "to": {"version": new.version, "epoch": new.epoch, "sha256": new.sha256},
        "added": added,
        "removed": removed,
        "changed": changed,
        "epoch_changed": old.epoch != new.epoch,
    }


def validate_update(old: Registry, new: Registry) -> None:
    """Check a local evolution policy; no key, signature or state is persisted.

    Identical canonical snapshots are a no-op. Other updates require increasing
    stable SemVer, nondecreasing epoch and generated time. Within one epoch all
    existing bindings, including labels/tags, are immutable; only additions are
    permitted. A higher epoch permits explicit rotation or removal.
    """
    if not isinstance(old, Registry) or not isinstance(new, Registry):
        raise RegistryError("update validation requires two validated snapshots")
    if old.namespace != new.namespace:
        raise RegistryError("registry update cannot change namespace")
    if old.sha256 == new.sha256 and old.to_json() == new.to_json():
        return
    old_version = tuple(map(int, old.version.split(".")))
    new_version = tuple(map(int, new.version.split(".")))
    if new_version <= old_version:
        raise RegistryError("registry update must increase the stable semantic version")
    if new.epoch < old.epoch:
        raise RegistryError("registry update cannot decrease epoch")
    if new._generated_at < old._generated_at:
        raise RegistryError("registry update cannot decrease generated time")
    if new.epoch == old.epoch:
        for canonical_id, identity in old._by_id.items():
            if new._by_id.get(canonical_id) != identity:
                raise RegistryError("same-epoch updates may only append immutable identity bindings")
