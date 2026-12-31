from collections import Counter
from pathlib import Path
import struct
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"tools"))
import latin
import layout
import vwf


def test_card_numbers_keep_their_cells(monkeypatch):
    monkeypatch.setattr(layout, "group", lambda row: "card")
    row = {"jp": "　　ＨＰ：　　　０　Ｃ：　　０"}
    text = layout.numbered(row, "HP: 0 C: 0")
    codes = struct.unpack("<15H", latin.Atlas().encode(text)[:-2])
    assert [i for i, c in enumerate(codes) if c == 0x1A] == [8, 14]
    assert text == " "*6 + "HP: " + " "*6 + "０" + " "*4 + "C:" + " "*4 + "０"
    assert layout.numbered(row, "Hit points remaining: 0 C: 0") is None


def test_tiles_leave_the_cells_the_code_draws():
    atlas = latin.Atlas()
    atlas.next, atlas.reserved = 277, vwf.CODE_DRAWN
    assert struct.unpack("<5H", atlas.encode("abcdefgh")) == (277, 279, 280, 281, 0x8000)
    atlas.encode("ij")
    assert atlas.codes["ij"] == 283


def test_battle_captions_fit_the_slot_the_game_copies_them_to(monkeypatch):
    monkeypatch.setattr(layout, "group", lambda row: "srpg_battle")
    row = {"jp": "「これで……」", "ptr": 0}
    assert "128 letters" in layout.problems(row, "a " * 64)[0]


def test_squeezed_words_leave_room_for_the_next_one():
    """vwf.asm puts the emotions 30px apart and the grade 32px behind the terrain."""
    def ink(word):
        rows = latin.strip(word, 2, 18, 22, False, layout.SQUEEZE)
        return max(x for row in rows for x, v in enumerate(row) if v) + 1
    assert max(map(ink, ("Focus", "Flash", "Strike", "Valor", "Jam"))) <= 28
    assert max(map(ink, ("Air", "Land", "Sea", "Space"))) <= 30
    for i, en in ((36, "Focus"), (82, "Air"), (41, "Awake")):
        row = {"box": "srpg_menu", "ptr": [0, 4*i], "jp": "空", "charset": "cs2", "max": 4, "id": "x"}
        assert layout.strip(row, en) and not layout.problems(row, en)


def test_letters_join_only_when_needed():
    atlas = latin.Atlas()
    atlas.next = vwf.BASE + vwf.COUNT
    text = "{target} hears the thunder"
    codes = struct.unpack("<16H", atlas.encode_letters(text, 16, Counter({"he": 9}), 308)[:-2])
    assert atlas.encode_letters("the", 3, Counter(), 308) == vwf.encode("the")
    assert codes[0] == latin.CONTROL["{target}"]
    joined = {code: pair for pair, code in atlas.codes.items() if isinstance(pair, tuple)}
    assert ("h", "e") in joined.values()
    letters = {struct.unpack("<H", v)[0]: k for k, v in vwf.CODES.items()}
    assert "".join("".join(joined[c]) if c in joined else letters[c] for c in codes[1:]) == text[8:]
    assert all(vwf.measure("".join(pair)) <= 18 for pair in joined.values())
    with pytest.raises(ValueError):
        atlas.encode_letters("iiii", 1, Counter(), 308)
