"""English versions of the pictures that hold Japanese (docs/re/graphics.md): drawn from the disc's own pictures by recipes.

    python -X utf8 tools/gfx.py export                the Japanese pictures -> work/gfx/jp/NNNN.png (and their TIM2s, for make)
    python -X utf8 tools/gfx.py make [GROUP|NNNN ...]  recipes -> work/gfx/en/NNNN.png, and JP|EN pairs in work/gfx/pair/
    python -X utf8 tools/gfx.py cells NNNN            the sprite rectangles the game cuts out of a picture: x y w h palette
    python -X utf8 tools/gfx.py ink NNNN x y w h      rows and columns of a box that hold lettering, to find exact boxes
    python -X utf8 tools/gfx.py check                 every row of gfx/rows.tsv has a recipe or a reason to stay, and no
                                                      lettering crosses the edge of the cell it is cut from

gfx/rows.tsv: number, files (every copy on the disc, `path[part][part]`), width, height, group, keep (the reason, empty = redraw).
gfx/GROUP.json: {"styles": {name: {text options}}, "pictures": {"NNNN": [steps]}}; the same picture number may be in one group
only.
"hold": ["NNNN"]: the game swaps other palettes under this picture (greyed buttons), so inside each step's box keep to the
indices the Japanese lettering used there. Look at the result in all its palettes: it suits only same-coloured states.
Steps, in order; a box is [x, y, w, h]:
    {"clear": box}                                transparent
    {"fill": box, "color": [r, g, b, a]}          one colour; "round": true: only the ellipse in the box; "radius": n: round corners
    {"doodle": box, "shape": "oval"|"cloud"|"burst", "color": [r, g, b, a]}   a closed chalk outline; "width" 2, "points" 10
                                                  (bumps or spikes), "depth" .2 (how deep they cut in)
    {"darkest": box, "picture": "NNNN"}           the darker pixel of this and another Japanese picture (white text on one ground)
    {"patch": box, "from": [x, y]}                copy the same-sized box at from over it (tiles it if "tile": [w, h])
    {"inpaint": box, "ink": [r, g, b], "near": 60, "grow": 2}   rub out pixels within `near` of a colour of ink (or a list of
                                                  colours), widened by grow; without ink: the whole box; "within": [[x, y], ..]:
                                                  only inside these corners (a slanted sign)
    {"copy": box, "picture": "NNNN"}             the same box of another Japanese picture with the same ground
    {"erase_alpha": box, "below": 255}            pixels as opaque as the lettering become transparent
    {"stretch": box, "column": x}                 fill the box with the picture column x (for bars with a vertical shading)
    {"paste": box, "picture": "NNNN", "from": box}  that box of another picture as redrawn, resized into this box
    clear, fill, patch, copy, stretch and paste take "within": [[x, y], ..] too: only inside these corners
    {"cell": box, "to": box}                      the game cuts this sprite out of another place from now on: the record in the part
                                                  after the picture changes too. Longer English in a free corner; not in "at"
    any step takes "at": [[dx, dy], ..]: drawn once at each offset (stretch: its column does not move)
    {"text": "..", "box": box, "style": name, ..}  one line, shrunk to fit; options: font, size, color [r, g, b(, a)], color2 (gradient
        downwards), outline [r, g, b, width], shadow [r, g, b, dx, dy], glow [r, g, b, radius], align left/center/right,
        valign top/middle/bottom, narrow (smallest horizontal scale, default .75), spacing (extra pixels), rotate (degrees),
        lines: "\\n" breaks, leading (line height)
    {"replace": "..", "style": name, ..}          clear the whole picture, then text (in the whole picture without a box)
gfx/tutorial/NNNN.png (tools/tutorial.py): the whole picture, with a palette of its own.
Colours the picture's palette lacks: nearest one. Adapted from ../tenshou-gakuen-gekkouroku-en/tools/gfx.py."""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import extract
import melan
import tim2

ROOT = Path(__file__).resolve().parents[1]
GFX, WORK, FONTS = ROOT / "gfx", ROOT / "work/gfx", ROOT / "fonts"
DEFAULT = {"font": "BarlowCondensed-Bold.ttf", "size": 24, "color": [255, 255, 255], "align": "center", "valign": "middle", "narrow": .75}
BOXED = ("clear", "fill", "patch", "copy", "paste", "inpaint", "erase_alpha", "stretch", "doodle", "darkest")


