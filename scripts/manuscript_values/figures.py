"""Facts the opening plates state about themselves, read from the generator that draws them."""

from __future__ import annotations

from manuscript_values import Sources


def values(src: Sources) -> dict[str, object]:
    grid = src.const("scripts/generate_cover.py:MATRIX_GRID")
    return {
        "figures.matrix_codes": len(grid),
        "figures.matrix_pairs": len(grid[0]),
    }
