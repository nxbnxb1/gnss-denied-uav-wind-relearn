"""Trajectory figure of the final study: three measured wind cases, one flight each, at the blind speed of the proposal.
Columns: the whole procedure in the GNSS zone (true path); true path in the denied zone, seen from above (sideways
offset from the planned track, stretched); position error against blind distance; error of the wind estimate
(5 s running mean) against blind distance.
Usage: python scripts/make_fig_traj.py --wind data/wind --model models/tuner_2026-12-11.pt --out fig/trajectories"""
import argparse
import json
import multiprocessing as mp
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from sim import ai, flight
from sim.wind import Measured, Wind

ROOT = pathlib.Path(__file__).parent.parent
CASES = (700002, 700000, 701002)                      # where the proposal gains most / loses / loses most (final grid 2026-12-11)
PATTERN, N_C, V_D, T_APP = "circle", 2, 11.0, 60.0
METHODS = (("S0", "A  straight, default filter (baseline)", "#3d405b", "-"), ("S1", "C  pattern, default filter", "#e07a5f", "-"),
           ("S1n", "D- pattern, AI filter, no fine-tuning", "#1982c4", "-"), ("S1a", "D  pattern, AI filter", "#2a9d8f", "-"),
           ("S1+w", "oracle: pattern, true wind given", "#8d99ae", ":"))
_A = {}