def rows():
    lines = (GFX / "rows.tsv").read_text(encoding="utf-8").splitlines()[1:]
    return {r[0]: dict(zip(("files", "width", "height", "group", "keep"), r[1:])) for r in (line.split("\t") for line in lines)}


def label(text):
    """`path[1][0]` -> (path, (1, 0))"""
    path, _, rest = text.partition("[")
    return path, tuple(int(n) for n in re.findall(r"\d+", rest))


def leaf(data, bank):
    for i in bank:
        data = extract.parts(data)[i]
    return extract.raw(data)


def companion(data, bank):
    """The rectangles of a sprite atlas stand in the part after the picture."""
    if not bank:
        return None
    siblings = extract.parts(leaf(data, bank[:-1])) if bank[:-1] else extract.parts(data)
    return tim2.rects(extract.raw(siblings[bank[-1]+1])) if bank[-1]+1 < len(siblings) else None


@lru_cache(None)
def original(number):
    folder = WORK / "tim"
    rects = folder / f"{number}.json"
    if not rects.exists():
        sys.exit("run `gfx.py export` first")
    return tim2.Picture((folder / f"{number}.tm2").read_bytes(), json.loads(rects.read_text()))


def recipes(group=None):
    """{number: (steps, styles)}"""
    out = {}
    for p in sorted(GFX.glob("*.json")):
        if group in (None, p.stem):
            doc = json.loads(p.read_text(encoding="utf-8"))
            for number, steps in doc["pictures"].items():
                if number in out:
                    raise ValueError(f"picture {number} is in two groups")
                out[number] = steps, doc.get("styles", {})
    if group in (None, "tutorial"):
        out.update({p.stem: ([{"shot": p.name}], {}) for p in sorted((GFX / "tutorial").glob("*.png"))})
    return out


