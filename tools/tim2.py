"""TIM2 pictures as RGBA arrays and back. Sprite atlases (sprite/*.sgs, many UI banks) hold several palettes and a
companion part that says which rectangle uses which one: pass its records as rects."""
import struct

import numpy as np


def rects(blob):
    """[(x, y, w, h, palette)] of a companion part, None if the bytes are something else."""
    if len(blob) < 16:
        return None
    n, = struct.unpack_from("<I", blob)
    if not 0 < n < 4096 or not 0 <= len(blob) - 4 - 12*n < 16:
        return None
    return [struct.unpack_from("<5H", blob, 4 + 12*i) for i in range(n)]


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
        for x, y, w, h, c in rects or []:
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

    def encode(self, new):
        """The TIM2 showing new; pixels that didn't change keep their bytes, the others take the nearest palette colour."""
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
        for c in np.unique(self.which[changed]):
            here = changed & (self.which == c)
            want, back = np.unique(new[here], axis=0, return_inverse=True)
            a, b = (np.concatenate([p[:, :3]*(p[:, 3:]/255), p[:, 3:]*1.5], 1) for p in (want, self.palettes[c]))
            best = np.concatenate([((part[:, None] - b[None])**2).sum(2).argmin(1)
                                   for part in np.array_split(a, len(a)//4096 + 1)])
            index[here] = best[back.ravel()]
        flat = index.ravel().astype(np.uint8)
        if self.type == 4:
            flat = flat[::2] | flat[1::2] << 4
        out[self.pixels:self.pixels+len(flat)] = flat.tobytes()
        return bytes(out)
