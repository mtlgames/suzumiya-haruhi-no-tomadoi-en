"""Export build/strings.tsv + build/text.tsv from the built ISO and run the skill's boxes.py gate.

    python -X utf8 tools/boxes_check.py [build/haruhi_en.iso]
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
BUILT_DEFAULT = ROOT / "build/haruhi_en.iso"


def main(argv=None):
    iso = str(Path(argv[0]) if argv else BUILT_DEFAULT)
    for cmd in (
        PY + ["tools/strings_export.py", iso],
        PY + ["tools/skill.py", "boxes.py", "build/text.tsv", "docs/boxes.tsv"],
    ):
        rc = subprocess.run(cmd, cwd=ROOT).returncode
        if rc:
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
