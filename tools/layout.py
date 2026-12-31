"""Lay English out in the game's boxes: which font a box uses, how wide it is, where lines break.

script/ holds each entry's English unwrapped. A hard break is written \\n and is rarely needed. The build and
batches.py both come through here, so what the check accepts is what the disc gets.
"""
import re

import latin
import marker
import vwf

# Boxes drawn by the patched event renderers: (pixels per line, lines). docs/re/vwf.md has the shots.
VWF = dict(dialogue=(558, 2), narration=(558, 2), bubble=(216, 3), choice=(450, 1), rpg_text=(414, 2),
           retro_text=(396, 2), lslg_text=(414, 2), pslg_text=(288, 3), srpg_dialogue=(324, 3))
# Lines a tile box takes when it isn't the Japanese row's own count.
LINES = dict(work_long=2, srpg_battle=3, srpg_help=2)
CAPTION = 127
# Other boxes whose renderer also takes proportional letters: used when the text fits its slot, else two-letter tiles.
# Not memory card messages, credits and the strategy RPG's scrolling prologue: the code centers those by counting 18px per glyph.
# Nor the preview panel's help line, which puts every glyph 18px apart.
LETTERS = {"board", "destination", "tutorial", "tutorial_prompt", "eyecatch",
           "srpg_menu", "srpg_name", "srpg_help", "srpg_battle",
           "lslg_task", "lslg_name", "lslg_full", "lslg_profile", "lslg_confirm", "rpg_retro", "rpg_retro_attack", "rpg_retro_name"}


def group(row):
    return marker.group(row)


def is_vwf(row):
    return group(row) in VWF


SQUEEZE = .72  # of the condensed font's own width: six emotions then stand side by side in the unit card


def squeezed(row):
    """The strategy RPG's six emotion marks and four terrains: one kanji each, now a word of two cells that vwf.asm makes room for."""
    return group(row) == "srpg_menu" and row["ptr"][1]//4 in (*range(36, 42), *range(82, 86))


def limits(row):
    """(per line, lines, unit): pixels for proportional boxes, characters for two-letter tiles."""
    key = group(row)
    if key in VWF:
        return *VWF[key], "px"
    if squeezed(row):
        return 4, 1, "chars"
    count = row["jp"].count("{br}") + 1
    if key == "save_title":
        return 16, 2, "chars"  # PS2 BIOS OSDSYS wraps icon.sys title at 16 fullwidth chars per line
    if key == "place":
        return 14, 1, "chars"
    native = max(map(len, row["jp"].split("{br}"))) if "{" not in row["jp"].replace("{br}", "") else 0
    return 2*max(marker.sprite_budget(row, key), native), LINES.get(key, count), "chars"


def cell(row):
    return 16 if row["charset"] == "cs1" else 18


def slot(row):
    """Glyph codes the entry can hold: strings behind a pointer table can grow."""
    return 10**6 if "ptr" in row else row["max"]//2 - 1


def letter_limits(row):
    most, count, _ = limits(row)
    return most//2*18, count, "px"


def letters(row, en):
    """Drawn in proportional letters outside the boxes of VWF (latin.Atlas.encode_letters)."""
    if group(row) not in LETTERS or squeezed(row) or misfits(row, en, letter_limits(row)):
        return False
    atlas = latin.Atlas()
    try:
        atlas.encode_letters("{br}".join(wrap(row, en, letter_limits(row))), slot(row), None, marker.limit(row, group(row)))
    except latin.TooLong:
        return False
    # A narrow pair joined to save a code leaves a gap: "th is". The tile budget lets these few be drawn another way.
    return not (group(row) in ("lslg_name", "lslg_confirm", "lslg_profile")
                and any(isinstance(k, tuple) and k[1] != " " and vwf.measure("".join(k)) < 16 for k in atlas.codes))


def strip_squeeze(row):
    """Horizontal scale factor for condensed-font strips."""
    if squeezed(row):
        return SQUEEZE
    key = group(row)
    if key == "lslg_name":
        return 0.82
    if key == "lslg_full":
        return 0.85
    return 1


