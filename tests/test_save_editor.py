"""Unit tests for PS2 memory card ECC (tools/debug/mc.py) and Haruhi save editor (tools/debug/save.py)."""
import argparse
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/debug"))
import mc  # noqa: E402
import save  # noqa: E402


def _make_blank_save():
    buf = bytearray(save.EXPECTED_SIZE)
    # Mark slot 0 used (week 0, day 1, points 2000)
    struct.pack_into("<I", buf, save.HDR_OFF + 8, 1)
    buf[save.HDR_OFF + 0x0C] = 1
    so = save.slot_off(0)
    buf[so + 2] = 0
    buf[so + 3] = 1
    struct.pack_into("<I", buf, so + 8, 2000)
    return bytes(buf)


def test_ecc128_deterministic_and_length():
    e0 = mc._ecc128(bytes(128))
    e1 = mc._ecc128(bytes([1]) + bytes(127))
    assert len(e0) == 3 and len(e1) == 3
    assert e0 != e1


def test_edit_save_unlock_and_slot_fields():
    base = _make_blank_save()
    args = argparse.Namespace(
        slot=0,
        week=3,
        day=5,
        time=2,
        points=9999,
        clears=4,
        unlock_all=True,
        max_progress=True,
        fill_slots=False,
    )
    edited = save.edit_save(base, args)
    assert len(edited) == save.EXPECTED_SIZE
    assert struct.unpack_from("<4I", edited, save.SYS_OFF + 0x08) == (
        0xFFFFFFFF, 0xFFFFFFFF, 0xFFFFFFFF, 0x00001FFF
    )
    assert edited[save.SYS_OFF + 0x30] == 0x03
    assert edited[save.SYS_OFF + 0x40] == 4
    so = save.slot_off(0)
    assert edited[so + 2] == 3
    assert edited[so + 3] == 5
    assert edited[so + 4] == 2
    assert struct.unpack_from("<I", edited, so + 8)[0] == 9999
    assert edited[save.HDR_OFF + 0x0C] == 3 * 7 + 5


def test_edit_save_fill_all_30_slots():
    base = _make_blank_save()
    args = argparse.Namespace(
        slot=0,
        week=2,
        day=4,
        time=None,
        points=7777,
        clears=None,
        unlock_all=False,
        max_progress=False,
        fill_slots=True,
    )
    edited = save.edit_save(base, args)
    for s in range(save.NUM_SLOTS):
        ho = save.HDR_OFF + s * save.HDR_STRIDE
        assert struct.unpack_from("<I", edited, ho + 8)[0] == 1
    so0 = save.slot_off(0)
    assert edited[so0 + 2] == 2 and edited[so0 + 3] == 4
    assert struct.unpack_from("<I", edited, so0 + 8)[0] == 7777
