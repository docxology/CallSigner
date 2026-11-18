"""The schema contract and the extra checks a JSON Schema cannot express."""

from copy import deepcopy
import json

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError

from callsigner.errors import RegistryError
from callsigner.registry import Registry, registry_format_checker, registry_schema


@pytest.fixture
def document():
    return {
        "format": "callsigner-registry",
        "schema_version": "1.0.0",
        "namespace": "cogsec",
        "version": "1.0.0",
        "epoch": 7,
        "generated": "2026-11-17T00:00:00Z",
        "expires": "2027-11-17T00:00:00Z",
        "entries": [{
            "canonical_id": "019a8c00-0000-7000-8000-000000000001",
            "callsign": "COGSEC-1",
            "code_value": "00112233445566778899aabbccddeeff",
            "tags": ["core"],
        }],
    }


@pytest.fixture
def validator():
    schema = registry_schema()
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=registry_format_checker())


def test_schema_is_valid_and_sample_conforms(document, validator):
    validator.validate(document)


def test_date_format_assertion_does_not_depend_on_jsonschema_optional_packages(monkeypatch):
    monkeypatch.delitem(FormatChecker.checkers, "date-time", raising=False)
    checker = registry_format_checker()
    assert checker.conforms("2026-11-17T00:00:00Z", "date-time")
    assert not checker.conforms("2026-02-30T00:00:00Z", "date-time")
    assert not checker.conforms("2026-11-17T00:00:60Z", "date-time")


