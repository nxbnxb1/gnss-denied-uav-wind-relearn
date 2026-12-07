"""Merge the shard results of a grid and write the report (markdown) with paired comparisons.

Statistics: for two methods on the SAME flight (same wind, same vehicle, same sensor noise) the paired log-ratio of
the blind distance is taken; the report gives its median as a percentage and a 90 % bootstrap interval, resampling
whole clusters (a measured day, or a Dryden case) because flights inside a cluster are not independent.
Verdicts: "benefit" (interval above 0), "harmful" (below 0), "negligible" (inside +-5 %), otherwise "unclear".
Usage: python scripts/merge_grid.py results/ [--train models/train_report.json] > report.md"""
import argparse
import csv
import glob
import json
import sys
from collections import defaultdict

import numpy as np

COMPARE = [("S4", "S0", "PROPOSED (turn back, pattern, AI) vs straight on"),
           ("S1", "S0", "pattern flight vs straight on (baseline filter)"),
           ("S0a", "S0", "AI without pattern vs straight on"),
           ("S4", "S0a", "pattern + AI vs AI without pattern"),
           ("S1t", "S0t", "pattern flight vs straight on (baseline filter, alternative tuning)"),
           ("S0t", "S0", "alternative tuning vs default tuning, straight on"),
           ("S1t", "S1", "alternative tuning vs default tuning, after pattern"),
           ("S4", "S1", "baseline filter + AI vs baseline filter"),
           ("S1r", "S0", "pattern + real-time filter vs BASELINE (old filter, straight on)"), ("S0r", "S0", "real-time filter vs old filter, both straight on"),
           ("S1r", "S0r", "pattern vs straight on, both with the real-time filter"), ("S1r", "S1", "real-time filter vs old filter, both after the pattern"),
           ("S1+w", "S1", "ORACLE true wind in blind flight vs baseline"), ("S1+w", "S0+w", "pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind)"), ("S4", "S2", "AI vs classical batch observer"), ("S2", "S1", "classical batch observer vs baseline filter"),
           ("S5", "S4", "oracle vs AI (head-room left)")]
ABL = [("S4-hand", "S1", "AI at hand-over only vs baseline"), ("S4-blind", "S1", "AI in blind flight only vs baseline"),
       ("S4-hand", "S4", "AI switched off in blind flight"), ("S4-blind", "S4", "AI not used at hand-over"),
       ("S4-rep", "S4", "AI report overwrites the filter instead of being fused"),
       ("S4-1h", "S4", "single head instead of 9 wind bands"),
       ("S4-noins", "S4", "AI without the integrated-accelerometer channels"),
       ("S1+w", "S1", "ORACLE true wind"), ("S1+kb", "S1", "ORACLE true drag coefficient and biases")]


def load(folder):
    rows = []
    for f in sorted(glob.glob(f"{folder}/**/*.csv", recursive=True)):
        rows += list(csv.DictReader(open(f)))
    return rows


def cluster(r):
    return f"{r['wind_set']}-{r['wind_day']}" if r["wind_kind"] == "measured" else f"dryden-{r['case_id']}"


def paired(by_flight, a, b, key, sel=lambda r: True):
    """Returns (log ratios, cluster labels) over flights that have both methods."""
    x, c = [], []
    for fl in by_flight.values():
        if a in fl and b in fl and sel(fl[a]):
            x.append(np.log(max(float(fl[a][key]), 1.0) / max(float(fl[b][key]), 1.0)))
            c.append(cluster(fl[a]))
    return np.array(x), np.array(c)


def boot(x, c, n=2000, seed=0):
    if len(x) < 5:
        return None
    rng = np.random.default_rng(seed)
    groups = [x[c == g] for g in np.unique(c)]
    med = []
    for _ in range(n):
        pick = rng.integers(0, len(groups), len(groups))
        med.append(np.median(np.concatenate([groups[i] for i in pick])))
    lo, hi = np.percentile(med, [5, 95])
    return np.median(x), lo, hi, len(x), len(groups)


