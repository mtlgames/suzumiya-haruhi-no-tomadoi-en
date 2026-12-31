"""Run live-renderer text coverage across all 39,690 in-scope strings on build/haruhi_en.iso.

    python -X utf8 tools/viewer_cover.py [--iso build/haruhi_en.iso] [--jobs 4] [--resume]

Runs:
  1. tools/strings_export.py to refresh build/strings.tsv, build/text.tsv, and playlists from the ISO.
  2. 8 parallel cs2 viewer blocks + 1 cs1 viewer block via pool.py (EventMsg_Draw live execution).
  3. 1 save_title verification run (in-game save on build/haruhi_en.iso + PS2 BIOS browser shot + icon.sys SJIS check).
  4. textcover.py work/qa/cover build/strings.tsv to prove 100% coverage (exit 0).
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
from pool import run_cmd, run_pool  # noqa: E402

EMU_PY = str(Path(SKILL) / "scripts/emu.py")
TEXTCOVER_PY = str(Path(SKILL) / "scripts/textcover.py")
VIEWER_LUA = str(ROOT / "tools/lua/viewer_cov.lua")
WARP_LUA = str(ROOT / "tools/debug/warp.lua")
COVER = ROOT / "work/qa/cover"
PLAYLISTS = COVER / "playlists"


def file_sha1(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def run_playlist_job(iso, playlist, out_dir, shoot=False):
    out_dir.mkdir(parents=True, exist_ok=True)
    n_items = sum(1 for ln in playlist.read_text(encoding="utf-8").splitlines() if ln.strip())
    frames = 1200 + n_items * (6 if shoot else 2)
    cmd = [
        sys.executable, "-X", "utf8", EMU_PY, str(iso),
        "--out", str(out_dir),
        "--frames", str(frames),
        "--script", VIEWER_LUA,
        "--var", f"PLAYLIST=[[{playlist.resolve().as_posix()}]]",
        *(["--var", "SHOOT=1", "--var", "HOLD_FRAMES=4"] if shoot else []),
        "--timeout", "1800",
    ]
    rc = run_cmd(cmd, out_dir / "emu.log", 1900)
    if rc:
        return rc
    log = (out_dir / "log.txt").read_text(encoding="utf-8", errors="replace")
    if f"VIEWER_COV_DONE {n_items}/{n_items}" not in log:
        print(f"{out_dir.name}: incomplete viewer coverage (expected {n_items})", file=sys.stderr, flush=True)
        return 1
    return 0


def run_save_title_job(iso, out_dir):
    """Save once on the built ISO, verify icon.sys holds the exact built save_title, and shoot in PS2 BIOS."""
    out_dir.mkdir(parents=True, exist_ok=True)
    save_dir = out_dir / "save_run"
    save_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        sys.executable, "-X", "utf8", EMU_PY, str(iso),
        "--out", str(save_dir),
        "--script", WARP_LUA,
        "--var", "SCENE='save'",
        "--var", "WEEK=1",
        "--var", "DAY=2",
        "--var", "AFTER='120 circle 120 left 30 circle 300 circle 120'",
        "--frames", "1200",
        "--timeout", "600",
    ]
    rc = run_cmd(cmd, save_dir / "emu.log", 700)
    if rc:
        return rc

    # Check icon.sys inside the newly saved memory card
    sys.path.insert(0, str(ROOT / "tools/debug"))
    import mc  # noqa: E402
    card = mc.Card(save_dir / "memcard1.ps2")
    icon_sys = card.read("BISLPS-25822HARUHI/icon.sys")
    hx, expected_hex, _ident = (PLAYLISTS / "save_title.tsv").read_text(encoding="utf-8").strip().split("\t")
    expected = bytes.fromhex(expected_hex)
    title_field = icon_sys[0xC0 : 0xC0 + 68]
    if not title_field.startswith(expected):
        print(f"save_title mismatch in icon.sys: got {title_field[:len(expected)].hex()}", file=sys.stderr)
        return 1

    # Also boot PS2 BIOS browser with this memory card to capture visual proof shot
    import browser  # noqa: E402
    elf = out_dir / "browser.elf"
    elf.write_bytes(browser.launcher())
    route = out_dir / "route.txt"
    route.write_text("900 -\n6 circle\n300 -\n6 circle\n500 -\n", encoding="ascii")
    rc = run_cmd(
        [
            str(ROOT / "tools/pcsx2-headless/pcsx2-headless.exe"), str(elf),
            "--out", str(out_dir),
            "--bios", str(ROOT / "tools/bios/ps2-0230j-20080220.bin"),
            "--memcard", str(save_dir / "memcard1.ps2"),
            "--timeout", "600",
            "--route", str(route),
            "--shot-every", "100",
        ],
        out_dir / "browser.log",
        700,
    )
    if rc:
        return rc
    (out_dir / "log.txt").write_text(f"TEXT {hx}\nSAVE_TITLE_OK\n", encoding="utf-8", newline="\n")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--iso", default=str(ROOT / "build/haruhi_en.iso"))
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args(argv)

    iso = Path(a.iso).resolve()
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "tools/strings_export.py"), str(iso)],
                   cwd=ROOT, check=True)
    lua_hash = file_sha1(VIEWER_LUA)

    job_map = {}
    for pl in sorted(PLAYLISTS.glob("cs2_b*.tsv")) + [PLAYLISTS / "cs1.tsv"]:
        name = f"viewer_{pl.stem}"
        out_dir = COVER / name
        key = hashlib.sha1((file_sha1(pl) + lua_hash).encode()).hexdigest()
        job_map[name] = (
            (lambda p=pl, d=out_dir: run_playlist_job(iso, p, d, shoot=False)),
            out_dir / ".done",
            key,
        )

    st_dir = COVER / "cardtitle"
    job_map["cardtitle"] = (
        (lambda d=st_dir: run_save_title_job(iso, d)),
        st_dir / ".done",
        file_sha1(PLAYLISTS / "save_title.tsv"),
    )

    results = run_pool(
        list(job_map),
        lambda n: job_map[n][0](),
        workers=a.jobs,
        key=(lambda n: job_map[n][2]) if a.resume else None,
        marker=(lambda n: job_map[n][1]) if a.resume else None,
    )
    for n, status in sorted(results.items()):
        print(f"  {n}: {status}", flush=True)
    failed = [n for n, s in results.items() if s.startswith("FAIL")]
    if failed:
        sys.exit(f"viewer_cover failed: {failed}")
    r = subprocess.run(
        [sys.executable, "-X", "utf8", TEXTCOVER_PY, str(COVER), str(ROOT / "build/strings.tsv")],
        cwd=ROOT,
    )
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
