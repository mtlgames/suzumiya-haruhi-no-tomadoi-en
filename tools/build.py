"""Rebuild the Japanese DVD from scratch and verify it against rom.sha1."""
import argparse
import hashlib
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time

import check_rom
import melan

ROOT = Path(__file__).resolve().parents[1]
DVD = ROOT / "tools/mkps2iso/mkps2iso-1.1.1-win64"
OUTPUT = ROOT / "build/haruhi_identity.iso"


def rebuild(output, edit=None) -> melan.Counts:
    start = time.monotonic()
    print("Checking original DVD against rom.sha1", flush=True)
    (original, expected), = check_rom.check().items()
    output.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)
        print("Extracting DVD, including SLPS_258.22", flush=True)
        subprocess.run([DVD / "dumps2iso.exe", "-q", "-o", "disc", "-x", "dvd.xml", original],
                       cwd=work, check=True)
        idx = work / "disc/melan.idx"
        img = work / "disc/melan.img"
        rebuilt = work / "new.img"
        print("Rebuilding MELAN.IDX and MELAN.IMG", flush=True)
        with img.open("rb") as src, rebuilt.open("wb") as dst:
            index, counts = melan.repack(idx.read_bytes(), src, dst, edit)
        idx.write_bytes(index)
        rebuilt.replace(img)
        print(f"{counts.files} files" + ("" if edit else f", {counts.bins} BIN, {counts.packed} Packed"), flush=True)

        if edit:
            elf = work / "disc/slps_258.22"
            elf.write_bytes(edit("SLPS_258.22", elf.read_bytes()))
        # The generated XML
        # carries the original mastering dates, file order and dummy sectors.
        image = work / "rebuilt.iso"
        subprocess.run([DVD / "mkps2iso.exe", "-q", "-o", image.name, "dvd.xml"],
                       cwd=work, check=True)
        with image.open("rb") as f:
            digest = hashlib.file_digest(f, "sha1").hexdigest()
        if not edit and (digest != expected or image.stat().st_size != original.stat().st_size):
            raise ValueError(f"rebuilt DVD SHA-1 {digest}, expected {expected}")
        image.replace(output)
    print(f"{output}: SHA-1 {digest} ({time.monotonic() - start:.1f}s)")
    return counts


def identity() -> melan.Counts:
    return rebuild(OUTPUT)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--identity", action="store_true", required=True,
                        help="unpack and repack without applying edits")
    parser.parse_args()
    identity()
