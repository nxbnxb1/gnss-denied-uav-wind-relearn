"""PROBE, separate from the final grid: a few flights to test hypotheses about the blind leg. Not a result of the study.

One flight in each of three measured wind cases, one configuration, blind flight at V_HI only. Both arms (straight on,
pattern) fly the blind leg in seven ways that differ only in the filter:
  default   the default filter (reference of the probe)
  wind      the filter is given the true wind at every step
  wind+k    ... and the true drag scale
  all       ... and, at the boundary, the true attitude, velocity, accelerometer, gyro and heading bias
            (everything that can be estimated is right: what is left is sensor noise)
  qw10      default filter, wind process noise x10 from the boundary on (the same quantity the AI scales)
  qw30      default filter, wind process noise x30 from the boundary on
  ai        the AI module of 2026-12-10 (models/tuner_2026-12-10.pt), fine-tuned in flight
Questions: does the wind estimate of the default filter make up for the wrong drag scale (wind against wind+k)?
What is the real ceiling of each arm (all)? Is the filter too stiff on the wind in blind flight (qw10, qw30)?

Second probe (--probe entry): which part of the state at the boundary matters. Starting from "true wind + true drag
scale", one group of states is made true at a time (accelerometer bias; attitude = tilt and heading; velocity; gyro
and heading bias), and starting from "everything true" one group is left as the filter has it. One more leg has
everything true at the boundary but estimates wind and drag scale itself (what a perfect calibration before the
boundary would give without any oracle in blind flight).

Third probe (--probe best): what a perfect calibration before the boundary could give when nobody tells the filter
the wind in blind flight. Boundary state true; then also the true drag scale; then also the true wind AT the
boundary (the instantaneous one, or its mean over the last 60 s), after which the filter is on its own. Two more
legs keep the filter's own state but shrink its errors of accelerometer bias, drag scale and wind at the boundary
to one half and one quarter (how good the calibration has to be).

Fourth probe (--probe follow): can the filter see the wind change in blind flight at all? The most favourable case:
everything true at the boundary (also drag scale and the wind at that moment), then no oracle. The wind process
noise is opened (x3, x10, x30, or set from how much the true wind changed in the last 120 s with GNSS), or the wind
estimate is carried on along the trend of the last 60 s with GNSS (kept, or fading with a 60 s time constant).
If the wind estimate does not follow the true wind even here, the inertial sensors do not hold the information.

Step 0 of docs/DESIGN_AI_v2.md (--probe step0 --cases all): the reference without AI on all 15 measured wind cases.
Default filter; the filter that also estimated the drag scale while GNSS was available ("calibrated", no oracle
anywhere); both with the wind process noise opened in blind flight (x3, x10); and the AI module of 2026-12-10.
Usage: python scripts/probe_ladder.py --wind data/wind --out probe/ladder [--probe entry|best|follow|step0] [--cases all]"""
import argparse
import json
import multiprocessing as mp
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from sim import ai, flight, nav
from sim.wind import Measured, Wind

ROOT = pathlib.Path(__file__).parent.parent
CASES = (700002, 700000, 701002)                      # the three wind cases of docs/figures/trajectories_2026-12-11.pdf
PATTERN, N_C, V_D, T_APP = "circle", 2, flight.V_HI, 60.0
WAYS = (("default", "default filter", "#3d405b", "-"), ("wind", "true wind given", "#8d99ae", ":"),
        ("wind+k", "true wind + true drag scale", "#e9c46a", "-"), ("all", "everything true at the boundary (ceiling)", "#111111", "--"),
        ("qw10", "wind noise x10", "#e07a5f", "-"), ("qw30", "wind noise x30", "#b23a48", "-"), ("ai", "AI module (2026-12-10)", "#2a9d8f", "-"))
