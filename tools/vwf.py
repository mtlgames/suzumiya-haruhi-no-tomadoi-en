"""Proportional English for the event text renderers: glyphs, widths, measuring, encoding, engine patch.

One tile per letter (codes BASE..BASE+94) in every 18x22 font sheet, drawn at the left of its cell. The patched
renderers (tools/asm/vwf.asm) advance by the width table; all other codes keep 18px.
"""
from functools import lru_cache
from pathlib import Path
import struct
import subprocess
from tempfile import TemporaryDirectory

from PIL import ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "fonts/LiberationSans-Bold.ttf"
ARMIPS = ROOT / "tools/armips/armips.exe"
SIZE = 15
BASE = 88  # after the native punctuation, digits and Latin that code still builds strings from
COUNT = 95
CELL_W, CELL_H, COLS, PAGE = 18, 22, 28, 1288
# where tools/asm/vwf.asm may change the ELF, in memory addresses
WRITES = [(0x17178C, 0x17179C), (0x1718E0, 0x171A50), (0x171B64, 0x171B74), (0x171E30, 0x171E40), (0x172160, 0x172170),
          (0x173708, 0x17370C), (0x1A6358, 0x1A6370), (0x1D5640, 0x1D5648), (0x1E5794, 0x1E5798), (0x1E57CC, 0x1E57D0),
          *((at, at + 4) for at in range(0x1F2390, 0x1F2445, 0x24)), *((at, at + 4) for at in range(0x1F4EB0, 0x1F4EC9, 8)),
          *((at, at + 4) for at in range(0x204F40, 0x204F59, 8)),
          *((span) for at in (0x23F750, 0x240EE0, 0x243B90, 0x2462B0, 0x247940) for span in ((at, at + 4), (at + 8, at + 16))),
          (0x24AFF0, 0x24B020), (0x251670, 0x251674), (0x25E608, 0x25E614),
          (0x25E688, 0x25E6C0), (0x260F0C, 0x260F2C), (0x2839B0, 0x2839E0), (0x28C464, 0x28C478), (0x28C4A4, 0x28C4BC),
          (0x2BCF60, 0x2BCF6C), (0x2BD3D0, 0x2BD400), (0x2C0320, 0x2C0360)]
CODE_DRAWN = (278, 282, 1781)  # ― ＋ ／: the strategy RPG's number strings (0x1CCD20..0x1CCDDC) use these native cells
NATIVE = {"♪": 22}  # symbols drawn from the untouched native cells, 18px wide
CODES = {c: struct.pack("<H", n) for c, n in
         [*NATIVE.items(), ("\n", 0x8001), *((chr(0x20+i), BASE+i) for i in range(COUNT))]}


@lru_cache
def font():
    return ImageFont.truetype(str(FONT), SIZE)


@lru_cache
def width(char):
    """Advance in pixels. The space is a pixel wider than the font's: at 15px words ran together."""
    if char in NATIVE:
        return CELL_W
    if char == " ":
        return 5
    return round(font().getlength(char))


def measure(text):
    return sum(map(width, text))


def widths():
    return bytes(width(chr(0x20 + i)) for i in range(COUNT))


@lru_cache
def glyph(char, binary):
    """22 rows of 18 4-bit coverage values."""
    mask, (left, top) = font().getmask2(char, mode="L")
    w, h = mask.size
    cell = [[0]*CELL_W for _ in range(CELL_H)]
    for y in range(h):
        for x in range(w):
            value = mask[y*w + x]
            value = (15 if value >= 110 else 0) if binary else (value + 8)//17
            if value:
                cx, cy = max(left, 0) + x, top + y + 2
                if not (0 <= cy < CELL_H and cx < CELL_W):
                    raise ValueError(f"{char!r} leaves its cell")
                cell[cy][cx] = value
    return cell


def encode(text):
    try:
        return b"".join(map(CODES.__getitem__, text.replace("{br}", "\n"))) + b"\x00\x80"
    except KeyError as e:
        raise ValueError(f"no glyph for {e} in {text!r}") from None


def render(data, page=0):
    """Draw the letters into one 18x22 TIM2 sheet (PSMT4, low nibble first)."""
    if page:
        return data
    width_, height = struct.unpack_from("<HH", data, 36)
    if data[:4] != b"TIM2" or width_ != 512 or len(data) != 128 + 256*height:
        raise ValueError("unexpected TIM2 format")
    binary = data[-8:-4] == b"\0\0\x08\x80"
    out = bytearray(data)
    for i in range(COUNT):
        x, y = (BASE+i) % COLS*CELL_W, (BASE+i)//COLS*CELL_H
        for row, pixels in enumerate(glyph(chr(0x20+i), binary)):
            pos = 64 + 256*(y+row) + x//2
            out[pos:pos+CELL_W//2] = bytes(a | b << 4 for a, b in zip(pixels[::2], pixels[1::2]))
    return bytes(out)


def patch(elf, title=("Perplexity of", "Haruhi Suzumiya"), places=(b"\0\x80",)*4):
    """title: the two lines of the memory card's save title, 16 fullwidth characters per line at most (PS2 BIOS wraps at 16).
    places: the four encoded meeting places of the love sim."""
    if elf[0x1C03A0:0x1C03E0] != bytes(64) or len(places) != 4 or max(map(len, places)) > 16:
        raise ValueError("no room for the meeting places")
    sjis = "".join(title).translate({c: c + 0xfee0 for c in range(0x21, 0x7f)} | {32: 0x3000}).encode("cp932") + b"\0"
    if len(sjis) > 68:
        raise ValueError(f"save title too long: {title}")
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work/"title.bin").write_bytes(sjis)
        (work/"places.bin").write_bytes(b"".join(p.ljust(16, b"\0") for p in places))
        (work/"elf.bin").write_bytes(elf)
        (work/"widths.bin").write_bytes(widths())
        r = subprocess.run([ARMIPS, ROOT/"tools/asm/vwf.asm", "-strequ", "ELF", "elf.bin", "-strequ", "WIDTHS",
                            "widths.bin", "-strequ", "TITLE", "title.bin", "-equ", "TITLE_BREAK", str(2*len(title[0])),
                            "-strequ", "PLACES", "places.bin", "-equ", "VWF_BASE", str(BASE), "-root", work],
                           capture_output=True, text=True)
        if r.returncode:
            raise ValueError("armips: " + r.stdout + r.stderr)
        out = (work/"elf.bin").read_bytes()
    if len(out) != len(elf):
        raise ValueError("the patch changed the ELF size")
    stray = [hex(i + 0xFFF80) for i in range(0, len(elf), 4) if elf[i:i+4] != out[i:i+4]
             and not any(a <= i + 0xFFF80 < b for a, b in WRITES)]
    if stray:
        raise ValueError(f"tools/asm/vwf.asm writes outside WRITES: {stray[:9]}")
    return out


if __name__ == "__main__":
    from debug.codegrep import ELF
    old = ELF.read_bytes()
    new = patch(old)
    print("changed words", sum(old[i:i+4] != new[i:i+4] for i in range(0, len(old), 4)))
    print("widths", list(widths()))
