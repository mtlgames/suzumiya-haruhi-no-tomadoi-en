"""A whole picture put back with a palette of its own (tutorial screenshots)."""
from pathlib import Path
import struct
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import tim2


def blank(w, h):
    header = b"TIM2\x04\x00" + struct.pack("<H", 1) + bytes(8)
    picture = struct.pack("<IIIHH", 48 + w*h + 1024, 1024, w*h, 48, 256) + struct.pack("<BBBBHH", 0, 1, 3, 5, w, h) + bytes(24)
    return header + picture + bytes(w*h + 1024)


def test_cells_in_the_picture_header_choose_the_palette():
    colours = bytes(1020) + bytes((10, 20, 30, 128)) + bytes(1020) + bytes((200, 0, 0, 128))  # index 255 in palettes 0 and 1
    cells = b"BUV\0" + struct.pack("<I", 2) + struct.pack("<6H", 0, 0, 4, 8, 1, 0) + struct.pack("<6H", 4, 0, 4, 8, 0, 0)
    header = b"TIM2\x04\x00" + struct.pack("<H", 1) + bytes(8)
    head = struct.pack("<IIIHH", 80 + 128 + 2048, 2048, 128, 80, 256) + struct.pack("<BBBBHH", 0, 1, 3, 5, 16, 8) + bytes(24)
    picture = tim2.Picture(header + head + cells + bytes([255])*128 + colours)
    assert picture.rgba()[0, 0].tolist() == [200, 0, 0, 255]
    assert picture.rgba()[0, 5].tolist() == [10, 20, 30, 255]


def test_a_moved_cell_changes_only_its_own_record():
    import gfx
    blob = struct.pack("<I", 2) + struct.pack("<6H", 0, 0, 4, 8, 1, 7) + struct.pack("<6H", 4, 0, 4, 8, 0, 9) + bytes(4)
    out = gfx.recut(blob, {(4, 0, 4, 8): (8, 0, 6, 8)})
    assert tim2.rects(out) == [(0, 0, 4, 8, 1), (8, 0, 6, 8, 0)]
    assert len(out) == len(blob) and out[:16] == blob[:16] and out[24:] == blob[24:]


def test_a_cell_moved_onto_another_is_reported(monkeypatch):
    import gfx
    cells = [(0, 0, 4, 8, 1), (8, 0, 4, 8, 0)]
    monkeypatch.setattr(gfx, "original", lambda number: tim2.Picture(blank(16, 8), cells))
    assert gfx.spills("0000", [{"cell": [0, 0, 4, 8], "to": [4, 0, 5, 8]}], {}) == ["0000: moved cell [4, 0, 5, 8] covers cell [8, 0, 4, 8]"]
    assert not gfx.spills("0000", [{"cell": [0, 0, 4, 8], "to": [2, 0, 6, 8]}], {})


def test_encode_all_keeps_colours_and_soft_edges():
    new = np.zeros((8, 16, 4), np.uint8)
    new[:, 4:] = 129, 187, 245, 255
    new[2:6, 8:12] = 221, 56, 56, 255
    new[:, 3] = 129, 187, 245, 32
    old = tim2.Picture(blank(16, 8))
    data = old.encode_all(new)
    assert len(data) == len(old.data)
    assert np.abs(tim2.Picture(data).rgba().astype(int) - new).max() <= 1