# flags of a way: wind, k (true wind / drag scale), bias, att, vel, gb (true at the boundary), qw10, qw30, ai
FLAGS = {"default": "", "wind": "wind", "wind+k": "wind k", "all": "wind k bias att vel gb", "qw10": "qw10", "qw30": "qw30", "ai": "ai"}
WAYS_ENTRY = (("wind+k", "true wind + true drag scale (start)", "#e9c46a", "-", "wind k"),
              ("+bias", "start + true accelerometer bias", "#e07a5f", "-", "wind k bias"),
              ("+att", "start + true attitude (tilt, heading)", "#1982c4", "-", "wind k att"),
              ("+vel", "start + true velocity", "#2a9d8f", "-", "wind k vel"),
              ("+gb", "start + true gyro and heading bias", "#9b5de5", "-", "wind k gb"),
              ("all-bias", "ceiling without the true accelerometer bias", "#e07a5f", "--", "wind k att vel gb"),
              ("all-att", "ceiling without the true attitude", "#1982c4", "--", "wind k bias vel gb"),
              ("all-vel", "ceiling without the true velocity", "#2a9d8f", "--", "wind k bias att gb"),
              ("all-gb", "ceiling without the true gyro and heading bias", "#9b5de5", "--", "wind k bias att vel"),
              ("all", "everything true at the boundary (ceiling)", "#111111", "--", "wind k bias att vel gb"),
              ("entry", "boundary state true, wind and drag scale estimated", "#b23a48", ":", "bias att vel gb"),
              ("default", "default filter", "#3d405b", "-", ""))
WAYS_BEST = (("default", "default filter", "#3d405b", "-", ""),
             ("a50", "default, errors of accel bias, drag scale, wind halved", "#e9c46a", "-", "a50"),
             ("a25", "default, the same errors quartered", "#e07a5f", "-", "a25"),
             ("entry", "boundary state true; wind and drag scale estimated", "#b23a48", ":", "bias att vel gb"),
             ("entry+k", "boundary state + drag scale true; wind estimated", "#9b5de5", "-", "bias att vel gb k"),
             ("best", "... + true wind at the boundary, then on its own", "#2a9d8f", "-", "bias att vel gb k w0"),
             ("best60", "... + mean true wind of the last 60 s, then on its own", "#1982c4", "-", "bias att vel gb k wm"),
             ("all", "everything true, true wind all the way (ceiling)", "#111111", "--", "wind k bias att vel gb"))
_B = "bias att vel gb k w0"
WAYS_FOLLOW = (("best", "perfect at the boundary, default wind noise", "#3d405b", "-", _B),
               ("qw3", "... wind noise x3", "#e9c46a", "-", _B + " qw3"),
               ("qw10", "... wind noise x10", "#e07a5f", "-", _B + " qw10"),
               ("qw30", "... wind noise x30", "#b23a48", "-", _B + " qw30"),
               ("qvol", "... wind noise from the last 120 s with GNSS", "#9b5de5", "-", _B + " qvol"),
               ("trend", "... wind carried on along the trend of the last 60 s", "#2a9d8f", "-", _B + " trend"),
               ("trend60", "... the same trend, fading (60 s)", "#1982c4", "-", _B + " trendfade"),
               ("all", "true wind all the way (ceiling)", "#111111", "--", "wind k bias att vel gb"))
WAYS_STEP0 = (("default", "default filter", "#3d405b", "-", ""),
              ("qw3", "default, wind noise x3", "#8d99ae", "-", "qw3"),
              ("qw10", "default, wind noise x10", "#8d99ae", ":", "qw10"),
              ("cal", "calibrated (drag scale estimated with GNSS)", "#e07a5f", "-", "kd"),
              ("cal+qw3", "calibrated, wind noise x3", "#2a9d8f", "-", "kd qw3"),
              ("cal+qw10", "calibrated, wind noise x10", "#1982c4", "-", "kd qw10"),
              ("ai", "AI module (2026-12-10)", "#9b5de5", "-", "ai"))
ARMS = (("straight", "S0a"), ("pattern", "S1a"))
_A = {}


