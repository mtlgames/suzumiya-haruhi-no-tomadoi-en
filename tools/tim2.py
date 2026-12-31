"""TIM2 pictures as RGBA arrays and back. Sprite atlases (sprite/*.sgs, many UI banks) hold several palettes and a
companion part that says which rectangle uses which one: pass its records as rects."""
import struct

import numpy as np
from PIL import Image


def rects(blob):
    """[(x, y, w, h, palette)] of a companion part, None if the bytes are something else."""
    if len(blob) < 16:
        return None
    n, = struct.unpack_from("<I", blob)
    if not 0 < n < 4096 or not 0 <= len(blob) - 4 - 12*n < 16:
        return None
    return [struct.unpack_from("<5H", blob, 4 + 12*i) for i in range(n)]


def own_rects(data, start, header):
    """The same records in the picture's own extended header ("BUV", 0, u32 count, records), [] if it has none.
    Reversed: of two records on one place the first, normal state wins in Picture."""
    if header < 56 or data[start+48:start+52] != b"BUV\0":
        return []
    n, = struct.unpack_from("<H", data, start + 52)
    if start + 56 + 12*n > len(data) or 56 + 12*n > header:
        raise ValueError(f"{n} rectangles do not fit a header of {header} bytes")
    return [struct.unpack_from("<5H", data, start + 56 + 12*i) for i in range(n)][::-1]


