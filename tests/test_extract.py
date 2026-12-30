"""Phase 4 gate. Always read the original DVD and the checked-in source text."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import struct
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import extract
from text_scan import leaves


def test_targets():
    # The second string is only halfword aligned. The first contains a newline.
    data = bytes.fromhex("010001800080 02000080")
    ptr = struct.pack("<II", 0, 6)
    assert list(extract.targets(data, ptr)) == [(0, 6), (6, 10)]
    with pytest.raises(ValueError, match="pointer"):
        extract.targets(data, struct.pack("<II", 0, 4))
    with pytest.raises(ValueError, match="trailer"):
        extract.targets(data + b"\0\0", ptr)
    # Marker and pointer, no 16-byte padding (ev020149 and ev999998).
    assert list(extract.targets(data + extract.MARK, ptr + struct.pack("<I", 10), True)) == [
        (0, 6), (6, 10)]


def test_noncanonical_and_unknown():
    codec = extract.Table(["0000=　", "0100=あ", "0200=あ", "0080={end}"])
    data = bytes.fromhex("0000 0200 9980 0100 0080")
    jp, used = codec.decode(data)
    assert jp == "　[02][00][99][80]あ{end}"
    assert used == len(data) and codec.encode(jp) == data


def test_dump_keeps_existing(tmp_path, monkeypatch):
    existing = tmp_path / "a.json"
    existing.write_bytes(b"edits")
    monkeypatch.setattr(extract, "sources", lambda disc, lang: [("a", []), ("b", [])])
    extract.dump(None, tmp_path)
    assert existing.read_bytes() == b"edits"
    assert (tmp_path / "b.json").read_bytes() == b"[]\n"


def verify_script(disc):
    base = ROOT / "script"
    remaining = set(base.rglob("*.json"))
    codecs = extract.tables(disc)
    assert {k: len(t.enc) for k, t in codecs.items()} == {"cs1": 1340, "cs2": 2262, "sjis": 8}
    ids = set()
    ends = defaultdict(set)
    counts, boxes, controls = Counter(), Counter(), Counter()
    for path, expected in extract.sources(disc):
        file = base / (path + ".json")
        remaining.remove(file)
        rows = json.loads(file.read_text(encoding="utf-8"))
        assert len(rows) == len(expected), path
        counts["files"] += 1
        for row, original in zip(rows, expected):
            assert row["id"] not in ids
            ids.add(row["id"])
            # Localizations, notes and workflow states may change in later phases.
            for key, value in original.items():
                if key in ("en", "notes", "status"):
                    assert isinstance(row[key], str)
                else:
                    assert row[key] == value, (row["id"], key)
            if original["status"] == "data":
                counts["data"] += 1
            counts["bytes"] += row["max"]
            counts["pointers"] += "ptr" in row
            boxes[row["box"]] += 1
            controls.update(re.findall(r"{(\w+)}", row["jp"]))
            encoded = codecs[row["charset"]].encode(row["jp"] + "{end}")
            if row["charset"] == "sjis":
                assert encoded == "涼宮ハルヒの戸惑".encode("cp932") + b"\0"
                continue
            key = path, tuple(row["bank"])
            ends[key].add(row["offset"] + len(encoded) - 2)
            if row["id"] == "worktbl/worklist.bin:10@000100":
                assert row["jp"] == "自信たっぷりに物語を構想するハルヒ"
    assert not remaining
    assert len(ids) == 44026
    assert counts == {"files": 2838, "bytes": 2116156, "pointers": 38576, "data": 3007}
    assert boxes["dialogue"] == 28648 and boxes["choice"] == 192
    assert boxes["tutorial"] == 11 * 61
    assert boxes["rpg_attack"] == 95 and boxes["rpg_retro_attack"] == 73
    assert boxes["work_menu"] == 424 and boxes["work_detail"] == boxes["work_hint"] == 209
    assert controls["target"] == 6
    assert sum(map(len, ends.values())) == 44025
    return ends


def check_terminators(disc, ends):
    # Scan independently of the extractor's path list, including non-text BIN
    # siblings. Every aligned 8000 outside the script must have a known origin.
    other = Counter()
    for path in [extract.ELF, *disc.files]:
        if path.startswith(("sound/", "zz_movie/")):
            continue
        for bank, data in leaves(disc.read(path)):
            if data.startswith(b"TIM2"):
                continue
            hits = {m.start() for m in re.finditer(b"\x00\x80", data) if not m.start() % 2}
            expected = ends.pop((path, bank), set())
            assert expected <= hits, (path, bank, expected - hits)
            extra = hits - expected
            if not extra:
                continue
            if path == extract.ELF:
                # Instructions and numeric tables. Only two additional words in
                # the data region immediately follow a nonzero in-range index.
                possible = {i + extract.BASE for i in extra if i + extract.BASE >= 0x2c8000
                            and 0 < int.from_bytes(data[i-2:i], "little") < 2262}
                assert possible == {0x2ca81e, 0x2ced4a}
                kind = "elf"
            elif path.startswith("event/ev") and bank == (0,):
                kind = "bytecode"
            elif path.endswith(".btl") and data.startswith(b"EFV\0") and bank == (0,):
                kind = "effects"
            elif path.endswith(".btl") and data.startswith(b"BTS\0") and bank == (2,):
                assert all(i % 52 == 20 for i in extra)
                kind = "battle_records"
            elif path == "minigame/lslg/lslg.bin" and bank == (8, 1):
                assert extra == set(range(14, 76, 12))
                kind = "sprite_table"
            elif path == "worktbl/workwin2.bin" and bank in ((2,), (11,)):
                assert extra == {14}
                kind = "menu_header"
            elif path == "worktbl/worklist.bin" and bank in ((2,), (3,), (4,), (5,)):
                kind = "work_data"
            elif path == "effect/rpg_eff.bnk":
                kind = "effect_bank"
            else:
                pytest.fail(f"unaccounted 8000 at {path} {bank} +{min(extra):#x}")
            other[kind] += len(extra)
    assert not ends
    assert other == dict(elf=1545, bytecode=1538, effects=75049, battle_records=35,
                         sprite_table=6, menu_header=2, work_data=4, effect_bank=5)


def test_original_dvd_roundtrip_and_coverage():
    (image,) = extract.check_rom.check()
    with image.open("rb") as dvd:
        disc = extract.Disc(dvd)
        assert len(disc.files) == 20589
        check_terminators(disc, verify_script(disc))
