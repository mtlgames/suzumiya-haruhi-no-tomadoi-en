"""Print script text compactly for reading: tools/show.py GLOB [GLOB ..] [--head N] [--en]

GLOB is relative to script/, e.g. "event/ev0000*". Lines are `speaker: text`; --head N keeps the first N lines per file.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("globs", nargs="+")
    p.add_argument("--head", type=int)
    p.add_argument("--en", action="store_true")
    a = p.parse_args()
    for g in a.globs:
        for f in sorted((ROOT / "script").glob(g)):
            rows = [r for r in json.loads(f.read_text(encoding="utf8")) if r["status"] != "data"]
            if not rows:
                continue
            print(f"== {f.name[:-5]} ({len(rows)})")
            for r in rows[:a.head]:
                print(f'{(r.get("speaker") or r["box"])[:9]}: {r["jp"].replace("{br}", "/")}' +
                      (f'\n    {r["en"]}' if a.en else ""))
