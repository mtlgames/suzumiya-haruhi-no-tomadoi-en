"""Verify no debug code or unexpected writes exist in the release ISO.

    python -X utf8 tools/debug_off.py [build/haruhi_en.iso]

All debug warps and viewers live purely in Lua scripts under tools/debug/ and are never compiled into the disc.
This check proves:
  1. SLPS_258.22 inside the built ISO differs from the clean original ONLY inside allowed text slots,
     RPG name lengths, SRPG buffer expansion, and vwf.WRITES (identical to tests/test_elf_writes.py).
  2. Every file in the built ISO matches english.py --check (no debug build or stray files on disc).
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import check_rom  # noqa: E402
import english  # noqa: E402
import extract  # noqa: E402
import vwf  # noqa: E402

BUILT_DEFAULT = ROOT / "build/haruhi_en.iso"


def allowed_elf_ranges():
    base = extract.BASE
    out = [(a - base, b - base) for a, b in vwf.WRITES]
    out += [(0x1B2880 - base, 0x1B2884 - base)]
    out += [(at + 240 - base, at + 260 - base) for at in (0x2DD1C0, 0x2DD2D0)]
    for r in json.loads((ROOT / f"script/{extract.ELF}.json").read_text(encoding="utf-8")):
        out.append((r["offset"], r["offset"] + r["max"]))
    return out


def main(argv=None):
    iso = Path(argv[0]) if argv else BUILT_DEFAULT
    if not iso.is_file():
        sys.exit(f"missing ISO: {iso}")
    (orig_iso,) = check_rom.check()
    with orig_iso.open("rb") as a, iso.open("rb") as b:
        old = extract.Disc(a).read(extract.ELF)
        new = extract.Disc(b).read(extract.ELF)
    if len(old) != len(new):
        sys.exit(f"debug_off: ELF size changed ({len(old)} -> {len(new)})")
    mask = bytearray(len(old))
    for lo, hi in allowed_elf_ranges():
        mask[lo:hi] = b"\1" * (hi - lo)
    stray = [hex(i + extract.BASE) for i, (x, y, ok) in enumerate(zip(old, new, mask)) if x != y and not ok]
    if stray:
        sys.exit(f"debug_off: unexpected ELF writes outside release ranges: {stray[:10]}")

    # Confirm the full disc matches the non-debug English build
    english.ISO = iso
    err = english.verify(english.plan())
    if err:
        sys.exit(f"debug_off: {err}")
    print(f"debug_off: ok ({iso.name} has zero debug hooks and matches release build)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
