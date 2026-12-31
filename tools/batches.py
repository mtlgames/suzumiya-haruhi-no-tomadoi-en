"""Translation batches (docs/translator-brief.md): split untranslated text, check translator output, merge it back.

    python -X utf8 tools/batches.py split [--size 4500]   work/tl/bNNN.tsv, .ids and build/terms_bNNN.txt
    python -X utf8 tools/batches.py check [bNNN ...]      a batch's output; with no batch, `check.py --translated`
    python -X utf8 tools/batches.py merge bNNN ... [--overwrite]   check, then write the English into script/
    python -X utf8 tools/batches.py fix FILE [--dry] [--same]   id<TAB>English rows (b012:45 or a key): check, overwrite.
                                                          Copies of the line that had the same old English follow
    python -X utf8 tools/batches.py lint                  whole script: check, and every line has English
    python -X utf8 tools/batches.py pairs bNNN ... --out FILE   reviewer pairs file
    python -X utf8 tools/batches.py chapters              one story-pass file per chapter of docs/synopsis.md
    python -X utf8 tools/batches.py fit bNNN:LINE "text"  how one line is laid out, and every check on it
    python -X utf8 tools/batches.py find TEXT [N]         translated lines whose Japanese or English has TEXT
    python -X utf8 tools/batches.py terms                 frequent katakana terms missing from glossary.md
    python -X utf8 tools/batches.py state                 progress per batch

From the skill's assets/batches.py, reshaped for 2,600 small files: rows are numbered per batch, a line repeated
with the same speaker is translated once, and only the files a batch touches are loaded.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout
import marker

ROOT = Path(__file__).resolve().parents[1]
TL = ROOT / "work/tl"
SCRIPT = ROOT / "script"
GLOSSARY = ROOT / "glossary.md"
JAPANESE = re.compile(r"[぀-ヿ一-鿿！-｠]")
TOKEN = re.compile(r"\{[^}]*\}")
MAX_ENTRIES = 220
SPEAKERS = {"ID 47": "Haruhi", "ID 48": "Mikuru", "ID 49": "Nagato", "ID 4A": "Koizumi", "ID 4B": "Tsuruya-san",
            "ID 4C": "Kyon", "ID 4D": "Taniguchi", "ID 4E": "Asakura", "ID 4F": "Kunikida", "ID 50": "Sister",
            "ID 5A": "Kyon", "Computer Club President / King": "CRS President", "ID FE": "?", "ID FD": "?", "ID FB": "?"}
HONORIFICS = {"さん": "-san", "くん": "-kun", "君": "-kun", "ちゃん": "-chan", "先輩": "-senpai", "先生": "-sensei"}
NAMES = ("涼宮", "ハルヒ", "朝比奈", "みくる", "長門", "有希", "古泉", "鶴屋", "谷口", "国木田", "朝倉", "キョン")


# ---- entries ----
def key_of(entry):
    """event/ev010000.bin:1.0@000038 -> 010000@38; other files keep their extraction id."""
    m = re.fullmatch(r"event/ev(\d{6})\.bin:1\.0@0*([0-9a-f]+)", entry["id"])
    return f"{m[1]}@{m[2]}" if m else entry["id"]


def path_of(key):
    m = re.fullmatch(r"(\d{6})@[0-9a-f]+", key)
    return SCRIPT / (f"event/ev{m[1]}.bin.json" if m else key.split(":")[0] + ".json")


def load(path):
    rows = json.loads(path.read_text(encoding="utf-8"))
    return [r for r in rows if marker.in_scope(r)], rows


def files():
    return sorted(SCRIPT.rglob("*.json"))


def index(keys=None):
    """{key: entry}; with keys, only the files those live in."""
    paths = files() if keys is None else sorted({path_of(k) for k in keys})
    return {key_of(e): e for p in paths if p.exists() for e in load(p)[0]}


def speaker(entry):
    s = entry.get("speaker") or ""
    n = entry["id"][8:11]
    if s == "Kyon" and n == "015":
        return "Hero"  # the love game's protagonist
    if s == "Narration" and n in ("010", "019"):
        return "Kyon"
    if s == "Demon Lord" and n in ("720", "900"):
        return "elder Asahina-san"  # both use the same portrait id
    return SPEAKERS.get(s, s)


def source(entry):
    """The Japanese a translator reads: wraps inside a sentence are dropped, layout spaces collapsed."""
    keep = layout.group(entry) in ("retro_text", "work_long", "tutorial", "srpg_menu", "srpg_help")
    jp = entry["jp"].replace("{br}", " / " if keep else "")
    return re.sub("\u3000+", " ", jp).strip()


def same(entry):
    """Entries with one value share a translation: a repeated line of one speaker, or a repeated table entry.
    Short event lines ("え？") depend on what came before, so each file translates its own."""
    group = layout.group(entry)
    if entry["id"].startswith("event/") and len(entry["jp"]) < 12 and re.search(r"[ぁ-んァ-ヶ一-龥]", entry["jp"]):
        return key_of(entry)
    return group, speaker(entry), entry["jp"]


# ---- checks ----
def kind(c):
    return "h" if "぀" <= c <= "ゟ" else "k" if "゠" <= c <= "ヿ" else "j" if "一" <= c <= "鿿" or c == "々" else "o"


def has_term(jp, term):
    for m in re.finditer(re.escape(term), jp):
        a, b = m.start(), m.end()
        if (a == 0 or kind(jp[a-1]) != kind(term[0])) and (b == len(jp) or kind(jp[b]) != kind(term[-1])):
            return True
    return False


def glossary():
    """[(JP forms, EN forms, avoid, everywhere)]. Terms under "## UI terms" bind menus only: 作業 or 覚悟 is an
    ordinary word in dialogue."""
    rows, ui = [], False
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            ui = line.startswith("## UI terms")
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) >= 2 and cells[0] not in ("JP", "") and not set(cells[0]) <= set("-: "):
            avoid = [x.strip() for x in cells[4].split("/") if x.strip() not in ("", "-")] if len(cells) > 4 else []
            rows.append(([x.strip() for x in cells[0].split(" / ")], [x.strip() for x in cells[1].split(" / ")], avoid, not ui))
    return rows


def problems(entry, en, terms):
    jp = entry["jp"]
    event = entry["id"].startswith("event/") or layout.is_vwf(entry)
    if not en.strip():
        return ["empty English"]
    out = []
    if JAPANESE.search(en):
        out.append("Japanese left in the English")
    allowed = "♪" if layout.is_vwf(entry) else ""
    if bad := sorted({c for c in TOKEN.sub("", en) if not (" " <= c <= "~" or c in allowed) and not JAPANESE.match(c)}):
        out.append(f"characters with no glyph {bad}")
    if Counter(TOKEN.findall(jp.replace("{br}", ""))) != Counter(TOKEN.findall(en)):
        out.append("control codes differ (copy {target}; write \\n for a forced break)")
    if en != en.strip(" ") or "  " in en.strip():
        out.append("stray spaces")
    flat = " ".join(en.replace("\\n", " ").split())
    low = flat.lower()
    for jps, ens, avoid, everywhere in terms:
        if event and not everywhere:
            continue
        hit = any(has_term(jp.replace("{br}", ""), j) for j in jps)
        # work_long is composed by worklong.py: its titles are cut to one line and its lists of moods summed up
        if hit and layout.group(entry) != "work_long" and not any(e.lower() in low for e in ens):
            out.append(f"glossary: {jps[0]} -> {' / '.join(ens)}")
        if hit:
            out += [f"glossary Avoid: {a}" for a in avoid if re.search(rf"\b{re.escape(a)}\b", flat)]
    plain = jp.replace("{br}", "")
    for j, e in HONORIFICS.items():
        if any(n+j in plain for n in NAMES) and e not in low:
            out.append(f"honorific {j} -> {e}")
    return out + layout.problems(entry, en)


# ---- batches ----
def existing():
    return sorted(TL.glob("b[0-9][0-9][0-9].tsv"))


def read_tsv(path):
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def ids(batch):
    return (TL / f"{batch}.ids").read_text(encoding="utf-8").split()


def split(size):
    """Files whose stories belong together stay in order. Lines another batch (or the script) covers are shown as
    `-` context rows when they sit inside a scene."""
    TL.mkdir(parents=True, exist_ok=True)
    seen, taken = {}, {k for p in existing() for k in ids(p.stem)}
    batches, cur, chars, last = [], [], 0, None

    def close():
        nonlocal cur, chars
        if any(n for n, _ in cur):
            batches.append(cur)
        cur, chars = [], 0

    for path in files():
        rows, _ = load(path)
        if not rows:
            continue
        name = path.relative_to(SCRIPT).as_posix()
        area = re.sub(r"event/ev(\d\d).*", r"\1", name) if name.startswith("event/") else name.split("/")[0]
        if area != last:
            close()
            last = area
        block = []
        for e in rows:
            k = same(e)
            new = (k not in seen and not e["en"] and key_of(e) not in taken
                   and layout.group(e) != "work_long")  # composed by worklong.py
            seen.setdefault(k, key_of(e))
            block.append((new, e))
        if not any(n for n, _ in block):
            continue
        need = sum(len(e["jp"]) for n, e in block if n)
        if cur and chars + need > size:
            close()
        for new, e in block:
            if not new and not name.startswith("event/"):
                continue
            if new and (chars > size or sum(n for n, _ in cur) >= MAX_ENTRIES):
                close()
            cur.append((new, e))
            chars += len(e["jp"]) if new else 0
    close()
    terms = glossary()
    number = max((int(p.stem[1:]) for p in existing()), default=0)
    for batch in batches:
        number += 1
        name = f"b{number:03}"
        out, keys, scene, who, n = [], [], None, None, 0
        for new, e in batch:
            here = key_of(e).split("@")[0]
            if here != scene:
                out.append(f"# {here}")
                scene, who = here, None
            box = layout.group(e)
            most, lines, unit = layout.limits(e)
            room = f"{round(most*lines*(0.9 if lines > 1 else 1)/(7.2 if unit == 'px' else 1))}"
            says = speaker(e)
            if new:
                n += 1
                keys.append(key_of(e))
                tag = f"{box}" if box not in ("dialogue", "bubble") else ""
                out.append(f"{n}\t{says}\t{tag}\t{room}\t{source(e)}")
            else:
                out.append(f"-\t{says}\t\t\t{source(e)[:24]}" + (f" = {e['en'][:60]}" if e["en"] else ""))
        (TL / f"{name}.tsv").write_text("\n".join(out)+"\n", encoding="utf-8", newline="\n")
        (TL / f"{name}.ids").write_text("\n".join(keys)+"\n", encoding="utf-8", newline="\n")
        text = " ".join(e["jp"].replace("{br}", "") for _, e in batch)
        used = [f"{j}\t{' / '.join(ens)}" for jps, ens, _, _ in terms for j in jps if has_term(text, j)]
        (ROOT / f"build/terms_{name}.txt").write_text("\n".join(used)+"\n", encoding="utf-8", newline="\n")
    print(f"{len(batches)} new batches, {sum(n for b in batches for n, _ in b)} lines")


def read_out(batch):
    path = TL / f"{batch}.out.tsv"
    return [(r[0], "\t".join(r[1:])) for r in read_tsv(path) if not r[0].startswith("#")] if path.exists() else []


def check_batch(batch, entries, terms):
    keys, rows, bad = ids(batch), read_out(batch), []
    got = [r[0] for r in rows]
    want = [str(i+1) for i in range(len(keys))]
    if got != want:
        miss = [w for w in want if w not in got]
        bad.append(f"row numbers differ: missing {miss[:12]} extra {[g for g in got if g not in want][:8]} "
                   f"repeated {[g for g, c in Counter(got).items() if c > 1][:8]}")
    good = {}
    for n, en in rows:
        if n.isdigit() and 0 < int(n) <= len(keys):
            k = keys[int(n)-1]
            bad += [f"{n}: {p}: {en!r}" for p in problems(entries[k], en, terms)]
            good[k] = en
    return bad, good


def write(new, overwrite):
    """Write {key: English}, then give every copy of the line the same English unless it already has its own."""
    shared, before = {}, {}
    for k, e in index(new).items():
        if k in new:
            shared[same(e)] = new[k]
            before[same(e)] = e["en"]
    changed = 0
    for path in files():
        scoped, rows = load(path)
        dirty = False
        for e in scoped:
            k = key_of(e)
            en = new.get(k)
            if en is None and same(e) in shared and (not e["en"] or overwrite and e["en"] == before[same(e)]):
                en = shared[same(e)]
            if en is None or en == e["en"]:
                continue
            if e["en"] and not overwrite:
                sys.exit(f"{k} would lose {e['en']!r}: pass --overwrite if that is meant")
            e["en"], e["status"], dirty = en, "done", True
            changed += 1
        if dirty:
            path.write_text(json.dumps(rows, ensure_ascii=False, indent=1)+"\n", encoding="utf-8", newline="\n")
    print(f"merged: {changed} entries changed")


def resolve(name):
    """b012:45 -> the entry's key."""
    m = re.fullmatch(r"(b\d{3}):(\d+)", name)
    return ids(m[1])[int(m[2])-1] if m else name


