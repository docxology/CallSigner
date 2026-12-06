"""A conservative fast acceptance check compiled from a bundled JSON Schema.

``compile_acceptor(schema)`` returns a function that answers one question:
is this value *clearly* valid? ``True`` means every keyword of the schema was
checked in a case where its meaning is unambiguous, and the value passed.
``False`` means "not established here": the value may be invalid, or it may
use a case this module declines to judge, such as a number where the schema
means text. The caller then runs the full validator, which alone decides
rejections and produces every diagnostic.

The acceptor therefore never rejects anything and can only skip work. It is
sound when each check below implies the full validator's check, which is why
each one is restricted to plain strings, plain integers, lists and
dictionaries. A schema that uses any keyword outside the supported set is
refused at compile time, and the caller falls back to the full validator
for every input.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
import re
from typing import Any

ANNOTATIONS = frozenset({"$schema", "$id", "title", "description", "$defs"})
KEYWORDS = frozenset({
    "type", "const", "enum", "pattern", "minLength", "maxLength", "minimum", "maximum",
    "required", "properties", "additionalProperties", "items", "minItems", "maxItems",
    "uniqueItems", "format", "not", "$ref",
})
_REFERENCE = re.compile(r"#/\$defs/([A-Za-z][A-Za-z0-9]*)\Z")
_DRAFT_2020_12 = "https://json-schema.org/draft/2020-12/schema"
Check = Callable[[Any], bool]
FormatCheck = Callable[[str], bool]


class UnsupportedSchema(ValueError):
    """The schema uses a keyword or shape this module does not compile."""


def compile_acceptor(schema: dict, formats: Mapping[str, FormatCheck | None] | None = None) -> Check:
    """Compile ``schema``. ``formats`` maps each asserted format name to its checker.

    A format that the full validator asserts must be supplied here. A format
    the full validator ignores must be mapped to ``None`` so the omission is
    deliberate.
    """
    formats = formats or {}
    if type(schema) is not dict:
        raise UnsupportedSchema("boolean and non-object schemas are not supported")
    if schema.get("$schema", _DRAFT_2020_12) not in (_DRAFT_2020_12, _DRAFT_2020_12 + "#"):
        raise UnsupportedSchema("only Draft 2020-12 schemas are supported")
    definitions = schema.get("$defs", {})
    if type(definitions) is not dict:
        raise UnsupportedSchema("$defs must be an object")
    compiled: dict[str, Check] = {}
    pending: set[str] = set()

    def reference(target: str) -> Check:
        match = _REFERENCE.match(target) if type(target) is str else None
        if match is None or match[1] not in definitions:
            raise UnsupportedSchema("only local $defs references are supported")
        name = match[1]
        if name in pending:
            raise UnsupportedSchema("recursive references are not supported")
        if name not in compiled:
            pending.add(name)
            compiled[name] = build(definitions[name])
            pending.discard(name)
        return compiled[name]

    def strings(values) -> frozenset[str]:
        if type(values) is not list or not values or any(type(v) is not str for v in values):
            raise UnsupportedSchema("enum is supported for lists of strings only")
        return frozenset(values)

    def negation(inner) -> Check:
        """``not`` is supported for one pattern or one string enum, applied to strings."""
        if type(inner) is not dict or len(inner) != 1:
            raise UnsupportedSchema("unsupported not")
        if "pattern" in inner:
            search = re.compile(inner["pattern"]).search
            return lambda value: type(value) is str and search(value) is None
        if "enum" in inner:
            banned = strings(inner["enum"])
            return lambda value: type(value) is str and value not in banned
        raise UnsupportedSchema("unsupported not")

    def build(node, *, root: bool = False) -> Check:
        if type(node) is not dict:
            raise UnsupportedSchema("boolean and non-object schemas are not supported")
        if not root and ("$id" in node or "$schema" in node):
            # A nested resource can change the meaning of a local reference
            # or select another dialect. This compiler resolves root $defs only.
            raise UnsupportedSchema("nested schema resources are not supported")
        unknown = set(node) - KEYWORDS - ANNOTATIONS
        if unknown:
            raise UnsupportedSchema(f"unsupported keyword: {sorted(unknown)[0]}")
        checks: list[Check] = []
        kind = node.get("type")
        if "$ref" in node:
            checks.append(reference(node["$ref"]))
        if "const" in node:
            constant = node["const"]
            if type(constant) is not str:
                raise UnsupportedSchema("const is supported for strings only")
            checks.append(lambda value: type(value) is str and value == constant)
        if "enum" in node:
            allowed = strings(node["enum"])
            checks.append(lambda value: type(value) is str and value in allowed)
        if "not" in node:
            checks.append(negation(node["not"]))

        text = {"pattern", "minLength", "maxLength", "format"} & set(node)
        number = {"minimum", "maximum"} & set(node)
        array = {"items", "minItems", "maxItems", "uniqueItems"} & set(node)
        mapping = {"required", "properties", "additionalProperties"} & set(node)
        expected = {"string": text, "integer": number, "array": array, "object": mapping}
        if kind is None:
            if text or number or array or mapping:
                # A typed keyword without a type applies to some values and not others.
                raise UnsupportedSchema("typed keywords require an explicit type")
        elif (type(kind) is not str or kind not in expected
              or (text | number | array | mapping) - expected[kind]):
            raise UnsupportedSchema("unsupported type or mixed keyword families")

        if kind == "string":
            low, high = node.get("minLength", 0), node.get("maxLength")
            if any(bound is not None and type(bound) is not int for bound in (low, high)):
                raise UnsupportedSchema("string length bounds must be integers")
            search = re.compile(node["pattern"]).search if "pattern" in node else None
            checker = None
            if "format" in node:
                if node["format"] not in formats:
                    raise UnsupportedSchema(f"no checker declared for format {node['format']}")
                checker = formats[node["format"]]

            def is_text(value) -> bool:
                if type(value) is not str or len(value) < low:
                    return False
                if high is not None and len(value) > high:
                    return False
                if search is not None and search(value) is None:
                    return False
                return checker is None or checker(value)

            checks.append(is_text)
        elif kind == "integer":
            low, high = node.get("minimum"), node.get("maximum")
            if any(bound is not None and type(bound) is not int for bound in (low, high)):
                raise UnsupportedSchema("integer bounds must be integers")
            checks.append(lambda value: type(value) is int
                          and (low is None or value >= low) and (high is None or value <= high))
        elif kind == "array":
            item = build(node["items"]) if "items" in node else None
            low, high = node.get("minItems", 0), node.get("maxItems")
            if any(bound is not None and type(bound) is not int for bound in (low, high)):
                raise UnsupportedSchema("array item bounds must be integers")
            unique = node.get("uniqueItems", False)
            if type(unique) is not bool:
                raise UnsupportedSchema("uniqueItems must be a boolean")

            def is_array(value) -> bool:
                if type(value) is not list or len(value) < low:
                    return False
                if high is not None and len(value) > high:
                    return False
                if item is not None and not all(map(item, value)):
                    return False
                # Uniqueness is judged here only for lists of plain strings.
                return not unique or (all(type(v) is str for v in value)
                                      and len(set(value)) == len(value))

            checks.append(is_array)
        elif kind == "object":
            if node.get("additionalProperties") is not False:
                raise UnsupportedSchema("objects must close additionalProperties")
            fields = {name: build(child) for name, child in node.get("properties", {}).items()}
            required = node.get("required", [])
            if type(required) is not list or not set(required) <= set(fields):
                raise UnsupportedSchema("required must name declared properties")
            needed = frozenset(required)

            def is_object(value) -> bool:
                if type(value) is not dict or not needed <= value.keys():
                    return False
                for key, item_value in value.items():
                    check = fields.get(key)
                    if check is None or not check(item_value):
                        return False
                return True

            checks.append(is_object)
        if not checks:
            raise UnsupportedSchema("a schema node must constrain its value")
        if len(checks) == 1:
            return checks[0]
        return lambda value: all(check(value) for check in checks)

    return build(schema, root=True)
