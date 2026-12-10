"""Overview figures of the final grid from the shard results (no flight is flown here).
Page 1: every wind case x blind speed, spread of the blind distance over the 36 design cells, groups A-D.
Page 2: every flight, each group against the baseline A in the same flight.
Usage: python scripts/make_fig_overview.py results docs/figures/overview"""
import csv
import glob
import json
import pathlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages

ROOT = pathlib.Path(__file__).parent.parent
G = (("S0", "A  straight, default filter (baseline)", "#3d405b"), ("S0a", "B  straight, AI filter", "#1982c4"),
     ("S1", "C  pattern, default filter", "#e07a5f"), ("S1a", "D  pattern, AI filter (E at 11 m/s)", "#2a9d8f"))
rows = []
for f in sorted(glob.glob(f"{sys.argv[1]}/*.csv")):
    rows += [r for r in csv.DictReader(open(f)) if r["method"] != "ERROR"]
out = sys.argv[2] if len(sys.argv) > 2 else "overview"
cases = json.loads((ROOT / "config" / "wind_cases.json").read_text())["cases"]
speeds = sorted({float(r["V_D"]) for r in rows})
L = {}
for r in rows:
    L[(r["flight_id"], r["method"])] = float(r["L100"])
info = {r["flight_id"]: r for r in rows}
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})

with PdfPages(out + ".pdf") as pdf:
    # ---- page 1
    fig, ax = plt.subplots(3, 5, figsize=(17, 10.5), gridspec_kw=dict(left=0.05, right=0.99, top=0.88, bottom=0.11, hspace=0.42, wspace=0.22))
    for c in cases:
        si, j = (c["id"] - 700000) // 1000, c["id"] % 1000
        a = ax[si, j]
        for vi, v in enumerate(speeds):
            fl = [f for f, r in info.items() if int(r["case_id"]) == c["id"] and float(r["V_D"]) == v]
            for gi, (m, lab, col) in enumerate(G):
                x = np.array([L[(f, m)] for f in fl if (f, m) in L])
                if not len(x):
                    continue
                pos = vi + (gi - 1.5) * 0.19
                bp = a.boxplot([x], positions=[pos], widths=0.15, whis=(0, 100), patch_artist=True, showfliers=False,
                               medianprops=dict(color="white", lw=1.4), whiskerprops=dict(color=col, lw=1), capprops=dict(color=col, lw=1))
                bp["boxes"][0].set(facecolor=col, edgecolor=col)
        a.set_xticks(range(len(speeds))); a.set_xticklabels([f"{v:.0f}" for v in speeds])
        a.set_xlim(-0.6, len(speeds) - 0.4); a.set_ylim(0, None); a.grid(axis="y", alpha=0.25)
        a.set_title(f"{c['set']} {c['day']}\nwind {c['U']:.1f} m/s, gust {c['gust']:.2f}, drift {c['drift']:.2f}", fontsize=9)
        if si == 2:
            a.set_xlabel("blind speed [m/s]")
        if j == 0:
            a.set_ylabel("blind distance, W = 100 m [m]")
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=col) for _, _, col in G], [lab for _, lab, _ in G], loc="lower center", ncol=4, frameon=False,
               fontsize=10.5, bbox_to_anchor=(0.5, 0.015))
    fig.text(0.5, 0.955, "All 15 measured wind cases: blind distance of the groups A-D at each blind speed\n"
             "box = middle half, whiskers = smallest and largest, white line = median of the 36 flights (4 patterns x 3 cycle counts x 3 run-ups)",
             ha="center", fontsize=12)
    pdf.savefig(fig); fig.savefig(out + "_1.png", dpi=95); plt.close(fig)
    # ---- page 2
    fig, ax = plt.subplots(1, 3, figsize=(17, 6.6), gridspec_kw=dict(left=0.05, right=0.99, top=0.83, bottom=0.2, wspace=0.16))
    cols = ["#577590", "#43aa8b", "#f9c74f", "#f94144"]
    fl = sorted(info, key=int)
    for a, (m, lab, _) in zip(ax, G[1:]):
        ok = [f for f in fl if (f, m) in L and (f, "S0") in L]
        x = np.array([L[(f, "S0")] for f in ok]); y = np.array([L[(f, m)] for f in ok]); v = np.array([float(info[f]["V_D"]) for f in ok])
        for vi, s in enumerate(speeds):
            k = v == s
            a.scatter(x[k], y[k], s=7, color=cols[vi], alpha=0.55, lw=0, label=f"{s:.0f} m/s", rasterized=True)
        lim = (60, 9000)
        a.plot(lim, lim, color="k", lw=0.9)
        a.set_xscale("log"); a.set_yscale("log"); a.set_xlim(lim); a.set_ylim(lim); a.set_aspect("equal"); a.grid(alpha=0.25, which="both", lw=0.4)
        a.set_xlabel("A: straight, default filter (baseline) [m]"); a.set_ylabel(f"{lab.split('(')[0].strip()} [m]")
        d = 100 * (y - x) / np.maximum(x, 1)
        a.set_title(f"{lab.split('(')[0].strip()}\nbetter than the baseline in {100 * np.mean(y > x):.0f} % of {len(x)} flights, "
                    f"median difference {np.median(d):+.1f} %", fontsize=10)
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=10.5, markerscale=3, title="blind speed", bbox_to_anchor=(0.5, 0.01))
    fig.text(0.5, 0.945, "Every flight of the final grid: blind distance (W = 100 m) of a group against the baseline in the same flight; "
             "points above the line are better than the baseline", ha="center", fontsize=12)
    pdf.savefig(fig, dpi=200); fig.savefig(out + "_2.png", dpi=95); plt.close(fig)
print("flights", len(info) // 1, "rows", len(rows))
