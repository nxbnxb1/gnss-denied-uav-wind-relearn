"""Choose N measured wind cases per data set that differ from each other as much as possible.

The choice uses the wind only (no flight result), so it cannot be tuned to any method. For every usable day a
candidate segment starts every 30 minutes. Three numbers describe a segment (horizontal wind):
  U      mean wind speed: length of the mean wind vector over the segment [m/s]
  gust   fast fluctuation: RMS of the wind minus its 60 s moving average [m/s]
  drift  slow change: RMS change of the 30 s mean wind vector over 60 s [m/s]  (what moves a vehicle that holds its wind estimate)
Selection per set, in the space of the standardised logarithms of (U, gust, drift): start with the segment closest
to the set median (the typical one), then add the segment farthest from all chosen ones, never two from one day.

Usage: python scripts/select_wind.py --wind data/wind --n 5 --out config/wind_cases.json
"""
import argparse
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from sim import flight
from sim.wind import FS, Measured

T = flight.T_LEAD_END + flight.T_GNSS_MAX + flight.T_BLIND + flight.T_TAIL
STEP = 1800
U_MAX = 10.0                 # m/s, segments with a stronger mean wind are left out (the vehicle could not fly the mission)


def box(x, n):
    c = np.cumsum(np.vstack([np.zeros((1, x.shape[1])), x]), axis=0)
    return (c[n:] - c[:-n]) / n


def features(x):
    h = x[:, :2]
    U = float(np.linalg.norm(h.mean(0)))
    m60 = box(h, 60 * FS)
    gust = float(np.sqrt(((h[30 * FS: 30 * FS + len(m60)] - m60) ** 2).sum(1).mean()))
    m30 = box(h, 30 * FS)
    d = m30[60 * FS:] - m30[:-60 * FS]
    drift = float(np.sqrt((d ** 2).sum(1).mean()))
    return U, gust, drift, float(np.linalg.norm(h, axis=1).max())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--wind", default="data/wind")
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--out", default="config/wind_cases.json")
    a = ap.parse_args()
    M = Measured(a.wind)
    chosen = []
    for si, name in enumerate(M.sets()):
        cand = []
        for day in M.days(name, "all"):
            for start in range(0, 86400 - int(T) - 1, STEP):
                x = M.segment(name, day, float(start), T)
                if x is not None:
                    U, gust, drift, peak = features(x)
                    if U <= U_MAX:
                        cand.append(dict(set=name, day=day, start=float(start), U=U, gust=gust, drift=drift, peak=peak))
        F = np.log(np.array([[c["U"], c["gust"], c["drift"]] for c in cand]) + 0.05)
        Z = (F - np.median(F, 0)) / (np.percentile(F, 75, 0) - np.percentile(F, 25, 0) + 1e-9)
        Z = np.clip(Z, -3, 3)                                     # one freak value must not decide the choice
        pick = [int(np.argmin((Z ** 2).sum(1)))]
        while len(pick) < a.n:
            dmin = np.min([((Z - Z[i]) ** 2).sum(1) for i in pick], axis=0)
            for i in pick:
                dmin[[c["day"] == cand[i]["day"] for c in cand]] = -1.0
            pick.append(int(np.argmax(dmin)))
        print(f"\n### {name}: {len(cand)} candidate segments on {len({c['day'] for c in cand})} days\n")
        print("| | U [m/s] | gust [m/s] | drift [m/s] |\n|---|---|---|---|")
        for q, lab in ((10, "10 %"), (50, "median"), (90, "90 %")):
            print(f"| all candidates, {lab} | " + " | ".join(f"{np.percentile([c[k] for c in cand], q):.2f}" for k in ("U", "gust", "drift")) + " |")
        print("\n| # | Day | Start | U [m/s] | gust [m/s] | drift [m/s] | peak [m/s] |\n|---|---|---|---|---|---|---|")
        for j, i in enumerate(sorted(pick, key=lambda i: cand[i]["U"])):
            c = dict(cand[i], id=700000 + 1000 * si + j)
            chosen.append(c)
            print(f"| {j + 1} | {c['day']} | {int(c['start']) // 3600:02d}:{int(c['start']) % 3600 // 60:02d} | {c['U']:.2f} | {c['gust']:.2f} | {c['drift']:.2f} | {c['peak']:.1f} |")
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"T": T, "cases": [{k: (round(v, 3) if isinstance(v, float) else v) for k, v in c.items()} for c in chosen]}, indent=1) + "\n")


if __name__ == "__main__":
    main()
