"""Statistics of the compressed wind files: prints a markdown table per day and per set."""
import pathlib
import sys

import numpy as np

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "data/wind")
print("| Set | Day | Valid % | 10-min mean: median | p90 | max | Max gust | Median turbulence intensity |")
print("|---|---|---|---|---|---|---|---|")
for sd in sorted(p for p in root.iterdir() if p.is_dir()):
    allm = []
    for f in sorted(sd.glob("*.npz")):
        d = np.load(f)
        fs, g = int(d["fs"]), d["ned_cms"]
        ok = g[:, 0] != -32768
        sp = np.where(ok, np.hypot(g[:, 0].astype(float), g[:, 1]) / 100, np.nan)
        blk = sp[: len(sp) // (600 * fs) * 600 * fs].reshape(-1, 600 * fs)
        good = np.isfinite(blk).mean(axis=1) > 0.9
        with np.errstate(all="ignore"):
            m, s = np.nanmean(blk[good], axis=1), np.nanstd(blk[good], axis=1)
        allm.append(m)
        if len(m) == 0:
            print(f"| {sd.name} | {f.stem} | {100 * ok.mean():.1f} | – | – | – | – | – |")
            continue
        print(f"| {sd.name} | {f.stem} | {100 * ok.mean():.1f} | {np.median(m):.2f} | {np.percentile(m, 90):.2f} | "
              f"{m.max():.2f} | {np.nanmax(sp):.2f} | {np.median(s / np.maximum(m, 0.1)):.2f} |")
    if allm and len(np.concatenate(allm)):
        a = np.concatenate(allm)
        print(f"| **{sd.name}** | **{len(allm)} days, {len(a)} 10-min intervals** | | **{np.median(a):.2f}** | **{np.percentile(a, 90):.2f}** | "
              f"**{a.max():.2f}** | | light <3: {100 * (a < 3).mean():.0f} %, moderate 3–6: {100 * ((a >= 3) & (a < 6)).mean():.0f} %, strong ≥6: {100 * (a >= 6).mean():.0f} % |")