def fly(cid):
    c = next(c for c in json.loads((ROOT / "config" / "wind_cases.json").read_text())["cases"] if c["id"] == cid)
    case = {"kind": "measured", "set": c["set"], "day": c["day"], "start": c["start"], "id": c["id"]}
    net = ai.load_net(_A["model"])
    rng = np.random.default_rng([20261206, case["id"]])
    series, _ = flight.make_wind(rng, case, Measured(_A["wind"]))
    wind, truth = Wind(series), flight.Truth(rng)
    lead = flight.lead_in(truth, wind, net=net)
    d = np.array([np.cos(truth.psi_d), np.sin(truth.psi_d)]); n = np.array([-d[1], d[0]])
    frame = lambda p, p0: np.column_stack([(p - p0) @ d, (p - p0) @ n])                    # noqa: E731
    st1 = flight._branch(lead); st1["path"] = []
    p_b = st1["q"].p[:2].copy()                                                           # first boundary crossing
    st1 = flight.pattern_arm(PATTERN, N_C, V_D, T_APP, truth, wind, st1)
    st0 = flight._branch(lead)
    st0 = flight.straight_arm(V_D, truth, wind, st0, st1["n_steps"], st1["k_rec"])
    g = np.array(st1["path"])
    out = dict(case=c, gnss=frame(g[:, 0:2], p_b), T_out=st1["t_h"] - flight.T_LEAD_END, legs={})
    for m, *_ in METHODS:
        st = st0 if m in flight.STRAIGHT else st1
        ekf, tuner, _ = flight.configure(m, st, wind)
        path, p0 = [], st["q"].p[:2].copy()
        res = flight.blind_leg(st, ekf, wind, V_D, truth.psi_d, tuner, path=path)
        p = np.array(path)
        out["legs"][m] = dict(true=frame(p[:, 0:2], p0), err=np.linalg.norm(p[:, 2:4] - p[:, 0:2], axis=1), L=res[50.0][0],
                              werr=np.linalg.norm(np.column_stack([np.convolve(p[:, 6 + j] - p[:, 4 + j], np.ones(25) / 25, "same") for j in (0, 1)]), axis=1))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--wind", default="data/wind")
    ap.add_argument("--model", default="models/tuner_2026-12-11.pt")
    ap.add_argument("--out", default="fig/trajectories")
    a = ap.parse_args()
    _A.update(wind=a.wind, model=a.model)
    with mp.Pool(3) as pool:
        R = pool.map(fly, CASES)
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9.5, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(3, 4, figsize=(19.5, 11.5), gridspec_kw=dict(width_ratios=[1.0, 1.3, 1.3, 1.3], hspace=0.42, wspace=0.24,
                                                                         left=0.045, right=0.99, top=0.9, bottom=0.11))
    for i, r in enumerate(R):
        c, g = r["case"], r["gnss"]
        a0, a1, a2, a3 = ax[i]
        a0.axvspan(0, max(120, g[:, 0].max() + 20), color="#f4d6d6", lw=0)
        a0.axvline(0, color="#b23a48", lw=1.2)
        a0.plot(g[:, 0], g[:, 1], color="#e07a5f", lw=1.3)
        a0.plot([g[0, 0]], [g[0, 1]], "o", color="#3d405b", ms=5)
        a0.annotate("no GNSS", xy=(0.985, 0.03), xycoords="axes fraction", ha="right", color="#b23a48", fontsize=8.5)
        a0.set_aspect("equal", adjustable="datalim")
        a0.set_xlabel("along the planned track [m] (boundary at 0)"); a0.set_ylabel("sideways [m]")
        a0.set_title(f"{c['set']} {c['day']}: mean wind {c['U']:.1f} m/s, gust {c['gust']:.2f}, drift {c['drift']:.2f} m/s\n"
                     f"with GNSS: in, back out, {PATTERN} x{N_C}, run-up {T_APP:.0f} s ({r['T_out']:.0f} s)", fontsize=9)
        x_max = 1.15 * max(r["legs"][m]["L"] for m, *_ in METHODS[:4])
        for m, lab, col, ls in METHODS:
            lg = r["legs"][m]
            keep = lg["true"][:, 0] <= x_max
            a1.plot(lg["true"][keep, 0], lg["true"][keep, 1], color=col, ls=ls, lw=1.6, label=lab)
            a2.plot(lg["true"][keep, 0], lg["err"][keep], color=col, ls=ls, lw=1.6)
            if m != "S1+w":
                a3.plot(lg["true"][keep, 0][12:-12], lg["werr"][keep][12:-12], color=col, ls=ls, lw=1.6)
        a1.axhline(0, color="k", lw=0.6)
        a1.set_xlim(0, x_max); a2.set_xlim(0, x_max); a3.set_xlim(0, x_max); a3.set_ylim(0, None)
        a3.set_xlabel("distance flown without GNSS [m]"); a3.set_ylabel("error of the wind estimate, 5 s mean [m/s]")
        a3.set_title("Wind estimate against the true wind", fontsize=9)
        a1.set_xlabel("distance flown without GNSS [m]"); a1.set_ylabel("true offset from the planned track [m]")
        a1.set_title("In the denied zone: where the vehicle really is (track = 0)", fontsize=9)
        a2.axhline(50, color="#b23a48", ls="--", lw=1.0)
        a2.set_ylim(0, 110)
        a2.set_xlabel("distance flown without GNSS [m]"); a2.set_ylabel("position error: true vs estimated [m]")
        a2.set_title("Position error; it reaches 50 m (W = 100 m) after [m]:\n"
                     + ",  ".join(f"{lab.split()[0].rstrip(':')} {r['legs'][m]['L']:.0f}" for m, lab, *_ in METHODS), fontsize=9)
        for a_ in (a0, a1, a2, a3):
            a_.grid(alpha=0.25)
    h, l = ax[0, 1].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, frameon=False, fontsize=10, bbox_to_anchor=(0.5, 0.025))
    fig.text(0.5, 0.955, f"One flight in each of three measured wind cases (proposal gains most / loses / loses most): 3DR Solo, blind flight at {V_D:.0f} m/s", ha="center", fontsize=13)
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(f"{out}.pdf"); fig.savefig(f"{out}.png", dpi=110)
    for r in R:
        print(r["case"]["set"], r["case"]["day"], {m: round(r["legs"][m]["L"]) for m, *_ in METHODS})