def make_filter(flags, st, wind, truth, ai_method):
    f = set(flags.split())
    if "ai" in f:
        e, tuner, _ = flight.configure(ai_method, st, wind)
        return e, tuner
    e = st["kd" if "kd" in f else "ekf"].copy()
    e.t = st["t_h"]
    q, s = st["q"], st["sensors"]
    if "wind" in f:
        e.wind_truth = wind
        e.fix(nav.IW, wind(e.t)[:2])
    if "k" in f:
        e.fix(nav.IK, truth.k)
    if "att" in f:
        e.R = q.R.copy()
        e.fix(nav.ITH, 0.0)
    if "vel" in f:
        e.fix(nav.IV3, q.v)
    if "bias" in f:
        e.fix(nav.IBA, s.ba)
    if "gb" in f:
        e.fix(nav.IBG, s.bg)
        e.fix(nav.IMAG, s.bmag)
    if "w0" in f:
        e.fix(nav.IW, wind(e.t)[:2])
    if "wm" in f:
        e.fix(nav.IW, np.mean([wind(e.t - dt)[:2] for dt in np.arange(0.0, 60.0, 0.5)], 0))
    for a in (50, 25):
        if f"a{a}" in f:                                                   # shrink the filter's own errors, covariance untouched
            for idx, tru in ((nav.IBA, s.ba), (nav.IK, truth.k), (nav.IW, wind(e.t)[:2])):
                e.x[idx] = tru + a / 100 * (e.x[idx] - tru)
    if "qvol" in f:                                                        # random-walk rate that gives the change seen over 30 s
        h = np.array([wind(e.t - dt)[:2] for dt in np.arange(0.0, 120.0, 1.0)])
        e.q_wind = float(np.sqrt(np.mean((h[30:] - h[:-30]) ** 2)) / np.sqrt(30.0))
    if "trend" in f or "trendfade" in f:
        tt = np.arange(0.0, 60.0, 1.0)
        h = np.array([wind(e.t - dt)[:2] for dt in tt])
        slope = np.array([np.polyfit(-tt, h[:, j], 1)[0] for j in (0, 1)])    # m/s per s, least squares over the last 60 s
        tau, t0, pred = (60.0 if "trendfade" in f else None), e.t, e.predict

        def predict(a_m, w_m, dt, e=e, pred=pred):
            pred(a_m, w_m, dt)
            age = e.t - t0
            if tau is not None:
                e.x[nav.IW] += slope * np.exp(-age / tau) * dt
            elif age < 120.0:                                              # a kept trend is not carried beyond 120 s
                e.x[nav.IW] += slope * dt
        e.predict = predict
    for m in (3, 10, 30):
        if f"qw{m}" in f:
            e.q_wind = nav.Q_WIND * m
    return e, None


def smooth(x, n=25):
    return np.convolve(x, np.ones(n) / n, "same")


