"""Pair two Latin letters per native sprite. Preserve the game's digit slots."""
from functools import lru_cache
from pathlib import Path
import struct

from PIL import ImageFont

FONT = Path(__file__).resolve().parents[1] / "fonts/LiberationMono-Bold.ttf"
CONTROL = {"{br}": 0x8001, "{target}": 0x8008}


def tokens(text):
    """Restart pairing at hard breaks and variable boundaries."""
    i = 0
    while i < len(text):
        tag = next((s for s in CONTROL if text.startswith(s, i)), None)
        if tag:
            yield tag
            i += len(tag)
        else:
            pair = text[i:i+2]
            if any(text.startswith(s, i+1) for s in CONTROL):
                pair = pair[:1]
            yield pair.ljust(2)
            i += len(pair)


class Atlas:
    def __init__(self):
        self.codes = {"  ": 0, **CONTROL}
        self.next = 88  # Do not overwrite code-built punctuation or numbers.

    def encode(self, text, limit=2576):
        out = bytearray()
        for pair in tokens(text):
            if pair not in self.codes:
                if not all(" " <= c <= "~" for c in pair):
                    raise ValueError(f"unmapped {pair!r}")
                self.codes[pair] = self.next
                self.next += 1
            index = self.codes[pair]
            if limit <= index < 0x8000:
                raise ValueError(f"{pair!r} at {index} outside {limit}-glyph atlas")
            out.extend(struct.pack("<H", index))
        return bytes(out) + b"\x00\x80"

    def render(self, data, small=False, page=0):
        """TIM2 PSMT4, low nibble first. Keep the original palettes and headers."""
        w, h, cols = (16, 20, 32) if small else (18, 22, 28)
        width, height = struct.unpack_from("<HH", data, 36)
        if data[:4] != b"TIM2" or width != 512 or len(data) != 128 + 256*height:
            raise ValueError("unexpected TIM2 format")
        binary = data[-8:-4] == b"\0\0\x08\x80"
        out = bytearray(data)
        for pair, code in self.codes.items():
            cell = code - 1288*page
            if code == 0 or not 0 <= cell < cols*(height//h):
                continue
            x, y = cell % cols*w, cell // cols*h
            halves = [raster(c, w//2, h, binary) for c in pair]
            for row in range(h):
                pixels = halves[0][row] + halves[1][row]
                pos = 64 + 256*(row+y) + x//2
                out[pos:pos+w//2] = bytes(a | b << 4 for a,b in zip(pixels[::2], pixels[1::2]))
        return bytes(out)


@lru_cache
def raster(c, advance, height, binary):
    """FreeType coverage, 1px gutter even on the widest letters."""
    font = ImageFont.truetype(str(FONT), 16)
    mask, (left, top) = font.getmask2(c, mode="L")
    width, rows = mask.size
    result = [[0]*advance for _ in range(height)]
    ink = advance-1
    for row in range(rows):
        y = top + row + (height-18)//2
        for x in range(ink):
            # Area-resample the nominal 10px advance into 7/8 columns.
            coverage = 0
            for sub in range(10):
                src = (10*x+sub)//ink - left
                if 0 <= src < width:
                    coverage += mask[row*width+src]
            value = (15 if coverage >= 800 else 0) if binary else min(15, (coverage+80)//160)
            if value:
                assert 0 <= y < height
                result[y][x] = value
    assert c == " " or any(map(any, result)), c
    assert all(row[-1] == 0 for row in result)
    return result
