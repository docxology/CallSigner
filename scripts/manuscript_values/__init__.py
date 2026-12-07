"""Values the manuscript cites, each read from a tracked source or computed from one.

A section template in ``scripts/templates`` names a value as ``<<key>>`` or
``<<key|filter>>``. The value modules in this package compute every key from a
:class:`Sources` object: tracked fixture and receipt files, the package's own
constants, the paper configuration, and declared analysis inputs: the example
choices a section states, such as a hypothetical prior, kept in
``inputs/<module>.json`` with a description of what they stipulate. A value
module never types a number; the dependency test changes each source in memory
and requires every value to follow it.
"""

from __future__ import annotations

import copy
from datetime import datetime
import importlib
import json
from pathlib import Path
import pkgutil
import re
import runpy
import sys
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[2]
MODULES = tuple(sorted(module.name for module in pkgutil.iter_modules([str(Path(__file__).parent)])))
"""Value modules, each defining ``values(src) -> dict[str, object]`` with dotted keys."""


class Sources:
    """Read-only access to every source a value module may use.

    ``overrides`` replaces a file's parsed JSON, a file's bytes, or a constant,
    which is how the dependency test perturbs one source at a time.
    """

    def __init__(self, root: Path = ROOT, overrides: dict[str, Any] | None = None):
        self.root = root
        self.overrides = overrides or {}
        self.read: set[str] = set()
        self._cache: dict[str, Any] = {}

    def json(self, path: str) -> Any:
        self.read.add(path)
        if path in self.overrides:
            data = self.overrides[path]
            return copy.deepcopy(json.loads(data) if isinstance(data, bytes) else data)
        if path not in self._cache:
            self._cache[path] = json.loads((self.root / path).read_text(encoding="utf-8"))
        return copy.deepcopy(self._cache[path])

    def bytes(self, path: str) -> bytes:
        self.read.add(path)
        if path in self.overrides:
            data = self.overrides[path]
            return data if isinstance(data, bytes) else json.dumps(data).encode()
        return (self.root / path).read_bytes()

    def exists(self, path: str) -> bool:
        return path in self.overrides or (self.root / path).is_file()

    def const(self, name: str) -> Any:
        """Return a constant named ``module:attribute.chain``.

        The module is an importable name such as ``callsigner.limits`` or ``hmac``,
        or a repository path to a script such as ``scripts/benchmark_reference.py``.
        """
        key = f"const:{name}"
        self.read.add(key)
        if key in self.overrides:
            return self.overrides[key]
        module, chain = name.split(":", 1)
        if module.endswith(".py"):
            if module not in self._cache:
                self._cache[module] = runpy.run_path(str(self.root / module), run_name="manuscript_values")
            value: Any = self._cache[module][chain.split(".")[0]]
            attributes = chain.split(".")[1:]
        else:
            value, attributes = importlib.import_module(module), chain.split(".")
        for attribute in attributes:
            value = getattr(value, attribute)
        return value

    def config(self) -> dict:
        return self.json("manuscript/config.yaml")

    def inputs(self, module: str) -> dict:
        """Return a module's declared analysis inputs, which must say what they stipulate."""
        data = self.json(f"scripts/manuscript_values/inputs/{module}.json")
        if not isinstance(data, dict) or not isinstance(data.get("description"), str):
            raise ValueError(f"inputs for {module} need a description")
        return data


def collect(src: Sources, modules: tuple[str, ...] = MODULES, *, skip_failures: bool = False) -> dict[str, Any]:
    """Merge the values of every module, refusing a key defined twice."""
    merged: dict[str, Any] = {}
    for name in modules:
        try:
            values = module_values(name, src)
        except Exception as error:  # noqa: BLE001 - reported, and only while drafting one section
            if not skip_failures:
                raise
            print(f"Skipped value module {name}: {error}", file=sys.stderr)
            continue
        for key, value in values.items():
            if key in merged:
                raise ValueError(f"value {key} is defined twice")
            merged[key] = value
    return merged


def module_values(name: str, src: Sources) -> dict[str, Any]:
    values = importlib.import_module(f"manuscript_values.{name}").values(src)
    for key in values:
        if not re.fullmatch(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+", key):
            raise ValueError(f"{name} defines a malformed key {key!r}")
    return values


# Filters turn a value into text. They hold presentation rules only, never data.

WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
         "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
         "eighteen", "nineteen")
TENS = ("", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety")
BITS_PER_BYTE = 8
DIGEST_PREFIX = 12
"""Hex characters shown when prose cites a SHA-256 digest by its prefix."""


def _integer(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{value!r} is not an integer")
    return value


def _word(value: Any) -> str:
    number = _integer(value)
    if 0 <= number < len(WORDS):
        return WORDS[number]
    tens, units = divmod(number, len(TENS))
    if not 2 <= tens < len(TENS):
        raise ValueError(f"{number} has no number word")
    return TENS[tens] + (f"-{WORDS[units]}" if units else "")


def _text(value: Any) -> str:
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise TypeError(f"{value!r} needs an explicit filter")
    return str(value)


def _digest(value: Any) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError(f"{value!r} is not a SHA-256 hex digest")
    return value[:DIGEST_PREFIX]


def _mebibytes(value: Any) -> str:
    whole, part = divmod(_integer(value), 1 << 20)
    if part:
        raise ValueError(f"{value} is not a whole number of MiB")
    return f"{whole} MiB"


def _power_of_ten(value: Any) -> str:
    number = _integer(value)
    exponent = len(str(number)) - 1
    if number != 10 ** exponent:
        raise ValueError(f"{number} is not a power of ten")
    return f"10^{exponent}"


def _scientific(digits: int) -> Callable[[Any], str]:
    """LaTeX scientific notation with a fixed number of decimals, as $1.47\\times10^{-29}$ prints."""
    def format_value(value: Any) -> str:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            raise ValueError(f"{value!r} is not a positive number")
        mantissa, exponent = f"{value:.{digits}e}".split("e")
        return f"{mantissa}\\times10^{{{int(exponent)}}}"
    return format_value


def _decimal(digits: int) -> Callable[[Any], str]:
    def format_value(value: Any) -> str:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise TypeError(f"{value!r} is not a number")
        return f"{value:.{digits}f}"
    return format_value


def _utc(value: Any) -> str:
    return datetime.fromisoformat(value).strftime("%Y-%m-%d %H:%M UTC")


FILTERS: dict[str, Callable[[Any], str]] = {
    "text": _text,
    "word": _word,
    "Word": lambda value: _word(value).capitalize(),
    "comma": lambda value: f"{_integer(value):,}",
    "digest": _digest,
    "utc": _utc,
    "mib": _mebibytes,
    "pow10": _power_of_ten,
    "sci2": _scientific(2),
    "sci3": _scientific(3),
    "dec2": _decimal(2),
    "dec3": _decimal(3),
}
