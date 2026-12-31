"""Export build/strings.tsv (for textcover.py), build/text.tsv (for qa_gate.py --export),
viewer coverage playlists from the built ISO, and work/qa/cover/bytes_map.lua for tour text coverage.

    python -X utf8 tools/strings_export.py [build/haruhi_en.iso]
"""
import argparse
from collections import defaultdict
import json
import shutil
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import extract  # noqa: E402
import insert  # noqa: E402
import layout  # noqa: E402
import marker  # noqa: E402

ISO_DEFAULT = ROOT / "build/haruhi_en.iso"
OUT_STRINGS = ROOT / "build/strings.tsv"
OUT_TEXT = ROOT / "build/text.tsv"
COVER_DIR = ROOT / "work/qa/cover"
PLAYLIST_DIR = COVER_DIR / "playlists"


def read_u16_terminated(buf, off, limit=4096):
    end = min(len(buf), off + limit)
    for pos in range(off, end - 1, 2):
        if buf[pos] == 0x00 and buf[pos + 1] == 0x80:
            return buf[off : pos + 2]
    raise ValueError(f"unterminated u16 string at offset {off:#x}")


def read_save_title_from_elf(elf):
    """Follow lui/addiu at 0x0024AFF0 (patched by vwf.asm) to read the NUL-terminated SJIS save title."""
    off = 0x0024AFF0 - extract.BASE
    hi = struct.unpack_from("<I", elf, off)[0] & 0xFFFF
    lo = struct.unpack_from("<I", elf, off + 0x28)[0] & 0xFFFF
    if lo >= 0x8000:
        hi -= 1
    va = (hi << 16) + lo
    foff = va - extract.BASE
    end = elf.index(b"\0", foff)
    return elf[foff:end]


