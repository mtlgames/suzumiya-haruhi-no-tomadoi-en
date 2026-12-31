"""Compose the English of the 1,253 long work-event captions (worktbl/worklist.bin, two lines) from their parts.

    python -X utf8 tools/worklong.py            check: which parts lack English, which captions don't fit
    python -X utf8 tools/worklong.py --todo     write the missing titles to docs/titles.tsv (JP<TAB>, English empty)
    python -X utf8 tools/worklong.py --write    write the captions into script/

A caption is `[conditions／]title`, then `入手タスク⇒task／task` or `次：conditions／title`. Titles come from the short
captions (work_short entries, translated in batches) and docs/titles.tsv, tasks from docs/names.tsv.
"""
import re
import sys

import batches

WORKLIST = batches.SCRIPT / "worktbl/worklist.bin.json"
TITLES = batches.ROOT / "docs/titles.tsv"
NAMES = batches.ROOT / "docs/names.tsv"
CONDITIONS = {"ハルヒ": "Haruhi", "みくる": "Mikuru", "長門": "Nagato", "古泉": "Koizumi", "連続": "again",
              "別作業": "new task", "作業時間外": "off hours", "平日": "weekday", "土曜": "Sat.", "日曜": "Sun.",
              "午前": "AM", "午後": "PM", "かなり": "a lot", "少し": "a bit", "４週間目": "week 4"}


SMALL = set("a an and as at but by for from in into nor of off on or out over per the to up via vs with".split())


def table(path):
    if not path.exists():
        return {}
    return dict(line.split("\t")[:2] for line in path.read_text(encoding="utf-8").splitlines() if "\t" in line)


def headline(title):
    """Title case, as the short captions have it (docs/style-reference.md)."""
    words = title.split(" ")
    for i, word in enumerate(words):
        inside = 0 < i < len(words)-1 and words[i-1][-1:] not in tuple(":.!?-")
        if not (inside and word in SMALL):
            words[i] = re.sub(r"(^[\"'(]*|[-/])(?!(?:san|kun|chan|sama|sensei|nyan)\b)([a-z])",
                              lambda m: m[1] + m[2].upper(), word)
    return " ".join(words)


def cut(text):
    """`conditions／title` -> ([conditions], title); a title may itself hold a ／."""
    head, slash, tail = text.strip("\u3000 ").partition("／")
    tags = head.split("・")
    return (tags, tail) if slash and all(t in CONDITIONS for t in tags) else ([], text.strip("\u3000 "))


def parts(jp):
    first, _, second = jp.partition("{br}")
    if second.startswith("入手タスク⇒"):
        return cut(first), "task", [t for t in second[len("入手タスク⇒"):].split("／") if t]
    if second.startswith("次："):
        return cut(first), "next", cut(second[len("次："):])
    if second:
        raise ValueError(f"unknown second line: {second}")
    return cut(first), None, None


def titled(tagged, titles):
    tags, title = tagged
    return (", ".join(CONDITIONS[t] for t in tags) + ": " if tags else "") + titles[title]


def main(argv):
    rows = batches.load(WORKLIST)[0]
    long = [e for e in rows if batches.layout.group(e) == "work_long"]
    short = {e["jp"].strip("\u3000 "): e["en"] for e in rows if batches.layout.group(e) == "work_short"}
    extra, names = table(TITLES), table(NAMES)
    # a title that starts with conditions cut() doesn't know keeps them as they are: "Haruhi, weekday, Tired: Title"
    split = {t: en.partition(": ") if "・" in t.partition("／")[0] and "／" in t else ("", "", en) for t, en in extra.items()}
    titles = {**{t: tags + colon + headline(en) for t, (tags, colon, en) in split.items()}, **short}
    wanted = {}
    for e in long:
        first, kind, second = parts(e["jp"])
        wanted[first[1]] = wanted.get(first[1], 0)
        if kind == "next":
            wanted[second[1]] = 0
        elif kind == "task" and (lost := [t for t in second if t not in names]):
            sys.exit(f"tasks missing from docs/names.tsv: {lost}")
    if "--todo" in argv:
        keep = {t: extra.get(t, "") for t in wanted if t not in short}
        TITLES.write_text("".join(f"{t}\t{en}\n" for t, en in keep.items()), encoding="utf-8", newline="\n")
        print(f"{TITLES}: {len(keep)} titles, {sum(not en for en in keep.values())} without English")
        return 0
    lost = [t for t in wanted if not titles.get(t)]
    print(f"{len(long)} captions, {len(wanted)} titles, {len(lost)} without English {lost[:5]}")
    if lost:
        return 1
    new, bad = {}, []
    for e in long:
        first, kind, second = parts(e["jp"])
        lines = [titled(first, titles)]
        if kind == "task":
            lines.append("Unlocks: " + (", ".join(names[t] for t in second) or "nothing"))
        elif kind == "next":
            lines.append("Next: " + titled(second, titles))
        en = "\\n".join(lines)
        new[batches.key_of(e)] = en
        bad += [f"{batches.key_of(e)}: {p}: {en!r}" for p in batches.layout.problems(e, en)]
    print(f"{len(bad)} problems\n" + "\n".join(bad[:60]))
    if not bad and "--write" in argv:
        batches.write(new, True)
    return int(bool(bad))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
