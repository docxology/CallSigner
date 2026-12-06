"""Behavioral and adversarial tests for selected local registry snapshots."""

from copy import deepcopy
from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone, tzinfo
import hashlib
import json
from traceback import format_exception
from uuid import UUID

import pytest

from callsigner.codec import encode
from callsigner.errors import CollisionError, RegistryError
from callsigner.registry import (
    MAX_ENTRIES,
    MAX_REGISTRY_BYTES,
    Registry,
    diff_registries,
    validate_update,
)


ID_A = "019a8c00-0000-7000-8000-000000000001"
ID_B = "019a8c00-0000-7000-8000-000000000002"
ID_C = "019a8c00-0000-7000-8000-000000000003"
VALUE_A = "00112233445566778899aabbccddeeff"
VALUE_B = "ffeeddccbbaa99887766554433221100"
VALUE_C = "0123456789abcdeffedcba9876543210"


@pytest.fixture
def document():
    # Assigned values deliberately do not claim HMAC derivation authority.
    return {
        "format": "callsigner-registry",
        "schema_version": "1.0.0",
        "namespace": "cogsec",
        "version": "1.0.0",
        "epoch": 7,
        "generated": "2026-11-17T00:00:00Z",
        "expires": "2027-11-17T00:00:00Z",
        "entries": [
            {"canonical_id": ID_A, "callsign": "COGSEC-1", "code_value": VALUE_A, "tags": ["team", "core"]},
            {"canonical_id": ID_B, "callsign": "COGSEC-2", "code_value": VALUE_B},
        ],
    }


def raw(document):
    return json.dumps(document, separators=(",", ":")).encode("utf-8")


def code(value=VALUE_A, *, namespace="cogsec", epoch=7, surface="v"):
    return encode(bytes.fromhex(value), namespace=namespace, epoch=epoch, surface=surface)


def update_document(document, **changes):
    candidate = deepcopy(document)
    candidate["version"] = "1.1.0"
    candidate["generated"] = "2026-11-18T00:00:00Z"
    candidate.update(changes)
    return candidate


def test_all_surfaces_resolve_the_same_immutable_binding(document):
    registry = Registry.from_dict(document)
    identities = [registry.expand(code(surface=surface)) for surface in ("v", "b", "e")]
    assert identities[0] is identities[1] is identities[2]
    assert identities[0].canonical_id == ID_A
    assert identities[0].callsign == "COGSEC-1"
    assert identities[0].code_value == VALUE_A
    assert identities[0].tags == ("core", "team")


def test_membership_is_public_and_does_not_require_a_seed(document):
    registry = Registry.from_dict(document)
    assert registry.verify_mapping(ID_A, code())
    assert not registry.verify_mapping(ID_B, code())
    assert not registry.verify_mapping(ID_C, code())
    assert not registry.verify_mapping("not-a-uuid", code())
    assert not registry.verify_mapping(ID_A, "not-a-code")
    assert not registry.verify_mapping(ID_A, code(namespace="other"))
    assert not registry.verify_mapping(ID_A, code(epoch=8))


def test_membership_compares_the_validated_uuid_text(document):
    class IdentityText(str):
        def __eq__(self, other):
            raise AssertionError("membership must compare validated UUID text")

    registry = Registry.from_dict(document)
    assert registry.verify_mapping(IdentityText(ID_A), code())
    assert not registry.verify_mapping(IdentityText(ID_B), code())
    assert not registry.verify_mapping(UUID(ID_A), code())
    assert not registry.verify_mapping(ID_A.upper(), code())


@pytest.mark.parametrize("kwargs", [{"namespace": "other"}, {"epoch": 8}, {"value": VALUE_C}])
def test_exact_snapshot_context_and_unknown_values_fail_closed(document, kwargs):
    registry = Registry.from_dict(document)
    with pytest.raises(RegistryError):
        registry.expand(code(**kwargs))


def test_malformed_checksum_never_resolves(document):
    envelope = code()
    replacement = "q" if envelope[-1] != "q" else "p"
    with pytest.raises(RegistryError):
        Registry.from_dict(document).expand(envelope[:-1] + replacement)


def test_empty_registry_is_valid_but_resolves_nothing(document):
    document["entries"] = []
    registry = Registry.from_dict(document)
    assert registry.entries == ()
    with pytest.raises(RegistryError):
        registry.expand(code())


