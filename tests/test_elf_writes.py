"""The English build changes SLPS_258.22 only in text slots, their lengths and the ranges vwf.py lists."""
import json
from pathlib import Path
import struct
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import english
import extract
import vwf

ISO = ROOT/"rom/Suzumiya Haruhi no Tomadoi (Japan).iso"


def allowed():
    base = extract.BASE
    out = [(a - base, b - base) for a, b in vwf.WRITES]
    out += [(0x1B2880 - base, 0x1B2884 - base)]                                      # insert.grow_srpg
    out += [(at + 240 - base, at + 260 - base) for at in (0x2DD1C0, 0x2DD2D0)]       # lengths after the RPG names
    for r in json.loads((ROOT/f"script/{extract.ELF}.json").read_text(encoding="utf8")):
        out.append((r["offset"], r["offset"] + r["max"]))
    return out


@pytest.mark.skipif(not ISO.exists(), reason="needs the original DVD")
def test_elf_writes_stay_in_their_ranges(monkeypatch):
    monkeypatch.setattr(english.gfx, "patch", lambda path, data: data)  # no pictures in the ELF, and drawing them is slow
    with ISO.open("rb") as f:
        old = extract.Disc(f).read(extract.ELF)
    new = english.plan()(extract.ELF, old)
    free = bytearray(len(old))
    for a, b in allowed():
        free[a:b] = b"\1" * (b - a)
    assert len(new) == len(old) and new != old
    assert not [hex(i + extract.BASE) for i, (a, b, ok) in enumerate(zip(old, new, free)) if a != b and not ok][:9]


@pytest.mark.skipif(not ISO.exists(), reason="needs the original DVD")
def test_elf_hooks_keep_branch_targets_clear():
    """No branch or jump in the original .text lands strictly inside an overwritten code span."""
    spans = [(a, b) for a, b in (*vwf.WRITES, (0x1B2880, 0x1B2884)) if 0x100000 <= a < 0x2C0400]
    with ISO.open("rb") as f:
        old = extract.Disc(f).read(extract.ELF)
    hits = []
    for off in range(0x100000 - extract.BASE, 0x2C0400 - extract.BASE, 4):
        va = off + extract.BASE
        insn, = struct.unpack_from("<I", old, off)
        op = insn >> 26
        if op in (2, 3):
            target = ((va + 4) & 0xF0000000) | ((insn & 0x03FFFFFF) << 2)
        elif op in (4, 5, 6, 7, 20, 21, 22, 23) or (op == 1 and ((insn >> 16) & 0x1F) in (0, 1, 2, 3, 16, 17, 18, 19)) or (op in (17, 18) and ((insn >> 21) & 0x1F) == 8):
            imm = insn & 0xFFFF
            target = va + 4 + ((imm - 0x10000 if imm >= 0x8000 else imm) << 2)
        else:
            continue
        for a, b in spans:
            if a < target < b and not (a <= va < b):
                hits.append(f"{va:#x} -> {target:#x} inside [{a:#x}, {b:#x})")
    assert not hits, f"swallowed branch targets: {hits[:9]}"
