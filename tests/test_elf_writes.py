"""The English build changes SLPS_258.22 only in text slots, their lengths and the ranges vwf.py lists."""
import json
from pathlib import Path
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
