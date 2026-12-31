"""Leftover-Japanese scan on the built DVD: ELF Shift-JIS via jp_left.py + all 39,690 custom-charset strings.

    python -X utf8 tools/jp_check.py [build/haruhi_en.iso]

Checks:
  1. Built SLPS_258.22 through the skill's jp_left.py --sjis --orig against the clean dump (only verified
     MIPS machine-code noise, developer VU/debug printf strings, and the unreachable vacated icon.sys
     template at 0x1DF420 are in KNOWN_ELF).
  2. Every in-scope string read directly back from the built ISO:
     - save_title decodes as CP932 with zero kana/kanji;
     - every custom-charset (cs1/cs2) string uses only non-kana/kanji native punctuation (<88, plus 0x0A dash
       for the "--" empty clock slot), English VWF/pair/strip cells (<atlas limit), and valid control codes;
     - every string whose original Japanese contained kana/kanji changed bytes from the original ISO.
"""
import contextlib
import io
import json
import re
import struct
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import extract  # noqa: E402
import layout  # noqa: E402
import marker  # noqa: E402
import strings_export  # noqa: E402
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import jp_left  # noqa: E402

BUILT_DEFAULT = ROOT / "build/haruhi_en.iso"
JP_RE = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]")

# Verified per-offset non-player-visible Shift-JIS runs in SLPS_258.22 (file offsets):
KNOWN_ELF = {
    0x152139: "MIPS .text code bytes (false positive)",
    0x156FF9: "MIPS .text code bytes (false positive)",
    0x16415B: "MIPS .text code bytes (false positive)",
    0x1D0051: "developer EE/VU crash-dump printf (浮動小数点レジスタ)",
    0x1D0071: "developer EE/VU crash-dump printf (整数レジスタ)",
    0x1D0724: "developer VU1 interrupt printf (vu1 割り込み handle)",
    0x1D07F4: "developer VU0 interrupt printf (vu0 割り込み handle)",
    0x1D2720: "developer DobTextureRegist debug printf (同じテクスチャ)",
    0x1D2730: "developer DobTextureRegist debug printf (が登録されています)",
    0x1DF420: "vacated icon.sys save-title template (repointed at 0x24AFF0; all 5 0x3C4 checks skip +0x00..+0x103)",
}


def check_elf_sjis(orig_elf, built_elf):
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        o_p, b_p, k_p = t / "orig.elf", t / "built.elf", t / "known.txt"
        o_p.write_bytes(orig_elf)
        b_p.write_bytes(built_elf)
        k_p.write_text("".join(f"{off:x}\n" for off in sorted(KNOWN_ELF)), encoding="ascii")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = jp_left.main([str(b_p), "--orig", str(o_p), "--sjis", "--known", str(k_p)])
        return rc, buf.getvalue().strip()


def main(argv=None):
    iso = Path(argv[0]) if argv else BUILT_DEFAULT
    if not iso.is_file():
        sys.exit(f"missing ISO: {iso}")
    (orig_iso,) = check_rom.check()

    with orig_iso.open("rb") as a, iso.open("rb") as b:
        orig_disc, built_disc = extract.Disc(a), extract.Disc(b)
        cs = extract.charsets(orig_disc)
        orig_elf = orig_disc.read(extract.ELF)
        built_elf = built_disc.read(extract.ELF)

    rc, report = check_elf_sjis(orig_elf, built_elf)
    if rc:
        print(f"ELF Shift-JIS leftover:\n{report}")
        return 1

    rows_by_file = {}
    for p in sorted((ROOT / "script").rglob("*.json")):
        rel = p.relative_to(ROOT / "script").as_posix()[:-5]
        rs = [r for r in json.loads(p.read_text(encoding="utf-8")) if marker.in_scope(r)]
        if rs:
            rows_by_file[rel] = rs

    orig_bytes = {}
    with orig_iso.open("rb") as a:
        od = extract.Disc(a)
        for rel, rs in sorted(rows_by_file.items()):
            data = od.read(rel)
            banks = {}
            for r in rs:
                banks.setdefault(tuple(r["bank"]), []).append(r)
            for bank, items in banks.items():
                buf = data if not bank else strings_export.insert.leaf(data, bank)
                if "ptr" in items[0]:
                    sibling = bank[:-1] + (items[0]["ptr"][0],)
                    ptr = strings_export.insert.leaf(data, sibling)
                    for r in items:
                        (str_off,) = struct.unpack_from("<I", ptr, r["ptr"][1])
                        orig_bytes[r["id"]] = strings_export.read_u16_terminated(buf, str_off)
                else:
                    for r in items:
                        if layout.group(r) == "save_title":
                            orig_bytes[r["id"]] = buf[r["offset"] : r["offset"] + r["max"]].split(b"\0", 1)[0]
                        else:
                            orig_bytes[r["id"]] = strings_export.read_u16_terminated(buf, r["offset"], r["max"])
    built_bytes = strings_export.extract_built_bytes(iso, rows_by_file)

    problems = []
    checked = 0
    for rel, rs in sorted(rows_by_file.items()):
        for r in rs:
            checked += 1
            ident = r["id"]
            grp = layout.group(r)
            raw = built_bytes[ident]
            if grp == "save_title":
                title = raw.decode("cp932", errors="replace")
                if JP_RE.search(title):
                    problems.append(f"{ident}: save_title still holds Japanese: {title!r}")
                continue

            cs_name = r["charset"]
            # Any Japanese original must not remain byte-identical on disc
            if JP_RE.search(r["jp"]) and raw == orig_bytes[ident]:
                # Only "--" clock uses native 0x0A ('ー') for its dash pair
                if not (grp == "clock" and r["en"] == "--"):
                    problems.append(f"{ident}: unchanged from original Japanese ({r['jp']!r})")

            # Verify no untouched Japanese glyph cell is drawn (cells >=88 are English VWF/atlas tiles up to capacity)
            cap = marker.limit(r, grp)
            for (w,) in struct.iter_unpack("<H", raw):
                if w in (0x8000, 0x8001, 0x8004, 0x8008):
                    continue
                if w >= cap:
                    problems.append(f"{ident}: glyph cell {w} exceeds English atlas capacity {cap}")
                    break
                if w < 88:
                    ch = cs[cs_name][w]
                    if JP_RE.search(ch) and not (grp == "clock" and w == 10):
                        problems.append(f"{ident}: native Japanese cell {w} ({ch!r}) in {r['en']!r}")
                        break

    if problems:
        for line in problems[:30]:
            print(line)
        print(f"jp_check: {len(problems)} problems across {checked} strings")
        return 1

    print(f"jp_check: ok (SLPS_258.22 clean, {checked} built strings verified, 0 Japanese left)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
