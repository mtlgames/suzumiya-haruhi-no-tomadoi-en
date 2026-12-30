"""Extract the SLPS-25822 Japanese text from the original DVD."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct

import check_rom
import melan
from tbl import Table

ROOT = Path(__file__).resolve().parents[1]
ELF = "SLPS_258.22"
BASE = 0x100000 - 0x80
EXTRA = "禄池京＜刊鷹朋會垣仁薫蟻靖紘橘嶋耕爾貞佑轟隆灘俊宏佳肇桐澤塚怜菱茂杖停紆浜稲也琢"


class Disc:
    """LBAs and byte counts for the SHA-1 checked pressing (disc-and-archives.md)."""
    def __init__(self, dvd):
        self.dvd = dvd
        dvd.seek(1495 * 2048)
        self.files = {e.path: e for e in melan.read_index(dvd.read(685216)) if e.size is not None}

    def read(self, path):
        if path == ELF:
            self.dvd.seek(273 * 2048)
            return self.dvd.read(1986352)
        entry = self.files[path]
        self.dvd.seek((1830 + entry.sector) * 2048)
        return self.dvd.read(entry.size)


def raw(data):
    return melan.unpack(data) if data.startswith(melan.PACKED) else data


def parts(data):
    children = melan.unpack_bin(raw(data))
    if children is None:
        raise ValueError("expected a BIN")
    return children


def charsets(disc):
    _, small, main = parts(disc.read("worktbl/wtfont.bin"))
    return {"cs1": "".join(small.decode("cp932").splitlines()),
            "cs2": "".join(main.decode("cp932").splitlines()) + EXTRA}


def tables(disc):
    # Generate both tables from this disc so a build needs no external font dump.
    result = {}
    for key, chars in charsets(disc).items():
        lines = [f"{i.to_bytes(2, 'little').hex()}={c}" for i, c in enumerate(chars)]
        result[key] = Table(lines + ["0080={end}", "0180={br}", "0480={var4}", "0880={target}"])
    title = "涼宮ハルヒの戸惑"
    result["sjis"] = Table([f"{c.encode('cp932').hex()}={c}" for c in title] + ["00={end}"])
    return result


SPEAKERS = ("Kyon", "Haruhi", "Mikuru", "Nagato", "Koizumi", "Tsuruya-san",
            "Taniguchi", "Kunikida", "Computer Club President / King", "Kyon's Sister",
            "Demon Lord", "Asakura", "Narration", "System")


def messages(code):
    """Index by the string operand, retaining flags and the instruction location."""
    refs = {}
    pos = 0
    while pos < len(code):
        op, size = struct.unpack_from("<HH", code, pos)
        if op == 0xffff and not any(code[pos+2:]):
            return refs
        if size < 2 or pos + 2 * size > len(code):
            raise ValueError(f"invalid instruction at {pos:#x}")
        if op in (0, 0x18):
            arg, index = struct.unpack_from("<HH", code, pos + 4)
            if size != 4 or index in refs:
                raise ValueError(f"unexpected message at {pos:#x}")
            refs[index] = (op, arg, pos)
        pos += 2 * size
    raise ValueError("missing event bytecode terminator")


MARK = b"\xff\x00" * 4


def targets(text, pointers, event=False):
    """Cross-check two independent walks, by terminator and by u32 byte pointer."""
    ends = [2*i + 2 for i, (word,) in enumerate(struct.iter_unpack("<H", text)) if word == 0x8000]
    boundaries = [0, *ends]
    tail = text[boundaries[-1]:]
    ptrs = b"".join(melan.WORD.pack(offset) for offset in boundaries[:-1])
    if event or tail:
        ptrs += melan.WORD.pack(boundaries[-1])
        marker = MARK
        if event and len(text) % 16 == 0 and len(pointers) % 16 == 0:
            ptrs += bytes(-len(ptrs) % 16)
            marker += bytes(-(boundaries[-1] + len(marker)) % 16)
        if tail != marker:
            raise ValueError(f"unexpected pool trailer {tail[:20].hex()}")
    if pointers != ptrs:
        raise ValueError("pointer table does not exactly cover the string boundaries")
    return zip(boundaries, ends)


def sprites(codes, small):
    """Reconstruct the entire fixed-capacity workwin2 UV array from the text."""
    w, h, cols, capacity = (16, 20, 32, 10) if small else (18, 22, 28, 30)
    out = bytearray(20 * capacity)
    for i, (glyph,) in enumerate(struct.iter_unpack("<H", codes)):
        cell = glyph if small else glyph % 1288
        x, y = cell % cols * w, cell // cols * h
        struct.pack_into("<I6H", out, i*20, 0, x, y, x+w, y+h, w, h)
    return bytes(out)


class Source:
    def __init__(self, path, data, codecs, lang):
        self.path = path
        self.data = data
        self.codecs = codecs
        self.lang = lang
        self.rows = []

    def string(self, bank, data, pos, size, box, charset="cs2", **info):
        slot = data[pos:pos+size]
        table = self.codecs[charset]
        jp, used = table.decode(slot)
        if len(slot) != size or any(slot[used:]) or table.encode(jp) != slot[:used]:
            raise ValueError(f"{bank} at {pos:#x}: slot does not roundtrip")
        if "[" in jp:
            raise ValueError(f"{bank} at {pos:#x}: unknown code in {jp!r}")
        jp = jp.removesuffix("{end}")
        ref = ".".join(map(str, bank)) or "-"
        row = dict(id=f"{self.path}:{ref}@{pos:06x}", bank=list(bank), offset=pos,
                   max=size, charset=charset, box=box, **info)
        row.update(jp=jp, status="todo", notes="")
        if self.lang in row:
            raise ValueError(f"target field {self.lang!r} conflicts with source metadata")
        row[self.lang] = ""
        if not jp.strip("　"):
            row.update(status="data", notes="Blank layout slot")
        if self.path in TEST_SCENES:
            row.update(status="data", notes="Developer test scene")
        if box == "tutorial" and jp in ("予備", "１２３４５６７８９０" * 3):
            row.update(status="data", notes="Reserved tutorial slot or width ruler")
        self.rows.append(row)
        return used

    def pool(self, children, parent, text, ptr, box, code=None):
        refs = messages(code) if code is not None else {}
        ranges = targets(children[text], children[ptr], code is not None)
        for index, (start, end) in enumerate(ranges):
            info = dict(ptr=[ptr, 4*index])
            kind = box
            if code is not None:
                op, arg, pc = refs.pop(index)
                info["pc"] = pc
                if op == 0x18:
                    kind = "choice"
                    info["choice"] = arg
                else:
                    speaker = arg & 255
                    name = SPEAKERS[speaker] if speaker < len(SPEAKERS) else f"ID {speaker:02X}"
                    info.update(speaker=name, flags=arg)
            self.string(parent + (text,), children[text], start, end-start, kind, **info)
        if refs:
            raise ValueError(f"unresolved event references {refs}")

    def event(self, data, parent=()):
        code, strings = parts(data)
        self.pool(parts(strings), parent + (1,), 0, 1,
                  "srpg_dialogue" if parent else "dialogue", code)

    def records(self, bank, data, count, stride, fields, header=0):
        if len(data) != header + count * stride:
            raise ValueError(f"wrong record count or stride in {bank}")
        for start in range(header, len(data), stride):
            for offset, size, box, charset in fields:
                self.string(bank, data, start+offset, size, box, charset)

    def workwin(self):
        *menus, help_text = parts(self.data)
        if len(menus) != 18 or menus[:9] != menus[9:]:
            raise ValueError("workwin2 menu copies differ")
        for i, data in enumerate([*menus, help_text]):
            small = i < 18
            header, stride, count = (32, 240, data[2]) if small else (0, 1336, 209)
            if len(data) != header + count * stride:
                raise ValueError("wrong workwin2 record size")
            for start in range(header, len(data), stride):
                for j in range(1 if small else 2):
                    pos = start + (20 if small else 16 + 60*j)
                    uv = start + (40 if small else 136 + 600*j)
                    box = "work_menu" if small else ("work_hint", "work_detail")[j]
                    info = {} if small else {"length_at": start+5+j}
                    used = self.string((i,), data, pos, 20 if small else 60, box,
                                       "cs1" if small else "cs2", uv=uv, **info)
                    if not small and data[start+5+j] != used//2 - 1:
                        raise ValueError(f"wrong workwin2 length at {pos:#x}")
                    sprite_data = sprites(data[pos:pos+used-2], small)
                    if data[uv:uv+len(sprite_data)] != sprite_data:
                        raise ValueError(f"wrong workwin2 UVs at {uv:#x}")


    def elf(self):
        # (virtual address, count, stride, group). Offsets in JSON are file-relative.
        for va, count, stride, group in (
            (0x2cccd0, 4, 8, "place"),
            (0x2dc0f0, 6, 32, "rpg_battle"), (0x2dc1b0, 1, 16, None),
            (0x2dc1c0, 5, 48, "rpg_battle"), (0x2dc2b0, 6, 32, "rpg_battle"),
            (0x2dc370, 13, 48, "rpg_battle"),
            (0x2dc5e0, 5, 32, "rpg_retro"), (0x2dc680, 6, 48, "rpg_retro"),
            (0x2dc7a0, 2, 32, "rpg_retro"), (0x2dc7e0, 13, 48, "rpg_retro"),
            (0x2dd1c0, 10, 24, "rpg_name"), (0x2dd2d0, 10, 24, "rpg_retro_name"),
            (0x2df3a0, 1, 18, "save_title"),
            (0x2dfa40, 13, 10, "lslg_name"), (0x2dfb40, 11, 14, "lslg_full"),
            (0x2e01d0, 11, 14, "lslg_full"), (0x2e2a70, 13, 10, "lslg_name"),
            (0x2e2af8, 2, 4, "lslg_gender"), (0x2e2b10, 4, 8, "lslg_blood"),
            (0x2e2b30, 1, 40, "lslg_confirm"),
        ):
            for addr in range(va, va + count * stride, stride):
                if group is None:
                    if any(self.data[addr-BASE:addr-BASE+stride]):
                        raise ValueError("nonzero RPG alignment gap")
                    continue
                charset = "sjis" if group == "save_title" else "cs2"
                self.string((), self.data, addr-BASE, stride, group, charset)

    def extract(self):
        p = self.path
        if p == ELF:
            self.elf()
        elif p in FLAT:
            count, stride, box, charset = FLAT[p]
            self.records((), self.data, count, stride, [(0, stride, box, charset)])
        elif p.startswith("event/"):
            self.event(self.data)
        elif p == "worktbl/workwin2.bin":
            self.workwin()
        elif p == "worktbl/worklist.bin":
            a = parts(self.data)
            self.records((10,), a[10], 1322, 224, [
                (8, 24, "work_name", "cs1"), (32, 64, "work_short", "cs1"),
                (96, 128, "work_long", "cs2")])
            for i in range(0, len(self.rows), 3):
                triple = self.rows[i:i+3]
                if [r["jp"] for r in triple[:2]] == ["ダミー", "ダミー"]:
                    for row in triple:
                        row.update(status="data", notes="Dummy work record")
            self.records((23,), a[23], 2, 128, [(0, 128, "work_notice", "cs2")])
        elif p == "minigame/lslg/lslg.bin":
            a = parts(self.data)
            for i, n, count, stride in [(1, 2, 8, 64), (2, 6, 11, 32)]:
                blocks = parts(parts(a[i])[2])
                if len(blocks) != n:
                    raise ValueError("wrong LSLG table count")
                for j, data in enumerate(blocks):
                    self.records((i, 2, j), data, count, stride,
                                 [(0, stride, "lslg_task" if i == 1 else "lslg_profile", "cs2")])
        elif p in ROLLS:
            parent = ROLLS[p]
            blocks = parts(self.data)
            for index in parent:
                blocks = parts(blocks[index])
            for i, pair in enumerate(blocks):
                self.pool(parts(pair), parent + (i,), 0, 1, "mg_credits")
            if p.startswith("minigame/rpg/"):
                attacks = parts(parts(parts(self.data)[3])[3])
                group = "rpg_attack" if p.endswith("/good.bin") else "rpg_retro_attack"
                for i, block in enumerate(attacks):
                    _, data = parts(block)
                    self.records((3, 3, i, 1), data, len(data)//64, 64,
                                 [(0, 64, group, "cs2")])
        else:
            a = parts(self.data)
            if p.endswith(".btl"):
                pairs = [(3, 4, "srpg_battle")]
            elif p.startswith("minigame/common/"):
                pairs = [(i, i+1, "mg_credits") for i in range(0, len(a), 2)]
            else:
                pairs = POOLS[p]
            for text, ptr, box in pairs:
                self.pool(a, (), text, ptr, box)
            if p.endswith("/srpg_sysdata.bin"):
                for j, event in enumerate(parts(a[7])):
                    self.event(event, (7, j))
        return self.rows


TEST_SCENES = {f"event/ev{i:06}.bin" for i in (1, 2, 3, 4, 5, 8, 9)}
FLAT = {
    "title/optiontxt2.dat": (12, 64, "option", "cs2"),
    "result/paneltxt2.dat": (80, 64, "panel", "cs2"),
    "result/result_workname2.dat": (162, 32, "result_name", "cs1"),
}
ROLLS = {"minigame/lslg/staffroll.bin": (), "minigame/card/staffroll.bin": (),
         "minigame/rpg/good.bin": (1,), "minigame/rpg/bad.bin": (1,)}
POOLS = {
    "tutorial/tutorial.dat": [(i+1, i, "tutorial") for i in (*range(0, 20, 2), 21)],
    "staffroll/staffroll.msg": [(0, 1, "credits")],
    "memorycard/mc_dialog.bin": [(2, 3, "mc_dialog")],
    "memorycard/mc_screen.bin.gzx": [(1, 2, "mc_screen")],
    "eyecatch/ec_data.bin.gzx": [(2, 3, "eyecatch")],
    "minigame/board/board_cs.dat": [(i+1, i, "board") for i in (28, 30, 32, 34)],
    "minigame/board/board_cs_b.dat": [(2, 1, "board")],
    "minigame/board/board_place.dat": [(i+1, i, "board") for i in (6, 15, 17, 19)],
    "minigame/board/board_place_b.dat": [(7, 6, "board")],
    "minigame/board/board_result.dat": [(15, 14, "mg_credits")],
    "minigame/board/board_result_b.dat": [(3, 2, "mg_credits")],
}
for style in ("good", "bad"):
    POOLS[f"minigame/card/battle_reg_{style}.zlb"] = [(9, 10, "card")]
    folder = f"minigame/srpg/{style}"
    POOLS[f"{folder}/srpg_sysdata.bin"] = [(1, 0, "srpg_menu"), (3, 2, "srpg_help"),
                                          (5, 4, "srpg_name")]
    POOLS[f"{folder}/srpg_opening.bin.gzx"] = [(0, 1, "srpg_opening")]
    for ext in ("bin", "bin.gzx"):
        POOLS[f"{folder}/btlfacename.{ext}"] = [(1, 2, "srpg_face")]


def sources(disc, lang="en"):
    if len(lang) != 2 or not lang.isascii() or not lang.isalpha() or not lang.islower() or lang == "jp":
        raise ValueError("expected a two-letter lowercase target language other than jp")
    paths = {*FLAT, *ROLLS, *POOLS, ELF, "worktbl/workwin2.bin", "worktbl/worklist.bin",
             "minigame/lslg/lslg.bin", "minigame/common/mg_roll_all.bin",
             "minigame/common/pslg.bin", "minigame/common/srpg.bin"}
    paths.update(p for p in disc.files if p.endswith(".btl") or
                 (p.startswith("event/ev") and p.endswith(".bin")))
    codecs = tables(disc)
    for path in sorted(paths):
        try:
            rows = Source(path, disc.read(path), codecs, lang).extract()
        except Exception as exc:
            raise ValueError(f"{path}: {exc}") from exc
        yield path, rows


def dump(disc, folder, lang="en"):
    counts = Counter()
    written = 0
    for path, rows in sources(disc, lang):
        target = folder / (path + ".json")
        if target.exists():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8", newline="\n") as out:
            out.write(json.dumps(rows, indent=1, ensure_ascii=False) + "\n")
        written += 1
        counts.update(row["status"] for row in rows)
    print(f"Wrote {written} missing files in {folder}, {counts.total()} rows, {dict(counts)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "script",
                        help="output folder (existing files are never overwritten)")
    parser.add_argument("--lang", default="en", help="target field, default en")
    args = parser.parse_args()
    (image,) = check_rom.check()
    with image.open("rb") as dvd:
        dump(Disc(dvd), args.out, args.lang)
