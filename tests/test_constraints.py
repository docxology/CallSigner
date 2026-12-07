"""The constraints file pins one tested version of every declared requirement."""

from __future__ import annotations

from pathlib import Path
import tomllib

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT = Path(__file__).resolve().parents[1]


def constraints() -> list[Requirement]:
    lines = (ROOT / "constraints.txt").read_text(encoding="utf-8").splitlines()
    return [Requirement(line) for line in (line.split("#", 1)[0].strip() for line in lines) if line]


def declared() -> list[Requirement]:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    names = [*project["project"]["dependencies"], *project["project"]["optional-dependencies"]["dev"],
             *project["build-system"]["requires"]]
    return [Requirement(name) for name in names]


def test_every_pin_is_one_exact_version():
    for pin in constraints():
        assert len(pin.specifier) == 1 and next(iter(pin.specifier)).operator == "==", pin
        assert not pin.extras, pin


def test_one_pin_applies_per_package_on_this_interpreter():
    applying = [canonicalize_name(pin.name) for pin in constraints() if pin.marker is None or pin.marker.evaluate()]
    assert len(applying) == len(set(applying))


def test_declared_requirements_are_pinned_inside_their_ranges():
    pins: dict[str, list[str]] = {}
    for pin in constraints():
        pins.setdefault(canonicalize_name(pin.name), []).append(next(iter(pin.specifier)).version)
    for requirement in declared():
        versions = pins.get(canonicalize_name(requirement.name))
        assert versions, f"{requirement.name} has no pinned version"
        assert all(requirement.specifier.contains(version) for version in versions), requirement


def test_the_constraints_file_ships_in_the_source_distribution():
    assert "constraints.txt" in (ROOT / "MANIFEST.in").read_text(encoding="utf-8").split()
