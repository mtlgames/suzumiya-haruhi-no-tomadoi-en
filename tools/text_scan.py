"""Survey every decompressed DVD leaf for text, including runs without terminators."""
import re
import struct

from extract import ELF, Disc, charsets, check_rom, melan, raw


def leaves(data, bank=()):
    data = raw(data)
    children = melan.unpack_bin(data)
    if children is None:
        yield bank, data
    else:
        for i, child in enumerate(children):
            yield from leaves(child, bank + (i,))


def patterns(fonts):
    names = set()
    for charset in fonts.values():
        for name in "キョン 涼宮 ハルヒ 朝比奈 みくる 長門 有希 古泉 一樹 鶴屋 谷口 国木田 朝倉".split():
            if set(name) <= set(charset):
                names.add(b"".join(struct.pack("<H", charset.index(c)) for c in name))
    return {
        "name": re.compile(b"|".join(map(re.escape, sorted(names)))),
        "kana": re.compile(rb"[\x58-\xfb]\0(?:[\x58-\xfb]\0){3,}"),
        "mixed": re.compile(rb"[\x58-\xfb]\0(?:[^\x00][\0-\x08]){2,12}\0\x80"),
    }


def survey(disc):
    fonts = charsets(disc)
    patterns_by_kind = patterns(fonts)
    for path in [ELF, *disc.files]:
        for bank, data in leaves(disc.read(path)):
            for kind, regex in patterns_by_kind.items():
                for m in regex.finditer(data):
                    yield path, bank, kind, m.start(), m.end()


if __name__ == "__main__":
    (iso,) = check_rom.check()
    with iso.open("rb") as dvd:
        for path, bank, kind, start, stop in survey(Disc(dvd)):
            print(path, ".".join(map(str, bank)) or "-", kind, start, stop, sep="\t")
