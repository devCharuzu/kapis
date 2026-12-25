#!/usr/bin/env python3
"""Draws the frames that come with kapis into Frames/<id>/.

Each category has a file in tools/art/. To draw all of them, or only some:

    python3 tools/build_frames.py
    python3 tools/build_frames.py banig mercury

Needs: rsvg-convert (librsvg), numpy, scipy and Pillow.
"""
import importlib
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
CATEGORIES = [p.stem for p in sorted(Path(__file__).resolve().parent.glob("art/*.py")) if p.stem not in ("__init__", "kit")]


def draw(job):
    category, name = job
    importlib.import_module(f"art.{category}").FRAMES[name]()
    return name


if __name__ == "__main__":
    wanted = sys.argv[1:]
    jobs = [(c, n) for c in CATEGORIES for n in importlib.import_module(f"art.{c}").FRAMES if not wanted or n in wanted]
    missing = set(wanted) - {n for _, n in jobs}
    if missing:
        sys.exit(f"There is no frame called {', '.join(sorted(missing))}.")
    with Pool(min(3, len(jobs))) as pool:
        for name in pool.imap_unordered(draw, jobs, chunksize=1):
            size = sum(f.stat().st_size for f in (Path(__file__).resolve().parent.parent / "Frames" / name).iterdir())
            print(f"{name}: {size // 1024} KB")
