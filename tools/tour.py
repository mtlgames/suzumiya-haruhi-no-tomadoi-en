"""Phase 8 QA tour for Suzumiya Haruhi no Tomadoi (PS2, SLPS-25822).

    python -X utf8 tools/tour.py [--iso ISO] [--out DIR] [--jobs N] [--resume] [--jp] [JOB ...]
    python -X utf8 tools/tour.py --list

Produces contact sheets directly under --out (default work/qa/tour/ for EN, work/qa/tour_jp/ with --jp)
so qa_gate.py init tracks every sheet by ID and vqa.py --jp pairs EN|JP twins automatically.
Raw emulator runs and per-scene textcover logs land under work/qa/cover/ (EN) or work/qa/runs_jp/ (JP).
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/debug"))
from skill import SKILL  # noqa: E402
import browser  # noqa: E402
import tour as dtour  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
from pool import run_cmd, run_pool  # noqa: E402

ORIGINAL = ROOT / "rom/Suzumiya Haruhi no Tomadoi (Japan).iso"
BUILT = ROOT / "build/haruhi_en.iso"
WARP = str(ROOT / "tools/debug/warp.lua")
MEASURE = str(ROOT / "tools/debug/measure.lua")
LAYOUT_LUA = str(ROOT / "tools/debug/layout.lua")
TEXTCOV = str(ROOT / "tools/lua/textcov.lua")
BYTES_MAP = ROOT / "work/qa/cover/bytes_map.lua"
EMU_PY = str(Path(SKILL) / "scripts/emu.py")
SHEET_PY = str(Path(SKILL) / "scripts/sheet.py")
SAVES = ROOT / "work/saves"

# Crop boxes on 640x448 PS2 frames for --zoom 2 sheets
DLG_CROP = "0,310,640,138"
BUBBLE_CROP = "200,30,360,260"
STRESS_LOAD_CROP = "40,60,560,320"
STRESS_HUD_CROP = "0,0,640,180"


def is_blank(path):
    a = np.asarray(Image.open(path).convert("RGB"))
    return float(a.std()) < 5.0


def dedupe(paths, keep_blank=False, max_shots=None):
    """Drop blank fade frames and consecutive near-identical frames."""
    out, prev = [], None
    for p in sorted(paths):
        if not p.exists():
            continue
        if not keep_blank and is_blank(p):
            continue
        # Compare downsampled thumbnails so cursor blink doesn't bloat sheets
        im = np.asarray(Image.open(p).convert("RGB").resize((80, 56)), dtype=np.int16)
        if prev is not None and float(np.abs(im - prev).mean()) < 1.2:
            continue
        out.append(p)
        prev = im
    if max_shots and len(out) > max_shots:
        # Sample evenly keeping first and last
        idxs = [round(i * (len(out) - 1) / (max_shots - 1)) for i in range(max_shots)]
        out = [out[i] for i in idxs]
    return out


def make_sheets(shots, out_dir, job_name, prefix, cols=2, per_sheet=4, div=1, crop=None, zoom=None):
    if not shots:
        return []
    target_dir = out_dir / job_name
    target_dir.mkdir(parents=True, exist_ok=True)
    # Remove stale sheets for this prefix before writing
    for old in target_dir.glob(f"{prefix}.png"):
        old.unlink()
    for old in target_dir.glob(f"{prefix}_[0-9][0-9].png"):
        old.unlink()
    written = []
    chunks = [shots[i : i + per_sheet] for i in range(0, len(shots), per_sheet)]
    for idx, chunk in enumerate(chunks, 1):
        name = f"{prefix}.png" if len(chunks) == 1 else f"{prefix}_{idx:02d}.png"
        dest = target_dir / name
        cmd = [sys.executable, "-X", "utf8", SHEET_PY, *map(str, chunk), "--cols", str(cols), "--out", str(dest)]
        if crop:
            cmd += ["--crop", crop]
        if zoom:
            cmd += ["--zoom", str(zoom)]
        else:
            cmd += ["--div", str(div)]
        subprocess.run(cmd, cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        written.append(dest)
    return written


def run_warp(ctx, job_name, run_name, scene, frames, after="", interval=120, extra_scripts=(), extra_vars=(),
             sav=None, state_out=False, start_shot=550, timeout=1800):
    run_dir = ctx["runs"] / job_name / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    for old in list(run_dir.glob("f*.png")) + [run_dir / "final.png", run_dir / "memcard1.ps2"]:
        old.unlink(missing_ok=True)
    shots = list(range(start_shot, frames + 1, interval))
    cmd = [
        sys.executable, "-X", "utf8", EMU_PY, str(ctx["iso"]),
        "--out", str(run_dir),
        "--frames", str(frames),
        "--script", WARP,
        "--var", f"SCENE='{scene}'",
        "--var", "FAST=1",
        "--var", f"AFTER='{after}'",
        "--shots", ",".join(map(str, shots)),
        "--timeout", str(timeout),
    ]
    if sav:
        cmd += ["--sav", str(sav)]
    if state_out:
        cmd += ["--state-out", str(run_dir / "end.p2s")]
    for sc in extra_scripts:
        cmd += ["--script", sc]
    for v in extra_vars:
        cmd += ["--var", v]
    if ctx["textcov"] and BYTES_MAP.exists():
        cmd += ["--script", TEXTCOV, "--var", f"BYTES_MAP='{BYTES_MAP.as_posix()}'"]
    rc = run_cmd(cmd, run_dir / "emu.log", timeout + 120)
    if rc:
        raise RuntimeError(f"{run_name} failed (exit {rc})")
    return sorted(run_dir.glob("f*.png"))


def run_route(ctx, job_name, run_name, route_str, sav=None, state_in=None, state_out=False, shot_every=120,
              extra_scripts=(), extra_vars=(), timeout=1800):
    run_dir = ctx["runs"] / job_name / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    for old in list(run_dir.glob("f*.png")) + [run_dir / "final.png", run_dir / "memcard1.ps2"]:
        old.unlink(missing_ok=True)
    cmd = [
        sys.executable, "-X", "utf8", EMU_PY, str(ctx["iso"]),
        "--out", str(run_dir),
        "--route-str", route_str,
        "--shot-every", str(shot_every),
        "--timeout", str(timeout),
    ]
    if sav:
        cmd += ["--sav", str(sav)]
    if state_in:
        cmd += ["--state-in", str(state_in)]
    if state_out:
        cmd += ["--state-out", str(run_dir / "end.p2s")]
    for sc in extra_scripts:
        cmd += ["--script", sc]
    for v in extra_vars:
        cmd += ["--var", v]
    if ctx["textcov"] and BYTES_MAP.exists():
        cmd += ["--script", TEXTCOV, "--var", f"BYTES_MAP='{BYTES_MAP.as_posix()}'"]
    rc = run_cmd(cmd, run_dir / "emu.log", timeout + 120)
    if rc:
        raise RuntimeError(f"{run_name} failed (exit {rc})")
    return sorted(run_dir.glob("f*.png"))


def ensure_stress_saves():
    base = SAVES / "base.ps2"
    if not base.exists():
        raise FileNotFoundError(f"missing {base}; run tools/debug/regen.py first")
    specs = [
        ("stress_w4_max.ps2", ["--week", "3", "--day", "5", "--points", "9999", "--unlock-all", "--clears", "3", "--max-progress"]),
        ("stress_30slots.ps2", ["--week", "3", "--day", "6", "--points", "9999", "--unlock-all", "--clears", "1", "--fill-slots"]),
        ("zero_w1.ps2", ["--week", "0", "--day", "0", "--points", "0", "--clears", "0"]),
    ]
    for name, flags in specs:
        out = SAVES / name
        if not out.exists() or out.stat().st_mtime < base.stat().st_mtime:
            subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/debug/save.py"), str(base), str(out), *flags],
                           cwd=ROOT, check=True)


# ---------------------------------------------------------------------------------------------------------------------
# Tour job definitions

def job_sys_boot(ctx):
    j = "sys_boot"
    shots = []
    shots += dedupe(run_warp(ctx, j, "bumper", "bumper", 900, "", 100, start_shot=550), max_shots=2)
    shots += dedupe(run_warp(ctx, j, "title", "title", 1100, "260 start 120 down 80 down 80", 120, start_shot=650), max_shots=4)
    shots += dedupe(run_warp(ctx, j, "cleared", "title_cleared", 1050, "260 start 120", 150, start_shot=650), max_shots=2)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_sys_options(ctx):
    j = "sys_options"
    shots = dedupe(
        run_warp(ctx, j, "options", "options", 1800,
                 "220 down 60 down 60 down 60 down 60 down 60 down 60 circle 120 right 60 circle 100",
                 100, start_shot=600),
        max_shots=8,
    )
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_sys_gallery(ctx):
    j = "sys_gallery"
    sav = SAVES / "stress_w4_max.ps2"
    shots = []
    shots += dedupe(run_warp(ctx, j, "hub", "gallery", 1150, "340 left 30 circle 90", 120, sav=sav, start_shot=850), max_shots=2)
    shots += dedupe(run_warp(ctx, j, "album", "gallery_album", 1400, "340 left 30 circle 90 circle 120 circle 120", 120, sav=sav, start_shot=900), max_shots=2)
    shots += dedupe(run_warp(ctx, j, "movies", "gallery_movies", 1350, "340 left 30 circle 90 down 30 circle 120", 120, sav=sav, start_shot=950), max_shots=2)
    shots += dedupe(run_warp(ctx, j, "games", "gallery_games", 1450, "340 left 30 circle 90 down 30 down 30 circle 120 down 60 down 60", 120, sav=sav, start_shot=950), max_shots=2)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_sys_interval(ctx):
    j = "sys_interval"
    shots = []
    shots += dedupe(run_warp(ctx, j, "eyecatch", "eyecatch", 1250, "260 down 60 down 60 down 60", 100, start_shot=650), max_shots=4)
    shots += dedupe(run_warp(ctx, j, "status", "status", 1100, "240 right 80 right 80", 120, start_shot=650), max_shots=2)
    shots += dedupe(run_warp(ctx, j, "progress", "progress", 1100, "240 down 80", 120, start_shot=650), max_shots=2)
    shots += dedupe(run_warp(ctx, j, "panel", "panel", 1500, "600 circle 180 circle", 100,
                             extra_scripts=(LAYOUT_LUA,), extra_vars=("SEED=1",), start_shot=650), max_shots=4)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_sys_save_load(ctx):
    j = "sys_save_load"
    shots = []
    save_shots = run_warp(ctx, j, "save", "save", 1800, "120 circle 120 left 30 circle 300 circle 120", 100, start_shot=600)
    shots += dedupe(save_shots, max_shots=4)
    shots += dedupe(run_warp(ctx, j, "ending_save", "ending_save", 1200, "240 circle 120", 120, start_shot=650), max_shots=2)
    shots += dedupe(run_warp(ctx, j, "load", "load", 1200, "240 circle 120", 120, sav=SAVES / "stress_w4_max.ps2", start_shot=650), max_shots=2)

    card = ctx["runs"] / j / "save" / "memcard1.ps2"
    bios_dir = ctx["runs"] / j / "bios_save"
    bios_dir.mkdir(parents=True, exist_ok=True)
    elf = bios_dir / "browser.elf"
    elf.write_bytes(browser.launcher())
    route = bios_dir / "route.txt"
    route.write_text("900 -\n6 circle\n300 -\n6 circle\n500 -\n", encoding="ascii")
    rc = run_cmd(
        [
            str(ROOT / "tools/pcsx2-headless/pcsx2-headless.exe"), str(elf),
            "--out", str(bios_dir),
            "--bios", str(ROOT / "tools/bios/ps2-0230j-20080220.bin"),
            "--memcard", str(card),
            "--timeout", "600",
            "--route", str(route),
            "--shot-every", "100",
        ],
        bios_dir / "browser.log",
        700,
    )
    if rc:
        raise RuntimeError(f"sys_bios_save failed (exit {rc})")
    bios_shots = sorted(bios_dir.glob("f*.png"))
    if bios_shots:
        shots.append(bios_shots[-1])
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_sys_credits_clear(ctx):
    j = "sys_credits_clear"
    shots = []
    shots += dedupe(run_warp(ctx, j, "staffroll", "staffroll", 2800, "", 250, start_shot=700), max_shots=6)
    shots += dedupe(run_warp(ctx, j, "allclear", "allclear", 1050, "", 120, start_shot=650), max_shots=2)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_stress_saves(ctx):
    j = "stress_saves"
    ensure_stress_saves()
    s30 = dedupe(
        run_warp(ctx, j, "30slots", "load", 1700,
                 "300 right 90 right 90 down 60 down 60 circle 100",
                 120, sav=SAVES / "stress_30slots.ps2", start_shot=750),
        max_shots=4,
    )
    make_sheets(s30, ctx["out"], j, "30slots", cols=2, per_sheet=4, div=1)
    make_sheets(s30[:4], ctx["out"], j, "30slots_crop", cols=2, per_sheet=4, crop=STRESS_LOAD_CROP, zoom=2)

    sav_load = "1150 -;8 start;90 -;8 down;30 -;8 circle;360 -;8 circle;90 -;8 left;30 -;8 circle;360 -;8 circle;180 -;8 cross;120 -;8 down;40 -;8 circle;180 -"
    smax = dedupe(run_route(ctx, j, "w4_max", sav_load, sav=SAVES / "stress_w4_max.ps2", shot_every=180), max_shots=4)
    make_sheets(smax, ctx["out"], j, "w4_max", cols=2, per_sheet=4, div=1)
    make_sheets(smax[:2], ctx["out"], j, "w4_max_crop", cols=2, per_sheet=2, crop=STRESS_HUD_CROP, zoom=2)

    szero = dedupe(run_route(ctx, j, "w1_zero", sav_load, sav=SAVES / "zero_w1.ps2", shot_every=220), max_shots=4)
    make_sheets(szero, ctx["out"], j, "w1_zero", cols=2, per_sheet=4, div=1)


def job_work_board(ctx):
    j = "work_board"
    shots = []
    shots += dedupe(run_warp(ctx, j, "main", "worktable", 2300, "440 circle*19/56", 150, start_shot=700), max_shots=4)
    shots += dedupe(run_warp(ctx, j, "assign", "worktable", 2700,
                             "440 circle*2/90 220 up right*2/1 120 circle 180 down 150 circle 220 circle",
                             180, start_shot=800), max_shots=4)
    shots += dedupe(run_warp(ctx, j, "memo", "worktable", 1950, "440 circle*2/90 220 right*4/1", 150,
                             extra_scripts=(MEASURE,), extra_vars=("BOARD=1",), start_shot=850), max_shots=2)
    shots += dedupe(run_warp(ctx, j, "yn", "worktable", 1800, "440 circle*2/90 120 start 120", 150, start_shot=850), max_shots=2)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_work_tasklist(ctx):
    j = "work_tasklist"
    shots = []
    shots += dedupe(run_warp(ctx, j, "tasklist", "worktable", 2800,
                             "440 circle*2/90 220 right*4/1 120 circle 180 down 80 circle 190 triangle 220 circle 200 down",
                             150, start_shot=850), max_shots=4)
    shots += dedupe(run_warp(ctx, j, "details", "worktable", 2650,
                             "440 circle*2/90 220 right*4/1 120 circle 180 down 80 circle 180 square 200 down",
                             150, start_shot=850), max_shots=4)
    shots += dedupe(run_warp(ctx, j, "catalog", "worktable", 1950, "440 circle*2/90 220 right*4/1", 150,
                             extra_scripts=(MEASURE,), extra_vars=("BOARD=2",), start_shot=1100), max_shots=4)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_weekly_result(ctx):
    j = "weekly_result"
    shots = []
    shots += dedupe(run_warp(ctx, j, "main", "weekly_result", 1850, "500 circle*11/60", 120, start_shot=650), max_shots=4)
    shots += dedupe(run_warp(ctx, j, "summary", "weekly_result", 1300, "500 circle", 120,
                             extra_scripts=(MEASURE,), extra_vars=("RESULT=1",), start_shot=750), max_shots=2)
    shots += dedupe(run_warp(ctx, j, "stats", "weekly_result", 2350,
                             "580 circle 100 circle 120 right 100 circle 120 down 120 circle", 150, start_shot=800), max_shots=2)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_ev_cards(ctx):
    """Title cards, epilogue cards, timed narration, and desktop sprite."""
    j = "ev_cards"
    shots = []
    shots += dedupe(run_warp(ctx, j, "prologue", "ev_000010", 3150, "420 circle 100 circle 100 circle", 220, start_shot=650), max_shots=4)
    shots += dedupe(run_warp(ctx, j, "voiceover", "ev_000140", 2750, "450 circle*23/60", 250, start_shot=750), max_shots=2)
    shots += dedupe(run_warp(ctx, j, "rpg", "ev_010900", 1600, "320 circle*6/90", 120, start_shot=600), max_shots=2)
    for ev in ("ev_015080", "ev_015081", "ev_015082", "ev_015083", "ev_019900"):
        shots += dedupe(run_warp(ctx, j, ev, ev, 2000, "320 circle*12/90", 180, start_shot=600), max_shots=2)
    shots += dedupe(run_warp(ctx, j, "desktop", "ev_002090", 1800, "320 circle*10/90", 150, start_shot=600), max_shots=2)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_ev_dialogue(ctx):
    """Representative dialogue events across speakers: full-frame sheets + 2x dialogue box crops."""
    j = "ev_dialogue"
    full_shots, dlg_shots = [], []
    for name, scene, frames, after in [
        ("haruhi", "ev_haruhi_work", 1600, "350 circle*8/90"),
        ("mikuru", "ev_mikuru_work", 1600, "350 circle*8/90"),
        ("nagato", "ev_nagato_work", 1600, "350 circle*8/90"),
        ("koizumi", "ev_koizumi_work", 1600, "350 circle*8/90"),
        ("midgame", "ev_midgame", 1600, "350 circle*8/90"),
        ("climax", "ev_climax", 1700, "350 circle*8/90"),
    ]:
        s = dedupe(run_warp(ctx, j, name, scene, frames, after, 120, start_shot=650), max_shots=4)
        full_shots += s[:2]
        dlg_shots += s
    make_sheets(full_shots, ctx["out"], j, "full", cols=2, per_sheet=4, div=1)
    make_sheets(dlg_shots, ctx["out"], j, "crop", cols=2, per_sheet=4, crop=DLG_CROP, zoom=2)


def job_ev_bubbles_choices(ctx):
    """Speech bubbles, choice boxes, night check."""
    j = "ev_bubbles_choices"
    bub = dedupe(run_warp(ctx, j, "bubble", "ev_weekend", 1500, "350 circle*6/90", 120, start_shot=650), max_shots=4)
    ch2 = dedupe(run_warp(ctx, j, "choice2", "ev_020240", 2600, "720 circle*8/85", 160, start_shot=800), max_shots=4)
    ngt = dedupe(run_warp(ctx, j, "night", "ev_night_check", 1500, "350 circle*6/90", 120, start_shot=650), max_shots=4)
    make_sheets(bub + ch2 + ngt, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)
    make_sheets(bub, ctx["out"], j, "bubble_crop", cols=2, per_sheet=4, crop=BUBBLE_CROP, zoom=2)


def job_mg_rpg_good(ctx):
    j = "mg_rpg_good"
    shots = dedupe(
        run_warp(ctx, j, "fight", "mg_rpg_good", 9900, "520 start 120 start 180 circle*230/28",
                 250, start_shot=650, timeout=3600),
        max_shots=12,
    )
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_mg_rpg_bad(ctx):
    j = "mg_rpg_bad"
    shots = dedupe(
        run_warp(ctx, j, "fight", "mg_rpg_bad", 9400, "520 start 120 start 180 circle*230/28",
                 250, start_shot=650, timeout=3600),
        max_shots=12,
    )
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_mg_srpg_good(ctx):
    j = "mg_srpg_good"
    all_shots = []
    all_shots += dedupe(run_warp(ctx, j, "intro", "mg_srpg_good", 3500, dtour.MINI, 200, start_shot=650), max_shots=4)
    grid_s = run_warp(ctx, j, "grid", "mg_srpg_good", 7500,
                      dtour.MINI + " start 150 circle*60/30 400 cross 100 cross 100 circle 160 down 80 circle",
                      300, state_out=True, start_shot=900, timeout=3600)
    all_shots += dedupe(grid_s, max_shots=4)
    for bname in ("combat", "unit", "yuki", "menu", "showdown"):
        parent, seq, interval = dtour.BRANCHES[bname]
        pdir = ctx["runs"] / j / parent
        s = run_route(ctx, j, bname, dtour.buttons(seq), state_in=pdir / "end.p2s",
                      state_out=True, shot_every=interval, timeout=2400)
        all_shots += dedupe(s, max_shots=2 if bname != "showdown" else 4)
    make_sheets(all_shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_mg_srpg_bad(ctx):
    j = "mg_srpg_bad"
    all_shots = []
    all_shots += dedupe(run_warp(ctx, j, "intro", "mg_srpg_bad", 3600, dtour.MINI, 200, start_shot=650), max_shots=4)
    grid_s = run_warp(ctx, j, "grid", "mg_srpg_bad", 7500,
                      dtour.MINI + " start 150 circle*60/30 400 cross 100 cross 100 circle 160 down 80 circle",
                      300, state_out=True, start_shot=900, timeout=3600)
    all_shots += dedupe(grid_s, max_shots=4)
    for bname in ("combat", "unit", "yuki"):
        parent, seq, interval = dtour.BRANCHES[bname]
        pdir = ctx["runs"] / j / parent
        s = run_route(ctx, j, bname, dtour.buttons(seq), state_in=pdir / "end.p2s",
                      state_out=True, shot_every=interval, timeout=2400)
        all_shots += dedupe(s, max_shots=2)
    make_sheets(all_shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_mg_pslg_good(ctx):
    j = "mg_pslg_good"
    shots = []
    for who in ("haruhi", "mikuru", "yuki"):
        s = run_warp(ctx, j, who, f"mg_pslg_good_{who}", 3200, "600 start 320 circle*14/80", 220, start_shot=600)
        shots += dedupe(s, max_shots=4)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_mg_pslg_bad(ctx):
    j = "mg_pslg_bad"
    shots = []
    for who in ("haruhi", "mikuru", "yuki"):
        s = run_warp(ctx, j, who, f"mg_pslg_bad_{who}", 2800, "450 start 240 circle*14/80", 220, start_shot=600)
        shots += dedupe(s, max_shots=4)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_mg_board_good(ctx):
    j = "mg_board_good"
    shots = dedupe(run_warp(ctx, j, "play", "mg_board_good", 4500,
                            "520 start 120 start 180 circle*10/55 270 down 90 circle 320 circle*18/55",
                            200, start_shot=600), max_shots=8)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_mg_board_bad(ctx):
    j = "mg_board_bad"
    shots = dedupe(run_warp(ctx, j, "play", "mg_board_bad", 4500,
                            "520 start 120 start 180 circle*10/55 270 down 90 circle 320 circle*18/55",
                            200, start_shot=600), max_shots=8)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_mg_card_good(ctx):
    j = "mg_card_good"
    shots = []
    shots += dedupe(run_warp(ctx, j, "play", "mg_card_good", 3000, dtour.MINI, 160, start_shot=600), max_shots=4)
    shots += dedupe(run_warp(ctx, j, "help", "mg_card_good", 3200,
                             "600 start 380 left 80 circle 320 circle*8/100", 160, start_shot=650), max_shots=4)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_mg_card_bad(ctx):
    j = "mg_card_bad"
    shots = dedupe(run_warp(ctx, j, "play", "mg_card_bad", 3000, dtour.MINI, 160, start_shot=600), max_shots=4)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_mg_lslg_good(ctx):
    j = "mg_lslg_good"
    shots = []
    shots += dedupe(run_warp(ctx, j, "profile", "mg_lslg_good", 5300,
                             "520 start 120 start 320 circle 850 up 70 circle 160 up 80 circle*40/55",
                             250, start_shot=600), max_shots=4)
    sched = run_warp(ctx, j, "schedule", "mg_lslg_good", 9450,
                     "520 start 120 start 320 circle 850 up 70 circle 160 up 80 circle*170/28",
                     450, state_out=True, start_shot=900, timeout=3600)
    shots += dedupe(sched, max_shots=2)
    for bname, evars in [
        ("cal", ()), ("plan", ()), ("phone", ()), ("week", ()), ("fri", ()),
        ("bio", ("LOVE=243", "AT=1580")), ("venue", ("LOVE=244",)),
    ]:
        parent, seq, interval = dtour.BRANCHES[bname]
        pdir = ctx["runs"] / j / parent
        s = run_route(ctx, j, bname, dtour.buttons(seq), state_in=pdir / "end.p2s",
                      state_out=True, shot_every=interval,
                      extra_scripts=(MEASURE,) if evars else (), extra_vars=evars, timeout=2400)
        shots += dedupe(s, max_shots=2)
    shots += dedupe(run_warp(ctx, j, "roll", "mg_lslg_good", 3000, "520 start 120 start 320 circle", 200,
                             extra_scripts=(MEASURE,), extra_vars=("ROLL=1",), start_shot=1200), max_shots=2)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


def job_mg_lslg_bad(ctx):
    j = "mg_lslg_bad"
    shots = dedupe(run_warp(ctx, j, "play", "mg_lslg_bad", 3600,
                            "520 start 120 start 320 circle*25/60", 200, start_shot=600), max_shots=4)
    make_sheets(shots, ctx["out"], j, "sheet", cols=2, per_sheet=4, div=1)


JOBS = {
    "sys_boot": (job_sys_boot, 3),
    "sys_options": (job_sys_options, 2),
    "sys_gallery": (job_sys_gallery, 4),
    "sys_interval": (job_sys_interval, 4),
    "sys_save_load": (job_sys_save_load, 5),
    "sys_credits_clear": (job_sys_credits_clear, 3),
    "stress_saves": (job_stress_saves, 6),
    "work_board": (job_work_board, 6),
    "work_tasklist": (job_work_tasklist, 6),
    "weekly_result": (job_weekly_result, 4),
    "ev_cards": (job_ev_cards, 8),
    "ev_dialogue": (job_ev_dialogue, 7),
    "ev_bubbles_choices": (job_ev_bubbles_choices, 6),
    "mg_rpg_good": (job_mg_rpg_good, 9),
    "mg_rpg_bad": (job_mg_rpg_bad, 9),
    "mg_srpg_good": (job_mg_srpg_good, 10),
    "mg_srpg_bad": (job_mg_srpg_bad, 9),
    "mg_pslg_good": (job_mg_pslg_good, 6),
    "mg_pslg_bad": (job_mg_pslg_bad, 6),
    "mg_board_good": (job_mg_board_good, 4),
    "mg_board_bad": (job_mg_board_bad, 4),
    "mg_card_good": (job_mg_card_good, 5),
    "mg_card_bad": (job_mg_card_bad, 3),
    "mg_lslg_good": (job_mg_lslg_good, 10),
    "mg_lslg_bad": (job_mg_lslg_bad, 4),
}


def iso_key(iso_path):
    st = iso_path.stat()
    src = Path(__file__).stat()
    return f"{iso_path.name}:{st.st_size}:{int(st.st_mtime)}:{int(src.st_mtime)}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("jobs", nargs="*", help="subset of jobs to run (default: all)")
    ap.add_argument("--iso", help="ISO path (default: build/haruhi_en.iso, or original with --jp)")
    ap.add_argument("--out", help="output sheet dir (default: work/qa/tour or work/qa/tour_jp)")
    ap.add_argument("--runs", help="raw emulator run dir (default: work/qa/cover/tour or work/qa/runs_jp)")
    ap.add_argument("--jobs", dest="workers", type=int, default=4)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--jp", action="store_true", help="run identical tour on the original Japanese ISO")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)

    if a.list:
        for k in JOBS:
            print(k)
        return 0

    iso = Path(a.iso) if a.iso else (ORIGINAL if a.jp else BUILT)
    out = Path(a.out) if a.out else (ROOT / ("work/qa/tour_jp" if a.jp else "work/qa/tour"))
    runs = Path(a.runs) if a.runs else (ROOT / ("work/qa/runs_jp" if a.jp else "work/qa/cover"))
    if not iso.exists():
        sys.exit(f"missing ISO: {iso}")

    selected = a.jobs or list(JOBS)
    unknown = [j for j in selected if j not in JOBS]
    if unknown:
        sys.exit(f"unknown tour jobs: {unknown}")

    ensure_stress_saves()
    out.mkdir(parents=True, exist_ok=True)
    runs.mkdir(parents=True, exist_ok=True)

    ctx = {"iso": iso.resolve(), "out": out.resolve(), "runs": runs.resolve(), "textcov": not a.jp}
    key_val = iso_key(ctx["iso"])

    def run_one(name):
        try:
            print(f"[start] {name} ({iso.name})", flush=True)
            JOBS[name][0](ctx)
            print(f"[ok]    {name}", flush=True)
            return 0
        except Exception as e:
            print(f"[FAIL]  {name}: {e}", file=sys.stderr, flush=True)
            return 1

    results = run_pool(
        selected,
        run_one,
        workers=a.workers,
        key=(lambda _n: key_val) if a.resume else None,
        marker=(lambda n: runs / f".done_{n}") if a.resume else None,
        cost=lambda n: JOBS[n][1],
    )
    failed = [n for n, s in results.items() if s.startswith("FAIL")]
    print(f"tour ({iso.name}): {len(results) - len(failed)}/{len(results)} ok", flush=True)
    if failed:
        print("FAILED:", ", ".join(failed), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
