"""Run one shard of an experiment grid (docs/GRID_PLAN.md).

The unit of work is a wind case: its 5000 m lead-in is flown once and all its flights (patterns, cycle counts,
entry speeds, methods) start from that state. The wind cases are shuffled with a fixed seed and dealt out
round-robin, so every shard holds a random sample of them. A shard stops when its time budget is used up and
reports what it finished; because the order is random, a partial result is still unbiased.
Usage: python scripts/run_grid.py --grid small --shard 0 --of 20 --models models --wind data/wind --out results/part_00.csv
       python scripts/run_grid.py --smoke          (quick self-test, no AI, no measured wind)"""
import argparse
import csv
import itertools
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

BASE = ["S0", "S1", "S0t", "S1t", "S2", "S4", "S5"]
ABLATION = ["S1k", "S4-hand", "S4-blind", "S4-rep", "S4-1h", "S4-noins", "S1+w", "S1+kb"]
GRIDS = {
    # name: patterns, completed pattern cycles, blind speeds, sensor scales, Dryden (means, seeds), measured (split, starts per day)
    "small": dict(patterns=["sweep", "circle"], N_C=[1, 3], V_D=[5.0, 8.0, 11.0], scale=[1.0],
                  dryden=([2.0, 5.0, 8.0], 15), measured=("dev", 8),
                  ablation=dict(patterns=["sweep"], N_C=[3], V_D=[5.0, 8.0])),
    # same design without the AI module: answers "pattern vs straight on" for the navigation filter alone
    "noai": dict(patterns=["sweep", "circle"], N_C=[1, 3], V_D=[5.0, 8.0, 11.0], scale=[1.0],
                 dryden=([2.0, 5.0, 8.0], 15), measured=("dev", 8),
                 base=["S0", "S1", "S0t", "S1t", "S2", "S1k", "S1+w", "S1+kb", "S5"]),
}


def wind_cases(g, measured):
    """Wind cases with stable integer ids. A case fixes the wind segment and every per-flight random draw."""
    cases = []
    means, n_seed = g["dryden"]
    for i, m in enumerate(means):
        for s in range(n_seed):
            cases.append({"kind": "dryden", "mean": m, "intensity": 1.0, "id": 100000 + 1000 * i + s})
    split, n_start = g["measured"]
    for si, name in enumerate(measured.sets()):
        for di, day in enumerate(measured.days(name, split)):
            for s in range(n_start):
                cases.append({"kind": "measured", "set": name, "day": day, "id": 200000 + 10000 * si + 100 * di + s})
    return cases


def plan(grid, measured):
    g = GRIDS[grid]
    ab = g.get("ablation", {})
    specs = []
    for case, pattern, N_C, V_D, scale in itertools.product(wind_cases(g, measured), g["patterns"], g["N_C"], g["V_D"], g["scale"]):
        extra = ab and pattern in ab["patterns"] and N_C in ab["N_C"] and V_D in ab["V_D"]
        specs.append(dict(case=case, pattern=pattern, N_C=N_C, V_D=V_D, scale=scale, methods=g.get("base", BASE) + (ABLATION if extra else [])))
    for i, s in enumerate(specs):
        s["flight_id"] = i
    groups = {}
    for s in specs:
        groups.setdefault((s["case"]["id"], s["scale"]), []).append(s)
    groups = list(groups.values())
    random.Random(f"grid-{grid}").shuffle(groups)
    return groups


_M = {}


def _init(models_dir, wind_dir):
    _M["measured"] = Measured(wind_dir)
    _M["models"] = None
    if models_dir:
        from sim import ai
        _M["models"] = {n: ai.Module(pathlib.Path(models_dir) / f"{n}.pt") for n in ("full", "1h", "noins")}


def _run(group):
    try:
        return flight.run_case(group, _M["measured"], _M["models"])
    except Exception as e:                                       # noqa: BLE001  one bad case must not kill the shard
        return [dict(flight_id=group[0]["flight_id"], method="ERROR", error=repr(e)[:200])]


def smoke():
    """Fast checks before the big jobs start: determinism, oracle, near-ideal sensors."""
    spec = dict(flight_id=0, case={"kind": "dryden", "mean": 5.0, "intensity": 1.0, "id": 1}, pattern="sweep", N_C=2,
                V_D=8.0, scale=1.0, methods=["S0", "S1", "S2", "S1+w", "S5"])
    t0 = time.time()
    a, b = flight.run_flight(spec), flight.run_flight(spec)
    dt = (time.time() - t0) / 2
    assert a == b, "same seed must give the same result"
    L = {r["method"]: r["L100"] for r in a}
    T = {r["method"]: r["t100"] for r in a}                      # time inside the corridor (distance differs slightly at the time limit)
    assert T["S5"] >= max(T.values()) - 1e-6, f"oracle must stay inside longest: {T}"
    ideal = dict(spec, scale=0.01, case={"kind": "dryden", "mean": 4.0, "intensity": 1e-6, "id": 2}, methods=["S2"])
    r = flight.run_flight(ideal)[0]
    assert r["cens100"] == 1 and r["err_w"] < 0.05 and r["err_k"] < 0.01, f"near-ideal case must reach the time limit: {r}"
    print(f"smoke OK: deterministic, oracle best {L}, ideal case censored; {dt:.1f} s per 5-method flight")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--grid", default="small")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--of", type=int, default=1)
    ap.add_argument("--models", default="")
    ap.add_argument("--wind", default="data/wind")
    ap.add_argument("--out", default="results/part.csv")
    ap.add_argument("--budget-min", type=float, default=75.0)
    ap.add_argument("--limit", type=int, default=0, help="only the first n flights of the shard (testing)")
    a = ap.parse_args()
    if a.smoke:
        smoke()
        sys.exit(0)
    groups = plan(a.grid, Measured(a.wind))
    mine = groups[a.shard:: a.of][: a.limit or None]
    n_mine = sum(len(g) for g in mine)
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    t0, rows, done = time.time(), [], 0
    with mp.Pool(os.cpu_count(), initializer=_init, initargs=(a.models, a.wind)) as pool:
        for res in pool.imap(_run, mine):
            rows += res
            done += len({r["flight_id"] for r in res})
            if time.time() - t0 > a.budget_min * 60:
                pool.terminate()
                break
    keys = sorted({k for r in rows for k in r})
    out = pathlib.Path(a.out); out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["commit", "grid", "shard", "planned", "done"] + keys)
        w.writeheader()
        for r in rows:
            w.writerow(dict(r, commit=commit, grid=a.grid, shard=a.shard, planned=n_mine, done=done))
    print(f"shard {a.shard}/{a.of}: {done}/{n_mine} flights in {len(mine)} wind cases ({sum(len(g) for g in groups)} flights total), {len(rows)} rows, {(time.time() - t0) / 60:.1f} min")
