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
ONE = {"srpg_menu"}  # line count fixed by the Japanese row


def group(row):
    return marker.group(row)


def is_vwf(row):
    return group(row) in VWF


def limits(row):
    """(per line, lines, unit): pixels for proportional boxes, characters for two-letter tiles."""
    key = group(row)
    if key in VWF:
        return *VWF[key], "px"
    count = row["jp"].count("{br}") + 1
    if key == "save_title":
        return 17, 2, "chars"  # vwf.patch gives this one and the places new homes
    if key == "place":
        return 14, 1, "chars"
    return 2*marker.sprite_budget(row, key), LINES.get(key, count), "chars"


def cell(row):
    return 16 if row["charset"] == "cs1" else 18


def strip(row, en):
    """Too long for two-letter tiles, but it fits as strips of the condensed font (latin.Atlas.encode_strip)."""
    return (not is_vwf(row) and group(row) not in ("save_title", "clock", "slot") and "{target}" not in row["jp"]
            and bool(misfits(row, en, limits(row))) and not misfits(row, en, strip_limits(row)))


def strip_limits(row):
    most, count, _ = limits(row)
    return most//2*cell(row), count, "strip px"


def size(text, unit):
    if unit == "px":
        return vwf.measure(text)
    if unit == "strip px":
        return latin.strip_width(text)
    return len(text.replace("{target}", ""))


def wrap(row, en, box=None):
    """Break the English to the box. Returns lines; the caller compares them with limits()."""
    most, _, unit = box or limits(row)
    if "{target}" in row["jp"]:
        most -= 2*marker.SIZES["rpg_retro_name" if group(row).startswith("rpg_retro") else "rpg_name"]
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


def problems(row, en):
    """Why the English doesn't fit, [] when it does."""
    return [] if strip(row, en) else misfits(row, en, limits(row))


def misfits(row, en, box):
    most, count, unit = box
    target = 2*marker.SIZES["rpg_retro_name" if group(row).startswith("rpg_retro") else "rpg_name"]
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
    return "{br}".join(wrap(row, en, strip_limits(row) if strip(row, en) else None))
