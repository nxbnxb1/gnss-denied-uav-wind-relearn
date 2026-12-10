"""Merge the shard results of the final grid into one report (markdown on stdout) and a table of all cells (CSV).

Groups of the study plan: A = S0 (straight on, default filter; the BASELINE), B = S0a (straight on, AI filter),
C = S1 (pattern, default filter), D = S1a (pattern, AI filter), E = D flown blind at the highest speed.
The measure is the blind distance flown before the true-vs-estimated position error exceeds W/2.
Uncertainty: 95 % bootstrap intervals that resample WIND CASES (flights in the same wind are not independent).
Usage: python scripts/merge_grid.py results [--train models/train_report.json] [--cells cells.csv]"""
import argparse
import csv
import glob
import json
import sys

import numpy as np

GROUP = {"S0": "A", "S0a": "B", "S1": "C", "S1a": "D"}
NAME = {"S0": "A  straight, default filter (baseline)", "S0a": "B  straight, AI filter", "S0n": "   straight, AI filter without fine-tuning",
        "S1": "C  pattern, default filter", "S1a": "D  pattern, AI filter", "S1n": "   pattern, AI filter without fine-tuning",
        "S0+w": "   ORACLE straight, true wind given", "S1+w": "   ORACLE pattern, true wind given"}
ORDER = list(NAME)
PAIRS = [("S0a", "S0", "B vs A: AI filter, straight"), ("S1", "S0", "C vs A: pattern, default filter"),
         ("S1a", "S0", "D vs A: pattern + AI filter"), ("S1a", "S1", "D vs C: AI filter, on the pattern arm"),
         ("S1a", "S0a", "D vs B: pattern, with the AI filter"), ("S0a", "S0n", "fine-tuning, straight"),
         ("S1a", "S1n", "fine-tuning, pattern"), ("S0+w", "S0", "oracle vs A (room left by the wind)"), ("S1+w", "S1", "oracle vs C")]
RNG = np.random.default_rng(1)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return np.nan


