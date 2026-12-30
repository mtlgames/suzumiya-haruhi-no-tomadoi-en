"""Debug-tool check & savestate regenerator for Suzumiya Haruhi no Tomadoi (PS2, SLPS-25822).

    python -X utf8 tools/debug/regen.py [ISO] [--jobs N] [--resume]

1. Ensures a game-written base PS2 memory card exists at work/saves/base.ps2 (generated from cold
   boot if missing; never asks the user for a save).
2. Builds edited stress saves (work/saves/stress_w4_max.ps2 and work/saves/stress_30slots.ps2)
   using tools/debug/save.py.
3. Runs scene_states.py regen across all scenes in tools/debug/scenes.tsv AND verifies every
   stress save loads cleanly from a cold boot (--sav-cases / --sav-route / --sav-flag).
4. Verifies the string viewer (tools/debug/viewer.lua) renders arbitrary string IDs in the game's
   dialogue box and writes proof shots + TEXT logs.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ORIGINAL = "rom/Suzumiya Haruhi no Tomadoi (Japan).iso"
WARP = "tools/debug/warp.lua"
VIEWER = "tools/debug/viewer.lua"
SCENES = "tools/debug/scenes.tsv"
SAVES = ROOT / "work/saves"

# Cold boot -> bumper -> title -> start -> down (Load) -> circle -> wait for MC read -> slot 1 -> circle -> left (Yes) -> circle -> eyecatch
SAV_ROUTE = "1150 -;8 start;90 -;8 down;30 -;8 circle;360 -;8 circle;90 -;8 left;30 -;8 circle;360 -"
SAV_FLAG = "0x002E5080=0x03"  # GameState->week == 3 (Week 4)


def run_skill(script, *args):
    subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", script, *args], cwd=ROOT, check=True)


def ensure_base_save(iso):
    base = SAVES / "base.ps2"
    if base.exists():
        return base
    out = ROOT / "work/qa/base_save"
    run_skill(
        "emu.py", iso, "--out", str(out),
        "--script", WARP,
        "--var", "SCENE='save'",
        "--var", "WEEK=1",
        "--var", "DAY=2",
        "--var", "AFTER='120 circle 120 left 30 circle 300 circle 120'",
        "--frames", "1200",
        "--timeout", "300",
    )
    SAVES.mkdir(parents=True, exist_ok=True)
    shutil.copy(out / "memcard1.ps2", base)
    return base


def check_viewer(iso, out_dir, resume):
    vdir = Path(out_dir) / "_viewer"
    stamp = vdir / "viewer.ok"
    iso_p = ROOT / iso if not Path(iso).is_absolute() else Path(iso)
    viewer_p = ROOT / VIEWER
    if resume and stamp.exists() and stamp.stat().st_mtime >= max(iso_p.stat().st_mtime, viewer_p.stat().st_mtime):
        print("viewer: ok (cached)", flush=True)
        return
    run_skill(
        "emu.py", iso, "--out", str(vdir),
        "--script", VIEWER,
        "--var", "EVENT_ID=110001",
        "--var", "IDS='0,1,2,3,4'",
        "--frames", "1500",
        "--timeout", "600",
    )
    log = (vdir / "log.txt").read_text(encoding="utf-8", errors="replace")
    texts = [ln for ln in log.splitlines() if ln.startswith("TEXT ")]
    shots = list(vdir.glob("v*.png"))
    if len(texts) != 5 or len(shots) != 5 or "VIEWER_DONE 5" not in log:
        sys.exit(f"viewer check failed: {len(texts)} TEXT lines, {len(shots)} shots in {vdir}")
    stamp.write_text("ok\n", encoding="utf-8")
    print(f"viewer: ok ({len(shots)} shots in {vdir})", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("iso", nargs="?", default=ORIGINAL)
    ap.add_argument("--out", default="work/states")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--resume", action="store_true", help="skip scenes already proven with this ISO and warp.lua")
    a = ap.parse_args()

    base = ensure_base_save(a.iso)
    subprocess.run(
        [sys.executable, "-X", "utf8", "tools/debug/save.py", str(base), str(SAVES / "stress_w4_max.ps2"),
         "--week", "3", "--day", "5", "--points", "9999", "--unlock-all", "--clears", "3", "--max-progress"],
        cwd=ROOT, check=True,
    )
    subprocess.run(
        [sys.executable, "-X", "utf8", "tools/debug/save.py", str(base), str(SAVES / "stress_30slots.ps2"),
         "--week", "3", "--day", "6", "--points", "9999", "--unlock-all", "--clears", "1", "--fill-slots"],
        cwd=ROOT, check=True,
    )

    run_skill(
        "scene_states.py", "regen", SCENES,
        "--rom", a.iso,
        "--warp", WARP,
        "--out", a.out,
        "--jobs", str(a.jobs),
        "--sav-cases", "work/saves/stress_*.ps2",
        "--sav-route", SAV_ROUTE,
        "--sav-flag", SAV_FLAG,
        *(["--resume"] if a.resume else []),
    )
    check_viewer(a.iso, a.out, a.resume)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(e.returncode)