def fly(cid):
    c = next(c for c in json.loads((ROOT / "config" / "wind_cases.json").read_text())["cases"] if c["id"] == cid)
    case = {"kind": "measured", "set": c["set"], "day": c["day"], "start": c["start"], "id": c["id"]}
    net = ai.load_net(_A["model"])
    rng = np.random.default_rng([20261206, case["id"]])                   # the draws of the final grid
    series, _ = flight.make_wind(rng, case, Measured(_A["wind"]))
    wind, truth = Wind(series), flight.Truth(rng)
    lead = flight.lead_in(truth, wind, net=net)
    d = np.array([np.cos(truth.psi_d), np.sin(truth.psi_d)]); n = np.array([-d[1], d[0]])
    st1 = flight.pattern_arm(PATTERN, N_C, V_D, T_APP, truth, wind, flight._branch(lead))
    st0 = flight.straight_arm(V_D, truth, wind, flight._branch(lead), st1["n_steps"], st1["k_rec"])
    out = dict(case=c, k_true=truth.k.tolist(), legs={})
    for (arm, ai_method), st in zip(ARMS, (st0, st1)):
        for way, *rest in _A["ways"]:
            ekf, tuner = make_filter(rest[3], st, wind, truth, ai_method)
            q, s = st["q"], st["sensors"]
            entry = dict(wind=float(np.linalg.norm(ekf.x[nav.IW] - wind(st["t_h"])[:2])), k=float(np.abs(ekf.x[nav.IK] / truth.k - 1).max()),
                         bias=float(np.linalg.norm(ekf.x[nav.IBM] - s.ba[:2])), tilt=nav.att_error(ekf.R, q.R)[0], yaw=nav.att_error(ekf.R, q.R)[1],
                         vel=float(np.linalg.norm(ekf.x[nav.IV] - q.v[:2])))
            path = []
            res = flight.blind_leg(st, ekf, wind, V_D, truth.psi_d, tuner, path=path)
            p = np.array(path)
            e = p[:, 2:4] - p[:, 0:2]
            e = e - e[0]                                                  # error grown since the boundary
            x = (p[:, 0:2] - p[0, 0:2]) @ d
            wt, we = np.column_stack([smooth(p[:, 4]), smooth(p[:, 5])]), np.column_stack([smooth(p[:, 6]), smooth(p[:, 7])])
            m = slice(12, min(len(p) - 12, 600))                            # 5 s means over the first 120 s
            dt_, de_ = (wt[m] - wt[12]).ravel(), (we[m] - we[12]).ravel()
            at = lambda arr, t: float(arr[min(int(t * 5), len(arr) - 1)]) if len(arr) > int(t * 5) else float("nan")   # noqa: E731
            out["legs"][arm, way] = dict(
                L100=res[50.0][0], L200=res[100.0][0], entry=entry, x=x, err=np.linalg.norm(e, axis=1), along=e @ d, across=e @ n,
                wt_n=wt @ n, we_n=we @ n, werr=np.linalg.norm(we - wt, axis=1),
                a60=at(e @ d, 60), c60=at(e @ n, 60), werr60=float(np.linalg.norm(we - wt, axis=1)[12:300].mean()) if len(p) > 312 else float("nan"),
                follow=float(dt_ @ de_ / max(dt_ @ dt_, 1e-9)), dw_true=float(np.sqrt(np.mean((wt[m] - wt[12]) ** 2) * 2)))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--wind", default="data/wind")
    ap.add_argument("--model", default="models/tuner_2026-12-10.pt")
    ap.add_argument("--out", default="probe/ladder")
    ap.add_argument("--probe", default="ladder", choices=("ladder", "entry", "best", "follow", "step0"))
    ap.add_argument("--cases", default="three", choices=("three", "all"))
    a = ap.parse_args()
    WAYS = {"entry": WAYS_ENTRY, "best": WAYS_BEST, "follow": WAYS_FOLLOW, "step0": WAYS_STEP0}.get(a.probe) or tuple(w + (FLAGS[w[0]],) for w in WAYS)
    _A.update(wind=a.wind, model=a.model, ways=WAYS)
    if a.cases == "all":
        CASES = tuple(c["id"] for c in json.loads((ROOT / "config" / "wind_cases.json").read_text())["cases"])
    with mp.Pool(4) as pool:
        R = pool.map(fly, CASES, chunksize=1)
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    L = [f"# Probe '{a.probe}': what limits the blind leg ({PATTERN} x{N_C}, run-up {T_APP:.0f} s, blind at {V_D:.0f} m/s)", "",
         f"{len(R)} single flights, one per wind case. A probe to test hypotheses, NOT a result of the study: with so few flights",
         "only large and consistent differences mean anything.", ""]
    rows = ["case,arm,way,L100,L200,along60,across60,wind_err_0_60,follow,entry_wind,entry_k,entry_bias,entry_tilt,entry_yaw,entry_vel"]
    for r in R:
        c = r["case"]
        L += [f"## {c['set']} {c['day']}: mean wind {c['U']:.1f} m/s, gust {c['gust']:.2f}, drift {c['drift']:.2f} m/s; true drag scale x {r['k_true'][0]:.2f}, y {r['k_true'][1]:.2f}", "",
              "| arm | filter | blind distance W=100 [m] | W=200 [m] | error after 60 s: along / across [m] | wind error, mean of the first 60 s [m/s] | follow ratio (first 120 s) | at the boundary: wind error [m/s] | drag-scale error | accel-bias error [m/s^2] | tilt / heading error [deg] |",
              "|---|---|---|---|---|---|---|---|---|---|---|"]
        for arm, _ in ARMS:
            for way, lab, *_ in WAYS:
                g = r["legs"][arm, way]; en = g["entry"]
                L.append(f"| {arm} | {lab} | {g['L100']:.0f} | {g['L200']:.0f} | {g['a60']:+.1f} / {g['c60']:+.1f} | {g['werr60']:.2f} | {g['follow']:+.2f} | "
                         f"{en['wind']:.2f} | {100 * en['k']:.1f} % | {en['bias']:.3f} | {en['tilt']:.2f} / {en['yaw']:.2f} |")
                rows.append(",".join(str(v) for v in (c["id"], arm, way, round(g["L100"], 1), round(g["L200"], 1), round(g["a60"], 2), round(g["c60"], 2),
                                                      round(g["werr60"], 3), round(g["follow"], 3), round(en["wind"], 3), round(en["k"], 4),
                                                      round(en["bias"], 4), round(en["tilt"], 3), round(en["yaw"], 3), round(en["vel"], 3))))
        L += ["", f"True wind in the first 120 s of the straight arm's first leg changed by {r['legs']['straight', WAYS[0][0]]['dw_true']:.2f} m/s (rms, 5 s means).", ""]
    if len(R) > 3:                                                         # summary over the wind cases, paired with the first way
        L += ["## Summary over the wind cases", "",
              "Blind distance W = 100 m: median over the cases, and the paired difference to the first filter of the same arm",
              "(median of the per-case difference in %, cases won).", "",
              "| arm | filter | median distance [m] | median difference | cases won | median wind error, first 60 s [m/s] | median follow ratio |", "|---|---|---|---|---|---|---|"]
        for arm, _ in ARMS:
            base = np.array([r["legs"][arm, WAYS[0][0]]["L100"] for r in R])
            for way, lab, *_ in WAYS:
                v = np.array([r["legs"][arm, way]["L100"] for r in R])
                d = 100 * (v / base - 1)
                L.append(f"| {arm} | {lab} | {np.median(v):.0f} | {np.median(d):+.0f} % | {int((d > 0).sum())}/{len(R)} | "
                         f"{np.nanmedian([r['legs'][arm, way]['werr60'] for r in R]):.2f} | {np.median([r['legs'][arm, way]['follow'] for r in R]):+.2f} |")
        b0 = np.array([r["legs"]["straight", WAYS[0][0]]["L100"] for r in R])
        L += ["", "Pattern arm against the straight arm's first filter (the baseline of the study):", "",
              "| filter (pattern arm) | median difference | cases won |", "|---|---|---|"]
        for way, lab, *_ in WAYS:
            d = 100 * (np.array([r["legs"]["pattern", way]["L100"] for r in R]) / b0 - 1)
            L.append(f"| {lab} | {np.median(d):+.0f} % | {int((d > 0).sum())}/{len(R)} |")
        L.append("")
    L += ["Follow ratio: least-squares slope of the change of the wind estimate on the change of the true wind (5 s means, both axes,",
          "first 120 s of the leg): 1 = follows fully, 0 = does not follow. For the legs that are given the true wind it is 1 by construction.",
          "Position errors are counted from the boundary (the error already there is removed); the blind distance uses the full error, as in the study."]
    out.with_suffix(".md").write_text("\n".join(L) + "\n")
    out.with_suffix(".csv").write_text("\n".join(rows) + "\n")
    print("\n".join(L))
    if len(R) > 3:
        sys.exit(0)                                                        # the figure is drawn for three cases only

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 9.5, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(3, 4, figsize=(20, 12.5), gridspec_kw=dict(hspace=0.5, wspace=0.24, left=0.045, right=0.99, top=0.9, bottom=0.14))
    for i, r in enumerate(R):
        c = r["case"]
        for j, (arm, _) in enumerate(ARMS):
            a_e, a_w = ax[i, j], ax[i, 2 + j]
            x_max = 1.1 * max(r["legs"][arm, w]["L100"] for w, *_ in WAYS)
            for way, lab, col, ls, _f in WAYS:
                g = r["legs"][arm, way]
                k = g["x"] <= x_max
                a_e.plot(g["x"][k], g["err"][k], color=col, ls=ls, lw=1.6, label=lab)
                if way in ("default", "qw3", "qw10", "qw30", "qvol", "trend", "trend60", "ai", "entry", "best", "best60"):
                    a_w.plot(g["x"][k][12:-12], g["we_n"][k][12:-12], color=col, ls=ls, lw=1.6)
            g = max((r["legs"][arm, w] for w, *_ in WAYS if w != "all"), key=lambda g_: len(g_["x"]))   # longest leg without the oracle
            k = g["x"] <= x_max
            a_w.plot(g["x"][k][12:-12], g["wt_n"][k][12:-12], color="#1982c4", lw=2.4, alpha=0.55, label="true wind")
            a_e.axhline(50, color="#b23a48", ls="--", lw=1.0)
            a_e.set_xlim(0, x_max); a_e.set_ylim(0, 110); a_w.set_xlim(0, x_max)
            a_e.set_xlabel("distance flown without GNSS [m]"); a_w.set_xlabel("distance flown without GNSS [m]")
            a_e.set_ylabel("position error grown since the boundary [m]"); a_w.set_ylabel("wind across the track, 5 s mean [m/s]")
            a_e.set_title(f"{c['set']} {c['day']}, {arm} arm: position error", fontsize=9.5)
            a_w.set_title(f"{c['set']} {c['day']}, {arm} arm: true wind and estimates", fontsize=9.5)
            a_e.grid(alpha=0.25); a_w.grid(alpha=0.25)
    h, l = ax[0, 0].get_legend_handles_labels()
    h2, l2 = ax[0, 2].get_legend_handles_labels()
    fig.legend(h + h2, l + l2, loc="lower center", ncol=4, frameon=False, fontsize=10, bbox_to_anchor=(0.5, 0.012))
    fig.text(0.5, 0.955, f"Probe (not a study result): three single flights, {PATTERN} x{N_C}, run-up {T_APP:.0f} s, blind flight at {V_D:.0f} m/s",
             ha="center", fontsize=13)
    fig.savefig(f"{out}.pdf"); fig.savefig(f"{out}.png", dpi=105)
