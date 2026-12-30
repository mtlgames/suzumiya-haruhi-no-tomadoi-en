"""Run named tour.py routes on another build, side by side: proof.py ISO OUTDIR ROUTE .. [--interval N] [--jobs N]

Same routes as tour.py, but the build and the output folder are arguments. Logs go to OUTDIR/<route>.log.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import contextlib
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from debug import tour

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("iso", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("routes", nargs="+")
    p.add_argument("--interval", type=int, default=100)
    p.add_argument("--jobs", type=int, default=3)
    a = p.parse_args()

    def one(name):
        scene, frames, after = tour.ROUTES[name]
        try:
            tour.run(name, scene, frames, after, a.iso.resolve(), a.out.resolve(), a.interval)
            return 0
        except (Exception, SystemExit) as e:
            print(f"{name}: {e!r}", flush=True)
            return 1

    with ThreadPoolExecutor(a.jobs) as pool:
        sys.exit(int(any(list(pool.map(one, a.routes)))))
