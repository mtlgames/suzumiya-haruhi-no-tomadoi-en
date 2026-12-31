"""Build the English DVD: python -X utf8 tools/english.py [--probe] [--count] [--check]

--check builds nothing: it rereads build/haruhi_en.iso and compares it with the original DVD and the current sources.
Entries without English keep their Japanese only when --probe or --partial allows it; Latin tiles overwrite kanji
cells, so untranslated lines come out as garbage. --probe fills every box with sample text up to its limits instead
(build/haruhi_probe.iso). --count reports the tile budget and stops.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import sys

import build
import gfx
import insert
import latin
import layout
import marker
import vwf

ROOT = build.ROOT
ISO = ROOT / "build/haruhi_en.iso"
SAMPLE = ("Um... this is just a suggestion, but shouldn't we tell Suzumiya-san? The SOS Brigade can't make a game "
          "in 4 weeks! Well, fine. Whatever you say, Kyon-kun. Wait, WHAT!? You did what with Mikuru's teapot? ")
_samples = {}
SHEETS = ("font/font.bin", "font/mgfont01b.fnt", "font/mgfont01g.fnt")


def sample(row, index):
    """English that fills the box: as many words as fit, starting somewhere else for each row."""
    key = layout.limits(row), index % 20
    if key not in _samples:
        text = "00000"  # digits share one width, so the row number can replace it
        for word in (SAMPLE*4).split()[index % 20:]:
            if layout.problems(row, text + " " + word):
                break
            text += " " + word
        _samples[key] = text[5:]
    return f"{index:05}" + _samples[key]


def capacity(row, key):
    return marker.limit(row, key)


def plan(probe=False, partial=False):
    sources, jobs, missing = {}, [], 0
    counts = Counter()
    for f in sorted((ROOT/"script").rglob("*.json")):
        rows = json.loads(f.read_text(encoding="utf8"))
        sources[f.relative_to(ROOT/"script").as_posix()[:-5]] = rows
        for r in rows:
            if not marker.in_scope(r):
                continue
            key = layout.group(r)
            if key == "save_title":
                title = layout.wrap(r, r["en"])  # the ELF patch holds it
                continue
            if probe:
                counts[key] += 1
                if key in ("clock", "slot") or not layout.is_vwf(r):
                    en = marker.marker(r, key, counts[key])
                    jobs.append((capacity(r, key), r, key, en))
                    continue
                en = sample(r, counts[key])
            else:
                en = r["en"]
                if not en:
                    missing += 1
                    continue
            if bad := layout.problems(r, en):
                raise ValueError(f"{r['id']}: {bad}")
            how = "/letters" if layout.letters(r, en) else "/strip" if layout.strip(r, en) else ""
            jobs.append((capacity(r, key), r, key + how, layout.text(r, en)))
    if missing and not partial:
        sys.exit(f"{missing} entries have no English (--partial builds anyway)")
    insert.SRPG_CAPACITY = 0x20000  # one tile per letter: the scripts outgrow the marker build's 0xc000
    atlas = latin.Atlas()
    atlas.next = vwf.BASE + vwf.COUNT
    atlas.reserved = vwf.CODE_DRAWN
    encoded = {}
    common = Counter(v[i:i+2] for _, _, key, v in jobs if key.endswith("/letters") for i in range(len(v)-1))
    for room, r, key, value in sorted(jobs, key=lambda j: j[0]):
        if key == "clock" and not probe:
            # Native fullwidth digits (0x1A..0x23) and dash (0x0A): 2 glyphs = 28px between date/time separators.
            encoded[r["id"]] = b"".join(
                (0x1A + int(c) if c.isdigit() else 0x0A).to_bytes(2, "little") for c in value
            ) + b"\x00\x80"
        elif key in layout.VWF:
            encoded[r["id"]] = vwf.encode(value)
        elif key.endswith("/letters"):
            try:
                encoded[r["id"]] = atlas.encode_letters(value, layout.slot(r), common, room)
            except latin.TooLong:       # choosing shared pairs first left too few; layout.letters proved this order
                encoded[r["id"]] = atlas.encode_letters(value, layout.slot(r), None, room)
        elif key.endswith("/strip"):
            encoded[r["id"]] = atlas.encode_strip(value, layout.cell(r), layout.limits(r)[0]//2, room,
                                                  layout.SQUEEZE if layout.squeezed(r) else 1,
                                                  center=key.startswith("mc_screen"))
        else:
            encoded[r["id"]] = atlas.encode(value, room)
    places = [encoded.pop(k) for k in sorted(r["id"] for _, r, key, _ in jobs if key.startswith("place"))]
    print(f"{len(encoded)} entries, {atlas.next - vwf.BASE - vwf.COUNT} pair tiles", flush=True)

    def edit(path, data):
        if path in sources:
            data = insert.patch(data, sources[path], encoded)
        data = insert.fonts(path, data, atlas)
        if path in SHEETS:
            data = insert.melan.pack_bin([vwf.render(b, i) for i, b in enumerate(insert.extract.parts(data))])
        elif path == "minigame/rpg/bad.bin":
            data = insert.rewrite(data, {(4, 0): vwf.render(insert.leaf(data, (4, 0)))})
        elif path == insert.extract.ELF:
            data = vwf.patch(data, title, places)
        return data if probe else gfx.patch(path, data)
    return edit


def verify(edit):
    """Reread the finished DVD: the files the build edits hold what it writes now, every other one is the original's."""
    (base,) = build.check_rom.check()
    touched, stale, stray, same = [], [], [], []
    ours = {f.relative_to(ROOT/"script").as_posix()[:-5] for f in (ROOT/"script").rglob("*.json")}
    ours |= {*SHEETS, "worktbl/wtfont.bin", "minigame/rpg/bad.bin", insert.extract.ELF, *gfx.redrawn()}

    def share(k, of):
        with base.open("rb") as src, ISO.open("rb") as dst:
            old, new = insert.extract.Disc(src), insert.extract.Disc(dst)
            if old.files.keys() != new.files.keys():
                raise ValueError("the DVD lists other files than the original")
            for path in sorted({*old.files, insert.extract.ELF})[k::of]:
                a, b = old.read(path), new.read(path)
                if path not in ours:
                    (same if a == b else stray).append(path)
                elif b != edit(path, a):
                    stale.append(path)
                elif a != b:
                    touched.append(path)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda k: share(k, 6), range(6)))
    print(f"{ISO.name}: {len(touched)} files changed as built now, {len(same)} others identical")
    return (f"rebuild, stale: {len(stale)} {stale[:5]}" if stale else "") + (f" changed by accident: {stray[:5]}" if stray else "")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--probe", action="store_true")
    p.add_argument("--partial", action="store_true")
    p.add_argument("--count", action="store_true")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    edit = plan(a.probe, a.partial or a.count)
    if a.check:
        sys.exit(verify(edit) or 0)
    if not a.count:
        build.rebuild(ROOT/"build/haruhi_probe.iso" if a.probe else ISO, edit)
