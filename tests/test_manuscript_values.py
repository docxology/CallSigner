"""Manuscript values follow their sources, and the editable prose carries no typed number."""

from __future__ import annotations

import copy
from pathlib import Path
import runpy
from typing import Any, Iterator

import pytest

ROOT = Path(__file__).resolve().parents[1]
GENERATOR = runpy.run_path(str(ROOT / "scripts/generate_manuscript.py"))

import manuscript_values  # noqa: E402  (importable once the generator has run)
from manuscript_values import MODULES, Sources, module_values  # noqa: E402


def test_generated_sections_match_their_templates(capsys):
    assert GENERATOR["main"](["--check"]) == 0
    assert "Verified" in capsys.readouterr().out


def _shifted(character: str) -> str:
    for alphabet in ("0123456789", "abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
        if character in alphabet:
            return alphabet[(alphabet.index(character) + 1) % len(alphabet)]
    return "x"


def _rotated_digits(text: str) -> str:
    return "".join(_shifted(character) if character.isdigit() else character for character in text)


def _variants(value: Any) -> Iterator[Any]:
    """Yield single changes to one node: a leaf edit or a collection that grows or shrinks."""
    if isinstance(value, bool):
        yield not value
    elif isinstance(value, int):
        yield value + 1
        yield value * (value + 1) + 1
        yield value * 10
    elif isinstance(value, float):
        yield value * 1.5 + 1
    elif isinstance(value, str) and value:
        yield _shifted(value[0]) + value[1:]
        yield value[:-1] + _shifted(value[-1])
        yield value[:-1]
        yield value[:1] + value
        yield value + value
        if any(character.isdigit() for character in value):
            yield _rotated_digits(value)
    elif isinstance(value, bytes) and value:
        yield bytes([value[0] ^ 1]) + value[1:]
        yield value + value
    elif isinstance(value, (list, tuple)) and value:
        yield value[:-1]
        yield type(value)([*value, copy.deepcopy(value[-1])])
        yield type(value)([*value, *copy.deepcopy(value)])
    elif isinstance(value, (set, frozenset)) and value:
        yield type(value)(sorted(value)[1:])
        yield type(value)({*value, sorted(value)[0] * 2})
    elif isinstance(value, dict) and value:
        last = list(value)[-1]
        yield {**value, f"{last}x": copy.deepcopy(value[last])}


def _perturbations(data: Any, path: tuple = ()) -> Iterator[tuple[tuple, Any]]:
    """Yield (path, document) for every single-node change to a JSON document."""
    for variant in _variants(data):
        yield path, variant
    children = data.items() if isinstance(data, dict) else enumerate(data) if isinstance(data, (list, tuple)) else ()
    for name, child in children:
        for child_path, changed in _perturbations(child, (*path, name)):
            whole = copy.copy(data) if isinstance(data, dict) else list(data)
            whole[name] = changed
            yield child_path, whole if isinstance(data, (dict, list)) else type(data)(whole)


@pytest.mark.parametrize("module", MODULES)
def test_every_value_follows_a_source(module):
    """A value that no change to any source can move was typed rather than derived."""
    base_src = Sources()
    base = module_values(module, base_src)
    moved = {key: False for key in base}
    for source in sorted(base_src.read):
        if source.startswith("const:"):
            original = base_src.const(source.removeprefix("const:"))
            changes = ((source, document) for _, document in _perturbations(original))
        else:
            changes = ((source, document) for _, document in _perturbations(base_src.json(source)))
        for name, changed in changes:
            try:
                values = module_values(module, Sources(overrides={name: changed}))
            except Exception:  # noqa: BLE001 - a change the module rejects attributes nothing
                continue
            for key, value in base.items():
                if not moved[key] and values.get(key) != value:
                    moved[key] = True
    unmoved = sorted(key for key, followed in moved.items() if not followed)
    assert unmoved == [], f"values no source change moves: {unmoved}"


def test_the_hand_drawn_budget_figure_shows_the_project_scope():
    """The information-budget SVG is drawn by hand; its caption values come from the Harbor fixture."""
    codes = Sources().json("examples/project/codes.json")
    figure = (ROOT / "docs/figures/information-budget.svg").read_text(encoding="utf-8")
    assert f"for namespace {codes['namespace']} and epoch {codes['epoch']}<" in figure


def test_the_witness_png_size_follows_the_renderer_layout():
    """The portfolios module restates the renderer's size rule so that its layout constants are sources."""
    from callsigner._portfolio_png import dimensions

    rows = len(Sources().inputs("portfolios")["witness"]["rows"])
    values = module_values("portfolios", Sources())
    assert dimensions(1, rows) == (values["portfolios.png_width"], values["portfolios.png_height"])


def test_scan_flags_a_typed_number_and_allows_names():
    scan = GENERATOR["scan_text"]
    assert [word for _, word in scan("The PNG is 932 pixels wide.")] == ["932"]
    assert scan("Scope `<<archive.scope>>` uses SHA-256 and UUIDv7 over PROTOCOL2.") == []
    assert scan("Cite [@tbl:x1] and $2^{-1}$ after `(DICT/zi3b)`.\n1. First item") == []
    assert [word for _, word in scan("$2^{128}$")] == ["^{128}$"]
    assert [word for _, word in scan("A `-128` span and `x.5` here.")] == ["`-128`", "`x.5`"]
    assert scan('Run `--png-sha256 "$EXPECTED_PNG_SHA256"` for `png.sha256`, {{dict_p50}}, and p99.') == []


def test_scan_flags_a_number_typed_into_a_value_module(tmp_path):
    module = tmp_path / "typed.py"
    module.write_text('"""Doc 932."""\nWIDTH = 932\nKEY = "registry_sha256"\nLABEL = "932 px"\n'
                      'SHIFT = "-128"\nNAME = "hmac:trans_36"\n', encoding="utf-8")
    assert [literal for _, literal in GENERATOR["scan_module"](module)] == ["932", "'932 px'", "'-128'"]


def test_render_refuses_unknown_values_and_filters():
    render = GENERATOR["render"]
    with pytest.raises(KeyError, match="unknown value"):
        render("<<missing.value>>", {}, set(), "probe")
    with pytest.raises(KeyError, match="unknown filter"):
        render("<<known.value|shout>>", {"known.value": 1}, set(), "probe")
    assert render("<<known.value|Word>> and <<known.value>>", {"known.value": 7}, set(), "probe") == "Seven and 7"


def test_a_changed_fixture_makes_the_check_fail():
    case = "examples/case_portfolios/archive/portfolio.json"
    portfolio = Sources().json(case)
    portfolio["png"]["width"] += 1
    rendered = GENERATOR["outputs"](Sources(overrides={case: portfolio}))
    section = ROOT / "manuscript/08_supplement_archive.md"
    assert rendered[section] != section.read_text(encoding="utf-8")


def test_filters_refuse_values_they_cannot_state():
    filters = manuscript_values.FILTERS
    with pytest.raises(ValueError):
        filters["word"](len(manuscript_values.TENS) ** 2)
    with pytest.raises(ValueError):
        filters["digest"]("not-a-digest")
    with pytest.raises(TypeError):
        filters["text"](1.5)
