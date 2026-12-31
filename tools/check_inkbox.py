"""Verify centring of choice/Yes-No buttons, dialogs, battle nameplates, credits, and centered bars with inkbox.py.

    python -X utf8 tools/check_inkbox.py

Reads raw tour frames under work/qa/cover/ (produced by tools/tour.py). Exits non-zero on any failure.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

INKBOX = str(Path(SKILL) / "scripts/inkbox.py")
COVER = ROOT / "work/qa/cover"

# Each check: (label, relative path under work/qa/cover/, [rects], [inkbox options])
CHECKS = [
    ("mc_save Yes button", COVER / "sys_save_load/save/f000700.png", ["198,243,82,12"],
     ["--ink", "130,130,130", "--diff", "60", "--tol", "4"]),
    ("mc_save No button", COVER / "sys_save_load/save/f000700.png", ["348,240,102,18"],
     ["--bg", "12,68,94", "--diff", "60", "--tol", "4"]),
    ("worktable Yes/No question", COVER / "work_board/yn/f001300.png", ["160,210,320,30"],
     ["--ink", "255,255,255", "--diff", "60", "--tol", "4"]),
    ("retro RPG Haruhi nameplate", COVER / "mg_rpg_bad/fight/f006150.png", ["78,378,122,16"],
     ["--bg", "0,0,0", "--diff", "60", "--tol", "4"]),
    ("retro RPG Kyon nameplate", COVER / "mg_rpg_bad/fight/f006150.png", ["258,378,122,16"],
     ["--bg", "0,0,0", "--diff", "60", "--tol", "4"]),
    ("main staffroll credits", COVER / "sys_credits_clear/staffroll/f000950.png", ["320,80,280,320"],
     ["--ink", "255,255,255", "--diff", "60", "--tol", "4"]),
    ("minigame credits scroll", COVER / "mg_lslg_good/roll/f002200.png", ["80,140,480,240"],
     ["--bg", "0,0,0", "--diff", "40", "--tol", "4"]),
    # Card battle bottom bar uses 18px tile grid centered around x=306 in JP (left 127, right 155 on 0..639);
    # measure inside the JP-centered 612px bar (0..612) within half a tile (10px).
    ("card battle prompt bar", COVER / "mg_card_good/play/f002680.png", ["0,420,612,35"],
     ["--ink", "255,255,255", "--diff", "60", "--tol", "14"]),
]


def main():
    bad = 0
    for label, shot, rects, opts in CHECKS:
        if not shot.exists():
            print(f"MISSING: {label}: {shot}")
            bad += 1
            continue
        r = subprocess.run([sys.executable, "-X", "utf8", INKBOX, str(shot), *rects, *opts],
                           cwd=ROOT, capture_output=True, text=True)
        status = "OK" if r.returncode == 0 else "FAIL"
        print(f"[{status}] {label}: " + " | ".join(r.stdout.strip().splitlines()))
        if r.returncode:
            bad += 1
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
