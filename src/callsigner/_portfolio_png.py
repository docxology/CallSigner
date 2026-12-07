"""Fixed indexed-color PNG profile for the portfolio report."""

from __future__ import annotations

from binascii import crc32
from struct import pack
from typing import Any
from zlib import adler32

PROFILE = "callsigner-indexed-png-v1"
_SIGNATURE = b"\x89PNG\r\n\x1a\n"

# CallSigner's fixed 5-by-7 glyphs. Each byte gives one row of five pixels.
_GLYPHS = {
    " ": "00000000000000",
    "A": "0e11111f111111",
    "B": "1e11111e11111e",
    "C": "0f10101010100f",
    "D": "1e11111111111e",
    "E": "1f10101e10101f",
    "F": "1f10101e101010",
    "G": "0f10101311110f",
    "H": "1111111f111111",
    "I": "0e04040404040e",
    "J": "0702020212120c",
    "K": "11121418141211",
    "L": "1010101010101f",
    "M": "111b1515111111",
    "N": "11111915131111",
    "O": "0e11111111110e",
    "P": "1e11111e101010",
    "Q": "0e11111115120d",
    "R": "1e11111e141211",
    "S": "0f10100e01011e",
    "T": "1f040404040404",
    "U": "1111111111110e",
    "V": "11111111110a04",
    "W": "1111111515150a",
    "X": "11110a040a1111",
    "Y": "11110a04040404",
    "Z": "1f01020408101f",
    "0": "0e11131519110e",
    "1": "040c040404040e",
    "2": "0e11010204081f",
    "3": "1e01010601011e",
    "4": "02060a121f0202",
    "5": "1f101e0101110e",
    "6": "0610101e11110e",
    "7": "1f010204080808",
    "8": "0e11110e11110e",
    "9": "0e11110f01010e",
    "-": "0000000e000000",
    "_": "0000000000001f",
    ".": "00000000000c0c",
    ":": "000c0c000c0c00",
    "/": "01010204081010",
    "(": "02040808080402",
    ")": "08040202020408",
    "+": "0004041f040400",
}
FONT = {character: bytes.fromhex(pixels) for character, pixels in _GLYPHS.items()}
_PALETTE = bytes.fromhex(
    "f5f6fa 172c47 ffffff d9dfeb 435577 daece6 155044 e0e8f7 2c477b"
    " f4e2d1 703e25 ece7f1 514362 c6d3e7"
)
_STYLES = {
    "typed": ("TYPED", 5, 6),
    "registry-only": ("BINDING", 7, 8),
    "absent": ("ABSENT", 9, 10),
    "out-of-scope": ("OUT OF SCOPE", 11, 12),
}
_MARGIN = 24
_LABEL_WIDTH = 260
_TABLE_TOP = 183
_ROW_PITCH = 57
_FOOTER_HEIGHT = 94
_MIN_WIDTH = 832
_COLUMN_WIDTH = 208


