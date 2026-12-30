"""Lay English out in the game's boxes: which font a box uses, how wide it is, where lines break.

script/ holds each entry's English unwrapped. A hard break is written \\n and is rarely needed. The build and
batches.py both come through here, so what the check accepts is what the disc gets.
"""
import re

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
        return 8, 1, "chars"
    return 2*marker.sprite_budget(row, key), LINES.get(key, count), "chars"


def size(text, unit):
    if unit == "px":
        return vwf.measure(text)
    return len(text.replace("{target}", ""))


def wrap(row, en):
    """Break the English to the box. Returns lines; the caller compares them with limits()."""
    most, _, unit = limits(row)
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
    most, count, unit = limits(row)
    target = 2*marker.SIZES["rpg_retro_name" if group(row).startswith("rpg_retro") else "rpg_name"]
    lines = wrap(row, en)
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
    return "{br}".join(wrap(row, en))
