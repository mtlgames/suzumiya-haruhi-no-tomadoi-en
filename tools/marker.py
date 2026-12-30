"""Build the phase 5 DVD, or verify the marker evidence against the script."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import build
import extract
import insert
from debug.mc import Card
from latin import Atlas

ROOT = build.ROOT
OUT = ROOT / "work/qa/marker"
ISO = ROOT / "build/haruhi_marker.iso"
FOX = "The quick brown fox jumps over the lazy dog.  MW 0123456789!"
TORTURE = "".join(map(chr, range(32, 127))) + "  End"


def in_scope(row):
    """Keep the extraction lossless, including unused fields and reserves."""
    if row["status"] == "data":
        return False
    if row["box"] == "board" and row["jp"] == "予備":
        return False
    if row["box"] == "work_name":
        # Internal event titles. Both worktable and result use +0x20, never +8.
        return False
    if row["box"] == "lslg_profile" and 32 <= row["offset"] < 192:
        # 0x2839e0 skips the five stats between phone number and zodiac.
        return False
    return True


def group(r):
    box = r["box"]
    if box == "mc_screen":
        i = r["ptr"][1]//4
        return "slot" if i < 30 else "clock" if i >= 60 else box
    if box == "dialogue":
        n = int(r["id"][8:14])//1000
        if n in (10, 11, 12, 15, 16, 17, 18, 19, 999):
            return {10:"rpg_text", 11:"srpg_dialogue",
                    15:"lslg_text", 19:"retro_text"}.get(n, "pslg_text")
        if r["speaker"] == "Narration":
            return "narration"
        if r["speaker"] != "Kyon":
            return "bubble"
    if box == "board":
        idx = r["ptr"][1]//4
        if idx < 5 or 30 <= idx < 40:
            return "destination"
    if box == "tutorial" and r["ptr"][1] < 8:
        return "tutorial_prompt"
    return box


# Whole native sprites. Narrower placements are in sprite_budget.
SIZES = dict(dialogue=31, narration=31, bubble=12, choice=22,
             rpg_text=23, retro_text=22, srpg_dialogue=18, tutorial_prompt=15,
             lslg_text=23, pslg_text=16, credits=10, mg_credits=24,
             work_menu=9, work_hint=29, work_detail=29,
             work_short=19, work_long=29, work_notice=25, tutorial=30,
             result_name=9, option=26, panel=29, place=3, eyecatch=24,
             mc_dialog=28, mc_screen=7, slot=3, clock=2, save_title=8,
             rpg_attack=24, rpg_retro_attack=22, rpg_battle=20, rpg_retro=20,
             rpg_name=9, rpg_retro_name=6, lslg_name=4, lslg_full=6,
             lslg_gender=1, lslg_blood=3, lslg_confirm=19, lslg_profile=9, lslg_task=14,
             board=30, destination=6, card=34, srpg_battle=19, srpg_help=15,
             srpg_menu=5, srpg_name=8, srpg_face=4, srpg_opening=26)


def sprite_budget(row, key):
    width = SIZES[key]
    if key == "lslg_profile" and row["offset"] == 192:
        return 5  # Zodiac centered on x520, inset from 473..568
    if key in ("work_hint", "work_detail") and row["jp"] == "発生中の効果":
        return 7  # 38..164 before the effect badge at 171
    if key == "srpg_menu":
        i = row["ptr"][1]//4
        if i == 45:
            return 4  # The middle two sprites hold the selected skill name.
        if i in (24,25):
            return 3  # support row, three adjacent strings
        if 36 <= i <= 41 or i in (28,52) or 82 <= i <= 92:
            return 1
        if 10 <= i <= 15 or i in (26,27,42,43,44,46,48,50,51) or 66 <= i <= 69:
            return 3
    if key == "srpg_name":
        i = row["ptr"][1]//4
        if 33 <= i <= 42:
            return 2  # Also drawn at x151..187 within menu[45].
        if 12 <= i <= 32:
            return 6
        if 96 <= i <= 100:
            return 1
    if "ptr" not in row:
        width = min(width, row["max"]//2 - 1)
    if key == "card":
        width = row["max"]//2 - 1
    return width


def marker(row, key, index):
    width = sprite_budget(row, key)
    if key == "srpg_menu" and row["ptr"][1] == 45*4:
        return "[     ] "
    if key == "save_title":
        return "MARK0001"
    if key == "clock":
        return f"{index:04}"
    if key == "slot":
        return f"[{index:02}]No"
    if width == 1 and index >= 100:
        prefix = chr(65 + index//10-10) + str(index%10)
    else:
        prefix = f"[{index:06}]" if width >= 4 else f"{index:0{2*width}}"
    lines = []
    for i, line in enumerate(row["jp"].split("{br}")):
        variable = "{target}" in line
        size = SIZES["rpg_retro_name" if key.startswith("rpg_retro") else "rpg_name"]
        count = width - (size if variable else 0)
        text = ((FOX if i else prefix + FOX) * 2)[:2*count]
        if key == "card":
            pairs = [text[j:j+2] for j in range(0,len(text),2)]
            for j,c in enumerate(line):
                if c == "０":
                    pairs[j] = "00"
            text = "".join(pairs)
        lines.append(("{target}" if variable else "") + text)
    return "{br}".join(lines)


def limit(row, key):
    if key.startswith("rpg_retro") or key == "retro_text":
        return 308
    if "uv" in row or row["charset"] == "cs1":
        return 1288
    return 2576


def plan():
    sources = {}
    counts = Counter()
    jobs = []
    for f in sorted((ROOT / "script").rglob("*.json")):
        rows = json.loads(f.read_text(encoding="utf8"))
        path = f.relative_to(ROOT/"script").as_posix()[:-5]
        sources[path] = rows
        for r in rows:
            if not in_scope(r):
                continue
            key = group(r)
            value = marker(r, key, counts[key])
            counts[key] += 1
            jobs.append((limit(r, key), r, key, value))
    atlas = Atlas()
    encoded = {}
    report = ["id\tgroup\tjp\ten"]
    for capacity, r, key, value in sorted(jobs, key=lambda j:j[0]):
        if key == "save_title":
            b = "".join(chr(ord(c)+0xfee0) for c in value).encode("cp932")+b"\0"
        else:
            b = atlas.encode(value, capacity)
        encoded[r["id"]] = b
        target = "M"*(12 if key == "rpg_retro_attack" else 18)
        en = value.replace("{br}", r"\n").replace("{target}", target)
        jp = r["jp"].replace("{br}", r"\n").replace("{target}", "Ｍ"*(4 if key == "rpg_retro_attack" else 8))
        report.append("\t".join((r["id"], key, jp, en)))
    if len(encoded) != 39690:
        raise ValueError("unexpected translation scope")
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT/"text.tsv").write_text("\n".join(report)+"\n", encoding="utf8")
    probes = [TORTURE[:52]+"{br}"+TORTURE[52:], "MW"*31+"{br}"+"Wi"*31,
              "Kyon  SOS Brigade!  Haruhi Suzumiya  Itsuki Koizumi"]
    playlist = [f"probe{i}\t{atlas.encode(v).hex()}" for i,v in enumerate(probes)]
    (OUT/"playlist.tsv").write_text("\n".join(playlist)+"\n", encoding="utf8")
    print(f"{len(encoded)} markers, {len(counts)} groups, {atlas.next-88} pair tiles", flush=True)

    def edit(path, data):
        if path in sources:
            data = insert.patch(data, sources[path], encoded)
        return insert.fonts(path, data, atlas)
    return edit


def check():
    edit = plan()
    if not ISO.is_file():
        sys.exit("build the marker ISO first")
    # Reread the actual remastered image. The only changed loose file is the
    # fixed-size executable, so the IDX and IMG still start at the same LBAs.
    (base,) = build.check_rom.check()
    with base.open("rb") as src, ISO.open("rb") as dst:
        original, marker_disc = extract.Disc(src), extract.Disc(dst)
        if original.files.keys() != marker_disc.files.keys():
            sys.exit("marker DFI inventory mismatch")
        paths = [f.relative_to(ROOT/"script").as_posix()[:-5] for f in (ROOT/"script").rglob("*.json")]
        for path in paths + ["font/font.bin", "font/mgfont01g.fnt", "font/mgfont01b.fnt", "worktbl/wtfont.bin"]:
            if marker_disc.read(path) != edit(path, original.read(path)):
                sys.exit(f"marker build stale: {path}")
        dst.seek(0)
        print("marker SHA-1", hashlib.file_digest(dst, "sha1").hexdigest(), flush=True)
    icon = Card(OUT/"savefile/memcard1.ps2").read("BISLPS-25822HARUHI/icon.sys")
    if icon[192:209] != "ＭＡＲＫ０００１".encode("cp932")+b"\0":
        sys.exit("the memory card title didn't survive the save")
    for i in range(3):
        if not (OUT/f"torture/v{i+1:04}_probe{i}.png").is_file():
            sys.exit(f"missing glyph probe {i}")
    evidence = [OUT/f"torture/v{i+1:04}_probe{i}.png" for i in range(3)]
    evidence.extend([OUT/"savefile/memcard1.ps2", OUT/"showdown/f000240.png",
                     OUT/"tasklist/f002200.png", OUT/"prologue/f001000.png"])
    for row in (ROOT/"docs/boxes.tsv").read_text(encoding="utf8").splitlines()[1:]:
        evidence.append(ROOT/row.split("\t")[3])
    for shot in evidence:
        if not shot.is_file() or shot.stat().st_mtime < ISO.stat().st_mtime:
            sys.exit(f"missing or stale proof {shot}: run tools/debug/tour.py --proof")
    subprocess.run([sys.executable, "-X", "utf8", "tools/smoke.py", ISO], cwd=ROOT, check=True)
    check_widths(OUT/"text.tsv", ROOT/"docs/boxes.tsv")
    return subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "boxes.py",
                           OUT/"text.tsv", "docs/boxes.tsv"], cwd=ROOT).returncode


def check_widths(text, boxes):
    """The generic gate delegates px rows. Charge a full tile for odd tails."""
    windows = {}
    for line in boxes.read_text(encoding="utf8").splitlines()[1:]:
        group, wrap, maximum, shot, note, lines, advance = line.split("\t")
        if group in windows:
            raise ValueError(f"duplicate window {group}")
        pitch = int(advance)
        pixels = int(maximum) if wrap == "px" else (int(maximum)//2)*pitch
        windows[group] = pixels, int(lines), pitch
    for line in text.read_text(encoding="utf8").splitlines()[1:]:
        name, key, jp, en = line.split("\t")
        if key not in windows:
            continue  # boxes.py will list missing groups
        width, count, advance = windows[key]
        rows = en.split(r"\n")
        # The BIOS consumes one full SJIS character per letter of the title.
        cells = [len(s) if key == "save_title" else (len(s)+1)//2 for s in rows]
        if len(rows)>count or max(cells)*advance>width:
            raise ValueError(f"{name} exceeds {key} ({width}px x {count})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        sys.exit(check())
    else:
        build.rebuild(ISO, plan())