def extract_built_bytes(iso_path, rows_by_file):
    """Read the actual encoded bytes for every in-scope row directly from the built ISO."""
    out = {}
    with open(iso_path, "rb") as f:
        disc = extract.Disc(f)
        place_idx = 0
        for rel, rows in sorted(rows_by_file.items()):
            data = disc.read(rel)
            if rel == extract.ELF:
                # Extract ELF strings (including relocated save_title and place_names)
                banks = defaultdict(list)
                for r in rows:
                    key = layout.group(r)
                    if key == "save_title":
                        out[r["id"]] = read_save_title_from_elf(data)
                    elif key == "place":
                        foff = (0x002C0320 - extract.BASE) + place_idx * 16
                        place_idx += 1
                        out[r["id"]] = read_u16_terminated(data, foff, 16)
                    else:
                        banks[tuple(r["bank"])].append(r)
                for bank, items in banks.items():
                    buf = insert.leaf(data, bank)
                    for r in items:
                        out[r["id"]] = read_u16_terminated(buf, r["offset"], r["max"])
                continue

            banks = defaultdict(list)
            for r in rows:
                banks[tuple(r["bank"])].append(r)
            for bank, items in banks.items():
                buf = insert.leaf(data, bank)
                if "ptr" in items[0]:
                    sibling = bank[:-1] + (items[0]["ptr"][0],)
                    ptr = insert.leaf(data, sibling)
                    for r in items:
                        (str_off,) = struct.unpack_from("<I", ptr, r["ptr"][1])
                        out[r["id"]] = read_u16_terminated(buf, str_off)
                else:
                    for r in items:
                        out[r["id"]] = read_u16_terminated(buf, r["offset"], r["max"])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("iso", nargs="?", default=str(ISO_DEFAULT))
    ap.add_argument("--blocks", type=int, default=8, help="number of parallel cs2 viewer blocks")
    a = ap.parse_args(argv)

    iso_path = Path(a.iso)
    if not iso_path.exists():
        sys.exit(f"missing ISO: {iso_path}")

    all_rows = []
    rows_by_file = defaultdict(list)
    for f in sorted((ROOT / "script").rglob("*.json")):
        rel = f.relative_to(ROOT / "script").as_posix()[:-5]
        for r in json.loads(f.read_text(encoding="utf-8")):
            if not marker.in_scope(r):
                continue
            all_rows.append((r["id"], rel, r))
            rows_by_file[rel].append(r)

    all_rows.sort(key=lambda x: x[0])
    built = extract_built_bytes(iso_path, rows_by_file)

    str_lines = []
    txt_lines = ["id\tgroup\tjp\ten"]
    cs2_items = []
    cs1_items = []
    save_title_items = []
    by_bytes = defaultdict(list)
    widest_by_group = defaultdict(list)

    for idx, (ident, _rel, r) in enumerate(all_rows, 1):
        hx = f"{idx:05x}"
        grp = layout.group(r)
        str_lines.append(f"{ident}\t{hx}")
        jp_clean = r["jp"].replace("\t", " ").replace("{br}", "\\n").replace("\n", "\\n")
        wrapped_en = layout.text(r, r["en"]) if grp != "save_title" else "\\n".join(layout.wrap(r, r["en"]))
        target = "M" * (12 if grp == "rpg_retro_attack" else 18)
        en_clean = wrapped_en.replace("\t", " ").replace("{br}", "\\n").replace("\n", "\\n").replace("{target}", target)
        jp_clean = jp_clean.replace("{target}", "Ｍ" * (4 if grp == "rpg_retro_attack" else 8))
        txt_lines.append(f"{ident}\t{grp}\t{jp_clean}\t{en_clean}")

        raw = built[ident]
        raw_hex = raw.hex()
        cs = r.get("charset", "sjis")
        if grp == "save_title":
            save_title_items.append((hx, raw_hex, ident))
        elif cs == "cs1":
            cs1_items.append((hx, raw_hex))
            by_bytes[raw_hex].append(idx)
        else:
            cs2_items.append((hx, raw_hex))
            by_bytes[raw_hex].append(idx)
            # Track widest strings per cs2 group for visual spot-check
            widest_by_group[grp].append((len(r["en"]), hx, raw_hex, ident))

    OUT_STRINGS.parent.mkdir(parents=True, exist_ok=True)
    OUT_STRINGS.write_text("\n".join(str_lines) + "\n", encoding="utf-8", newline="\n")
    OUT_TEXT.write_text("\n".join(txt_lines) + "\n", encoding="utf-8", newline="\n")

    COVER_DIR.mkdir(parents=True, exist_ok=True)
    PLAYLIST_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy2(OUT_STRINGS, COVER_DIR / "strings.tsv")

    # Split cs2 items into N equal blocks
    for old in PLAYLIST_DIR.glob("cs2_b*.tsv"):
        old.unlink()
    n = a.blocks
    chunk = (len(cs2_items) + n - 1) // n
    for b in range(n):
        part = cs2_items[b * chunk : (b + 1) * chunk]
        if part:
            (PLAYLIST_DIR / f"cs2_b{b:02d}.tsv").write_text(
                "".join(f"{hx}\t{h}\n" for hx, h in part), encoding="utf-8", newline="\n"
            )

    (PLAYLIST_DIR / "cs1.tsv").write_text(
        "".join(f"{hx}\t{h}\n" for hx, h in cs1_items), encoding="utf-8", newline="\n"
    )
    (PLAYLIST_DIR / "save_title.tsv").write_text(
        "".join(f"{hx}\t{h}\t{ident}\n" for hx, h, ident in save_title_items), encoding="utf-8", newline="\n"
    )

    # Widest 2 per cs2 group for visual spot-checking
    widest_lines = []
    for grp in sorted(widest_by_group):
        top = sorted(widest_by_group[grp], key=lambda x: (-x[0], x[1]))[:2]
        for _, hx, raw_hex, ident in top:
            widest_lines.append(f"{grp}_{hx}\t{raw_hex}\n")
    (COVER_DIR / "widest_playlist.tsv").write_text("".join(widest_lines), encoding="utf-8", newline="\n")

    # Build Lua map: hex_u16_le (without trailing 0080) -> {idx1, idx2, ...}
    lua_lines = ["return {"]
    for raw_hex, idxs in by_bytes.items():
        key = raw_hex[:-4] if raw_hex.endswith("0080") else raw_hex
        if not key:
            continue
        lua_lines.append(f'  ["{key}"] = {{{",".join(str(i) for i in idxs)}}},')
    lua_lines.append("}")
    (COVER_DIR / "bytes_map.lua").write_text("\n".join(lua_lines) + "\n", encoding="utf-8", newline="\n")

    print(
        f"strings_export: {len(all_rows)} strings ({len(cs2_items)} cs2 in {n} blocks, "
        f"{len(cs1_items)} cs1, {len(save_title_items)} save_title), "
        f"{len(by_bytes)} unique byte sequences -> {OUT_STRINGS.name}, {OUT_TEXT.name}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
