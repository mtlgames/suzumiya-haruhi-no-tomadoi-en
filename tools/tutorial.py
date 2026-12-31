"""The tutorial's 139 screenshots (gfx numbers 0238-0376), taken again from the English build.

    python -X utf8 tools/tutorial.py [NNNN ...]   emulator shots -> gfx/tutorial/NNNN.png, and JP|EN pairs in work/gfx/pair/
    python -X utf8 tools/tutorial.py todo         numbers without a picture

gfx/tutorial/*.tsv, one line per picture: number, shot, callouts, note.
    shot      an emulator shot under work/ (whole screen, any size), or two joined by "|" (left|right) or " / " (top / bottom) for a split picture;
              "jp" keeps the Japanese picture (no text in it); "+NNNN:u,v,w,h,x,y" after a shot lays that cell of the
              English picture NNNN at x, y of the 640x448 screen, for a badge no reachable scene shows; each may end in "@x,y", the shot's own point that lands in the top left corner of its half
    callouts  red boxes "x y w h", joined by ";", in pixels of the Japanese picture (work/gfx/jp/NNNN.png)
The game's screenshots are its screen at 9/16 size inside a blue frame; 0261 and 0262 have no frame and fill a 448x304 picture.
tools/gfx.py puts gfx/tutorial/NNNN.png on the disc with a palette of its own."""
from pathlib import Path
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

import gfx
import tim2

OUT = gfx.GFX / "tutorial"
FIRST, LAST = 238, 376
INNER = 142, 43, 360, 252  # the screen behind the frame's dark inner edge
RED, DARK = (221, 56, 56, 255), (47, 54, 80, 255)


def specs():
    for p in sorted(OUT.glob("*.tsv")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if re.match(r"\d{4}\t", line):
                number, shot, callouts = (line.split("\t") + ["", ""])[:3]
                yield number, shot, [[int(n) for n in c.split()] for c in callouts.split(";") if c.strip()]


def screen(text):
    path, _, at = text.partition("@")
    path, _, badge = path.partition("+")
    shot = Image.open(gfx.ROOT / "work" / path.strip()).convert("RGB")
    if badge:
        number, box = badge.split(":")
        u, v, w, h, x, y = map(int, box.split(","))
        old, new = gfx.original(number), tim2.Picture(gfx.encoded(number, *gfx.recipes()[number]))
        new.which = old.which
        art = Image.fromarray(new.rgba()[v:v+h, u:u+w])
        shot = shot.resize((640, 448), Image.LANCZOS)
        shot.paste(art, (x, y), art)
    at= [int(n)*to//size for n, to, size in zip(at.split(","), INNER[2:], shot.size)] if at else [0, 0]
    return shot.resize(INNER[2:], Image.LANCZOS), at


def callout(picture, x, y, w, h):
    """Red line of 3, dark line of 2 inside it; drawn four times as large for smooth corners."""
    big = Image.new("RGBA", (w*4, h*4))
    pen = ImageDraw.Draw(big)
    pen.rounded_rectangle([0, 0, w*4-1, h*4-1], 28, outline=RED, width=12)
    pen.rounded_rectangle([12, 12, w*4-13, h*4-13], 18, outline=DARK, width=10)
    picture.alpha_composite(big.resize((w, h), Image.LANCZOS), (x, y))


def compose(number, shot, callouts):
    old = gfx.original(number).rgba()
    if old.shape[1] != 640:
        path = gfx.ROOT / "work" / shot
        picture = Image.open(path).convert("RGBA").resize((old.shape[1], old.shape[0]), Image.LANCZOS)
    else:
        x, y, w, h = INNER
        picture = Image.new("RGBA", (640, 448))
        halves = shot.split("|" if "|" in shot else " / ")
        if len(halves) == 1:
            picture.paste(screen(shot)[0], (x, y))
        else:
            wide = "|" in shot
            size = (w//2 - 4, h - 4) if wide else (w - 4, h//2 - 4)
            ImageDraw.Draw(picture).rectangle([x, y, x+w-1, y+h-1], fill=DARK)
            for i, half in enumerate(halves):
                part, (u, v) = screen(half)
                at = (x + 2 + i*(w//2), y + 2) if wide else (x + 2, y + 2 + i*(h//2))
                picture.paste(part.crop((u, v, u + size[0], v + size[1])), at)
                ImageDraw.Draw(picture).rectangle([*at, at[0]+size[0]-1, at[1]+size[1]-1], outline=RED, width=2)
        # the frame, from a Japanese picture: everything outside the screen
        frame = gfx.original("0238").rgba().copy()
        frame[y:y+h, x+1:x+w-1] = 0
        picture = Image.fromarray(np.where(frame[:, :, 3:] > 0, frame, np.asarray(picture)))
        outside = np.asarray(picture).copy()
        outside[:y-6], outside[y+h+6:], outside[:, :x-6], outside[:, x+w+6:] = 0, 0, 0, 0
        picture = Image.fromarray(outside)
    for box in callouts:
        callout(picture, *box)
    return picture


def main(names):
    if names == ["todo"]:
        left = [f"{n:04d}" for n in range(FIRST, LAST+1) if not (OUT / f"{n:04d}.png").exists()]
        print(len(left), *left)
        return
    (gfx.WORK / "pair").mkdir(parents=True, exist_ok=True)
    for number, shot, callouts in specs():
        if names and number not in names:
            continue
        picture = Image.fromarray(gfx.original(number).rgba()) if shot == "jp" else compose(number, shot, callouts)
        picture.save(OUT / f"{number}.png", optimize=True)
        jp, en = gfx.on_ground(gfx.original(number).rgba()), gfx.on_ground(np.asarray(picture))
        box = (130, 30, 514, 308) if jp.width == 640 else (0, 0, *jp.size)
        pair = Image.new("RGB", (2*(box[2]-box[0])+8, box[3]-box[1]), (255, 0, 255))
        pair.paste(jp.crop(box), (0, 0))
        pair.paste(en.crop(box), (box[2]-box[0]+8, 0))
        pair.resize((pair.width*2, pair.height*2), Image.LANCZOS).save(gfx.WORK / f"pair/{number}.png")
        print(number, "ok")


if __name__ == "__main__":
    main(sys.argv[1:])
