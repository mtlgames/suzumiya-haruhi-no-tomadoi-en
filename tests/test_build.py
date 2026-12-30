"""Run this file directly with pytest for the full phase 3 disc check."""
from io import BytesIO
from pathlib import Path
import struct
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import melan
from melan import Entry


def test_dfi_sector_and_sibling_fixups():
    # Grow the first file past a sector. Directory entries take no space,
    # and the empty file shares its sector with the next real file.
    entries = [Entry("", 0, None), Entry("a", 0, None), Entry("a/x", 0, 2049),
               Entry("a/y", 1, 0), Entry("b", 1, None), Entry("b/z", 1, 5)]
    index = melan.write_index(entries)
    assert len(index) % 16 == 0
    assert struct.unpack_from("<HHIII", index, 32) == (1, 3, 82, 0, 0)
    assert melan.read_index(index) == entries[:3] + [
        Entry("a/y", 2, 0), Entry("b", 2, None), Entry("b/z", 2, 5)]


def test_nested_bin_and_packed():
    inner = melan.pack_bin([b"abc", bytes(17), b""])
    assert struct.unpack_from("<7I", inner) == (3, 32, 3, 48, 17, 80, 0)
    assert len(inner) == 80
    assert melan.unpack_bin(inner) == [b"abc", bytes(17), b""]
    member = melan.pack(melan.pack_bin([melan.pack(inner)]))
    idx = melan.write_index([Entry("", 0, None), Entry("test", 0, len(member))])
    dest = BytesIO()
    new_idx, counts = melan.repack(idx, BytesIO(member), dest)
    assert counts == melan.Counts(files=1, bins=2, packed=2)
    assert idx == new_idx
    assert dest.getvalue() == member.ljust(2048, b"\0")


def test_reject_truncation():
    with pytest.raises(ValueError, match="payload length"):
        melan.unpack(melan.pack(b"test")[:-1])
    idx = melan.write_index([Entry("", 0, None), Entry("test", 0, 4)])
    with pytest.raises(ValueError, match="short IMG read"):
        melan.repack(idx, BytesIO(b"abc"), BytesIO())


@pytest.mark.dvd
def test_identity_dvd():
    # Always rebuild and require the original. No skip or cached ISO for this gate.
    counts = build.identity()
    assert counts == melan.Counts(files=20589, bins=7384, packed=1435)
    assert build.OUTPUT.stat().st_size == 2991357952
