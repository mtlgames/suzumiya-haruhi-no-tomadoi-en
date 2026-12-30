"""The dump listing is sane, and the discs in rom/ are the ones the notes describe.
Quick by design (it runs at every commit): the full SHA-1 is checked by tools/check_rom.py, which the build calls."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

MAIN = ROOT / "rom/Suzumiya Haruhi no Tomadoi (Japan).iso"
SIZE = 2991357952


def test_listing_names_the_main_disc():
    lines = [x for x in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines() if x and x[0] != "#"]
    assert [x.split(None, 1)[1] for x in lines] == [f"rom/{MAIN.name}"]
    assert all(re.fullmatch(r"[0-9a-f]{40}  rom/.+", x) for x in lines)


@pytest.mark.skipif(not MAIN.is_file(), reason="no dump in rom/")
def test_main_disc_is_slps_25822():
    assert MAIN.stat().st_size == SIZE
    with open(MAIN, "rb") as f:
        f.seek(272 * 2048)
        assert f.read(2048).startswith(b"BOOT2 = cdrom0:\\SLPS_258.22;1")
