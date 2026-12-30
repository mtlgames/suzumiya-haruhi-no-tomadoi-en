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


def test_mixed_placements():
    def records(path):
        return json.loads((ROOT/"script"/(path+".json")).read_text(encoding="utf8"))

    for version in ("good", "bad"):
        rows = records(f"minigame/srpg/{version}/srpg_sysdata.bin")
        menu = {r["ptr"][1]//4:r for r in rows if r["box"]=="srpg_menu"}
        for i in (24,25):
            assert marker.sprite_budget(menu[i], "srpg_menu") == 3
        assert menu[45]["jp"] == "［　　］"
        assert list(latin.tokens(marker.marker(menu[45], "srpg_menu", 45))) == [
            "[ ", "  ", "  ", "] "]
        names = [r for r in rows if r["box"]=="srpg_name" and 33<=r["ptr"][1]//4<=42]
        assert len(names)==10
        assert all(marker.sprite_budget(r,"srpg_name")==2 for r in names)
    footer = [r for r in records("worktbl/workwin2.bin") if r["jp"]=="発生中の効果"]
    assert len(footer)==2
    assert all(marker.sprite_budget(r,r["box"])==7 for r in footer)
    profiles = [r for r in records("minigame/lslg/lslg.bin") if r["box"]=="lslg_profile"]
    assert len(profiles)==66 and sum(map(marker.in_scope,profiles))==36
    assert [marker.sprite_budget(r,r["box"]) for r in profiles if marker.in_scope(r)] == [
        9,5,9,9,9,9]*6
    tasks = records("worktbl/worklist.bin")
    assert sum(r["box"]=="work_name" and r["status"]!="data" for r in tasks)==1253
    assert {r["box"] for r in tasks if marker.in_scope(r)} == {
        "work_long", "work_short", "work_notice"}


def test_timed_narration_uses_lower_box():
    with (ROOT/"rom/Suzumiya Haruhi no Tomadoi (Japan).iso").open("rb") as src:
        disc = extract.Disc(src)
        for event, count in ((10,5),(140,1)):
            path = f"event/ev{event:06}.bin"
            rows = json.loads((ROOT/"script"/(path+".json")).read_text(encoding="utf8"))
            voices = [r for r in rows if r.get("speaker")=="Narration"]
            assert len(voices)==count
            data = disc.read(path)
            code = insert.leaf(data,(0,))
            assert insert.leaf(insert.patch(data,rows,{}),(0,)) == code
            changes = {r["id"]:latin.Atlas().encode("Hello") for r in voices}
            patched = insert.leaf(insert.patch(data,rows,changes),(0,))
            expected = bytearray(code)
            struct.pack_into("<6H", expected, voices[0]["pc"]-20,0x1c,6,1,0,0,0)
            for r in voices:
                struct.pack_into("<H",expected,r["pc"]+4,0)
            assert patched == expected
