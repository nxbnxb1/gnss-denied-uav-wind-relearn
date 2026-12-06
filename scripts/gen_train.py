"""Generate training flights for the AI module: pattern + blind flight in Dryden wind (never measured wind).
Each sample holds the raw 5 Hz sensor log and the labels (true wind at several blind times, true coefficients).
Usage: python scripts/gen_train.py --n 3000 --shard 0 --of 20 --out train/shard_00.npz"""
import argparse
import multiprocessing as mp
import os
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from sim import ai, flight

N_MAX = ai.N_GNSS_MAX + int(flight.T_TRAIN_BLIND * ai.FS) + 1       # longest log


def one(seed):
    s = flight.training_sample(seed)
    if s is None:
        return None
    log = np.zeros((N_MAX, ai.N_CH), np.float32)
    log[: len(s["log"])] = s["log"]
    return log, s["n_pat"], s["kb"], s["w_lab"], s["mean"], seed


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=3000)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--of", type=int, default=1)
    ap.add_argument("--out", default="train/shard.npz")
    a = ap.parse_args()
    seeds = list(range(a.n))[a.shard:: a.of]
    with mp.Pool(os.cpu_count()) as pool:
        res = [r for r in pool.map(one, seeds, chunksize=4) if r is not None]
    keys = ("log", "n_pat", "kb", "w_lab", "mean", "seed")
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(a.out, **{k: np.array([r[i] for r in res]) for i, k in enumerate(keys)})
    print(f"wrote {len(res)} samples to {a.out}")