class Picture:
    def __init__(self, data, rects=None):
        if data[:4] != b"TIM2":
            raise ValueError("not a TIM2")
        self.data, self.start = data, 16 if data[5] == 0 else 128
        _, self.clut_size, size, header, _ = struct.unpack_from("<IIIHH", data, self.start)
        _, _, self.clut_type, self.type, self.w, self.h = struct.unpack_from("<BBBBHH", data, self.start + 16)
        self.pixels = self.start + header
        self.clut = self.pixels + size
        if self.type not in (3, 4, 5) or self.type != 3 and self.clut_type & 7 != 3:
            raise ValueError(f"TIM2 type {self.type}, palette {self.clut_type:#x}")
        self.which = np.zeros((self.h, self.w), int)
        if self.type == 3:
            return
        n = 256 if self.type == 5 else 16
        k = np.arange(n)
        order = (k & ~24) | (k & 8) << 1 | (k & 16) >> 1 if self.type == 5 and not self.clut_type & 0x80 else k
        table = np.frombuffer(data, np.uint8, self.clut_size, self.clut).reshape(-1, n, 4)[:, order].astype(int)
        self.palettes = table.copy()
        self.palettes[:, :, 3] = np.minimum(255, table[:, :, 3]*2)
        self.cells = rects or own_rects(data, self.start, header)
        for x, y, w, h, c in self.cells:
            c *= 256//n//4 or 1  # palettes are numbered by GS blocks of 64 colours: a 16-colour one fills a quarter
            if c < len(self.palettes):
                self.which[y:y+h, x:x+w] = c

    def index(self):
        body = np.frombuffer(self.data, np.uint8, self.clut - self.pixels, self.pixels)
        if self.type == 4:
            body = np.stack([body & 15, body >> 4], 1).ravel()
        return body[:self.w*self.h].reshape(self.h, self.w).astype(int)

    def rgba(self):
        if self.type == 3:
            out = np.frombuffer(self.data, np.uint8, self.w*self.h*4, self.pixels).reshape(self.h, self.w, 4).astype(int)
            out[:, :, 3] = np.minimum(255, out[:, :, 3]*2)
        else:
            out = self.palettes[self.which, self.index()]
        return out.astype(np.uint8)

    def encode_all(self, new):
        """The TIM2 showing the RGBA array new with a palette made for it (one 256-colour palette, no part kept)."""
        if self.type != 5 or len(self.palettes) != 1 or new.shape != (self.h, self.w, 4):
            raise ValueError(f"type {self.type}, {len(self.palettes)} palettes, {new.shape}")
        half = new.astype(int).copy()
        half[:, :, 3] = (half[:, :, 3] + 1)//2
        half[half[:, :, 3] == 0] = 0
        packed = np.unique(half[half[:, :, 3] < 128] @ np.array([1 << 24, 1 << 16, 1 << 8, 1], np.int64))[:48]  # ten times faster than axis=0
        soft = packed[:, None] >> [24, 16, 8, 0] & 255
        whole = half[:, :, 3] == 128
        solid = Image.fromarray(half[whole][None, :, :3].astype(np.uint8)).quantize(256 - len(soft), Image.Quantize.MEDIANCUT,
                                                                                 dither=Image.Dither.NONE)
        colours = np.array(solid.getpalette(), int).reshape(-1, 3)
        colours = np.concatenate([colours, np.zeros((256 - len(soft) - len(colours), 3), int)])[:256 - len(soft)]
        table = np.concatenate([soft, np.column_stack([colours, np.full(len(colours), 128)])])
        index = np.zeros(half.shape[:2], int)
        index[whole] = np.asarray(solid)[0] + len(soft)
        if len(soft):
            index[~whole] = ((half[~whole][:, None] - soft[None])**2).sum(2).argmin(1)
        k = np.arange(256)
        order = (k & ~24) | (k & 8) << 1 | (k & 16) >> 1 if not self.clut_type & 0x80 else k
        stored = np.zeros((256, 4), np.uint8)
        stored[order] = table
        out = bytearray(self.data)
        out[self.pixels:self.pixels+index.size] = index.astype(np.uint8).tobytes()
        out[self.clut:self.clut+1024] = stored.tobytes()
        return bytes(out)

    def encode(self, new, boxes=(), stretched=()):
        """The TIM2 showing new; pixels that didn't change keep their bytes, the others take the nearest palette colour.

        boxes [x, y, w, h]: inside one, prefer the indices its old pixels used, so it holds in the palettes the game
        swaps in (a greyed-out button) and not only in the one matched here."""
        new = np.asarray(new).astype(int)
        old = self.rgba().astype(int)
        if new.shape != old.shape:
            raise ValueError(f"size {new.shape} instead of {old.shape}")
        changed = (new != old).any(2)
        out = bytearray(self.data)
        if self.type == 3:
            body = np.frombuffer(self.data, np.uint8, self.w*self.h*4, self.pixels).reshape(self.h, self.w, 4).copy()
            stored = new.copy()
            stored[:, :, 3] = (stored[:, :, 3] + 1)//2
            body[changed] = stored[changed]
            out[self.pixels:self.pixels+body.size] = body.tobytes()
            return bytes(out)
        index = self.index()
        before = index.copy()

        def nearest(here, c, allowed):
            want, back = np.unique(new[here], axis=0, return_inverse=True)
            a, b = (np.concatenate([p[:, :3]*(p[:, 3:]/255), p[:, 3:]*1.5], 1) for p in (want, self.palettes[c][allowed]))
            parts = [((part[:, None] - b[None])**2).sum(2) for part in np.array_split(a, len(a)//4096 + 1)]
            best = np.concatenate([p.argmin(1) for p in parts])
            error = np.concatenate([p.min(1) for p in parts])
            return allowed[best][back.ravel()], error[back.ravel()]

        for c in np.unique(self.which[changed]):
            here = changed & (self.which == c)
            index[here] = nearest(here, c, np.arange(len(self.palettes[c])))[0]
            for x, y, w, h in boxes:
                inside = np.zeros_like(here)
                inside[y:y+h, x:x+w] = here[y:y+h, x:x+w]
                if inside.any():
                    # rare indices are stray antialias steps that other palettes paint anything: leave them out
                    used, count = np.unique(before[y:y+h, x:x+w], return_counts=True)
                    # most used first: two indices alike here (both clear) may differ in another palette
                    found, error = nearest(inside, c, used[np.argsort(-count)][:(count >= count.sum()//100).sum()])
                    close = error < 60000  # half-opaque edges snap; a colour the box never had keeps the full-palette match
                    inside[inside] = close
                    index[inside] = found[close]
        # [x, y, w, h, column]: what still shows the stretched column takes its indices, not a look-alike
        for x, y, w, h, column in stretched:
            area = index[y:y+h, x:x+w]
            same = changed[y:y+h, x:x+w] & (new[y:y+h, x:x+w] == new[y:y+h, column:column+1]).all(2)
            area[same] = np.broadcast_to(before[y:y+h, column:column+1], area.shape)[same]
        flat = index.ravel().astype(np.uint8)
        if self.type == 4:
            flat = flat[::2] | flat[1::2] << 4
        out[self.pixels:self.pixels+len(flat)] = flat.tobytes()
        return bytes(out)
