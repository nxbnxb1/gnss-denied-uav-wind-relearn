"""Run one shard of the final grid.

Wind: the measured cases chosen in config/wind_cases.json (five per data set, chosen from the wind alone).
A unit of work is one wind case x pattern x cycle count; its flights (run-up times, blind speeds) and all their
methods are flown by one process. The units are shuffled with a fixed seed and dealt out round-robin. A shard stops
when its time budget is used up and reports what it finished.
Usage: python scripts/run_grid.py --grid final --shard 0 --of 20 --models models --wind data/wind --out results/part_00.csv
       python scripts/run_grid.py --smoke          (quick self-test, no AI, no measured wind)"""
import argparse
import csv
import itertools
import json
import multiprocessing as mp
import os
import pathlib
import random
import subprocess
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from sim import flight
from sim.wind import Measured

ROOT = pathlib.Path(__file__).parent.parent
METHODS = ["S0", "S0d", "S0a", "S0n", "S0+w", "S1", "S1d", "S1a", "S1n", "S1+w"]
GRIDS = {
    # the final grid of the study plan of 2026-12-10
    "final": dict(patterns=list(flight.PATTERNS), N_C=[1, 2, 4], V_D=list(flight.V_BLIND), T_app=list(flight.T_APPS), per_set=5),
    # test of the whole pipeline: one wind case per data set, two patterns
    "check": dict(patterns=["sweep", "circle"], N_C=[1], V_D=[8.0, flight.V_HI], T_app=[30.0], per_set=1),
}


def wind_cases(g):
    cases, seen = [], {}
    for c in json.loads((ROOT / "config" / "wind_cases.json").read_text())["cases"]:
        seen[c["set"]] = seen.get(c["set"], 0) + 1
        if seen[c["set"]] <= g["per_set"]:
            cases.append({"kind": "measured", "set": c["set"], "day": c["day"], "start": c["start"], "id": c["id"]})
    return cases


def plan(grid):
    g = GRIDS[grid]
    groups, i = [], 0
    for case, pattern, N_C in itertools.product(wind_cases(g), g["patterns"], g["N_C"]):
        grp = []
        for T_app, V_D in itertools.product(g["T_app"], g["V_D"]):
            grp.append(dict(flight_id=i, case=case, pattern=pattern, N_C=N_C, V_D=V_D, T_app=T_app, methods=METHODS))
            i += 1
        groups.append(grp)
    random.Random(f"grid-{grid}").shuffle(groups)
    return groups


_M = {}


def _init(models_dir, wind_dir):
    _M["measured"] = Measured(wind_dir)
    _M["net"] = None
    if models_dir:
        from sim import ai
        _M["net"] = ai.load_net(pathlib.Path(models_dir) / "tuner.pt")


def _run(group):
    try:
        return flight.run_case(group, _M["measured"], _M["net"])
    except Exception as e:                                       # noqa: BLE001  one bad unit must not kill the shard
        return [dict(flight_id=s["flight_id"], case_id=s["case"]["id"], pattern=s["pattern"], N_C=s["N_C"], V_D=s["V_D"],
                     T_app=s["T_app"], method="ERROR", error=repr(e)[:200]) for s in group]


def smoke():
    """Fast checks before the big jobs start: determinism and the oracle."""
    spec = dict(flight_id=0, case={"kind": "dryden", "mean": 5.0, "intensity": 1.0, "id": 1}, pattern="sweep", N_C=2,
                V_D=8.0, T_app=30.0, methods=["S0", "S0d", "S0n", "S1", "S1d", "S1n", "S0+w", "S1+w"])
    t0 = time.time()
    a, b = flight.run_flight(spec), flight.run_flight(spec)
    dt = (time.time() - t0) / 2
    assert a == b, "same seed must give the same result"
    L = {r["method"]: round(r["L100"]) for r in a}
    T = {r["method"]: r["t100"] for r in a}
    assert T["S1+w"] >= max(T["S1"], T["S0"]) - 1e-6, f"the oracle must stay inside longest: {T}"
    assert T["S0n"] == T["S0d"] and T["S1n"] == T["S1d"], f"without a network the AI filter must equal the drag-estimating filter: {T}"
    k = {r["method"]: round(r["err_k"], 3) for r in a}
    print(f"smoke OK: deterministic, distances {L}; drag scale error {k}; {dt:.1f} s per 8-method flight")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--grid", default="final")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--of", type=int, default=1)
    ap.add_argument("--models", default="")
    ap.add_argument("--wind", default="data/wind")
    ap.add_argument("--out", default="results/part.csv")
    ap.add_argument("--budget-min", type=float, default=75.0)
    ap.add_argument("--plan", action="store_true", help="print the size of the grid and stop")
    a = ap.parse_args()
    if a.smoke:
        smoke()
        sys.exit(0)
    groups = plan(a.grid)
    if a.plan:
        M = Measured(a.wind)
        T = flight.T_LEAD_END + flight.T_GNSS_MAX + flight.T_BLIND + flight.T_TAIL
        for c in wind_cases(GRIDS[a.grid]):
            ok = M.segment(c["set"], c["day"], c["start"], T) is not None
            print(c["id"], c["set"], c["day"], c["start"], "ok" if ok else "MISSING")
            assert ok, "a chosen wind case is not in the wind snapshot"
        print(f"grid {a.grid}: {len({g_[0]['case']['id'] for g_ in groups})} wind cases, {sum(len(g_) for g_ in groups)} flights, "
              f"{sum(len(s_['methods']) for g_ in groups for s_ in g_)} blind legs, {len(groups)} units of work")
        sys.exit(0)
    mine = groups[a.shard:: a.of]
    n_mine = sum(len(g) for g in mine)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    t0, rows, done = time.time(), [], 0
    with mp.Pool(os.cpu_count(), initializer=_init, initargs=(a.models, a.wind)) as pool:
        for res in pool.imap_unordered(_run, mine):
            rows += res
            done += len({r["flight_id"] for r in res})
            if time.time() - t0 > a.budget_min * 60:
                pool.terminate()
                break
    keys = sorted({k for r in rows for k in r})
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["commit", "grid", "uav", "acc_bias", "shard", "planned", "done"] + keys)
        w.writeheader()
        for r in rows:
            w.writerow(dict(r, commit=commit, grid=a.grid, uav=flight.quad.UAV, acc_bias=flight.nav_acc_bias(), shard=a.shard, planned=n_mine, done=done))
    print(f"shard {a.shard}/{a.of}: {done}/{n_mine} flights in {len(mine)} units, {len(rows)} rows, {(time.time() - t0) / 60:.1f} min")