def test_packaged_schema_has_only_local_references_and_copies_are_independent():
    first = registry_schema()
    assert first["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    pending = [first]
    references = []
    while pending:
        value = pending.pop()
        if isinstance(value, dict):
            if "$ref" in value:
                references.append(value["$ref"])
            pending.extend(value.values())
        elif isinstance(value, list):
            pending.extend(value)
    assert references
    assert all(ref.startswith("#/$defs/") for ref in references)
    first["properties"]["format"] = {"const": "modified"}
    assert registry_schema()["properties"]["format"] == {"const": "callsigner-registry"}


@pytest.mark.parametrize("field", ["format", "schema_version", "namespace", "version", "epoch", "generated", "expires", "entries"])
def test_every_top_level_field_is_required(document, validator, field):
    del document[field]
    with pytest.raises(ValidationError):
        validator.validate(document)


@pytest.mark.parametrize("field", ["canonical_id", "callsign", "code_value"])
def test_every_binding_field_is_required(document, validator, field):
    del document["entries"][0][field]
    with pytest.raises(ValidationError):
        validator.validate(document)


@pytest.mark.parametrize("field,value", [
    ("format", "other"), ("schema_version", "1.0.1"),
    ("namespace", ""), ("namespace", "A"), ("namespace", "1a"),
    ("namespace", "a" * 33), ("namespace", "a\n"),
    ("namespace", "cоgsec"), ("namespace", "a_b"),
    ("version", "01.0.0"), ("version", "1.01.0"), ("version", "1.0.01"),
    ("version", "1.0"), ("version", "1.0.0-alpha"), ("version", "1.0.0+build"),
    ("version", "1.0.0\n"), ("version", "123456789012345678901234567890.0.0"),
    ("epoch", 0), ("epoch", -1), ("epoch", True), ("epoch", "7"), ("epoch", 4294967296),
    ("generated", "2026-02-30T00:00:00Z"), ("generated", "2026-11-17T24:00:00Z"),
    ("generated", "2026-11-17T00:00:60Z"), ("generated", "2026-11-17T00:00:00+00:00"),
    ("generated", "2026-11-17T00:00:00.1Z"), ("generated", "2026-11-17t00:00:00z"),
    ("entries", {}), ("entries", None),
])
def test_structural_root_rejections(document, validator, field, value):
    document[field] = value
    with pytest.raises(ValidationError):
        validator.validate(document)
    with pytest.raises(RegistryError):
        Registry.from_dict(document)


@pytest.mark.parametrize("field,value", [
    ("canonical_id", "00000000-0000-0000-0000-000000000000"),
    ("canonical_id", "019a8c00-0000-4000-8000-000000000001"),
    ("canonical_id", "019a8c00-0000-7000-7000-000000000001"),
    ("canonical_id", "019A8C00-0000-7000-8000-000000000001"),
    ("canonical_id", "019a8c00-0000-7000-8000-000000000001\n"),
    ("callsign", ""), ("callsign", "-A"), ("callsign", "a"), ("callsign", "A B"),
    ("callsign", "A" * 65), ("callsign", "A\n"), ("callsign", "CОGSEC"),
    ("code_value", "0" * 32), ("code_value", "f" * 32),
    ("code_value", "A" * 32), ("code_value", "a" * 31), ("code_value", "a" * 33),
    ("code_value", "00112233445566778899aabbccddeeff\n"),
    ("tags", "core"), ("tags", ["core", "core"]),
    ("tags", ["A"]), ("tags", ["-a"]), ("tags", ["a\n"]), ("tags", ["a" * 33]),
    ("tags", [str(i) for i in range(17)]),
])
def test_structural_entry_rejections(document, validator, field, value):
    document["entries"][0][field] = value
    with pytest.raises(ValidationError):
        validator.validate(document)
    with pytest.raises(RegistryError):
        Registry.from_dict(document)


@pytest.mark.parametrize("scope", ["root", "entry"])
def test_closed_objects_reject_external_schema_and_surprise_fields(document, validator, scope):
    target = document if scope == "root" else document["entries"][0]
    target["$ref"] = "https://attacker.invalid/reinterpret-registry"
    with pytest.raises(ValidationError):
        validator.validate(document)
    with pytest.raises(RegistryError):
        Registry.from_dict(document)


def test_valid_boundaries_and_optional_tags(document, validator):
    document["namespace"] = "a" + "0" * 31
    document["epoch"] = 4294967295
    document["version"] = "0.0.0"
    document["entries"][0]["callsign"] = "A" * 64
    document["entries"][0]["tags"] = ["a" + str(i) for i in range(16)]
    validator.validate(document)
    assert Registry.from_dict(document).epoch == 4294967295
    del document["entries"][0]["tags"]
    validator.validate(document)
    assert Registry.from_dict(document).entries[0].tags == ()


def test_0001_date_is_not_accidentally_rejected_by_platform_year_formatting(document, validator):
    document["generated"] = "0001-01-01T00:00:00Z"
    document["expires"] = "0001-01-02T00:00:00Z"
    validator.validate(document)
    assert Registry.from_dict(document).generated == "0001-01-01T00:00:00Z"


def test_json_schema_integer_representation_is_deliberately_stricter_at_runtime(document, validator):
    document["epoch"] = 7.0
    # Draft 2020-12 treats an integral JSON number as type integer. The Python
    # API additionally rejects float epochs so serialization cannot hide types.
    validator.validate(document)
    with pytest.raises(RegistryError):
        Registry.from_dict(document)


def test_cross_field_time_order_is_a_semantic_runtime_check(document, validator):
    document["expires"] = document["generated"]
    validator.validate(document)
    with pytest.raises(RegistryError):
        Registry.from_dict(document)


def test_key_uniqueness_is_a_semantic_runtime_check(document, validator):
    second = deepcopy(document["entries"][0])
    second["tags"] = ["different"]
    document["entries"].append(second)
    validator.validate(document)
    with pytest.raises(RegistryError):
        Registry.from_dict(document)


def test_schema_alone_does_not_recover_duplicate_json_keys(document, validator):
    text = json.dumps(document).replace('"epoch": 7', '"epoch": 8, "epoch": 7')
    validator.validate(json.loads(text))
    with pytest.raises(RegistryError):
        Registry.from_json(text)
