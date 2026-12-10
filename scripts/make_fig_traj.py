"""Figure: what a flight looks like. One overview of the procedure and, for three measured-wind cases (short,
typical, long blind leg of the baseline), the true path in blind flight relative to where the filter believes
the vehicle is, and the position error against the distance flown.

Usage: python scripts/make_fig_traj.py --wind data/wind --out docs/figures/trajectories
"""
import argparse
import copy
import multiprocessing as mp
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from scripts.run_grid import GRIDS, wind_cases
from sim import flight
from sim.wind import Measured, Wind

PATTERN, N_C, V_D = "circle", 2, 8.0
METHODS = [("S0", "Bay thẳng, lọc cũ (baseline)", "#1F6FB2", "-"),
           ("S1", "Bay hình, lọc cũ", "#E08A1E", "-"),
           ("S1r", "Bay hình, lọc mới", "#C62828", "-"),
           ("S1+w", "Bay hình, biết gió thật (trần trên)", "#2E8B57", "--")]
_W = {}


def _init(root):
    _W["m"] = Measured(root)


def fly(case):
    rng = np.random.default_rng([20261206, case["id"]])
    series, _ = flight.make_wind(rng, case, _W["m"])
    if series is None:
        return None
    wind, truth = Wind(series), flight.Truth(rng, 1.0)
    lead = flight.lead_in(truth, wind, 1.0, with_rt=True)
    b0 = lead["q"].p[:2].copy()
    d = np.array([np.cos(truth.psi_d), np.sin(truth.psi_d)])
    n = np.array([-d[1], d[0]])
    st1 = copy.deepcopy(lead); st1["path"] = []
    try:
        st1 = flight.pattern_arm(PATTERN, N_C, V_D, truth, wind, st1)
    except RuntimeError:
        return None
    st0 = flight.straight_arm(V_D, truth, wind, copy.deepcopy(lead), st1["n_steps"], st1["k_rec"])
    g = np.array(st1["path"])
    k_pat, k_app = flight._mission(PATTERN, N_C, V_D)[4:6]
    out = {"case": case, "gnss": np.column_stack([(g[:, :2] - b0) @ d, (g[:, :2] - b0) @ n]), "k": (k_pat // 20, k_app // 20),
           "wind": float(np.linalg.norm(series[int(flight.T_LEAD_END * 10): int(st1["t_h"] * 10), :2].mean(0))), "legs": {}}
    for m, *_ in METHODS:
        st = st0 if m.startswith("S0") else st1
        ekf, _ = flight.configure(m, st, None, truth, wind, None)
        path = []
        res = flight.blind_leg(st, ekf, wind, V_D, truth.psi_d, path=path)
        a = np.array(path)
        e = a[:, :2] - a[:, 2:]                                            # true minus believed position
        out["legs"][m] = {"x": (a[:, :2] - st["q"].p[:2]) @ d, "y": e @ n, "err": np.linalg.norm(e, axis=1),
                          "L100": res[50.0][0], "L200": res[100.0][0]}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wind", default="data/wind")
    ap.add_argument("--out", default="docs/figures/trajectories")
    ap.add_argument("--n", type=int, default=13)
    a = ap.parse_args()
    cases = [c for c in wind_cases(GRIDS["noai"], Measured(a.wind)) if c["id"] % 100 == 0]
    cases = cases[:: max(1, len(cases) // a.n)]
    with mp.Pool(initializer=_init, initargs=(a.wind,)) as pool:
        flights = [f for f in pool.map(fly, cases) if f is not None]
    flights.sort(key=lambda f: f["legs"]["S0"]["L100"])
    for f in flights:
        print(f["case"]["set"], f["case"]["day"], f"wind {f['wind']:.1f} m/s", {m: round(v["L100"]) for m, v in f["legs"].items()})
    pick = [flights[int(round(q * (len(flights) - 1)))] for q in (0.2, 0.5, 0.8)]

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42})
    fig = plt.figure(figsize=(11, 13.5))
    gs = fig.add_gridspec(4, 2, height_ratios=[1.25, 1, 1, 1], hspace=0.8, wspace=0.2, left=0.07, right=0.98, top=0.955, bottom=0.09)

    ax = fig.add_subplot(gs[0, :])
    f = pick[1]; g = f["gnss"]; k1, k2 = f["k"]
    x_hi = 260.0
    ax.axvspan(0, x_hi, color="#E9E9E9", zorder=0)
    ax.axvline(0, color="#555555", lw=1.2)
    ax.plot([-500, 0], [0, 0], color="#888888", lw=1.6, ls=(0, (4, 2)), label="1. Bay tới ranh giới (500 m, có GNSS)")
    for seg, col, lab in ((slice(0, k1 + 1), "#7B4FA3", "2. Vào vùng mất GNSS 5 s, nhận ra, quay ra"),
                          (slice(k1, k2 + 1), "#E08A1E", "3. Bay hình để học lại gió (2 vòng tròn)"),
                          (slice(k2, None), "#1F6FB2", "4. Về lại đường bay cũ, lấy đà 30 s")):
        ax.plot(g[seg, 0], g[seg, 1], color=col, lw=1.8, label=lab)
    ax.annotate("", xy=(x_hi - 15, 0), xytext=(15, 0), arrowprops=dict(arrowstyle="-|>", color="#C62828", lw=1.8))
    ax.plot([], [], color="#C62828", lw=1.8, label="5. Bay mù thẳng vào (các hình dưới)")
    ax.set_aspect("equal")
    ax.set_xlim(min(-520, g[:, 0].min() - 30), x_hi)
    pad = 40
    ax.set_ylim(max(g[:, 1].max(), 60) + pad, min(g[:, 1].min(), -60) - pad)          # east to the right of the track = down
    ax.text(x_hi - 8, ax.get_ylim()[1] + 12, "vùng mất GNSS", ha="right", va="top", color="#555555")
    ax.set_xlabel("dọc đường bay [m] (0 = ranh giới)"); ax.set_ylabel("ngang đường bay [m]")
    fig.text(0.07, 0.975, f"Quy trình của nhánh bay hình, nhìn từ trên xuống (đường bay thật; gió {f['case']['set']} {f['case']['day']})", fontweight="bold", fontsize=10)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, frameon=False)

    names = ("Ca bay mù ngắn", "Ca điển hình", "Ca bay mù dài")
    for r, (f, name) in enumerate(zip(pick, names), start=1):
        a1, a2 = fig.add_subplot(gs[r, 0]), fig.add_subplot(gs[r, 1])
        x_max = max(v["x"][-1] for m, v in f["legs"].items() if "+w" not in m) * 1.25     # the oracle curve is cut here
        a1.axhspan(-50, 50, color="#DDEBF7", zorder=0); a1.axhline(0, color="#555555", lw=0.8)
        for hw in (50, 100):
            a2.axhline(hw, color="#555555", lw=0.8, ls=":")
        for m, lab, col, ls in METHODS:
            v = f["legs"][m]
            a1.plot(v["x"], v["y"], color=col, ls=ls, lw=1.5)
            a2.plot(v["x"], v["err"], color=col, ls=ls, lw=1.5, label=lab)
            i = int(np.argmax(v["err"] > 50)) if (v["err"] > 50).any() else None
            if i is not None:
                a1.plot(v["x"][i], v["y"][i], "o", color=col, ms=5); a2.plot(v["x"][i], v["err"][i], "o", color=col, ms=5)
        a1.set_xlim(0, x_max); a2.set_xlim(0, x_max); a1.set_ylim(-110, 110); a2.set_ylim(0, 110)
        a1.set_ylabel("lệch ngang thật [m]"); a2.set_ylabel("sai số vị trí [m]")
        a1.set_title(f"{name}: {f['case']['set']} {f['case']['day']}, gió trung bình {f['wind']:.1f} m/s", loc="left", fontweight="bold")
        a2.set_title("Sai số vị trí. Vượt 50 m (chấm tròn) sau: " + " / ".join(f"{f['legs'][m]['L100']:.0f}" for m, *_ in METHODS) + " m",
                     loc="left", fontsize=9)
        if r == 3:
            h, l = a2.get_legend_handles_labels()
            fig.legend(h, l, loc="lower center", ncol=4, frameon=False, fontsize=9, bbox_to_anchor=(0.5, 0.012),
                       title="Bốn cách bay (các số trên tiêu đề hình bên phải xếp theo đúng thứ tự này)", title_fontsize=9)
        a1.set_xlabel("quãng đã bay mù [m]"); a2.set_xlabel("quãng đã bay mù [m]")
        if r == 1:
            a1.text(0.99, 0.04, "dải xanh nhạt: lệch ngang trong ±50 m; đường 0: nơi bộ lọc tin là mình đang bay", transform=a1.transAxes,
                    ha="right", va="bottom", fontsize=7.5, color="#444444")
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out.with_suffix(".pdf")); fig.savefig(out.with_suffix(".png"), dpi=110)


if __name__ == "__main__":
    main()
