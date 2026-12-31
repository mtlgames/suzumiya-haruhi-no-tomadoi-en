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


def test_encode_all_keeps_colours_and_soft_edges():
    new = np.zeros((8, 16, 4), np.uint8)
    new[:, 4:] = 129, 187, 245, 255
    new[2:6, 8:12] = 221, 56, 56, 255
    new[:, 3] = 129, 187, 245, 32
    old = tim2.Picture(blank(16, 8))
    data = old.encode_all(new)
    assert len(data) == len(old.data)
    assert np.abs(tim2.Picture(data).rgba().astype(int) - new).max() <= 1
