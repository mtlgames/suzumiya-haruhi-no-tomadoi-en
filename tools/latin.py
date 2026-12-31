"""Pair two Latin letters per native sprite. Preserve the game's digit slots."""
from functools import lru_cache
from pathlib import Path
import re
import struct

from PIL import Image, ImageDraw, ImageFont

import vwf

FONT = Path(__file__).resolve().parents[1] / "fonts/LiberationMono-Bold.ttf"
CONTROL = {"{br}": 0x8001, "{target}": 0x8008}
RETRO = 308  # glyphs in the retro RPG's sheet: too few for tile pairs, so its lines may join narrower letters, gaps and all
ZERO = "０"  # the native digit, where the game puts a number in


def tokens(text):
    """Restart pairing at hard breaks and variable boundaries."""
    i = 0
    while i < len(text):
        tag = next((s for s in CONTROL if text.startswith(s, i)), None)
        if tag or text[i] == ZERO:
            yield tag or ZERO
            i += len(tag or ZERO)
        else:
            pair = text[i:i+2]
            if any(text.startswith(s, i+1) for s in CONTROL):
                pair = pair[:1]
            yield pair.ljust(2)
            i += len(pair)


def narrow(size):
    return ImageFont.truetype(str(FONT.with_name("BarlowCondensed-Bold.ttf")), size)


@lru_cache(None)
def strip_width(text):
    """Pixels a line needs in the condensed font, squeezed as far as it stays readable."""
    return .8 * narrow(17).getlength(text) + 1


@lru_cache(None)
def strip(text, cells, w, h, binary, squeeze=1, center=False):
    """A whole line in the condensed font, cut later into cells: rows of 4-bit coverage."""
    natural, room = narrow(17).getlength(text), cells*w - 1
    big = Image.new("L", (round(natural*4), h*4))
    base = ImageFont.truetype(str(FONT), 16).getmetrics()[0] + (h-18)//2  # the baseline of the two-letter tiles
    ImageDraw.Draw(big).text((0, base*4), text, 255, narrow(68), anchor="ls")
    line = big.resize((min(room, round(natural*squeeze)), h), Image.BOX)
    full = Image.new("L", (cells*w, h))
    full.paste(line, ((cells*w - line.width)//2, 0) if center else (0, 0))
    level = (lambda v: 15*(v >= 110)) if binary else (lambda v: min(15, round(v/16)))
    data = [level(v) for v in full.tobytes()]
    return [data[y*cells*w:(y+1)*cells*w] for y in range(h)]


class TooLong(ValueError):
    pass


class Atlas:
    def __init__(self):
        self.codes, self.slices = {"  ": 0, **CONTROL}, {}
        self.next = 88  # Do not overwrite code-built punctuation or numbers.
        self.reserved = ()

    def take(self):
        """The next free cell."""
        while self.next in self.reserved:
            self.next += 1
        self.next += 1
        return self.next - 1

    def encode_strip(self, text, w, most, limit=2576, squeeze=1, center=False):
        """Lines too long for two-letter tiles: one tile per slice of the line drawn in the condensed font,
        squeezed only by `squeeze`, or when its natural width needs more than `most` cells."""
        out = bytearray()
        for n, line in enumerate(text.split("{br}")):
            if n:
                out.extend(struct.pack("<H", CONTROL["{br}"]))
            cells = most if center else min(most, -int(-(narrow(17).getlength(line)*squeeze + 1)//w))
            for i in range(cells):
                key = line, cells, i, w, squeeze, center
                if key not in self.codes:   # slices that look the same ("Support Defense 1", "2" ..) share a tile
                    art = w, *(tuple(tuple(r[i*w:(i+1)*w]) for r in strip(line, cells, w, w+4, b, squeeze, center)) for b in (False, True))
                    if art not in self.slices:
                        self.slices[art] = self.take() if any(map(any, art[1])) else 0
                    self.codes[key] = self.slices[art]
                if self.codes[key] >= limit:
                    raise ValueError(f"{line!r} at {self.codes[key]} outside {limit}-glyph atlas")
                out.extend(struct.pack("<H", self.codes[key]))
        return bytes(out) + b"\x00\x80"

    def encode_letters(self, text, most, common, limit):
        """Proportional letters, with just enough pairs joined into one tile to get down to `most` codes. Only pairs
        about as wide as a tile's fixed 18px are joined, or ones ending a word, where the gap only widens the space. The
        ones `common` counts most often go first."""
        parts = re.findall(r"\{\w+\}|.", text)
        fits = {i for i, (a, b) in enumerate(zip(parts, parts[1:]))
                if len(a+b) == 2 and (11 if b == " " or limit == RETRO else 14) <= vwf.measure(a+b) <= 18}
        good = {i for i in fits if parts[i+1] == " " or vwf.measure(parts[i] + parts[i+1]) >= 15}
        while len(parts) - parts.count("") > most:
            if not fits:
                raise TooLong(f"{text!r} doesn't fit {most} codes")
            i = max(fits, key=lambda i: (i in good, common and (parts[i], parts[i+1]) in self.codes,
                                         common and common[parts[i]+parts[i+1]], -i))
            parts[i:i+2] = [(parts[i], parts[i+1]), ""]
            fits -= {i-1, i, i+1}
        out = bytearray()
        for part in filter(None, parts):
            if isinstance(part, tuple) and part not in self.codes:
                self.codes[part] = self.take()
            code = self.codes[part] if part in self.codes else struct.unpack("<H", vwf.CODES[part])[0]
            if limit <= code < 0x8000:
                raise ValueError(f"{part!r} at {code} outside {limit}-glyph atlas")
            out.extend(struct.pack("<H", code))
        return bytes(out) + b"\x00\x80"

    def encode(self, text, limit=2576):
        out = bytearray()
        for pair in tokens(text):
            if pair == ZERO:
                out.extend(struct.pack("<H", 0x1A))
                continue
            if pair not in self.codes:
                if not all(" " <= c <= "~" for c in pair):
                    raise ValueError(f"unmapped {pair!r}")
                self.codes[pair] = self.take()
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
            if isinstance(pair, tuple) and len(pair) == 2:
                if small:
                    continue        # joined letters are only used on the 18px retro sheet
                a, b = (vwf.glyph(c, binary) for c in pair)
                at = vwf.width(pair[0])
                art = [bytes(map(max, r, bytes(at) + bytes(s[:w-at]))) for r, s in zip(a, b)]
            elif isinstance(pair, tuple):
                line, cells, i, made_for, squeeze, center = pair
                if made_for != w:
                    continue
                art = [r[i*w:(i+1)*w] for r in strip(line, cells, w, h, binary, squeeze, center)]
            else:
                art = [a + b for a, b in zip(*(raster(c, w//2, h, binary) for c in pair))]
            for row in range(h):
                pixels = art[row]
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