def test_snapshot_deeply_isolates_caller_and_returned_data(document):
    registry = Registry.from_dict(document)
    original_bytes, original_digest = registry.to_json(), registry.sha256
    document["namespace"] = "changed"
    document["entries"][0]["tags"].append("added")
    document["entries"].clear()
    identity = registry.expand(code())
    returned = identity.to_dict()
    returned["tags"].append("another")
    returned["callsign"] = "CHANGED"
    assert registry.to_json() == original_bytes
    assert registry.sha256 == original_digest
    assert identity.tags == ("core", "team")
    with pytest.raises(FrozenInstanceError):
        registry.epoch = 8
    with pytest.raises(FrozenInstanceError):
        identity.callsign = "CHANGED"
    with pytest.raises(TypeError):
        registry._by_value[VALUE_C] = identity


def test_canonicalization_has_exact_ordering_and_normalized_optional_tags(document):
    source = deepcopy(document)
    source["entries"].reverse()
    source["entries"][1]["tags"].reverse()
    source["entries"][0]["tags"] = []
    registry = Registry.from_json(json.dumps(source, indent=3))
    expected = deepcopy(document)
    expected["entries"][0]["tags"] = ["core", "team"]
    expected["entries"][1]["tags"] = []
    expected_bytes = json.dumps(expected, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    assert registry.to_json() == expected_bytes
    assert not registry.to_json().endswith(b"\n")
    assert registry.sha256 == hashlib.sha256(expected_bytes).hexdigest()
    assert Registry.from_dict(document).sha256 == registry.sha256


def test_digest_pin_is_over_canonical_snapshot(document):
    registry = Registry.from_dict(document)
    reordered = dict(reversed(list(document.items())))
    assert Registry.from_json(json.dumps(reordered, indent=2), expected_sha256=registry.sha256) == registry
    assert Registry.from_dict(document, expected_sha256=registry.sha256) == registry
    with pytest.raises(RegistryError, match="digest"):
        Registry.from_dict(document, expected_sha256="0" * 64)


@pytest.mark.parametrize("pin", [True, 123, b"0" * 64, "0" * 63, "g" * 64, "A" * 64, "0" * 64 + "\n"])
def test_digest_pin_requires_exact_lowercase_hex(document, pin):
    with pytest.raises(RegistryError):
        Registry.from_dict(document, expected_sha256=pin)


@pytest.mark.parametrize("field", ["canonical_id", "code_value", "callsign"])
def test_selected_key_collisions_are_rejected_even_when_entries_differ(document, field):
    document["entries"][1][field] = document["entries"][0][field]
    document["entries"][1]["tags"] = ["different"]
    with pytest.raises(CollisionError):
        Registry.from_dict(document)


def test_duplicate_identical_entries_are_rejected(document):
    document["entries"].append(deepcopy(document["entries"][0]))
    with pytest.raises(CollisionError):
        Registry.from_dict(document)


@pytest.mark.parametrize("replacement", [True, False, 0, -1, 4294967296, 7.0, "7"])
def test_runtime_epoch_is_an_actual_integer_in_range(document, replacement):
    document["epoch"] = replacement
    with pytest.raises(RegistryError):
        Registry.from_dict(document)


@pytest.mark.parametrize("key,value", [
    ("generated", "2026-02-30T00:00:00Z"),
    ("generated", "2026-11-17T00:00:60Z"),
    ("generated", "2026-11-17T00:00:00+00:00"),
    ("generated", "2026-11-17T00:00:00.0Z"),
    ("expires", "2026-11-17T00:00:00Z"),
    ("expires", "2026-11-16T23:59:59Z"),
])
def test_invalid_dates_and_nonpositive_validity_intervals_are_rejected(document, key, value):
    document[key] = value
    with pytest.raises(RegistryError):
        Registry.from_dict(document)


def test_freshness_is_explicit_and_boundaries_are_half_open(document):
    registry = Registry.from_dict(document)
    start = datetime(2026, 11, 17, tzinfo=timezone.utc)
    end = datetime(2027, 11, 17, tzinfo=timezone.utc)
    registry.check_freshness(start)
    registry.check_freshness(end - timedelta(seconds=1))
    for now in (start - timedelta(seconds=1), end, end + timedelta(seconds=1)):
        with pytest.raises(RegistryError):
            registry.check_freshness(now)
    # Pure expansion gives the same mapping after freshness fails.
    assert registry.expand(code()).canonical_id == ID_A


@pytest.mark.parametrize("now", [None, "2026-11-17T00:00:00Z", datetime(2026, 11, 17), datetime(2026, 11, 17, tzinfo=timezone(timedelta(hours=1)))])
def test_freshness_requires_an_explicit_aware_utc_clock(document, now):
    with pytest.raises(RegistryError):
        Registry.from_dict(document).check_freshness(now)


def test_freshness_samples_a_custom_utc_offset_once(document):
    class Clock(tzinfo):
        calls = 0

        def utcoffset(self, _now):
            self.calls += 1
            return timedelta(0)

    clock = Clock()
    now = datetime(2026, 11, 17, tzinfo=clock)
    Registry.from_dict(document).check_freshness(now)
    assert clock.calls == 1


def test_invalid_timezone_uses_a_registry_error(document):
    class InvalidOffset(tzinfo):
        def utcoffset(self, _now):
            return 0

    now = datetime(2026, 11, 17, tzinfo=InvalidOffset())
    with pytest.raises(RegistryError, match="timezone-aware UTC time"):
        Registry.from_dict(document).check_freshness(now)


@pytest.mark.parametrize("payload", [
    b"\xff", b"\xef\xbb\xbf{}", "\ufeff{}", "", "[]", "null", "true", "{} trailing",
    '{"epoch":7,"epoch":8}', '{"entry":{"tags":[],"tags":[]}}',
    '{"epoch":NaN}', '{"epoch":Infinity}', '{"epoch":-Infinity}', '{"epoch":1e99999}',
    r'{"namespace":"\ud800"}', "\ud800", b'"unterminated',
    "[" * 2000 + "0" + "]" * 2000,
])
def test_strict_json_failures_are_registry_errors(payload):
    with pytest.raises(RegistryError):
        Registry.from_json(payload)


def test_duplicate_key_in_an_otherwise_valid_snapshot_is_not_last_wins(document):
    text = raw(document).decode("utf-8").replace('"epoch":7', '"epoch":7,"epoch":8')
    with pytest.raises(RegistryError, match="duplicate"):
        Registry.from_json(text)
    text = raw(document).decode("utf-8").replace('"callsign":"COGSEC-1"', '"callsign":"COGSEC-1","callsign":"COGSEC-3"')
    with pytest.raises(RegistryError, match="duplicate"):
        Registry.from_json(text)


@pytest.mark.parametrize("value", [object(), (1, 2), b"data", float("nan"), float("inf")])
def test_from_dict_rejects_python_only_values(document, value):
    document["injected"] = value
    with pytest.raises(RegistryError):
        Registry.from_dict(document)


def test_from_dict_rejects_nonstring_keys(document):
    document[123] = "not-json"
    with pytest.raises(RegistryError):
        Registry.from_dict(document)


@pytest.mark.parametrize("input_type", [bytes, str])
def test_raw_byte_limit_accepts_exact_limit_and_rejects_one_more(document, input_type):
    payload = raw(document)
    exact = payload + b" " * (MAX_REGISTRY_BYTES - len(payload))
    if input_type is str:
        exact = exact.decode("utf-8")
    assert Registry.from_json(exact).namespace == "cogsec"
    with pytest.raises(RegistryError, match="input limit"):
        Registry.from_json(exact + (" " if input_type is str else b" "))


def test_overlong_text_is_rejected_before_utf8_encoding(monkeypatch):
    import callsigner.registry as module
    monkeypatch.setattr(module, "MAX_REGISTRY_BYTES", 32)
    # Encoding this malformed text would raise UnicodeError first. The cheap
    # character bound must reject it without processing an encoded copy.
    with pytest.raises(RegistryError, match="input limit"):
        Registry.from_json("\ud800" + "x" * 32)


def test_text_below_character_limit_still_checks_actual_utf8_bytes(monkeypatch):
    import callsigner.registry as module
    monkeypatch.setattr(module, "MAX_REGISTRY_BYTES", 32)
    # Ten characters need 34 UTF-8 bytes, so the early character check alone
    # must not admit this otherwise well-formed JSON string.
    with pytest.raises(RegistryError, match="input limit"):
        Registry.from_json('"' + "💡" * 8 + '"')


def test_canonical_limit_is_applied_independently(document, monkeypatch):
    import callsigner.registry as module
    # Adding explicit empty tags in normalization can exceed a raw input budget.
    source = raw(document)
    normalized_length = len(Registry.from_dict(document).to_json())
    assert normalized_length > len(source)
    monkeypatch.setattr(module, "MAX_REGISTRY_BYTES", normalized_length - 1)
    with pytest.raises(RegistryError, match="canonical-data"):
        Registry.from_json(source)


def test_canonical_limit_accepts_exact_normalized_size(document, monkeypatch):
    import callsigner.registry as module

    registry = Registry.from_dict(document)
    monkeypatch.setattr(module, "MAX_REGISTRY_BYTES", len(registry.to_json()))
    assert Registry.from_dict(document).to_json() == registry.to_json()
    assert Registry.from_json(registry.to_json()).sha256 == registry.sha256


def test_repeated_mapping_values_fit_under_the_same_copy_budget(monkeypatch):
    import callsigner.registry as module

    monkeypatch.setattr(module, "MAX_REGISTRY_BYTES", 100)
    repeated = {"value": "x" * 20}
    # Repeated mappings cost the same as separate copies. Once the byte limit
    # is certain to be exceeded, later opaque values need not be visited.
    with pytest.raises(RegistryError, match="canonical-data"):
        Registry.from_dict({"unexpected": [repeated] * 5, "other": object()})


def test_schema_error_traceback_omits_registry_values(document):
    private_value = "private input that should stay out of diagnostics"
    document["entries"][0]["callsign"] = private_value
    with pytest.raises(RegistryError, match="does not conform") as raised:
        Registry.from_dict(document)
    assert private_value not in "".join(format_exception(raised.value))


def test_entry_count_limit_refuses_before_ambiguous_duplicate_handling(document):
    document["entries"] = [{}] * (MAX_ENTRIES + 1)
    with pytest.raises(RegistryError, match="100000"):
        Registry.from_dict(document)


def test_oversized_entry_list_is_rejected_before_visiting_members(document):
    # An opaque member would fail the JSON-value copy pass if visited. A list
    # whose count already disqualifies it must be refused without that traversal.
    document["entries"] = [object()] * (MAX_ENTRIES + 1)
    with pytest.raises(RegistryError, match="100000"):
        Registry.from_dict(document)


def test_same_snapshot_is_an_idempotent_update(document):
    registry = Registry.from_dict(document)
    validate_update(registry, Registry.from_json(registry.to_json()))


def test_same_epoch_addition_is_allowed_and_diff_is_deterministic(document):
    newer = update_document(document)
    newer["entries"].append({"canonical_id": ID_C, "callsign": "COGSEC-3", "code_value": VALUE_C})
    old, new = Registry.from_dict(document), Registry.from_dict(newer)
    validate_update(old, new)
    diff = diff_registries(old, new)
    assert diff["from"] == {"version": old.version, "epoch": old.epoch, "sha256": old.sha256}
    assert diff["to"] == {"version": new.version, "epoch": new.epoch, "sha256": new.sha256}
    assert diff["added"] == [{"canonical_id": ID_C, "callsign": "COGSEC-3", "code_value": VALUE_C, "tags": []}]
    assert diff["removed"] == diff["changed"] == []
    assert diff["epoch_changed"] is False


@pytest.mark.parametrize("change", ["remove", "code_value", "callsign", "tags"])
def test_same_epoch_existing_bindings_cannot_change(document, change):
    newer = update_document(document)
    if change == "remove":
        newer["entries"].pop(0)
    else:
        newer["entries"][0][change] = {"code_value": VALUE_C, "callsign": "RENAMED-1", "tags": ["new"]}[change]
    with pytest.raises(RegistryError, match="same-epoch"):
        validate_update(Registry.from_dict(document), Registry.from_dict(newer))


@pytest.mark.parametrize("changes", [
    {"namespace": "other"}, {"version": "0.9.9"}, {"version": "1.0.0"},
    {"epoch": 6}, {"generated": "2026-11-16T00:00:00Z"},
])
def test_update_rejects_context_version_epoch_and_time_rollback(document, changes):
    newer = update_document(document, **changes)
    with pytest.raises(RegistryError):
        validate_update(Registry.from_dict(document), Registry.from_dict(newer))


def test_epoch_rotation_is_explicit_and_old_snapshot_stays_usable(document):
    newer = update_document(document, epoch=8)
    newer["entries"][0]["code_value"] = VALUE_C
    newer["entries"].pop(1)
    old, new = Registry.from_dict(document), Registry.from_dict(newer)
    validate_update(old, new)
    diff = diff_registries(old, new)
    assert diff["epoch_changed"] is True
    assert [entry["canonical_id"] for entry in diff["removed"]] == [ID_B]
    assert [entry["canonical_id"] for entry in diff["changed"]] == [ID_A]
    assert old.expand(code()).canonical_id == ID_A
    with pytest.raises(RegistryError):
        new.expand(code())
    assert new.expand(code(VALUE_C, epoch=8)).canonical_id == ID_A


def test_stable_versions_use_numeric_semver_order(document):
    document["version"] = "1.9.0"
    newer = update_document(document, version="1.10.0")
    validate_update(Registry.from_dict(document), Registry.from_dict(newer))


def test_diff_is_read_only_and_rejects_unrelated_namespace(document):
    old = Registry.from_dict(document)
    assert diff_registries(old, old)["changed"] == []
    other = deepcopy(document)
    other["namespace"] = "other"
    with pytest.raises(RegistryError):
        diff_registries(old, Registry.from_dict(other))
    for operation in (diff_registries, validate_update):
        with pytest.raises(RegistryError):
            operation(old, {})


def test_diff_orders_each_group_by_uuid_with_unsorted_sources(document):
    def binding(index):
        return {
            "canonical_id": f"019a8c00-0000-7000-8000-{index:012x}",
            "callsign": f"BEFORE-{index}",
            "code_value": f"{index:032x}",
        }

    def revised(index):
        return {**binding(index), "callsign": f"AFTER-{index}"}

    old = Registry.from_dict({**document, "entries": [binding(i) for i in (7, 4, 1, 3, 2)]})
    new = Registry.from_dict(update_document(document, epoch=8, entries=[
        binding(6), revised(4), binding(7), revised(3), binding(5),
    ]))

    validate_update(old, new)
    diff = diff_registries(old, new)
    assert [item["callsign"] for item in diff["removed"]] == ["BEFORE-1", "BEFORE-2"]
    assert [item["callsign"] for item in diff["added"]] == ["BEFORE-5", "BEFORE-6"]
    assert [item["after"]["callsign"] for item in diff["changed"]] == ["AFTER-3", "AFTER-4"]


@pytest.mark.parametrize("payload", [42, 3.5, object(), bytearray(b"{}"), memoryview(b"{}")])
def test_from_json_requires_utf8_bytes_or_text(payload):
    with pytest.raises(RegistryError, match="UTF-8 bytes or text"):
        Registry.from_json(payload)


def test_from_dict_rejects_unencodable_and_undeclared_object_keys(document):
    document["ключ"] = "not-a-declared-field"
    with pytest.raises(RegistryError, match="does not conform"):
        Registry.from_dict(document)
    document.clear()
    document["\ud800"] = "lone surrogate key"
    with pytest.raises(RegistryError, match="invalid canonical data"):
        Registry.from_dict(document)


def test_from_dict_enforces_the_json_nesting_limit():
    nested = {}
    chain = nested
    for _ in range(20):
        chain["x"] = {}
        chain = chain["x"]
    with pytest.raises(RegistryError, match="nesting limit"):
        Registry.from_dict(nested)


def test_canonical_limit_rejects_a_completed_copy_whose_escaping_inflates_it(monkeypatch):
    import callsigner.registry as module
    monkeypatch.setattr(module, "MAX_REGISTRY_BYTES", 500)
    # The copy pass charges each string its raw length plus quotes; JSON
    # escaping can double those bytes, so a completed copy may still exceed
    # the limit. The exact byte check after the copy decides this case.
    with pytest.raises(RegistryError, match="canonical-data limit"):
        Registry.from_dict({"note": "\"" * 400})
