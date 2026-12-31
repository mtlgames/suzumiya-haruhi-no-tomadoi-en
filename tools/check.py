"""The pre-commit check: every test file except the slow DVD rebuild case, and the text lint with its box limits.
--translated adds the pictures and the story-pass verdicts: every line and picture is in English and reviewed.
--dvd adds those, the comparison of build/haruhi_en.iso with the sources and the original, and a boot.
Only what failed is printed in full."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(step):
    name, args = step
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True,
                       stdin=subprocess.DEVNULL, text=True, encoding="utf-8")
    lines = (r.stdout + r.stderr).strip().splitlines() or ["(no output)"]
    print(f"{name}: " + ("\n".join(lines) + f"\nexit {r.returncode}" if r.returncode else lines[-1]), flush=True)
    return r.returncode


tests = sorted(f.relative_to(ROOT).as_posix() for f in (ROOT / "tests").glob("test_*.py"))
if not tests:
    sys.exit("no tests found in tests/")
steps = [(t, ["-m", "pytest", "-q", "-m", "not dvd", t]) for t in tests] + [("lint", ["tools/batches.py", "lint"])]
if {"--translated", "--dvd"} & {*sys.argv}:
    steps += [("pictures", ["tools/gfx.py", "check"]),
              ("story pass", ["tools/skill.py", "qa_gate.py", "check", "work/qa/story/manifest.tsv", "work/qa/story/verdicts",
                              "--polish", "docs/polish.md"])]
if "--dvd" in sys.argv:
    steps += [("dvd", ["tools/english.py", "--check"]), ("boot", ["tools/smoke.py", "build/haruhi_en.iso"])]
with ThreadPoolExecutor(4) as pool:
    sys.exit(int(any(list(pool.map(run, steps)))))