def check_all():
    entries, terms = index(), glossary()
    bad = [f"{k}: {p}: {e['en']!r}" for k, e in entries.items() if e["en"] for p in problems(e, e["en"], terms)]
    todo = [k for k, e in entries.items() if not e["en"]]
    if todo:
        bad.append(f"{len(todo)} entries have no English: {todo[:8]}")
    print(f"{len(entries)} entries, {len(todo)} without English, {len(bad)} problems")
    print("\n".join(bad[:120]))
    return int(bool(bad))


def pairs(names, out):
    text = []
    for b in names:
        keys = ids(b)
        entries, new = index(keys), dict(read_out(b))
        n = 0
        for line in (TL / f"{b}.tsv").read_text(encoding="utf-8").splitlines():
            cells = line.split("\t")
            if len(cells) < 5:
                text.append(line)
            elif cells[0] == "-":
                text.append(f"   ({cells[1]}: {cells[4]})")
            else:
                n += 1
                en = entries[keys[n-1]]["en"] or new.get(cells[0], "")
                text.append(f"{b}:{cells[0]} {cells[1]} {cells[2]}| {cells[4]}\n   {en}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + f"\n## END - {len(text)} rows\n", encoding="utf-8", newline="\n")
    print(f"{out}: {len(text)} rows")


def story():
    """[(chapter, [paths])] from docs/synopsis.md: `scripts:` globs under each ## heading."""
    out, heading = [], None
    for line in (ROOT / "docs/synopsis.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
        elif heading and line.startswith("scripts:"):
            out.append((heading, [p for g in line.split(":", 1)[1].split() for p in sorted(SCRIPT.glob(g)) if p.is_file()]))
    return out


def chapters():
    """Story files, cut near 60 KB so one review holds one file. Repeated lines appear in the first scene only."""
    folder = ROOT / "work/qa/story/chapters"
    folder.mkdir(parents=True, exist_ok=True)
    written, placed, shown = set(), set(), set()
    for n, (name, paths) in enumerate(story(), 1):
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
        pieces, cur = [], []
        for path in paths:
            placed.add(path)
            rows, _ = load(path)
            block = []
            for e in rows:
                if same(e) not in shown:
                    shown.add(same(e))
                    block.append(f"{key_of(e)} | {speaker(e)} | {source(e)}\n   {e['en']}")
            if block:
                cur.append(f"## {path.name[:-5]}\n" + "\n".join(block))
            if sum(len(c.encode()) for c in cur) > 60000:
                pieces.append(cur)
                cur = []
        if cur:
            pieces.append(cur)
        for i, piece in enumerate(pieces):
            path = folder / f"{n:02}_{slug}_{i+1:02}.txt"
            path.write_text("\n".join(piece)+"\n## END\n", encoding="utf-8", newline="\n")
            written.add(path)
    for old in set(folder.glob("*.txt")) - written:
        old.unlink()
    lost = [p.name for p in files() if p not in placed and load(p)[0]]
    print(f"{len(written)} chapter files" + (f"; in no chapter: {len(lost)} files {lost[:8]}" if lost else ""))
    return int(bool(lost))


def fit(name, text):
    key = resolve(name)
    entry = index([key])[key]
    most, lines, unit = layout.limits(entry)
    print(f"{layout.group(entry)}: {lines} line(s) of {most} {unit}")
    for line in layout.wrap(entry, text):
        print(f"{layout.size(line, unit):5}  {line}")
    bad = problems(entry, text, glossary())
    print("; ".join(bad) or "OK")
    return int(bool(bad))


def find(text, most=12):
    n = 0
    for k, e in index().items():
        if e["en"] and (text in e["jp"].replace("{br}", "") or text.lower() in e["en"].lower()):
            print(f"{k} {speaker(e)} | {source(e)}\n   {e['en']}")
            n += 1
            if n == most:
                break
    return 0


def terms():
    known = {j for jps, *_ in glossary() for j in jps}
    seen = defaultdict(set)
    for p in files():
        for e in load(p)[0]:
            if layout.group(e) not in ("credits", "mg_credits"):
                for t in re.findall(r"[ァ-ヺ][ァ-ヺー・]{3,}|“([^”]{2,14})”", e["jp"].replace("{br}", "")):
                    pass
                for m in re.finditer(r"[ァ-ヺ][ァ-ヺー・]{3,}|“[^”]{2,14}”", e["jp"].replace("{br}", "")):
                    if m[0].strip("“”") not in known:
                        seen[m[0]].add(p.stem)
    for t, where in sorted(seen.items(), key=lambda x: -len(x[1]))[:160]:
        print(f"{t}\t{len(where)}")
    return 0


def state():
    done = Counter()
    line = []
    for p in existing():
        b = p.stem
        want, got = len(ids(b)), len(read_out(b))
        s = "merged" if (TL / f"{b}.merged").exists() else "out" if got >= want else f"{got}/{want}" if got else "todo"
        done[s if s in ("merged", "out", "todo") else "part"] += 1
        if s != "merged":
            line.append(f"{b}:{s}")
    print(dict(done), " ".join(line)[:1500])
    return 0


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd, args = argv[0], argv[1:]
    if cmd == "split":
        return split(int(args[1]) if args[:1] == ["--size"] else 4500)
    if cmd == "check" and not args:  # phase 6's check in docs/status.json, which may not be edited: the whole gate
        return subprocess.call([sys.executable, "-X", "utf8", "tools/check.py", "--translated"], cwd=ROOT)
    if cmd == "lint":
        return check_all()
    if cmd == "fit":
        return fit(args[0], " ".join(args[1:]))
    if cmd == "find":
        return find(args[0], int(args[1]) if len(args) > 1 else 12)
    if cmd == "pairs":
        i = args.index("--out")
        return pairs(args[:i] + args[i+2:], ROOT / args[i+1])
    if cmd in ("chapters", "terms", "state"):
        return globals()[cmd]()
    if cmd == "fix":
        rows = {resolve(r[0]): "\t".join(r[1:]) for r in read_tsv(ROOT / args[0])}
        entries, gl = index(rows), glossary()
        bad = [f"{k}: {p}: {en!r}" for k, en in rows.items()
               for p in (problems(entries[k], en, gl) if k in entries else ["unknown id"])]
        print(f"{args[0]}: " + ("OK" if not bad else f"{len(bad)} problems\n  " + "\n  ".join(bad)))
        if not bad and "--dry" not in args:
            write(rows, True)
        return int(bool(bad))
    if cmd not in ("check", "merge"):
        sys.exit(__doc__)
    names = [a for a in args if not a.startswith("--")]
    entries, gl, failed, ready = index([k for b in names for k in ids(b)]), glossary(), 0, {}
    for b in names:
        bad, rows = check_batch(b, entries, gl)
        failed += bool(bad)
        print(f"{b}: " + ("OK" if not bad else f"{len(bad)} problems\n  " + "\n  ".join(bad[:60])))
        if not bad:
            ready.update(rows)
    if cmd == "merge" and ready:
        write(ready, "--overwrite" in args)
        for b in names:
            if not check_batch(b, entries, gl)[0]:
                (TL / f"{b}.merged").touch()
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
