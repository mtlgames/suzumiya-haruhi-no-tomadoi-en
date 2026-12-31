"""Take the tutorial's emulator shots again after a rebuild: replays every run that gfx/tutorial/*.tsv takes a shot from.

    python -X utf8 tools/debug/retake.py --list            runs, their parents and frames
    python -X utf8 tools/debug/retake.py [RUN ...]         replay (default: all that are older than the DVD), parents first

A run is a folder work/qa/en/RUN. Its _run.lua, written by emu.py, holds everything the run was made with: route or warp,
shots, the state it started from. Then `python -X utf8 tools/tutorial.py` composes the pictures again."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "work/qa/en"
ISO = ROOT / "build/haruhi_en.iso"


def read(run):
    """What a run was made with; its first _run.lua is kept as retake.lua, for a replay writes a new one."""
    folder = RUNS / run
    kept = folder / "retake.lua"
    if not kept.exists():
        kept.write_text((folder / "_run.lua").read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    text = kept.read_text(encoding="utf-8")
    head = dict(re.findall(r"^(\w+) = (.*)$", text.split("\nL = {")[0], re.M))
    chunks = re.findall(r"^L\.safe\(function\(\) local f, e = \(loadstring or load\)\(\[(=+)\[\n(.*?)\]\1\], \"([^\"]*)\"", text, re.M | re.S)
    parent = re.search(r"work/qa/en/([^/]+)/", head.get("STATE_IN", ""))
    return {"head": head, "vars": [(name.removeprefix("=--var").strip(), body.removeprefix("return ")) for _, body, name in chunks if name.startswith("=--var")],
            "scripts": [(name[1:], body) for _, body, name in chunks if name.startswith("@")], "parent": parent and parent[1]}


def frames(spec):
    steps = re.findall(r"\{(\d+),", spec["head"].get("ROUTE_STEPS", ""))
    return sum(map(int, steps)) or int(spec["head"].get("FRAMES", 0))


def wanted():
    shots = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "gfx/tutorial").glob("*.tsv"))
    return sorted(set(re.findall(r"qa/en/([^/]+)/", shots)))


def replay(run, spec):
    folder, head = RUNS / run, spec["head"]
    args = [sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", str(ISO), "--out", str(folder), "--timeout", "3600"]
    if spec["parent"]:
        args += ["--state-in", str(RUNS / spec["parent"] / "end.p2s")]
    if "STATE_OUT" in head:
        args += ["--state-out", str(folder / "end.p2s")]
    if "ROUTE_STEPS" in head:
        route = folder / "retake.txt"
        route.write_text("".join(f"{n} {keys}\n" for n, keys in re.findall(r'\{(\d+),"([^"]*)"\}', head["ROUTE_STEPS"])), encoding="utf-8")
        args += ["--route", str(route)]
    elif "FRAMES" in head:
        args += ["--frames", head["FRAMES"]]
    if int(head.get("SHOT_EVERY", 0)):
        args += ["--shot-every", head["SHOT_EVERY"]]
    if head.get("SHOTS", "{}") != "{}":
        args += ["--shots", head["SHOTS"].strip("{}")]
    for name, value in spec["vars"]:
        args += ["--var", f"{name}={value}"]
    for name, body in spec["scripts"]:
        script = folder / f"retake_{name}"
        script.write_text(body, encoding="utf-8", newline="\n")
        args += ["--script", str(script)]
    begin = time.time()
    done = subprocess.run(args, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8")
    print(f"{run} rc={done.returncode} {time.time()-begin:.0f}s {done.stderr[-300:] if done.returncode else ''}", flush=True)
    return done.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="*")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--jobs", type=int, default=3)
    opts = parser.parse_args()
    specs, todo = {}, opts.runs or wanted()
    while todo:
        run = todo.pop()
        if run not in specs:
            specs[run] = read(run)
            if specs[run]["parent"]:
                todo.append(specs[run]["parent"])
    if opts.list:
        for run, spec in sorted(specs.items()):
            print(run, "<-", spec["parent"], frames(spec))
        print(len(specs), "runs", sum(map(frames, specs.values())), "frames")
        return 0
    built = ISO.stat().st_mtime
    left = {r: s for r, s in specs.items() if r in opts.runs or (RUNS / r / "log.txt").stat().st_mtime < built}
    failed = set()
    with ThreadPoolExecutor(opts.jobs) as pool:
        while left:
            ready = [r for r, s in left.items() if s["parent"] not in left]
            for run, code in zip(ready, pool.map(lambda r: 1 if specs[r]["parent"] in failed else replay(r, specs[r]), ready)):
                if code:
                    failed.add(run)
                del left[run]
    print("failed:", *sorted(failed) or ["none"])
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