def strip(row, en):
    """Too long for two-letter tiles, but it fits as strips of the condensed font (latin.Atlas.encode_strip)."""
    uniform_day = group(row) == "mc_screen" and en.startswith("Week ")
    lslg_long_name = group(row) == "lslg_name" and len(en) >= 7
    return (not is_vwf(row) and not letters(row, en) and not is_numbered(row) and group(row) not in ("save_title", "clock", "slot") and "{target}" not in row["jp"]
            and (squeezed(row) or uniform_day or lslg_long_name or bool(misfits(row, en, limits(row)))) and not misfits(row, en, strip_limits(row)))


def strip_limits(row):
    most, count, _ = limits(row)
    return most//2*cell(row), count, "strip px"


def size(text, unit):
    text = text.replace("{target}", "")
    if unit == "px":
        return vwf.measure(text)
    if unit == "strip px":
        return latin.strip_width(text)
    return len(text)


def target_size(row, unit):
    """Room for the longest name the RPG puts in for {target}."""
    return marker.SIZES["rpg_retro_name" if group(row).startswith("rpg_retro") else "rpg_name"]*(2 if unit == "chars" else 18)


def wrap(row, en, box=None):
    """Break the English to the box. Returns lines; the caller compares them with limits()."""
    most, _, unit = box or limits(row)
    if "{target}" in row["jp"]:
        most -= target_size(row, unit)
    out = []
    for part in en.split("\\n"):
        line, used = "", 0
        for word in re.findall(r" *[^ ]+", part) or [part]:
            more = size(word, unit)  # advances only add up: no kerning
            if line and used + more > most:
                out.append(line)
                word = word.lstrip(" ")
                line, used = word, size(word, unit)
            else:
                line += word
                used += more
        out.append(line)
    return out


def numbered(row, en):
    """Card game lines: the code writes each number's digits into fixed cells (the ０ of the Japanese and the blanks
    before it), so every label goes right in front of its number's cells. None when a label has no room."""
    jp, cells, end = row["jp"], ["  "]*len(row["jp"]), 0
    labels, places = en.split("0"), [i for i, c in enumerate(jp) if c == "０"]
    if len(labels) != len(places) + 1:
        return None
    for label, place in zip(labels, places):
        field = place
        while field > end and jp[field-1] == "\u3000":
            field -= 1
        tiles = list(latin.tokens(label.strip()))
        if field - len(tiles) < end:
            return None
        cells[field-len(tiles):field] = tiles
        cells[place], end = "０", place + 1
    tiles = list(latin.tokens(labels[-1].rstrip()))
    if end + len(tiles) > len(jp):
        return None
    cells[end:end+len(tiles)] = tiles
    return "".join(cells)


def is_numbered(row):
    return group(row) == "card" and "０" in row["jp"]


def problems(row, en):
    """Why the English doesn't fit, [] when it does."""
    if is_numbered(row):
        return [] if numbered(row, en) else ["a label runs into the cells of a number (layout.numbered)"]
    if group(row) == "srpg_battle" and len(en) > CAPTION:
        return [f"{len(en)} letters: the game copies a caption into {CAPTION} (tools/asm/vwf.asm, CAPTION_SLOTS)"]
    return [] if letters(row, en) or strip(row, en) else misfits(row, en, limits(row))


def misfits(row, en, box):
    most, count, unit = box
    target = target_size(row, unit)
    lines = wrap(row, en, box)
    bad = []
    for line in lines:
        room = most - (target if "{target}" in line else 0)
        if size(line, unit) > room:
            bad.append(f"{line!r} is {size(line, unit)} of {room} {unit}")
    if len(lines) > count:
        spill = " ".join(lines[count:])
        bad.append(f"{len(lines)} lines of {count}: {spill!r} doesn't fit, cut about {size(spill, unit)} {unit} "
                   f"({len(spill)} letters)")
    return bad


def text(row, en):
    if is_numbered(row):
        return numbered(row, en)
    key = group(row)
    if key == "srpg_menu" and row["ptr"][1] == 45 * 4:
        return "  [        ]"
    if key == "srpg_menu" and row["ptr"][1] == 0:
        return "  " + en
    if key == "lslg_confirm":
        return "      " + en
    if key == "card" and row["jp"].startswith("\u3000"):
        pad = max(0, (34 - (len(en) + 1) // 2) // 2)
        return "  " * pad + en
    box = letter_limits(row) if letters(row, en) else strip_limits(row) if strip(row, en) else None
    return "{br}".join(wrap(row, en, box))
