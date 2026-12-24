"""Vaultborn - read a frame recording of the game and say, per marked stretch, where the time went.

The test pilot's level views (vb.Debug.AutoRun 9) and preset sweep (10) start the engine's own frame recorder
("csvprofile") and mark the frame at which each measuring window begins (an event named after the view or the
preset). The recorder writes Saved/Profiling/CSV/Profile(<date>).csv: one row per frame, with the time of the
whole frame, of the game code, of the render code and of the graphics card, the number of draw calls and the
graphics memory in use. This script averages each window: from its event to the next one, at most --seconds long.

    python Tools/Run/read_frame_profile.py                 (the newest recording)
    python Tools/Run/read_frame_profile.py <file.csv> --seconds 1.0

Reading the table: "frame" is what the player gets. If "gpu" is close to it, the graphics card is the limit; if
"game" or "render" is, the processor is.
"""

import csv
import glob
import os
import sys

COLUMNS = (("frame", "FrameTime"), ("game", "GameThreadTime"), ("render", "RenderThreadTime"), ("gpu", "GPUTime"),
           ("draws", "RHI/DrawCalls"), ("tris k", "RHI/PrimitivesDrawn"), ("vram MB", "GPUMem/LocalUsedMB"))


def newest():
    here = os.path.dirname(os.path.abspath(__file__))
    files = glob.glob(os.path.join(here, "..", "..", "Saved", "Profiling", "CSV", "*.csv"))
    if not files:
        sys.exit("no recording in Saved/Profiling/CSV")
    return max(files, key=os.path.getmtime)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    seconds = float(sys.argv[sys.argv.index("--seconds") + 1]) if "--seconds" in sys.argv else 1.0
    path = args[0] if args else newest()
    with open(path, encoding="utf-8", errors="replace", newline="") as handle:
        rows = list(csv.reader(handle))
    head = rows[0]
    at = {name: head.index(name) for name in ("EVENTS",) + tuple(c for _, c in COLUMNS) if name in head}
    frames = [r for r in rows[1:] if len(r) == len(head) and r[at["FrameTime"]].replace(".", "", 1).isdigit()]
    starts = [(i, r[at["EVENTS"]]) for i, r in enumerate(frames) if r[at["EVENTS"]].strip()]
    print(f"{os.path.basename(path)}: {len(frames)} frames, {len(starts)} marked stretches, {seconds:g} s each")
    print(f"{'stretch':<24}{'frames':>7}" + "".join(f"{label:>9}" for label, _ in COLUMNS))
    for n, (first, name) in enumerate(starts):
        last = starts[n + 1][0] if n + 1 < len(starts) else len(frames)
        window, spent = [], 0.0
        for row in frames[first:last]:
            window.append(row)
            spent += float(row[at["FrameTime"]]) / 1000.0
            if spent >= seconds:
                break
        cells = []
        for label, column in COLUMNS:
            if column not in at:
                cells.append(f"{'-':>9}")
                continue
            mean = sum(float(r[at[column]] or 0.0) for r in window) / len(window)
            cells.append(f"{mean / 1000.0:>9.0f}" if label == "tris k" else f"{mean:>9.1f}")
        print(f"{name.strip(';')[:23]:<24}{len(window):>7}" + "".join(cells))


if __name__ == "__main__":
    main()
