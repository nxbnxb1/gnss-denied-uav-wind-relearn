"""Generate training flights for the AI module: full procedure + blind flight in Dryden wind (never measured wind).
Each flight stores the sensor data from the moment the AI is switched on, and the true position and the true wind as labels.
Usage: python scripts/gen_train.py --n 4000 --shard 0 --of 20 --out train/shard_00.npz"""
import argparse
import multiprocessing as mp
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from sim import flight

SEQ = ("imu", "mag", "mode", "gnss", "baro", "truth", "wtrue")
ONE = ("x0", "P0", "R0", "n_g", "seed", "straight", "V_D", "T_app")


def one(seed):
    try:
        r = flight.training_sample(seed)
    except Exception as e:                                       # noqa: BLE001
        print("seed", seed, "failed:", repr(e)[:200], flush=True)
        return None
    if r is None:
        return None
    return {k: (r[k].astype(np.int8 if k == "mode" else np.float32) if k in SEQ else r[k]) for k in SEQ + ONE}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=4000)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--of", type=int, default=1)
    ap.add_argument("--out", default="train/shard.npz")
    a = ap.parse_args()
    seeds = list(range(a.n))[a.shard:: a.of]
    with mp.Pool(os.cpu_count()) as pool:
        res = [r for r in pool.imap(one, seeds, chunksize=2) if r is not None]
    out = {k: np.concatenate([r[k] for r in res]) for k in SEQ}
    out.update({k: np.array([r[k] for r in res]) for k in ONE})
    out["len"] = np.array([len(r["mode"]) for r in res])
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(a.out, **out)
    print(f"wrote {len(res)} of {len(seeds)} flights, {int(out['len'].sum())} ticks, to {a.out}")