def verdict(lo, hi):
    if lo > 0:
        return "benefit"
    if hi < 0:
        return "harmful"
    if lo > np.log(0.95) and hi < np.log(1.05):
        return "negligible"
    return "unclear"


def pct(v):
    return f"{100 * (np.exp(v) - 1):+.0f} %"


def table(by_flight, pairs, key, sel=lambda r: True):
    out = ["| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |", "|---|---|---|---|---|---|"]
    for a, b, text in pairs:
        r = boot(*paired(by_flight, a, b, key, sel))
        if r is None:
            out.append(f"| {text} | {a} vs {b} | – | – | too few | – |")
        else:
            m, lo, hi, n, g = r
            out.append(f"| {text} | {a} vs {b} | {pct(m)} | {pct(lo)} … {pct(hi)} | {n} ({g}) | {verdict(lo, hi)} |")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--train", default="")
    a = ap.parse_args()
    rows = load(a.folder)
    errs = [r for r in rows if r["method"] == "ERROR"]
    rows = [r for r in rows if r["method"] != "ERROR"]
    all_rows = rows
    rows = [r for r in rows if float(r["scale"]) == 1.0]          # main tables: nominal sensor errors
    by_flight = defaultdict(dict)
    for r in rows:
        by_flight[r["flight_id"]][r["method"]] = r
    P = print
    shards = {r["shard"]: (int(r["done"]), int(r["planned"])) for r in rows}
    done, planned = sum(v[0] for v in shards.values()), sum(v[1] for v in shards.values())
    P(f"# Grid report\n\nCommit `{rows[0]['commit']}`, grid `{rows[0]['grid']}`, airframe `{rows[0].get('uav', 'uav')}`, run-up {rows[0].get('t_app', '?')} s, accelerometer bias {rows[0].get('acc_bias', '?')} m/s^2. Flights finished: {done} of {planned} planned in {len(shards)} shards; "
      f"{len(rows)} result rows; {len(errs)} flights raised an error.\n")
    sets = defaultdict(int)
    for fl in by_flight.values():
        r = next(iter(fl.values())); sets[r["wind_set"]] += 1
    P("Wind: " + ", ".join(f"{k} {v} flights" for k, v in sorted(sets.items())) + ".\n")

    P("## 1. Checks\n")
    # placebo: S0 never flies the pattern, so it must not depend on the pattern factor
    s0 = defaultdict(set)
    for fl in by_flight.values():
        if "S0" in fl:
            r = fl["S0"]; s0[(r["case_id"], r["T_out"], r["V_D"], r["scale"])].add(round(float(r["L100"]), 6))
    n0 = defaultdict(int)
    for fl in by_flight.values():
        if "S0" in fl:
            r = fl["S0"]; n0[(r["case_id"], r["T_out"], r["V_D"], r["scale"])] += 1
    multi = [v for k, v in s0.items() if n0[k] > 1]
    P(f"- Placebo / determinism: S0 (no pattern) gave identical results in {sum(len(v) == 1 for v in multi)} of {len(multi)} "
      f"groups of flights that share the wind case, the time before the boundary and the speed.")
    tb = [len({r["t_blind"] for r in fl.values()}) == 1 for fl in by_flight.values() if all("t_blind" in r and r["t_blind"] for r in fl.values())]
    if tb:
        P(f"- Same wind in blind flight: in {sum(tb)} of {len(tb)} flights every method (straight arm and pattern arm) starts "
          f"its blind leg at the same time of the wind series.")
    worse = tot = 0
    for fl in by_flight.values():
        if "S5" in fl:
            for m, r in fl.items():
                if m != "S5" and "+" not in m:
                    tot += 1
                    worse += float(r["L100"]) > float(fl["S5"]["L100"]) * 1.02 and fl["S5"]["cens100"] == "0"
    P(f"- Oracle: a realistic method beat the full oracle S5 by more than 2 % in {worse} of {tot} cases "
      f"({100 * worse / max(tot, 1):.1f} %; should be small).")
    P(f"- Blind legs that reached the technical time limit before leaving the widest corridor (W = 200 m): "
      + ", ".join(f"{m} {100 * np.mean([r['cens200'] == '1' for r in rows if r['method'] == m] or [0]):.1f} %" for m in ("S0", "S1", "S0a", "S4", "S2", "S1+w", "S5")) + ".\n")

    for key, name in (("L100", "W = 100 m"), ("L200", "W = 200 m")):
        P(f"## 2. Blind distance, {name}\n")
        P("| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at the boundary [m/s] | k error | accel-bias error [m/s²] | tilt error [deg] | heading error [deg] |\n|---|---|---|---|---|---|---|---|---|---|")
        for m in ["S0", "S1", "S0r", "S1r", "S0a", "S4", "S0t", "S1t", "S2", "S0+w", "S1+w", "S5"]:
            v = np.array([float(r[key]) for r in rows if r["method"] == m])
            if len(v):
                e = [np.median([float(r[k]) for r in rows if r["method"] == m]) for k in ("err_w", "err_k", "err_b", "err_tilt", "err_yaw")]
                P(f"| {m} | {np.median(v):.0f} | {np.percentile(v, 25):.0f} | {np.percentile(v, 75):.0f} | {len(v)} | {e[0]:.2f} | {100 * e[1]:.0f} % | {e[2]:.2f} | {e[3]:.2f} | {e[4]:.2f} |")
        P("\nPaired comparisons, all wind:\n")
        P("\n".join(table(by_flight, COMPARE, key)))
        for kind in ("measured", "dryden"):
            P(f"\nPaired comparisons, {kind} wind only:\n")
            P("\n".join(table(by_flight, COMPARE, key, lambda r, kind=kind: r["wind_kind"] == kind)))
        if any(r.get("wind_seen") == "0" and r["wind_kind"] == "measured" for r in rows):
            P("\nPaired comparisons, measured wind, only days never used in a trial grid:\n")
            P("\n".join(table(by_flight, COMPARE, key, lambda r: r["wind_kind"] == "measured" and r.get("wind_seen") == "0")))
        P("")

    if any(r.get("ea30") for r in rows):
        P("## 2a. Diagnostics: position error grown since the boundary (median of the absolute value [m]; along / across the track)\n")
        P("| Method | velocity error at the boundary [m/s] | 10 s | 30 s | 60 s | flights |\n|---|---|---|---|---|---|")
        for m in ["S0", "S1", "S0r", "S1r", "S0+w", "S1+w"]:
            sub = [r for r in rows if r["method"] == m]
            if sub:
                cells = []
                for T_e in (10, 30, 60):
                    v = np.abs([[float(r[f"ea{T_e}"]), float(r[f"ec{T_e}"])] for r in sub if r.get(f"ea{T_e}")])
                    cells.append(f"{np.median(v[:, 0]):.1f} / {np.median(v[:, 1]):.1f}" if len(v) else "–")
                P(f"| {m} | {np.median([float(r['err_v']) for r in sub]):.2f} | " + " | ".join(cells) + f" | {len(sub)} |")
        if any(r.get("q_wind") for r in rows):
            P("\nWind process noise used in blind flight [m/s/sqrt(s)], median: " + ", ".join(
                f"{m} {np.median([float(r['q_wind']) for r in rows if r['method'] == m and r.get('q_wind')]):.3f}"
                for m in ("S0", "S1", "S0r", "S1r") if any(r["method"] == m for r in rows)) + ".")
        P("")
    if any(r.get("dwt_a60") for r in rows):
        P("## 2a'. Diagnostics: reaction to a change of the wind in blind flight (first 5 s vs the 5 s before 30 s / 60 s)\n")
        P("Slope of a least-squares line over flights, along / across the track. 1 = follows the wind change fully, 0 = not at all. "
          "Tilt: degrees of thrust tilt per m/s of wind change.\n")
        P("| Method | time | median wind change [m/s] | wind estimate follows the wind | true velocity follows the wind (0 = track held) | velocity estimate follows the wind | tilt per m/s of wind change [deg] | flights |\n|---|---|---|---|---|---|---|---|")
        for m in ["S0", "S1", "S0r", "S1r", "S0+w", "S1+w"]:
            for T_e in (30, 60):
                sub = [r for r in rows if r["method"] == m and r.get(f"dwt_a{T_e}")]
                if len(sub) > 10:
                    g = lambda n_, ax: np.array([float(r[f"d{n_}_{ax}{T_e}"]) for r in sub])
                    sl = lambda n_, ax: float(g(n_, ax) @ g("wt", ax) / (g("wt", ax) @ g("wt", ax)))
                    P(f"| {m} | {T_e} s | {np.median(np.abs(g('wt', 'a'))):.2f} / {np.median(np.abs(g('wt', 'c'))):.2f} | "
                      + " | ".join(f"{sl(n_, 'a'):.2f} / {sl(n_, 'c'):.2f}" for n_ in ("we", "vt", "ve"))
                      + f" | {np.degrees(sl('ti', 'a')):.2f} / {np.degrees(sl('ti', 'c')):.2f} | {len(sub)} |")
        P("")
    P("## 2b. Which pattern, how many cycles, which speed (paired change of blind distance, W = 100 m; 90 % interval)\n")
    for fac in ("pattern", "N_C", "V_D"):
        levels = sorted({r[fac] for r in rows}, key=lambda s: (len(s), s) if fac != "pattern" else (0, s))
        P(f"| {fac} | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |\n|---|---|---|---|---|---|")
        for l in levels:
            cells = []
            for a_, b_ in (("S1", "S0"), ("S4", "S0"), ("S4", "S1"), ("S1t", "S0t")):
                rb = boot(*paired(by_flight, a_, b_, "L100", lambda r, l=l, fac=fac: r[fac] == l))
                cells.append("–" if rb is None else f"{pct(rb[0])} ({pct(rb[1])} … {pct(rb[2])})")
            P(f"| {l} | " + " | ".join(cells) + f" | {sum(1 for fl in by_flight.values() if 'S1' in fl and fl['S1'][fac] == l)} |")
        P("")
    P("| pattern × cycles | S1 vs S0 | S4 vs S0 |\n|---|---|---|")
    for pt in sorted({r["pattern"] for r in rows}):
        for nc in sorted({r["N_C"] for r in rows}, key=float):
            cells = []
            for a_, b_ in (("S1", "S0"), ("S4", "S0")):
                rb = boot(*paired(by_flight, a_, b_, "L100", lambda r, pt=pt, nc=nc: r["pattern"] == pt and r["N_C"] == nc))
                cells.append("–" if rb is None else f"{pct(rb[0])} ({pct(rb[1])} … {pct(rb[2])})")
            P(f"| {pt} × {nc} | " + " | ".join(cells) + " |")
    P("")
    P("## 3. Factors (median blind distance [m], W = 100 m)\n")
    for fac in ("pattern", "N_C", "V_D", "wind_set"):
        levels = sorted({r[fac] for r in rows})
        P(f"| Method | " + " | ".join(f"{fac}={l}" for l in levels) + " |\n|" + "---|" * (len(levels) + 1))
        for m in ["S0", "S1", "S0r", "S1r", "S0a", "S4", "S0t", "S1t", "S2", "S0+w", "S1+w", "S5"]:
            P(f"| {m} | " + " | ".join(f"{np.median([float(r['L100']) for r in rows if r['method'] == m and r[fac] == l] or [np.nan]):.0f}" for l in levels) + " |")
        P("")
    P("Wind speed class (mean wind during the pattern):\n")
    P("| Method | < 3 m/s | 3–6 m/s | ≥ 6 m/s |\n|---|---|---|---|")
    for m in ["S0", "S1", "S0r", "S1r", "S0a", "S4", "S0t", "S1t", "S2", "S0+w", "S1+w", "S5"]:
        cells = []
        for lo, hi in ((0, 3), (3, 6), (6, 99)):
            v = [float(r["L100"]) for r in rows if r["method"] == m and lo <= float(r["wind_speed"]) < hi]
            cells.append(f"{np.median(v):.0f} (n={len(v)})" if v else "–")
        P(f"| {m} | " + " | ".join(cells) + " |")

    scales = sorted({float(r["scale"]) for r in all_rows}, reverse=True)
    if len(scales) > 1:
        P("\n## 3b. Sensor error scale (sweep pattern, 2 cycles; W = 100 m)\n")
        P("| Sensor errors | " + " | ".join(f"{m} median [m]" for m in ("S0", "S1", "S0a", "S4", "S5")) + " | S1 vs S0 | S4 vs S0 | S4 vs S1 |\n|" + "---|" * 9)
        for sc in scales:
            sub = defaultdict(dict)
            for r in all_rows:
                if float(r["scale"]) == sc and r["pattern"] == "sweep" and r["N_C"] == "2":
                    sub[r["flight_id"]][r["method"]] = r
            med = [np.median([float(fl[m]["L100"]) for fl in sub.values() if m in fl] or [np.nan]) for m in ("S0", "S1", "S0a", "S4", "S5")]
            cmp = []
            for a_, b_ in (("S1", "S0"), ("S4", "S0"), ("S4", "S1")):
                rb = boot(*paired(sub, a_, b_, "L100"))
                cmp.append("–" if rb is None else f"{pct(rb[0])} ({pct(rb[1])} … {pct(rb[2])})")
            P(f"| ×{sc:g} | " + " | ".join(f"{v:.0f}" for v in med) + " | " + " | ".join(cmp) + " |")
    P("\n## 4. Component study (sweep pattern, 2 cycles, 8 m/s; W = 100 m)\n")
    P("\n".join(table(by_flight, ABL, "L100")))
    P("\nSame, W = 200 m:\n")
    P("\n".join(table(by_flight, ABL, "L200")))

    if a.train:
        t = json.load(open(a.train))
        P(f"\n## 5. AI training (Dryden only)\n\nTraining flights {t['n_train']}, validation flights {t['n_val']}. "
          f"Validation loss of an untrained network: {t['val_nll_untrained']:.2f}.\n")
        P("| Network | Parameters | Validation loss | k error | bias error [m/s²] | error / stated sigma (1 = honest) |\n|---|---|---|---|---|---|")
        for k, v in t["models"].items():
            e = v["errors"]
            P(f"| {k} | {v['params']} | {v['val_nll']:.2f} | {100 * e['k_rel_rmse']:.0f} % | {e['bm_rmse']:.3f} | {e['sigma_ratio_wind']:.2f} |")
        P("\nWind error of the AI report on validation flights [m/s RMS] by time since the start of blind flight "
          "(in brackets: error of always answering zero wind):\n")
        cuts = list(t["models"]["full"]["errors"]["wind_rmse_by_blind_time"])
        P("| Network | " + " | ".join(f"{c} s" for c in cuts) + " |\n|" + "---|" * (len(cuts) + 1))
        for k, v in t["models"].items():
            e = v["errors"]
            P(f"| {k} | " + " | ".join(f"{e['wind_rmse_by_blind_time'][c]:.2f} ({e['wind_rmse_if_zero'][c]:.1f})" for c in cuts) + " |")
        P("\nLearning curve of the full network (validation loss by number of training flights): "
          + ", ".join(f"{k}: {v:.2f}" for k, v in t["curve"].items()) + ".")
    if errs:
        P("\n## Errors\n\n" + "\n".join(f"- flight {e['flight_id']}: {e.get('error', '')}" for e in errs[:20]))
