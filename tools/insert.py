"""Rebuild native text banks, including their pointer siblings and worktable UVs."""
from collections import defaultdict
import struct

import extract
import melan

SRPG_CAPACITY = 0xc000


def grow_srpg(elf):
    # Pool zero is allocated using this same size at 1b2a10 and passed
    # to the async reader at 1ba290. Above the cap it never finishes.
    pos = 0x1b2880 - extract.BASE
    if struct.unpack_from("<I", elf, pos) != (0x34038000,):
        raise ValueError("expected ori v1, zero, 0x8000")
    return elf[:pos] + struct.pack("<H", SRPG_CAPACITY) + elf[pos+2:]


def rewrite(data, changes, prefix=()):
    if prefix in changes:
        return changes[prefix]
    if not any(bank[:len(prefix)] == prefix for bank in changes):
        return data
    packed = data.startswith(melan.PACKED)
    parts = extract.parts(data)
    result = melan.pack_bin([rewrite(b, changes, prefix+(i,)) for i,b in enumerate(parts)])
    return melan.pack(result) if packed else result


def leaf(data, bank):
    for i in bank:
        data = extract.parts(data)[i]
    return data


def patch(data, rows, encoded):
    banks = defaultdict(list)
    for row in rows:
        banks[tuple(row["bank"])].append(row)
    changes = {}
    for bank, items in banks.items():
        old = leaf(data, bank)
        if "ptr" in items[0]:
            sibling = bank[:-1] + (items[0]["ptr"][0],)
            ptr = bytearray(leaf(data, sibling))
            pool = bytearray()
            for r in items:
                melan.WORD.pack_into(ptr, r["ptr"][1], len(pool))
                pos = r["offset"]
                pool.extend(encoded.get(r["id"], old[pos:pos+r["max"]]))
            last = items[-1]
            tail = old[last["offset"]+last["max"]:]
            if tail:
                if not tail.startswith(extract.MARK):
                    raise ValueError("unexpected bank trailer")
                melan.WORD.pack_into(ptr, 4*len(items), len(pool))
                pool.extend(extract.MARK)
                if "pc" in last and len(old)%16 == len(ptr)%16 == 0:
                    pool.extend(bytes(-len(pool)%16))
            extract.targets(pool, ptr, "pc" in last)
            changes[sibling] = bytes(ptr)
            changes[bank] = bytes(pool)
        else:
            result = bytearray(old)
            for r in items:
                if r["id"] not in encoded:
                    continue
                b = encoded[r["id"]]
                pos, size = r["offset"], r["max"]
                if len(b) > size:
                    raise ValueError(f'{r["id"]}: {len(b)} bytes > {size}')
                result[pos:pos+size] = b.ljust(size, b"\0")
                if r["box"] in ("rpg_name", "rpg_retro_name"):
                    # 0x1f06b0 expands 0x8008 by memcpy, using the u16 count
                    # immediately after the ten 24-byte slots of each variant.
                    base = (0x2dd1c0 if r["box"] == "rpg_name" else 0x2dd2d0) - extract.BASE
                    index = (pos-base)//24
                    length_at = base + 240 + 2*index
                    original, = struct.unpack_from("<H", old, length_at)
                    if old[pos+original*2:pos+original*2+2] != b"\0\x80":
                        raise ValueError(f"{r['id']}: broken RPG name length")
                    struct.pack_into("<H", result, length_at, len(b)//2-1)
                if "uv" in r:
                    uv = r["uv"]
                    sprites = extract.sprites(b[:-2], r["charset"] == "cs1")
                    result[uv:uv+len(sprites)] = sprites
                    if "length_at" in r:
                        result[r["length_at"]] = len(b)//2-1
            changes[bank] = bytes(result)
    output = rewrite(data, changes)
    if rows and rows[0]["id"].startswith(extract.ELF+":"):
        output = grow_srpg(output)
    if rows and "/srpg_sysdata.bin:" in rows[0]["id"] and len(output)>SRPG_CAPACITY:
        raise ValueError("SRPG system bank exceeds its allocation")
    return output


def fonts(path, data, atlas):
    if path in ("font/font.bin", "font/mgfont01b.fnt", "font/mgfont01g.fnt"):
        return melan.pack_bin([atlas.render(b, page=i) for i,b in enumerate(extract.parts(data))])
    if path == "worktbl/wtfont.bin":
        return rewrite(data, {(0,): atlas.render(leaf(data, (0,)), small=True)})
    if path == "minigame/rpg/bad.bin":
        return rewrite(data, {(4,0): atlas.render(leaf(data, (4,0)))})
    return data
