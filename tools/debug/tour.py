"""Cold-boot marker routes. Each named route owns work/qa/marker/<name>/."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
MINI = "520 start 120 start 180 circle*30/55"
# Branch from a state made on this same build. These use --route-str rather
# than warp.lua's input queue. Use *count/gap for a sequence of taps.
BRANCHES = {
    "combat": ("grid", "start 90 circle*25 90 cross cross 70 circle 100 down 70 circle 100", 100),
    "unit": ("combat", "cross 100 up 100 up 100 circle 100 cross 100 circle 100", 60),
    "yuki": ("combat", "cross 90 right 100 circle 160 down 100 circle 200", 60),
    "menu": ("yuki", "cross 100 up circle 160 up*4 100 circle 250 circle 180 circle 200", 80),
    "duel": ("menu", "up 100 circle 100 circle 100 circle 200 circle*7 1900", 60),
    # Stop tapping before the animation begins. Another tap skips the .btl lines.
    "showdown": ("menu", "up 100 circle 100 circle 100 circle 200 circle*3/70 circle 2758", 80),
    "cal": ("schedule", "circle*20/34 86 down 38 circle 48", 50),
    "plan": ("cal", "down circle down circle down right circle down circle down right circle down down circle 240 up circle 300", 100),
    "phone": ("plan", "cross 40 up*2 circle 70 right*3 circle 100 down*4 circle 150 up circle 180 circle*6", 100),
    "week": ("phone", "circle 100 down*2 circle 140 up 100 circle 300 circle*35", 100),
    "fri": ("week", "circle 60 down*4 90 circle 100 right 100 circle 160 down*2 100 circle 120 up 80 circle 200 circle*48", 120),
    "talk": ("fri", "circle 60 circle 70 circle*65 420", 180),
    "bio": ("week", "circle 60 down*4 90 circle 100 right 100 circle 160 down*2 100 circle 120 up 80 circle 898", 100),
    "venue": ("week", "circle 60 down*4 90 circle 100 right 100 circle 160 down*2 100 circle 120 up 80 circle 898", 100),
}


def buttons(text):
    steps = []
    for token in text.split():
        if token.isdigit():
            steps.append(f"{token} -")
        else:
            keys, _, delay = token.partition("/")
            name, _, count = keys.partition("*")
            steps.extend([f"6 {name};{delay or 42} -"]*int(count or 1))
    return ";".join(steps)


ROUTES = {
    "rpg": ("mg_rpg_good", 3300, MINI),
    "retro": ("mg_rpg_bad", 3000, MINI),
    "srpg": ("mg_srpg_good", 3500, MINI),
    "board": ("mg_board_good", 2950, MINI),
    "card": ("mg_card_good", 2800, MINI),
    "love": ("mg_lslg_good", 3400, MINI),
    "work": ("worktable", 2300, "440 circle*19/56"),
    "result": ("weekly_result", 1850, "500 circle*11/60"),
    "choice": ("ev_001100", 1600, ""),
    "places": ("ev_020240", 2600, "720 circle*8/85"),
    "intro": ("mg_pslg_good_haruhi", 3200, "600 start 320 circle*12/80"),
    "opening": ("mg_srpg_good", 2600, "600 start"),
    "battle": ("mg_rpg_good", 5500, "580 start 480 start*3/250 circle*60/40"),
    "profile": ("mg_lslg_good", 5300, "520 start 120 start 320 circle 850 up 70 circle 160 up 80 circle*40/55"),
    "rpgfight": ("mg_rpg_good", 9900, "520 start 120 start 180 circle*230/28"),
    "retrofight": ("mg_rpg_bad", 9400, "520 start 120 start 180 circle*230/28"),
    "srpgtrace": ("mg_srpg_good", 1100, ""),
    "field": ("ev_020240", 4800, "460 circle*50/60"),
    "help": ("mg_card_good", 3200, "600 start 380 left 80 circle 320 circle*8/100"),
    "seed": ("worktable", 2600, "440 circle*2/90 left*4/30 up*3/25 circle 120 circle 180 triangle"),
    "task": ("worktable", 2700, "440 circle*2/90 220 right*4/1 120 circle 200 circle 180 down 120 circle 120"),
    "tasklist": ("worktable", 2800, "440 circle*2/90 220 right*4/1 120 circle 180 down 80 circle 190 triangle 220 circle 200 down"),
    "events": ("worktable", 2900, "440 circle*2/90 220 right*4/1 120 circle 200 circle 180 triangle 200 circle 200 down 120 circle"),
    "boardplay": ("mg_board_good", 4500, "520 start 120 start 180 circle*10/55 270 down 90 circle 320 circle*18/55"),
    "introtext": ("ev_prologue", 3200, "420 circle 100 circle 100 circle"),
    "voice": ("ev_000140", 3900, "450 circle*10/146"),
    "voiceover": ("ev_000140", 2750, "450 circle*23/60"),
    "prologue": ("ev_000010", 3150, ""),
    "roll": ("mg_lslg_good", 3000, "520 start 120 start 320 circle"),
    "summary": ("weekly_result", 1200, "500 circle"),
    "memo": ("worktable", 1950, "440 circle*2/90 220 right*4/1"),
    "catalog": ("worktable", 1950, "440 circle*2/90 220 right*4/1"),
    "assign": ("worktable", 2700, "440 circle*2/90 220 up right*2/1 120 circle 180 down 150 circle 220 circle"),
    "stats": ("weekly_result", 2350, "580 circle 100 circle 120 right 100 circle 120 down 120 circle"),
    "strategy": ("mg_srpg_good", 10500, MINI+" start 150 circle*60/30 start 160 circle*60/30"),
    "grid": ("mg_srpg_good", 7500, MINI+" start 150 circle*60/30 400 cross 100 cross 100 circle 160 down 80 circle"),
    "schedule": ("mg_lslg_good", 9450, "520 start 120 start 320 circle 850 up 70 circle 160 up 80 circle*170/28"),
    "details": ("worktable", 2650, "440 circle*2/90 220 right*4/1 120 circle 180 down 80 circle 180 square 200 down"),
    "date": ("mg_lslg_good", 10500, "520 start 120 start 320 circle 850 up 70 circle 160 up 80 circle*210/28"),
    "paneltest": ("panel", 1500, "600 circle 180 circle"),
    "savefile": ("save", 1800, "120 circle 120 left 30 circle 300 circle 120"),
    "map": ("mg_srpg_good", 5900, "600 start 520 start 900 start 450 start 120 circle*25/50"),
    "week1": ("worktable", 2600, "440 circle*6/70 down 80 circle*6/90"),
    "dialogue": ("ev_haruhi_work", 1300, "450 circle 140 circle"),
    "bubble": ("ev_weekend", 1100, ""),
    "narration": ("ev_climax", 1500, ""),
    "save": ("save", 1400, "510 circle"),
    "options": ("options", 1100, ""),
    "credits": ("staffroll", 2000, ""),
    "eye": ("eyecatch", 1100, ""),
    "panel": ("panel", 1650, "470 circle 180 circle"),
}


def run(name, scene, frames, after, iso, out, interval=100, extra=()):
    dest = out / name
    args = [sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", iso,
            "--out", str(dest), "--frames", str(frames), "--script", "tools/debug/warp.lua",
            "--var", f"SCENE='{scene}'", "--var", "FAST=1", "--var", f"AFTER='{after}'",
            "--shots", ",".join(map(str, range(600, frames+1, interval))), *extra]
    if scene.startswith("@"):
        state = out / scene[1:] / "end.p2s"
        if state.stat().st_mtime < Path(iso).stat().st_mtime:
            raise ValueError(f"{state}: regenerate from cold boot after rebuilding")
        args = args[:8] + ["--state-in", str(out/scene[1:]/"end.p2s"),
                            "--route-str", after, "--shot-every", str(interval), *extra]
    # The longest cold boots can take over 30 minutes on a busy shared host.
    args.extend(["--timeout", "5400" if frames >= 7000 else "1800"])
    print(name, flush=True)
    for attempt in range(2):
        proc = subprocess.run(args, cwd=ROOT)
        if not proc.returncode:
            return
        log = dest / "log.txt"
        if attempt or (log.exists() and log.read_bytes().strip()):
            proc.check_returncode()


def proof(opts):
    """Regenerate the measurement shots, including all parent states."""
    settings = dict(bio=("LOVE=243","AT=1580"), venue=("LOVE=244",),
                    summary=("RESULT=1",), memo=("BOARD=1",), catalog=("BOARD=2",),
                    roll=("ROLL=1",), voiceover=("NARRATE=1",), prologue=("NARRATE=1",))

    def capture(name):
        extra = []
        if name in settings:
            extra.extend(["--script","tools/debug/measure.lua"])
            for setting in settings[name]:
                extra.extend(["--var",setting])
        if name == "paneltest":
            extra.extend(["--script","tools/debug/layout.lua","--var","SEED=1"])
        if name in BRANCHES or name in ("grid","schedule"):
            extra.extend(["--state-out",str(opts.out/name/"end.p2s")])
        if name in BRANCHES:
            parent, sequence, interval = BRANCHES[name]
            run(name,"@"+parent,0,buttons(sequence),opts.iso,opts.out,interval,extra)
        else:
            interval = 300 if name in ("grid","schedule") else 100
            run(name,*ROUTES[name],opts.iso,opts.out,interval,extra)
        if name == "savefile":
            subprocess.run([sys.executable,"-X","utf8","tools/debug/browser.py"],check=True)

    def chain(names):
        for name in names.split():
            capture(name)

    if opts.out != Path("work/qa/marker") or opts.iso != "build/haruhi_marker.iso":
        raise ValueError("--proof uses the marker build and default output")
    jobs = ["grid combat unit yuki menu showdown", "schedule cal plan phone week fri bio venue",
            "tasklist", "prologue", "voiceover", "savefile", "memo", "catalog", "summary",
            "roll", "rpgfight", "retrofight", "dialogue", "bubble", "field", "options", "eye",
            "credits", "card", "help", "intro", "board", "profile", "task", "srpg", "paneltest"]
    with ThreadPoolExecutor(opts.jobs) as pool:
        list(pool.map(chain, jobs))
    subprocess.run([sys.executable,"-X","utf8","tools/skill.py","emu.py",opts.iso,
                    "--out", str(opts.out/"torture"),"--script","tools/debug/viewer.lua",
                    "--var",f"PLAYLIST=[[{(opts.out/'playlist.tsv').resolve().as_posix()}]]",
                    "--frames","1600","--timeout","1800"],check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("routes", nargs="*")
    parser.add_argument("--iso", default="build/haruhi_marker.iso")
    parser.add_argument("--out", type=Path, default=Path("work/qa/marker"))
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--interval", type=int, default=100)
    parser.add_argument("--states", action="store_true")
    parser.add_argument("--proof", action="store_true")
    parser.add_argument("--branch", nargs="+", choices=list(BRANCHES),
                        help="play in order after running grid or schedule with --states")
    parser.add_argument("--custom", nargs=3, metavar=("SCENE", "FRAMES", "AFTER"))
    parser.add_argument("--script", action="append", default=[])
    parser.add_argument("--var", action="append", default=[])
    opts = parser.parse_args()
    if opts.proof:
        proof(opts)
        sys.exit(0)
    if opts.custom:
        (key,) = opts.routes
        scene, frame, after = opts.custom
        ROUTES[key] = scene, int(frame), after
    extra = [v for k in ("script", "var") for a in getattr(opts, k) for v in ("--"+k, a)]
    if opts.branch:
        for name in opts.branch:
            start, sequence, every = BRANCHES[name]
            run(name, "@"+start, 0, buttons(sequence), opts.iso, opts.out, every,
                extra + ["--state-out", str(opts.out/name/"end.p2s")])
        sys.exit(0)
    with ThreadPoolExecutor(opts.jobs) as pool:
        list(pool.map(lambda n: run(n, *ROUTES[n], opts.iso, opts.out, opts.interval,
                      extra + (["--state-out", str(opts.out / n / "end.p2s")] if opts.states else [])),
                      opts.routes or ROUTES))