class _Canvas:
    def __init__(self, width: int, height: int) -> None:
        self.width, self.height = width, height
        self.pixels = bytearray(width * height)

    def rectangle(self, x: int, y: int, width: int, height: int, color: int) -> None:
        row = bytes((color,)) * width
        for line in range(y, y + height):
            start = line * self.width + x
            self.pixels[start:start + width] = row

    def text(self, x: int, y: int, label: str, scale: int, color: int) -> None:
        for character in label:
            for row, mask in enumerate(FONT[character]):
                for column in range(5):
                    if mask & (16 >> column):
                        self.rectangle(x + column * scale, y + row * scale, scale, scale, color)
            x += 6 * scale

    def centered(self, x: int, y: int, width: int, label: str, scale: int, color: int) -> None:
        text_width = (6 * len(label) - 1) * scale
        self.text(x + (width - text_width) // 2, y, label, scale, color)


def _chunk(kind: bytes, data: bytes) -> bytes:
    return pack(">I", len(data)) + kind + data + pack(">I", crc32(kind + data))


_IEND = _chunk(b"IEND", b"")


def _header(width: int, height: int) -> bytes:
    image_header = pack(">IIBBBBB", width, height, 4, 3, 0, 0, 0)
    return _SIGNATURE + _chunk(b"IHDR", image_header) + _chunk(b"PLTE", _PALETTE)


def dimensions(columns: int, rows: int) -> tuple[int, int]:
    width = max(_MIN_WIDTH, 2 * _MARGIN + _LABEL_WIDTH + _COLUMN_WIDTH * columns)
    height = _TABLE_TOP + _ROW_PITCH * rows + _FOOTER_HEIGHT
    return width, height


def matches_png_layout(png: bytes, width: int, height: int) -> bool:
    """Check this profile's dimensions, palette, and four-chunk framing."""
    header = _header(width, height)
    if not png.startswith(header) or not png.endswith(_IEND):
        return False
    data = memoryview(png)[len(header):-len(_IEND)]
    length = len(data) - 12  # IDAT framing adds a length, type, and CRC.
    return (
        length > 0
        and data[:8] == pack(">I4s", length, b"IDAT")
        and data[-4:] == pack(">I", crc32(data[4:-4]))
    )


def _stored_zlib(data: bytes) -> bytes:
    """Wrap DEFLATE's literal stored blocks in the RFC 1950 zlib format."""
    stream = bytearray(b"\x78\x01")
    for start in range(0, len(data), 65535):
        payload = data[start:start + 65535]
        stream.append(int(start + len(payload) == len(data)))
        stream.extend(pack("<HH", len(payload), len(payload) ^ 0xFFFF))
        stream.extend(payload)
    stream.extend(pack(">I", adler32(data)))
    return bytes(stream)


def _encode(canvas: _Canvas) -> bytes:
    scanlines = bytearray()
    pixels = canvas.pixels
    for start in range(0, len(pixels), canvas.width):
        scanlines.append(0)  # All rows use the PNG None filter.
        scanlines.extend(
            (pixels[index] << 4) | pixels[index + 1]
            for index in range(start, start + canvas.width, 2)
        )
    return b"".join((
        _header(canvas.width, canvas.height),
        _chunk(b"IDAT", _stored_zlib(bytes(scanlines))),
        _IEND,
    ))


def render_png(
    title: str, at: str, columns: list[dict[str, Any]], rows: list[dict[str, Any]],
) -> tuple[bytes, int, int]:
    """Render an already-validated ordered table with a shared status legend."""
    width, height = dimensions(len(columns), len(rows))
    cell_width = (width - 2 * _MARGIN - _LABEL_WIDTH) // len(columns)
    table_bottom = height - _FOOTER_HEIGHT
    canvas = _Canvas(width, height)
    canvas.rectangle(0, 0, width, 102, 1)
    canvas.text(_MARGIN, 18, "CALLSIGN / PORTFOLIO EXPORT", 1, 13)
    canvas.text(_MARGIN, 39, title, 3, 2)
    canvas.text(_MARGIN, 78, at, 2, 13)
    counts = f"{len(rows):02d} ROWS / {len(columns):02d} VIEWS"
    canvas.text(width - _MARGIN - len(counts) * 12, 78, counts, 2, 13)
    canvas.text(_MARGIN + 8, 130, "CALLSIGN / QUERY", 2, 1)
    canvas.text(_MARGIN + 8, 155, "CODE SCOPE AND SURFACE", 1, 4)
    tile_width = cell_width - 5
    for index, column in enumerate(columns):
        left = _MARGIN + _LABEL_WIDTH + index * cell_width
        canvas.rectangle(left, 120, tile_width, 55, 3)
        canvas.centered(left, 128, tile_width, column["label"], 2, 1)
        canvas.centered(left, 150, tile_width, column["namespace"].upper(), 1, 4)
        canvas.centered(left, 161, tile_width, f'EPOCH {column["epoch"]}', 1, 4)
    for number, row in enumerate(rows):
        top = _TABLE_TOP + number * _ROW_PITCH
        canvas.rectangle(_MARGIN, top, _LABEL_WIDTH - 6, 51, 2)
        canvas.text(_MARGIN + 8, top + 8, row["label"], 2, 1)
        canvas.text(_MARGIN + 8, top + 29, row["namespace"].upper(), 1, 4)
        context = f'EPOCH {row["epoch"]} / SURFACE {row["surface"].upper()}'
        canvas.text(_MARGIN + 8, top + 40, context, 1, 4)
        for index, lookup in enumerate(row["cells"]):
            left = _MARGIN + _LABEL_WIDTH + index * cell_width
            status = lookup["status"]
            word, background, ink = _STYLES[status]
            canvas.rectangle(left, top, tile_width, 51, background)
            if status == "typed":
                word = f'TYPED / {lookup["kind"].upper()}'
            name = lookup.get("callsign", "")
            canvas.centered(left, top + (8 if name else 19), tile_width, word, 2, ink)
            if 1 <= len(name) <= 16:
                canvas.centered(left, top + 30, tile_width, name, 2, ink)
            else:
                for start in range(0, len(name), 32):
                    canvas.centered(left, top + 29 + (start // 32) * 11,
                                    tile_width, name[start:start + 32], 1, ink)
    canvas.rectangle(_MARGIN, table_bottom + 4, width - 2 * _MARGIN, 2, 3)
    canvas.text(_MARGIN, table_bottom + 19, "LOOKUP STAGES", 1, 4)
    width_per_key = (width - 2 * _MARGIN) // 4
    for index, (caption, (_, background, ink)) in enumerate(zip(
        ("TYPED / GRAPH", "BINDING / REGISTRY", "ABSENT / NO BINDING", "OUT OF SCOPE"),
        _STYLES.values(), strict=True,
    )):
        x = _MARGIN + index * width_per_key
        canvas.rectangle(x, table_bottom + 36, width_per_key - 7, 23, background)
        canvas.centered(x, table_bottom + 44, width_per_key - 7, caption, 1, ink)
    canvas.text(_MARGIN, table_bottom + 73, "PINNED LOCAL SNAPSHOTS / NO AUTHENTICATION CLAIM", 1, 4)
    return _encode(canvas), width, height
