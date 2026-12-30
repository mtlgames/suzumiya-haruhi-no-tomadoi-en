"""Task names: docs/names.tsv is the one source for the work menus and the weekly results.

    names.py            check lengths and coverage
    names.py --write    also write them into script/
"""
import sys

import batches
import layout

GROUPS = ("work_menu", "result_name")


def table():
    rows = batches.read_tsv(batches.ROOT / "docs/names.tsv")
    names = dict(rows)
    if len(names) != len(rows):
        raise ValueError("a name is listed twice")
    return names


if __name__ == "__main__":
    names, bad, new = table(), [], {}
    for file in ("worktbl/workwin2.bin", "result/result_workname2.dat"):
        for e in batches.load(batches.SCRIPT / f"{file}.json")[0]:
            if layout.group(e) in GROUPS:
                en = names.get(e["jp"])
                if not en:
                    bad.append(f"{e['jp']}: no name")
                elif p := layout.problems(e, en):
                    bad.append(f"{e['jp']}: {p}")
                else:
                    new[batches.key_of(e)] = en
    print(f"{len(names)} names, {len(new)} entries, {len(set(bad))} problems")
    print("\n".join(sorted(set(bad))))
    if "--write" in sys.argv and not bad:
        batches.write(new, True)
    sys.exit(int(bool(bad)))