# ---- drawing ----
def glyphs(text, o, size):
    """The line as an opacity mask, with room for descenders; one line of text."""
    font = ImageFont.truetype(FONTS / o["font"], size)
    up, down = font.getmetrics()
    space = o.get("spacing", 0)
    widths = [font.getlength(text[:i]) for i in range(len(text) + 1)]
    mask = Image.new("L", (round(widths[-1] + space * len(text)) + size, up + down + 4))
    draw = ImageDraw.Draw(mask)
    if space:
        for i, c in enumerate(text):
            draw.text((size // 2 + widths[i] + i * space, 2), c, 255, font)
    else:
        draw.text((size // 2, 2), text, 255, font)
    x0, _, x1, _ = mask.getbbox() or (0, 0, 1, 1)
    return mask.crop((x0, 0, x1, mask.height))


def lettering(o):
    """A picture of the text with outline, shadow and glow; its size is that of the box."""
    x, y, w, h = o["box"]
    turned = o.get("rotate", 0) % 180 == 90
    if turned:
        w, h = h, w
    lines, edge = o["text"].split("\n"), (o.get("outline") or [0, 0, 0, 0])[3]
    for size in range(o["size"], 7, -1):
        masks = [glyphs(t, o, size) if t.strip() else Image.new("L", (1, 1)) for t in lines]
        step = o.get("leading") or round(size * 1.15)
        ink = [m.getbbox() or (0, 0, 1, 1) for m in masks]
        top, bottom = ink[0][1], step * (len(lines) - 1) + ink[-1][3]
        scale = min(1, (w - 2 * edge) / max(m.width for m in masks))
        if scale >= o["narrow"] and bottom - top + 2 * edge <= h:
            break
    else:
        raise ValueError(f"{o['text']!r} doesn't fit {o['box']}")
    free = h - 2 * edge - (bottom - top)
    first = edge - top + {"top": 0, "middle": free // 2, "bottom": free}[o["valign"]]
    ink = Image.new("L", (w, h))
    for i, m in enumerate(masks):
        if scale < 1:
            m = m.resize((max(1, int(m.width * scale)), m.height), Image.LANCZOS)
        left = {"left": edge, "center": (w - m.width) // 2, "right": w - edge - m.width}[o["align"]]
        ink.paste(m, (left, first + i * step), m)
    if o.get("rotate"):
        ink = ink.rotate(o["rotate"], expand=turned, resample=Image.BICUBIC)
        w, h = ink.size
    out = Image.new("RGBA", (w, h))

    def layer(color, mask):
        a = color[3] if len(color) > 3 else 255
        out.alpha_composite(Image.merge("RGBA", [Image.new("L", (w, h), c) for c in color[:3]] + [mask.point(lambda v: v * a // 255)]))

    fat = ink
    if edge:
        big = np.pad(np.asarray(ink, np.float32), edge)
        r = range(-edge, edge + 1)
        near = [np.roll(big, (dy, dx), (0, 1)) for dy in r for dx in r if dx * dx + dy * dy <= (edge + .3) ** 2]
        fat = Image.fromarray(np.max(near, 0)[edge:-edge, edge:-edge].astype(np.uint8))
    if glow := o.get("glow"):
        layer(glow[:3], fat.filter(ImageFilter.GaussianBlur(glow[3])).point(lambda v: min(255, v * 2)))
    if shadow := o.get("shadow"):
        moved = Image.new("L", (w, h))
        moved.paste(fat, tuple(shadow[3:5]))
        layer(shadow[:3], moved)
    if edge:
        layer(o["outline"][:3], fat)
    if o.get("color2"):
        a, b = np.array(o["color"][:3], float), np.array(o["color2"][:3], float)
        box = ink.getbbox() or (0, 0, w, h)
        t = np.clip((np.arange(h) - box[1]) / max(1, box[3] - box[1] - 1), 0, 1)[:, None]
        shade = np.repeat((a + (b - a) * t)[:, None], w, 1).astype(np.uint8)
        out.alpha_composite(Image.fromarray(np.dstack([shade, np.asarray(ink)]), "RGBA"))
    else:
        layer(o["color"], ink)
    return out


def ink_mask(area, step):
    if "ink" not in step:
        return np.ones(area.shape[:2], np.uint8)
    inks = step["ink"] if isinstance(step["ink"][0], list) else [step["ink"]]
    mask = np.zeros(area.shape[:2], np.uint8)
    for c in inks:
        mask |= (np.abs(area[:, :, :3].astype(int) - c).max(2) <= step.get("near", 60)).astype(np.uint8)
    if grow := step.get("grow", 2):
        import cv2
        mask = cv2.dilate(mask, np.ones((2 * grow + 1,) * 2, np.uint8))
    return mask


def inpaint(a, box, step):
    import cv2
    (x, y, w, h), m = box, 12
    y0, x0 = max(0, y - m), max(0, x - m)
    around = a[y0:y + h + m, x0:x + w + m]
    mask = np.zeros(around.shape[:2], np.uint8)
    mask[y - y0:y - y0 + h, x - x0:x - x0 + w] = ink_mask(a[y:y + h, x:x + w], step)
    if "within" in step:
        mask &= cv2.fillPoly(np.zeros_like(mask), [np.array(step["within"]) - (x0, y0)], 1)
    colour = cv2.inpaint(around[:, :, :3].copy(), mask, 4, cv2.INPAINT_TELEA)
    alpha = cv2.inpaint(around[:, :, 3].copy(), mask, 4, cv2.INPAINT_TELEA)
    around[mask > 0] = np.dstack([colour, alpha])[mask > 0]


def repeated(steps):
    """A step with "at": [[dx, dy], ..] is drawn once at each offset."""
    for step in steps:
        for dx, dy in step.get("at", [(0, 0)]):
            moved = dict(step)
            for k in ("box", *BOXED):
                if isinstance(step.get(k), list):
                    moved[k] = [step[k][0] + dx, step[k][1] + dy, *step[k][2:]]
            if "within" in step:
                moved["within"] = [[x + dx, y + dy] for x, y in step["within"]]
            yield moved


def moves(steps):
    return {tuple(s["cell"]): tuple(s["to"]) for s in steps if "cell" in s}


def moved(number, steps):
    """The Japanese picture with the cells where the recipe puts them."""
    picture = original(number)
    if not (to := moves(steps)):
        return picture
    if gone := to.keys() - {c[:4] for c in map(tuple, picture.cells)}:
        raise ValueError(f"{number} has no cell {sorted(gone)}")
    return tim2.Picture(picture.data, [(*to.get(tuple(c[:4]), c[:4]), c[4]) for c in picture.cells])


def recut(blob, to):
    """The companion part with its rectangles moved."""
    out = bytearray(blob)
    for i, c in enumerate(tim2.rects(blob)):
        if c[:4] in to:
            struct.pack_into("<4H", out, 4 + 12 * i, *to[c[:4]])
    return bytes(out)


def encoded(number, steps, styles):
    """The picture's new TIM2."""
    picture = moved(number, steps)
    if "shot" in steps[0]:
        return picture.encode_all(np.asarray(Image.open(GFX / "tutorial" / steps[0]["shot"]).convert("RGBA")))
    return picture.encode(draw(picture.rgba(), steps, styles), *shared(number, picture, steps))


@lru_cache(None)
def source_rgba(number):
    """An untouched picture that steps copy from, hundreds of times in one recipe."""
    return original(number).rgba()


@lru_cache(None)
def drawn(number):
    """A redrawn picture that others paste from."""
    return draw(original(number).rgba(), *recipes()[number])


def tinted(area, mask, color):
    """The area with a colour laid over it through an opacity mask."""
    base, alpha = Image.fromarray(area.copy()), (color + [255])[3]
    base.alpha_composite(Image.merge("RGBA", [Image.new("L", mask.size, c) for c in color[:3]] + [mask.point(lambda v: v * alpha // 255)]))
    return np.asarray(base)


def doodle(w, h, step):
    """A closed chalk outline that fills the box, as an opacity mask."""
    t = np.linspace(0, 2 * np.pi, 361)
    points, depth, width = step.get("points", 10), step.get("depth", .2), step.get("width", 2)
    wave = {"oval": np.ones_like(t), "cloud": np.abs(np.sin(points * t / 2)),
            "burst": np.abs((points * t / np.pi) % 2 - 1)}[step["shape"]]
    r = 1 - depth + depth * wave if step["shape"] != "oval" else wave
    big = Image.new("L", (w * 4, h * 4))
    line = list(zip(w * 2 + (w - width - 1) * 2 * r * np.cos(t), h * 2 + (h - width - 1) * 2 * r * np.sin(t)))
    ImageDraw.Draw(big).line(line, 255, width * 4, joint="curve")
    return big.resize((w, h), Image.BOX)


def draw(a, steps, styles):
    a = a.copy()
    whole = [0, 0, a.shape[1], a.shape[0]]
    steps = [s for s in steps if "cell" not in s]
    for step in (s for one in repeated(steps) for s in ([{"clear": whole}, {"box": whole} | one | {"text": one["replace"]}] if "replace" in one else [one])):
        kind = next(k for k in (*BOXED, "text") if k in step)
        box = x, y, w, h = step["box"] if kind == "text" else step[kind]
        if x < 0 or y < 0 or x + w > a.shape[1] or y + h > a.shape[0]:
            raise ValueError(f"box {[x, y, w, h]} leaves the picture {a.shape[1]}x{a.shape[0]}")
        area = a[y:y + h, x:x + w]
        before = area.copy() if "within" in step and kind not in ("inpaint", "text") else None
        if kind == "clear":
            area[:] = 0
        elif kind == "fill":
            v, u = np.ogrid[:h, :w]
            inside = ((2 * u + 1) / w - 1) ** 2 + ((2 * v + 1) / h - 1) ** 2 <= 1
            if "radius" in step:
                big = Image.new("L", (w * 4, h * 4))
                ImageDraw.Draw(big).rounded_rectangle([0, 0, w * 4 - 1, h * 4 - 1], step["radius"] * 4, 255)
                area[:] = tinted(area, big.resize((w, h), Image.BOX), step["color"])
            else:
                area[inside if step.get("round") else ...] = (step["color"] + [255])[:4]
        elif kind == "doodle":
            area[:] = tinted(area, doodle(w, h, step), step["color"])
        elif kind == "darkest":
            other = source_rgba(step["picture"])[y:y + h, x:x + w]
            darker = other[:, :, :3].sum(2, int) < area[:, :, :3].sum(2, int)
            area[darker] = other[darker]
        elif kind == "patch":
            u, v = step["from"]
            tw, th = step.get("tile", (w, h))
            source = a[v:v + th, u:u + tw].copy()
            area[:] = np.tile(source, (h // th + 1, w // tw + 1, 1))[:h, :w]
        elif kind == "copy":
            area[:] = source_rgba(step["picture"])[y:y + h, x:x + w]
        elif kind == "paste":
            u, v, tw, th = step["from"]
            source = Image.fromarray(drawn(step["picture"])[v:v + th, u:u + tw])
            area[:] = np.asarray(source.resize((w, h), Image.LANCZOS))
        elif kind == "stretch":
            area[:] = a[y:y + h, step["column"]][:, None].copy()
        elif kind == "erase_alpha":
            area[area[:, :, 3] <= step.get("below", 255)] = 0
        elif kind == "inpaint":
            inpaint(a, box, step)
        else:
            base = Image.fromarray(a)
            base.alpha_composite(lettering(DEFAULT | styles.get(step.get("style", ""), {}) | step).crop((0, 0, w, h)), (x, y))
            a = np.array(base)
        if before is not None:
            inside = Image.new("1", (w, h))
            ImageDraw.Draw(inside).polygon([(u - x, v - y) for u, v in step["within"]], 1)
            area[~np.array(inside)] = before[~np.array(inside)]
    return a


def shared(number, picture, steps):
    """What encode holds to the old palette indices (pictures listed in a recipe file's "hold"): the boxes of the steps,
    and the stretches."""
    if not any(number in json.loads(p.read_text(encoding="utf-8")).get("hold", []) for p in GFX.glob("*.json")):
        return [], []
    done = [s for s in repeated(steps) if "replace" not in s and "cell" not in s]
    boxes = [s["box"] if "text" in s else next(s[k] for k in BOXED if k in s) for s in done]
    return boxes, [s["stretch"] + [s["column"]] for s in done if "stretch" in s]


# ---- back onto the disc ----
@lru_cache(None)
def redrawn():
    """{path: {bank: (TIM2 bytes, moved cells)}} for every copy of every picture that has a recipe."""
    out, table, found = defaultdict(dict), rows(), recipes()
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:  # over a minute in one process
        for number, new in zip(found, pool.map(encoded, found, *zip(*found.values()), chunksize=4)):
            for text in table[number]["files"].split():
                path, bank = label(text)
                out[path][bank] = new, moves(found[number][0])
    return dict(out)


def patch(path, data):
    """The file with its redrawn pictures, for the build."""
    for bank, (new, to) in redrawn().get(path, {}).items():
        data = put(data, bank, new)
        if to:
            beside = *bank[:-1], bank[-1] + 1
            data = put(data, beside, recut(leaf(data, beside), to))
    return data


def put(data, bank, new):
    packed = data.startswith(melan.PACKED)
    if bank:
        parts = extract.parts(data)
        parts[bank[0]] = put(parts[bank[0]], bank[1:], new)
        new = melan.pack_bin(parts)
    return melan.pack(new) if packed else new


# ---- commands ----
def on_ground(a):
    """On a ground that shows transparent parts and light and dark lettering."""
    picture = Image.fromarray(a)
    ground = Image.new("RGBA", picture.size, (90, 110, 90, 255))
    ground.alpha_composite(picture)
    return ground.convert("RGB")


def export():
    import check_rom
    (iso, _), = check_rom.check().items()
    for d in ("jp", "tim"):
        (WORK / d).mkdir(parents=True, exist_ok=True)
    with open(iso, "rb") as dvd:
        disc = extract.Disc(dvd)
        for number, row in rows().items():
            path, bank = label(row["files"].split()[0])
            data = disc.read(path)
            (WORK / f"tim/{number}.tm2").write_bytes(leaf(data, bank))
            (WORK / f"tim/{number}.json").write_text(json.dumps(companion(data, bank)))
            Image.fromarray(original(number).rgba()).save(WORK / f"jp/{number}.png")


def make(names):
    table = rows()
    for d in ("en", "pair"):
        (WORK / d).mkdir(parents=True, exist_ok=True)
    for number, (steps, styles) in recipes().items():
        if names and number not in names and table[number]["group"] not in names:
            continue
        picture = moved(number, steps)
        try:
            new = tim2.Picture(encoded(number, steps, styles))
        except Exception as e:
            raise SystemExit(f"{number}: {type(e).__name__}: {e}")
        new.which = picture.which
        Image.fromarray(new.rgba()).save(WORK / f"en/{number}.png")
        jp, en = on_ground(picture.rgba()), on_ground(new.rgba())
        side = jp.width <= jp.height * 2
        pair = Image.new("RGB", (jp.width * 2 + 8, jp.height) if side else (jp.width, jp.height * 2 + 8), (255, 0, 255))
        pair.paste(jp, (0, 0))
        pair.paste(en, (jp.width + 8, 0) if side else (0, jp.height + 8))
        pair.save(WORK / f"pair/{number}.png")
        print(number, "ok")


def cells(number):
    found = original(number).cells
    print("\n".join(" ".join(map(str, r)) for r in found) if found else "no rectangles known: they are in the code")


def runs(flags, start):
    edges = np.flatnonzero(np.diff(np.concatenate([[0], flags.astype(int), [0]])))
    return " ".join(f"{start+a}-{start+b-1}" for a, b in zip(edges[::2], edges[1::2])) or "none"


def ink(number, x, y, w, h):
    """Lettering = what differs from the commonest colour of its own line."""
    area = original(number).rgba()[y:y + h, x:x + w].astype(int)
    ground = np.array([np.unique(line, axis=0, return_counts=True) for line in area], dtype=object)
    paper = np.array([colours[counts.argmax()] for colours, counts in ground]).astype(int)
    marks = np.abs(area - paper[:, None]).max(2) > 40
    print("rows", runs(marks.any(1), y))
    print("columns", runs(marks.any(0), x))


def spills(number, steps, styles):
    """Lettering that crosses the edge of the cell the game cuts out: its end is lost, or shows beside another word.
    A cell moved onto another one: the game draws pieces of the word there."""
    cells, bad = [c[:4] for c in moved(number, steps).cells], []
    for x, y, w, h in moves(steps).values():
        bad += [f"{number}: moved cell {[x, y, w, h]} covers cell {list(c)}" for c in sorted(set(cells))
                if c != (x, y, w, h) and x < c[0] + c[2] and c[0] < x + w and y < c[1] + c[3] and c[1] < y + h]
    for step in repeated([s for s in steps if "text" in s]):
        box = lettering(DEFAULT | styles.get(step.get("style", ""), {}) | step).getbbox()
        if not cells or not box:
            continue
        a, b, c, d = box[0] + step["box"][0], box[1] + step["box"][1], box[2] + step["box"][0], box[3] + step["box"][1]
        around = [(x, y, w, h) for x, y, w, h in cells if x <= (a + c) // 2 < x + w and y <= (b + d) // 2 < y + h]
        past = [max(x - a, y - b, c - x - w, d - y - h) for x, y, w, h in around]
        if past and min(past) > 0:
            bad.append(f"{number}: {step['text']!r} runs {min(past)} px out of its cell {list(around[past.index(min(past))])}")
    return bad


def check():
    table, found = rows(), recipes()
    bad = [f"{n} {r['files'].split()[0]} ({r['group']}): neither recipe nor reason to keep" for n, r in table.items() if n not in found and not r["keep"]]
    bad += [f"{n}: recipe without a row" for n in found if n not in table]
    drawn_here = {n: r for n, r in found.items() if "shot" not in r[0][0]}
    with ProcessPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
        bad += [b for some in pool.map(spills, drawn_here, *zip(*drawn_here.values()), chunksize=4) for b in some]
    print("\n".join(bad) or f"graphics OK: {len(found)} redrawn, {sum(bool(r['keep']) for r in table.values())} kept")
    return int(bool(bad))


if __name__ == "__main__":
    what, args = sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2:]
    if what == "make":
        make(args)
    elif what == "cells":
        cells(args[0])
    elif what == "ink":
        ink(args[0], *map(int, args[1:]))
    elif what in ("export", "check"):
        sys.exit(globals()[what]())
    else:
        sys.exit(__doc__)
