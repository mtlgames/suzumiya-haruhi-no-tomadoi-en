"""Guard the text writer independently of PCSX2, including the SRPG load cap."""
import json
from pathlib import Path
import struct
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import extract
import insert
import latin
import marker
import melan


def test_glyph_coverage_and_boundaries():
    for size in (8, 9):
        for binary in (True, False):
            for c in marker.TORTURE:
                rows = latin.raster(c, size, 2*size+4, binary)
                assert all(len(row) == size and row[-1] == 0 for row in rows)
                assert any(map(any, rows)) == (c != " ")
    font = latin.Atlas()
    assert list(latin.tokens("A{br}B{target}CD")) == ["A ", "{br}", "B ", "{target}", "CD"]
    assert font.encode("A{br}B{target}CD") == struct.pack("<6H",88,0x8001,89,0x8008,90,0x8000)
    assert font.encode("  ") == b"\0\0\0\x80"
    with pytest.raises(ValueError, match="outside"):
        font.encode("AB", limit=91)


def test_real_banks():
    with (ROOT/"rom/Suzumiya Haruhi no Tomadoi (Japan).iso").open("rb") as src:
        disc = extract.Disc(src)
        font = latin.Atlas()
        def change(path, i, text):
            rows = json.loads((ROOT/"script"/(path+".json")).read_text(encoding="utf8"))
            r = rows[i]
            data = insert.patch(disc.read(path), rows, {r["id"]:font.encode(text)})
            return r, insert.leaf(data, r["bank"])
        for path in ("event/ev110001.bin","memorycard/mc_screen.bin.gzx"):
            _, bank = change(path, 0, "The quick brown fox"*5)
            assert bank.startswith(font.encode("The quick brown fox"*5))
        for index in (0,-1):
            r, bank = change("worktbl/workwin2.bin",index,"AbC")
            uv = extract.sprites(font.encode("AbC")[:-2], index==0)
            assert bank[r["uv"]:r["uv"]+len(uv)] == uv
            if index == -1:
                assert bank[r["length_at"]] == 2
        with pytest.raises(ValueError, match="bytes >"):
            change("worktbl/workwin2.bin",0,"M"*19)
        r, elf = change(extract.ELF,60,"Kyon")
        assert r["offset"] == 0x2dd1c0-extract.BASE
        assert struct.unpack_from("<H",elf,0x2dd2b0-extract.BASE) == (2,)
        assert melan.WORD.unpack_from(elf,0x1b2880-extract.BASE) == (0x34030000 | insert.SRPG_CAPACITY,)


def test_pixel_lint(tmp_path):
    boxes, text = tmp_path/"boxes.tsv", tmp_path/"text.tsv"
    boxes.write_text("header\na\tpx\t36\tfile\tnote\t1\t18\n")
    for value in ("abcde",r"a\nb"):
        text.write_text("header\nid\ta\tjp\t"+value+"\n")
        with pytest.raises(ValueError,match="exceeds"):
            marker.check_widths(text,boxes)
