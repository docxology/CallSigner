"""Conformance of the experimental lookup structures against the exact oracle."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from callsigner.codec import Code, decode, encode  # noqa: E402
from callsigner.errors import RegistryError  # noqa: E402
from callsigner.registry import Registry  # noqa: E402
from experiments.lookup import backends, corpus, discovery, filters, run, sidecar  # noqa: E402

SIZES = (0, 1, 2, 3, 33, 700)


def registry(population="derived", count=300, **options) -> Registry:
    return Registry.from_dict(corpus.registry_document(corpus.keys(population, count), **options))


def test_corpus_is_deterministic_distinct_and_matches_the_package_derivation():
    from callsigner.codec import derive_value

    for population in corpus.POPULATIONS:
        first, second = corpus.keys(population, 400), corpus.keys(population, 400)
        assert first == second and len(set(first)) == 400
        assert not set(first) & set(corpus.RESERVED)
        assert corpus.keys(population, 100) == first[:100]
    assert corpus.derived_value(9).to_bytes(16, "big") == derive_value(
        corpus.PUBLIC_SEED, corpus.identity(9), namespace="bench", epoch=1)
    assert corpus.manifest("derived", 200, probes=80, corpus_class="registry") == corpus.manifest(
        "derived", 200, probes=80, corpus_class="registry")


def test_traces_separate_splits_and_label_truth():
    keys = sorted(corpus.keys("derived", 500))
    members = set(keys)
    seen = set()
    for popularity in ("uniform", "zipf"):
        for split in corpus.SPLITS:
            item = corpus.trace(keys, split=split, popularity=popularity, count=600)
            assert corpus.digest_ints(item.probes) not in seen
            seen.add(corpus.digest_ints(item.probes))
            for probe, truth in zip(item.probes, item.truth, strict=True):
                assert (probe in members) == (truth >= 0)
                assert truth < 0 or keys[truth] == probe
            misses = sum(1 for truth in item.truth if truth < 0)
            assert 60 <= misses <= 180
    skewed = corpus.trace(keys, split="test", popularity="zipf", count=3000).truth
    flat = corpus.trace(keys, split="test", popularity="uniform", count=3000).truth
    top = lambda truth: max(truth.count(p) for p in set(truth) if p >= 0)  # noqa: E731
    assert top(skewed) > 5 * top(flat)


@pytest.mark.parametrize("population", corpus.POPULATIONS)
@pytest.mark.parametrize("size", SIZES)
def test_every_backend_matches_the_dictionary(population, size):
    keys = sorted(corpus.keys(population, size))
    oracle = {key: position for position, key in enumerate(keys)}
    probes = set(keys)
    for key in keys:
        probes.update((key - 1, key + 1))
    probes.update((1, 2, corpus.KEY_SPACE - 2, corpus.KEY_SPACE // 2))
    if keys:
        probes.update(corpus.trace(keys, split="test", popularity="zipf", count=300).probes)
    structures = [cls(keys) for cls in backends.ALL]
    structures += [cls(keys, epsilon=e) for e in (0, 1, 4, 64)
                   for cls in (backends.PiecewiseLinear, backends.RecursiveLinear,
                               backends.RadixSpline)]
    for structure in structures:
        for probe in probes:
            assert structure.find(probe) == oracle.get(probe, -1), (structure.name, probe)
        for key in keys:
            # A member always lies inside the window the final search may touch.
            assert structure.window(key) >= 1


def test_model_error_is_proven_over_all_members_and_tracks_epsilon():
    keys = sorted(corpus.keys("derived", 4000))
    for epsilon in (2, 8, 32):
        model = backends.PiecewiseLinear(keys, epsilon=epsilon)
        assert model.error == max(abs(model.predict(k) - p) for p, k in enumerate(keys))
        assert model.error <= epsilon + 1
        assert model.segments >= backends.PiecewiseLinear(keys, epsilon=epsilon * 4).segments
    dense = sorted(corpus.keys("assigned-dense", 4000))
    assert backends.PiecewiseLinear(dense).segments == 1
    with pytest.raises(backends.BuildLimit):
        backends.PiecewiseLinear(keys, epsilon=1, max_segments=3)
    with pytest.raises(ValueError):
        backends.SortedSearch([3, 3])


def reseal(body: bytes) -> bytes:
    return body + hashlib.sha256(body).digest()


def test_sidecar_is_deterministic_and_resolves_exactly_with_audit():
    for population in corpus.POPULATIONS:
        snapshot = registry(population, 400)
        for algorithm in (sidecar.ALGORITHM_SORTED, sidecar.ALGORITHM_PIECEWISE):
            payload = sidecar.build(snapshot, algorithm=algorithm)
            assert payload == sidecar.build(snapshot, algorithm=algorithm)
            resolver = sidecar.Resolver(snapshot, payload, audit=True)
            for entry in snapshot.entries:
                value = bytes.fromhex(entry.code_value)
                for surface in ("v", "b", "e"):
                    parsed = decode(encode(value, namespace="bench", epoch=1, surface=surface))
                    assert resolver.expand_decoded(parsed) is entry
                near = (int.from_bytes(value, "big") + 1).to_bytes(16, "big")
                if near.hex() not in {e.code_value for e in snapshot.entries}:
                    with pytest.raises(RegistryError, match="not present"):
                        resolver.expand_decoded(Code("bench", 1, "b", near))
            with pytest.raises(RegistryError, match="namespace or epoch"):
                resolver.expand_decoded(Code("other", 1, "b", value))
            assert resolver.counts["mismatch"] == 0 and resolver.counts["fallback"] == 0


def test_invalid_sidecars_are_named_and_the_exact_path_answers():
    snapshot, other = registry(count=300), registry(count=301)
    payload = sidecar.build(snapshot)
    body = payload[:-32]
    header = 12 + 32 + 1 + len("bench") + 16
    swapped = bytearray(body)
    swapped[header:header + 16], swapped[header + 16:header + 32] = (
        body[header + 16:header + 32], body[header:header + 16])
    wrong_reference = bytearray(body)
    reference = header + 16 * 300
    wrong_reference[reference:reference + 4] = body[reference + 4:reference + 8]
    foreign_key = bytearray(body)
    foreign_key[header + 15] ^= 1
    narrow = bytearray(body)
    struct.pack_into(">I", narrow, header - 4, 0)
    vectors = {
        "truncated": payload[:40],
        "damaged": payload[:-1] + bytes([payload[-1] ^ 1]),
        "not-a-sidecar": reseal(b"XXXX" + body[4:]),
        "unsupported-format": reseal(body[:4] + struct.pack(">H", 2) + body[6:]),
        "trailing-bytes": payload + b"\x00",
        "keys-not-strictly-increasing": reseal(bytes(swapped)),
        "references-not-a-permutation": reseal(bytes(wrong_reference)),
        "inconsistent-with-parent": reseal(bytes(foreign_key)),
        "window-does-not-cover-members": reseal(bytes(narrow)),
    }
    probe = decode(encode(bytes.fromhex(snapshot.entries[5].code_value), namespace="bench",
                          epoch=1, surface="b"))
    for reason, candidate in vectors.items():
        with pytest.raises(sidecar.SidecarUnavailable) as caught:
            sidecar.admit(candidate, snapshot)
        assert caught.value.reason == reason
        resolver = sidecar.Resolver(snapshot, candidate)
        assert resolver.unavailable == reason and resolver.sidecar is None
        assert resolver.expand_decoded(probe) is snapshot.entries[5]
        assert resolver.counts == {"accelerated": 0, "fallback": 1, "mismatch": 0}
        # A diagnostic never carries key, label, or identity text.
        assert all(e.code_value not in str(caught.value) for e in snapshot.entries[:20])
    with pytest.raises(sidecar.SidecarUnavailable, match="stale-parent"):
        sidecar.admit(payload, other)
    with pytest.raises(sidecar.SidecarUnavailable, match="stale-parent"):
        sidecar.admit(payload, registry(count=300, epoch=2))
    with pytest.raises(sidecar.SidecarUnavailable, match="byte-budget"):
        sidecar.admit(b"\x00" * (sidecar.MAX_SIDECAR_BYTES + 1), snapshot)
    with pytest.raises(sidecar.SidecarUnavailable, match="parent-not-validated"):
        sidecar.admit(payload, {"entries": []})  # type: ignore[arg-type]
    assert sidecar.Resolver(snapshot).unavailable == "not-supplied"


def test_build_budgets_yield_controlled_unavailability():
    snapshot = registry(count=600)
    for options, reason in (
        ({"max_segments": 2, "epsilon": 1}, "segment-budget-exceeded"),
        ({"max_seconds": -1.0}, "build-time-budget-exceeded"),
        ({"epsilon": sidecar.MAX_EPSILON + 1}, "unsupported-parameters"),
        ({"algorithm": 7}, "unsupported-parameters"),
    ):
        with pytest.raises(sidecar.SidecarUnavailable) as caught:
            sidecar.build(snapshot, **options)
        assert caught.value.reason == reason
    # The validated snapshot is untouched by any refused build.
    assert snapshot.sha256 == registry(count=600).sha256


def test_cache_reuses_invalidates_recovers_and_cleans(tmp_path):
    first, second, rotated = registry(count=200), registry(count=201), registry(count=200, epoch=2)
    cache = sidecar.Cache(tmp_path / "cache", max_files=3)
    assert cache.files() == [] and cache.clean() == []
    cache.load(first)
    cache.load(first)
    assert cache.stats == {"built": 1, "reused": 1, "rejected": 0}
    cache.load(second)
    cache.load(rotated)
    assert cache.stats["built"] == 3 and len(cache.files()) == 3
    assert len({path.name.split(".")[0] for path in cache.files()}) == 3
    with pytest.raises(sidecar.SidecarUnavailable, match="cache-full"):
        cache.load(first, epsilon=4)
    # An interrupted build and a damaged file never reach a reader.
    (cache.directory / "partial.csix.1.pending").write_bytes(b"CSIX")
    target = cache.path(first, sidecar.ALGORITHM_PIECEWISE, 8)
    target.write_bytes(target.read_bytes()[:50])
    cache.max_files = 4
    recovered = cache.load(first)
    assert cache.stats["rejected"] == 1 and recovered.registry_sha256 == first.sha256
    assert sidecar.admit(target.read_bytes(), first) == recovered
    removed = cache.clean(keep={first.sha256})
    assert "partial.csix.1.pending" in removed
    assert [path.name.split(".")[0] for path in cache.files()] == [first.sha256]


def test_break_even_units_and_the_never_case():
    assert sidecar.break_even(1.0, 0.5, 2e-6, 1e-6) == pytest.approx(1.5e6)
    assert sidecar.break_even(1.0, 0.5, 2e-6, 1e-6, processes=3) == pytest.approx(2.5e6)
    assert sidecar.break_even(1.0, 0.5, 1e-6, 1e-6) is None
    assert sidecar.break_even(0.0, 0.0, 1e-6, 2e-6) is None


def test_filters_admit_every_member_and_send_positives_to_exact_lookup():
    for population in ("derived", "assigned-clustered"):
        keys = sorted(corpus.keys(population, 3000))
        members = set(keys)
        negatives = [key + 1 for key in keys if key + 1 not in members][:2000]
        for candidate in (filters.Bloom(keys, 10), filters.PrefixScoreFilter(keys, 10)):
            assert all(key in candidate for key in keys)
            positives = [value for value in negatives if value in candidate]
            exact = backends.DictInt(keys)
            assert all(exact.find(value) == -1 for value in positives)
        bloom = filters.Bloom(keys, 10)
        observed = sum(v in bloom for v in negatives) / len(negatives)
        assert observed < 4 * bloom.expected_false_positive_rate() + 0.01
    assert filters.Bloom([], 10).expected_false_positive_rate() == 0.0
    derived = sorted(corpus.keys("derived", 3000))
    source = corpus.stream("test-negatives")
    uniform = [(next(source) << 64) | next(source) for _ in range(3000)]
    assert abs(filters.prefix_signal(derived, uniform) - 0.5) < 0.05
    clustered = sorted(corpus.keys("assigned-clustered", 3000))
    assert filters.prefix_signal(clustered, uniform) > 0.95
    assert filters.prefix_signal([], uniform) == 0.5


def test_label_discovery_is_scoped_bounded_paged_and_literal():
    names = corpus.labels(400)
    registries = []
    for namespace in ("north", "south"):
        document = corpus.registry_document(corpus.keys("derived", 400), namespace=namespace)
        for entry, name in zip(document["entries"], names, strict=True):
            entry["callsign"] = name
        registries.append(Registry.from_dict(document))
    directory = discovery.LabelDirectory(registries)
    prefix = names[0][:8]
    everything = directory.linear(prefix)
    assert {c.namespace for c in everything} == {"north", "south"}
    seen, cursor, pages = [], None, 0
    while True:
        page, cursor = directory.search(prefix, limit=5, after=cursor)
        assert len(page) <= 5
        seen.extend(page)
        pages += 1
        if cursor is None:
            break
    assert seen == everything and pages > 1
    scoped, _ = directory.search(names[0], scope=("south", 1))
    assert [(c.namespace, c.callsign) for c in scoped] == [("south", names[0])]
    # The candidate becomes an identity only through the exact path in that scope.
    south = registries[1]
    entry = next(e for e in south.entries if e.canonical_id == scoped[0].canonical_id)
    code = encode(bytes.fromhex(entry.code_value), namespace="south", epoch=1, surface="b")
    assert south.expand(code).callsign == names[0]
    assert directory.search(prefix.lower())[0] == []
    for bad in ("", "HA", 7):
        with pytest.raises(ValueError):
            directory.search(bad)  # type: ignore[arg-type]
    with pytest.raises(ValueError):
        directory.search(prefix, limit=discovery.MAX_RESULTS + 1)
    with pytest.raises(TypeError):
        discovery.LabelDirectory([{"entries": []}])


def test_runner_writes_an_asserted_smoke_report(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(run, "source_binding", lambda: ("a" * 40, False))
    assert run.main(["--profile", "smoke", "--allow-dirty", "--output", str(tmp_path)]) == 0
    summary = json.loads(capsys.readouterr().out)
    report = json.loads(Path(summary["written"]).read_text(encoding="utf-8"))
    assert report["schema"] == "callsigner-lookup-measurements-v1"
    assert report["source_clean"] is False and report["source_unchanged"] is False
    assert {row["backend"] for row in report["comparison"][0]["backends"]} >= {
        "dict-hex", "sorted-bisect", "piecewise-linear", "radix-spline"}
    assert all(event.get("diagnostic", "stale-parent") == "stale-parent"
               for event in report["sidecar"]["lifecycle"])
    assert not list(tmp_path.glob("tmp*"))


@pytest.mark.skipif(shutil.which("git") is None, reason="git builds the fixture tree")
def test_source_dist_under_another_git_tree_is_unbound(tmp_path, monkeypatch):
    subprocess.run(["git", "init", "--quiet", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "commit", "--quiet", "--allow-empty", "-m", "Fixture"], check=True)
    nested = tmp_path / "unpacked"
    nested.mkdir()
    monkeypatch.setattr(run, "ROOT", nested)
    assert run.source_binding() == ("not-a-git-checkout", False)
