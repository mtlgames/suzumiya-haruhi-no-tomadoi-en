"""Phase 8 gate: smoke test, box centring (inkbox), text coverage (textcover), and Visual QA gate (qa_gate)."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

STEPS = [
    ("smoke", ["tools/smoke.py", "build/haruhi_en.iso"]),
    ("inkbox", ["tools/check_inkbox.py"]),
    ("textcover", ["tools/skill.py", "textcover.py", "work/qa/cover", "build/strings.tsv"]),
    ("qa_gate", ["tools/skill.py", "qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts",
                 "--polish", "docs/polish.md"]),
]

for label, args in STEPS:
    print(f"== {label}", flush=True)
    subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, check=True)
print("phase 8 OK")