def boot(per_case, f, n=2000):
    """per_case: dict case -> array. Statistic f of the pooled values, with a case-resampling 95 % interval."""
    ks = list(per_case)
    if not ks:
        return np.nan, np.nan, np.nan
    est = f(np.concatenate([per_case[k] for k in ks]))
    bs = [f(np.concatenate([per_case[k] for k in RNG.choice(ks, len(ks))])) for _ in range(n)]
    return est, np.percentile(bs, 2.5), np.percentile(bs, 97.5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dir")
    ap.add_argument("--train", default="")
    ap.add_argument("--cells", default="cells.csv")
    a = ap.parse_args()
    rows = []
    for f in sorted(glob.glob(f"{a.dir}/*.csv")):
        rows += list(csv.DictReader(open(f)))
    if not rows:
        print("no results"); return
    err = [r for r in rows if r["method"] == "ERROR"]
    rows = [r for r in rows if r["method"] != "ERROR"]
    planned = {}
    for r in rows + err:
        planned[r["shard"]] = (int(r["planned"]), int(r["done"]))
    print(f"# Final grid: report\n\ncommit {rows[0]['commit']}, grid {rows[0]['grid']}, vehicle {rows[0]['uav']}\n")
    print(f"Flights planned {sum(p for p, _ in planned.values())} (shards reporting: {len(planned)}), finished {sum(d for _, d in planned.values())}, "
          f"blind legs {len(rows)}, flights that could not be flown {len({r['flight_id'] for r in err})}.\n")
    if err:
        kinds = {}
        for r in err:
            kinds[r.get("error", "")[:90]] = kinds.get(r.get("error", "")[:90], 0) + 1
        for k, v in kinds.items():
            print(f"- {v} x: {k}")
        print()
    by = {}                                                          # (flight_id, method) -> row
    for r in rows:
        by[(r["flight_id"], r["method"])] = r
    flights = sorted({r["flight_id"] for r in rows}, key=int)
    meth = [m for m in ORDER if any((f, m) in by for f in flights)]
    full = [f for f in flights if all((f, m) in by for m in meth)]   # comparisons only on flights where every method flew
    info = {f: by[(f, meth[0])] for f in full}
    speeds = sorted({num(info[f]["V_D"]) for f in full})
    print(f"All comparisons use the {len(full)} flights in which every method flew ({len({info[f]['case_id'] for f in full})} wind cases).\n")

    for W in (100, 200):
        print(f"## 1. Median blind distance [m], corridor W = {W} m\n")
        print("| method | all | " + " | ".join(f"{v:.0f} m/s" for v in speeds) + " | still inside at the time limit |\n|---|---|" + "---|" * (len(speeds) + 1))
        for m in meth:
            L = np.array([num(by[(f, m)][f"L{W}"]) for f in full]); V = np.array([num(info[f]["V_D"]) for f in full])
            c = np.mean([num(by[(f, m)][f"cens{W}"]) for f in full])
            print(f"| {NAME[m]} | {np.median(L):.0f} | " + " | ".join(f"{np.median(L[V == v]):.0f}" for v in speeds) + f" | {100 * c:.0f} % |")
        print()
    print("## 2. Paired comparisons (same flight: same wind, pattern, cycles, run-up, blind speed)\n")
    print("Median of the difference in blind distance, in % of the second method; W = 100 m; [95 % interval over wind cases]; share of flights won.\n")
    print("| comparison | all | " + " | ".join(f"{v:.0f} m/s" for v in speeds) + " |\n|---|---|" + "---|" * len(speeds))
    for m1, m2, label in PAIRS:
        if m1 not in meth or m2 not in meth:
            continue
        cells = []
        for v in [None] + speeds:
            pc = {}
            for f in full:
                if v is None or num(info[f]["V_D"]) == v:
                    l1, l2 = num(by[(f, m1)]["L100"]), num(by[(f, m2)]["L100"])
                    pc.setdefault(info[f]["case_id"], []).append(100 * (l1 - l2) / max(l2, 1.0))
            pc = {k: np.array(x) for k, x in pc.items()}
            e, lo, hi = boot(pc, np.median, 1000)
            win = np.mean(np.concatenate(list(pc.values())) > 0) if pc else np.nan
            cells.append(f"{e:+.0f} % [{lo:+.0f}, {hi:+.0f}], won {100 * win:.0f} %")
        print(f"| {label} | " + " | ".join(cells) + " |")
    print()

    # cells: group x pattern x cycles x run-up x speed -> per wind case distance
    cell = {}
    for f in full:
        for m in GROUP:
            if m in meth:
                k = (GROUP[m], info[f]["pattern"], int(num(info[f]["N_C"])), num(info[f]["T_app"]), num(info[f]["V_D"]))
                cell.setdefault(k, {})[info[f]["case_id"]] = num(by[(f, m)]["L100"])
    with open(a.cells, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["group", "pattern", "cycles", "run_up_s", "blind_speed", "n_wind", "median_L100", "mean_L100", "min_L100"])
        for k, d in sorted(cell.items()):
            x = np.array(list(d.values()))
            w.writerow([*k, len(x), round(float(np.median(x)), 1), round(float(x.mean()), 1), round(float(x.min()), 1)])
    v_max = max(speeds)
    E = {k: d for k, d in cell.items() if k[0] == "D" and k[4] == v_max}
    print(f"## 3. The proposal E (pattern + AI filter, blind at {v_max:.0f} m/s) against EVERY cell of the groups A-D\n")
    print(f"A cell = pattern x cycles x run-up x blind speed; its score = median blind distance (W = 100 m) over the wind cases. "
          f"Cells: {', '.join(f'{g} {sum(1 for k in cell if k[0] == g)}' for g in 'ABCD')}; E has {len(E)} cells (a subset of D). "
          f"All cells are in {a.cells}.\n")
    med = {k: float(np.median(list(d.values()))) for k, d in cell.items()}
    print("| run-up | best E cell | its score [m] | best cell of A | of B | of C | of D (any speed) | share of all A-D cells that this E cell beats |\n|---|---|---|---|---|---|---|---|")
    fmt = lambda k: f"{k[1]} x{k[2]}, run-up {k[3]:.0f} s, {k[4]:.0f} m/s: {med[k]:.0f}"     # noqa: E731
    for T in sorted({k[3] for k in E}) + [None]:
        Es = {k: v for k, v in med.items() if k in E and (T is None or k[3] == T)}
        if not Es:
            continue
        kb = max(Es, key=Es.get)
        best = [max((k for k in med if k[0] == g), key=med.get, default=None) for g in "ABCD"]
        beats = np.mean([med[kb] > v for k, v in med.items()])
        print(f"| {'any' if T is None else f'{T:.0f} s'} | {kb[1]} x{kb[2]}" + (f", {kb[3]:.0f} s" if T is None else "") + f" | {med[kb]:.0f} | "
              + " | ".join(fmt(k) if k else "-" for k in best) + f" | {100 * beats:.0f} % |")
    print("\nThe best cells are picked on the same flights they are scored on, which favours whichever group has more cells; "
          "the fair comparisons are the paired ones in section 2 and the table below.\n")
    print("Each E cell against the baseline cell A with the same pattern timing, cycles and run-up, for every blind speed of A "
          "(paired by wind case; median difference in metres and wind cases won):\n")
    print("| E cell | score | " + " | ".join(f"vs A at {v:.0f} m/s" for v in speeds) + " |\n|---|---|" + "---|" * len(speeds))
    for k in sorted(E, key=lambda k: -med[k]):
        out = []
        for v in speeds:
            A = cell.get(("A", k[1], k[2], k[3], v), {})
            common = [c for c in E[k] if c in A]
            d = np.array([E[k][c] - A[c] for c in common])
            out.append(f"{np.median(d):+.0f} m, {int((d > 0).sum())}/{len(d)}" if len(d) else "-")
        print(f"| {k[1]} x{k[2]}, run-up {k[3]:.0f} s | {med[k]:.0f} | " + " | ".join(out) + " |")
    print()
    print("## 4. Effect of the grid factors (median blind distance, W = 100 m)\n")
    for key, label in (("pattern", "pattern"), ("N_C", "cycles"), ("T_app", "run-up [s]")):
        vals = sorted({info[f][key] for f in full}, key=lambda x: (num(x), x))
        print(f"| {label} | " + " | ".join(str(v) for v in vals) + " |\n|---|" + "---|" * len(vals))
        for m in ("S0", "S0a", "S1", "S1a"):
            if m in meth:
                print(f"| {NAME[m]} | " + " | ".join(f"{np.median([num(by[(f, m)]['L100']) for f in full if info[f][key] == v]):.0f}" for v in vals) + " |")
        print()
    print("## 5. Per wind case (median blind distance, W = 100 m)\n")
    cases = sorted({info[f]["case_id"] for f in full}, key=int)
    print("| wind case | set | day | mean wind [m/s] | " + " | ".join(m for m in meth) + " |\n|---|---|---|---|" + "---|" * len(meth))
    for c in cases:
        fs = [f for f in full if info[f]["case_id"] == c]
        print(f"| {c} | {info[fs[0]]['wind_set']} | {info[fs[0]]['wind_day']} | {np.median([num(info[f]['wind_speed']) for f in fs]):.1f} | "
              + " | ".join(f"{np.median([num(by[(f, m)]['L100']) for f in fs]):.0f}" for m in meth) + " |")
    print()
    print("## 6. State of the filter at the boundary and what the AI set (medians)\n")
    print("| method | wind error [m/s] | velocity error [m/s] | accel-bias error [m/s^2] | tilt error [deg] | heading error [deg] | "
          "factor attitude: boundary / blind | velocity | wind |\n|---|---|---|---|---|---|---|---|---|")
    for m in meth:
        g = lambda k: np.nanmedian([num(by[(f, m)].get(k)) for f in full])                    # noqa: E731
        fac = " | ".join(f"{g(f'f_{n}_0'):.2f} / {g(f'f_{n}_blind'):.2f}" if m in ("S0a", "S0n", "S1a", "S1n") else "1 / 1" for n in ("att", "vel", "wind"))
        print(f"| {NAME[m]} | {g('err_w'):.2f} | {g('err_v'):.2f} | {g('err_b'):.3f} | {g('err_tilt'):.2f} | {g('err_yaw'):.2f} | {fac} |")
    print()
    for m in ("S0a", "S1a"):
        if m in meth:
            ok = np.array([num(by[(f, m)].get("ft_ok")) for f in full]); n_w = np.array([num(by[(f, m)].get("ft_n")) for f in full])
            b, af = (np.array([num(by[(f, m)].get(k)) for f in full]) for k in ("ft_before", "ft_after"))
            print(f"Fine-tuning in flight, {NAME[m].strip()}: windows per flight (median) {np.nanmedian(n_w):.0f}; change kept in "
                  f"{100 * np.nanmean(ok):.0f} % of the flights; check loss before {np.nanmedian(b):.3f}, after {np.nanmedian(af):.3f} m/s (median).")
    print()
    if a.train:
        try:
            h = json.load(open(a.train))
            v = h["val"]
            ib = int(np.argmin([x["loss"] for x in v]))
            print("## 7. Training of the AI module (Dryden wind)\n")
            print(f"Training flights {h['n_train']}, validation flights {h['n_val']}; optimiser steps {h['steps'][-1]} "
                  f"({h['steps'][-1] * h['flights_per_step']} flight passes), {h.get('hours', 0):.1f} h; stopped: {h['stop'] or 'time budget'}.\n")
            print("| | loss [m/s] | " + " | ".join(f"error growth after {t:.0f} s [m]" for t in h["loss_times_s"]) + " |\n|---|---|" + "---|" * len(h["loss_times_s"]))
            print("| default filter | " + f"{h['baseline']['loss']:.4f} | " + " | ".join(f"{x:.2f}" for x in h["baseline"]["err"]) + " |")
            print(f"| AI filter (best step {h['steps'][ib]}) | {v[ib]['loss']:.4f} | " + " | ".join(f"{x:.2f}" for x in v[ib]["err"]) + " |")
            print(f"\nMean factors set by the AI on the validation flights: at the boundary {np.round(v[ib]['f0'], 2).tolist()}, "
                  f"after 150 s blind {np.round(v[ib]['f1'], 2).tolist()} (attitude, velocity, wind).")
        except Exception as e:                                                               # noqa: BLE001
            print("training report not readable:", e)


if __name__ == "__main__":
    main()
