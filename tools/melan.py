"""DFI, BIN and Packed readers/writers for MELAN.IDX + MELAN.IMG."""
from dataclasses import dataclass
from struct import Struct
from typing import BinaryIO
import zlib

SECTOR = 2048
HEADER = b"DFI\0\x00\x01" + bytes(10)
RECORD = Struct("<HHIII")
WORD = Struct("<I")
PAIR = Struct("<II")
PACKED = b"Packed\0\0"


@dataclass(frozen=True)
class Entry:
    path: str  # relative to root (""), slash-separated
    sector: int
    size: int | None  # None = directory, 0 = empty file


def read_index(data: bytes) -> list[Entry]:
    """Read the preorder tree. The root name starts immediately after the records."""
    if not data.startswith(HEADER) or len(data) < 32:
        raise ValueError("bad DFI header")
    pool = 16 + WORD.unpack_from(data, 20)[0]
    if not 32 <= pool < len(data) or pool % 16:
        raise ValueError("bad DFI string pool")
    entries = []

    def walk(pos, end, parent):
        while pos < end:
            kind, delta, rel, sector, size = RECORD.unpack_from(data, pos)
            stop = pos + 16 * delta if delta else end
            if stop > end or pos + rel < pool or kind not in (0, 1):
                raise ValueError(f"bad DFI record at {pos:#x}")
            name = data[pos + rel:data.index(0, pos + rel)].decode("ascii")
            if pos == 16:
                if name != "/" or not kind or delta:
                    raise ValueError("bad DFI root")
                path = ""
            else:
                path = f"{parent}/{name}" if parent else name
            entries.append(Entry(path, sector, None if kind else size))
            if kind:
                walk(pos + 16, stop, path)
            elif stop != pos + 16:
                raise ValueError(f"{path}: file has children")
            pos = stop

    walk(16, pool, "")
    return entries


def write_index(entries: list[Entry]) -> bytes:
    """Recalculate siblings, name pointers and all sectors from the new sizes."""
    table = bytearray(HEADER) + bytearray(16 * len(entries))
    names = bytearray()
    previous = {}
    sector = 0
    for i, entry in enumerate(entries):
        parent, _, name = entry.path.rpartition("/")
        pos = 16 + 16 * i
        if i:
            if parent in previous:
                sibling = previous[parent]
                table[sibling + 2:sibling + 4] = ((pos - sibling) // 16).to_bytes(2, "little")
            previous[parent] = pos
        size = entry.size or 0
        RECORD.pack_into(table, pos, entry.size is None, 0, len(table) + len(names) - pos, sector, size)
        names.extend((name or "/").encode("ascii") + b"\0")
        sector += (size + SECTOR - 1) // SECTOR
    return bytes(table + names + bytes(-len(names) % 16))


def unpack(data: bytes) -> bytes:
    if not data.startswith(PACKED) or len(data) < 16:
        raise ValueError("bad Packed header")
    compressed, size = PAIR.unpack_from(data, 8)
    if compressed != len(data) - 16:
        raise ValueError("wrong Packed payload length")
    raw = zlib.decompress(data[16:])
    if len(raw) != size:
        raise ValueError("wrong Packed uncompressed length")
    return raw


def pack(raw: bytes, level: int = 9) -> bytes:
    payload = zlib.compress(raw, level)
    return PACKED + PAIR.pack(len(payload), len(raw)) + payload


def unpack_bin(data: bytes) -> list[bytes] | None:
    """BIN has no magic. Require a contiguous, 16-byte-aligned layout to recognize it."""
    if len(data) < 16 or len(data) % 16:
        return None
    count, = WORD.unpack_from(data)
    end = 4 + 8 * count
    if not count or end > len(data):
        return None
    parts = []
    for offset, size in PAIR.iter_unpack(data[4:end]):
        if offset != (end + 15) & ~15 or offset + size > len(data):
            return None
        end = offset + size
        parts.append(data[offset:end])
    return parts if (end + 15) & ~15 == len(data) else None


def pack_bin(parts: list[bytes]) -> bytes:
    data = bytearray((4 + 8 * len(parts) + 15) & ~15)
    WORD.pack_into(data, 0, len(parts))
    for i, part in enumerate(parts):
        PAIR.pack_into(data, 4 + 8 * i, len(data), len(part))
        data.extend(part)
        data.extend(bytes(-len(part) % 16))
    return bytes(data)


@dataclass
class Counts:
    files: int = 0
    bins: int = 0
    packed: int = 0


def rebuild_member(data: bytes, counts: Counts, level: int = 9) -> bytes:
    if data.startswith(PACKED):
        counts.packed += 1
        return pack(rebuild_member(unpack(data), counts), level)
    parts = unpack_bin(data)
    if parts is None:
        return data
    counts.bins += 1
    return pack_bin([rebuild_member(part, counts) for part in parts])


def repack(index: bytes, source: BinaryIO, dest: BinaryIO, edit=None) -> tuple[bytes, Counts]:
    """Stream the IMG in index order, generating fresh padding and a new IDX."""
    counts = Counts()
    entries = []
    for entry in read_index(index):
        if entry.size is None:
            entries.append(entry)
            continue
        source.seek(entry.sector * SECTOR)
        data = source.read(entry.size)
        if len(data) != entry.size:
            raise ValueError(f"{entry.path}: short IMG read")
        # 78 DA covers levels 7-9. Only this outer stream needs level 8.
        if edit:
            rebuilt = edit(entry.path, data)
        else:
            level = 8 if entry.path == "worktbl/wtmain.bin" else 9
            rebuilt = rebuild_member(data, counts, level)
            if rebuilt != data:
                raise ValueError(f"{entry.path}: member did not roundtrip")
        entries.append(Entry(entry.path, dest.tell() // SECTOR, len(rebuilt)))
        dest.write(rebuilt)
        dest.write(bytes(-len(rebuilt) % SECTOR))
        counts.files += 1
    return write_index(entries), counts
