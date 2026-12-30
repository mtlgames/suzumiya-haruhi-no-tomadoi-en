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


def identity() -> melan.Counts:
    start = time.monotonic()
    print("Checking original DVD against rom.sha1", flush=True)
    (original, expected), = check_rom.check().items()
    OUTPUT.parent.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT.parent) as tmp:
        work = Path(tmp)
        print("Extracting DVD, including SLPS_258.22", flush=True)
        subprocess.run([DVD / "dumps2iso.exe", "-q", "-o", "disc", "-x", "dvd.xml", original],
                       cwd=work, check=True)
        idx = work / "disc/melan.idx"
        img = work / "disc/melan.img"
        rebuilt = work / "new.img"
        print("Rebuilding MELAN.IDX and MELAN.IMG", flush=True)
        with img.open("rb") as src, rebuilt.open("wb") as dst:
            index, counts = melan.repack(idx.read_bytes(), src, dst)
        idx.write_bytes(index)
        rebuilt.replace(img)
        print(f"{counts.files} files, {counts.bins} BIN, {counts.packed} Packed", flush=True)

        # Keep the extracted ELF and other loose files intact. The generated XML
        # carries the original mastering dates, file order and dummy sectors.
        image = work / "rebuilt.iso"
        subprocess.run([DVD / "mkps2iso.exe", "-q", "-o", image.name, "dvd.xml"],
                       cwd=work, check=True)
        with image.open("rb") as f:
            digest = hashlib.file_digest(f, "sha1").hexdigest()
        if digest != expected or image.stat().st_size != original.stat().st_size:
            raise ValueError(f"rebuilt DVD SHA-1 {digest}, expected {expected}")
        image.replace(OUTPUT)
    print(f"{OUTPUT}: identical, SHA-1 {digest} ({time.monotonic() - start:.1f}s)")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--identity", action="store_true", required=True,
                        help="unpack and repack without applying edits")
    parser.parse_args()
    identity()
