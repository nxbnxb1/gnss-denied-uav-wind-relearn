"""Train the AI module (sim/ai.py) on the Dryden training flights.

The loss is the growth of the horizontal position error in blind flight divided by the blind time [m/s], averaged
over 30, 60, 90, 120, 150 s, plus ai.W_LOSS times the mean error of the filter's wind estimate in blind flight [m/s].
Its gradient is taken through the PyTorch copy of the navigation filter.
Validation: flights whose seed is a multiple of 10 (never used for a gradient). The curve of the validation error
against the training step is the learning curve; training stops when it has been flat (see PLATEAU) or when the
time budget of this job is used up (the next job continues from models/last.pt).
Usage: python scripts/train_ai.py --data train --out models --hours 5 [--resume models_in]"""
import argparse
import glob
import json
import multiprocessing as mp
import os
import pathlib
import sys
import time

import numpy as np
import torch

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from sim import ai

BS, N_WORK = 8, os.cpu_count() or 4       # flights per worker batch (memory: about 2 GB per worker); one optimiser step uses N_WORK batches
LR, CLIP = 2e-3, 1.0
EVAL_EVERY, N_VAL = 10, 96
PLATEAU = dict(min_steps=250, window=4, back=5, rel=0.01)   # flat = the mean of the last 4 evaluations is not 1 % below the mean 5 evaluations (50 steps) earlier
TICKS = tuple(int(round(t * 5)) for t in ai.LOSS_T)
MAX_GRAPH = ai.GRAD_TICKS + TICKS[-1] + 100   # most ticks with a gradient in one batch (about 2 GB per 1000 ticks and worker)
D = {}


def load(data):
    parts = [np.load(f) for f in sorted(glob.glob(f"{data}/*.npz"))]
    for k in parts[0].files:
        D[k] = np.concatenate([p[k] for p in parts])
    D["off"] = np.concatenate([[0], np.cumsum(D["len"])])
    assert np.all(D["len"] == D["n_g"] + TICKS[-1]), "record length"


def batch(idx):
    T = int(max(D["len"][i] for i in idx))
    def seq(k, fill=0):                                                     # noqa: E306
        out = np.full((len(idx), T) + D[k].shape[1:], fill, np.int64 if k == "mode" else np.float64)
        for j, i in enumerate(idx):
            out[j, : D["len"][i]] = D[k][D["off"][i]: D["off"][i + 1]]
        return torch.from_numpy(out)
    b = {k: seq(k) for k in ("imu", "mag", "gnss", "baro", "truth", "wtrue")}
    b["mode"] = seq("mode", 3)
    for k in ("x0", "P0", "R0"):
        b[k] = torch.from_numpy(np.array([D[k][i] for i in idx], np.float64))
    b["i0"] = torch.from_numpy(np.array([D["n_g"][i] - 1 for i in idx], np.int64))
    return b


def errors(pos, b):
    """Position error grown since the boundary [m] at the loss times, (B, len(TICKS))."""
    r = torch.arange(pos.shape[0])
    e = pos - b["truth"]
    return torch.stack([torch.sqrt(((e[r, b["i0"] + k] - e[r, b["i0"]]) ** 2).sum(1) + 1e-12) for k in TICKS], 1)


def work(args):
    state, idx, train = args
    torch.set_num_threads(1)
    net = None
    if state is not None:
        net = ai.make_net(); net.load_state_dict({k: torch.from_numpy(v) for k, v in state.items()})
    b = batch(idx)
    g0 = max(0, int(b["i0"].min()) + 1 - ai.GRAD_TICKS)
    g0 = max(g0, b["mode"].shape[1] - MAX_GRAPH)                            # flights of unequal length in one batch: bounded memory
    pos, ms, ws = ai.replay(net, b, grad_from=g0, grad=train)
    err = errors(pos, b)
    j = b["i0"][:, None] + torch.arange(1, TICKS[-1] + 1)[None, :]            # the blind ticks of every flight
    r2 = torch.arange(len(idx))[:, None]
    werr = torch.sqrt(((ws[r2, j] - b["wtrue"][r2, j]) ** 2).sum(2) + 1e-12)  # wind error in blind flight (B, ticks)
    loss = (err / torch.tensor(ai.LOSS_T)).mean(1) + ai.W_LOSS * werr.mean(1)
    err = torch.cat([err, werr[:, [TICKS[0] - 1, TICKS[1] - 1, TICKS[-1] - 1]], werr.mean(1, keepdim=True)], 1)
    grads = None
    if train:
        loss.mean().backward()
        grads = [p.grad.numpy().copy() for p in net.parameters()]
    with torch.no_grad():
        r = torch.arange(len(idx))
        f = torch.exp(torch.stack([ms[r, b["i0"]], ms[r, b["i0"] + TICKS[-1]]], 1))   # factors at the boundary and at the end
    return grads, loss.detach().numpy(), err.detach().numpy(), f.numpy()


def evaluate(pool, state, groups):
    res = pool.map(work, [(state, g, False) for g in groups])
    loss, err, f = (np.concatenate([r[i] for r in res]) for i in (1, 2, 3))
    n_t = len(TICKS)
    return dict(loss=float(loss.mean()), err=[float(x) for x in err[:, :n_t].mean(0)], werr=[float(x) for x in err[:, n_t:].mean(0)], f0=[float(x) for x in f[:, 0].mean(0)],
                f1=[float(x) for x in f[:, 1].mean(0)])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train")
    ap.add_argument("--out", default="models")
    ap.add_argument("--resume", default="")
    ap.add_argument("--hours", type=float, default=5.0)
    ap.add_argument("--max-steps", type=int, default=100000)
    a = ap.parse_args()
    t_start = time.time()
    torch.set_num_threads(1)
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(0)
    load(a.data)
    n = len(D["len"])
    val = [i for i in range(n) if D["seed"][i] % 10 == 0]
    tr = [i for i in range(n) if D["seed"][i] % 10 != 0]
    val = sorted(val, key=lambda i: D["len"][i])[:: max(1, len(val) // N_VAL)][:N_VAL]
    val_groups = [val[i: i + BS] for i in range(0, len(val), BS)]
    tr = sorted(tr, key=lambda i: D["len"][i])                               # batches of flights of similar length
    tr_groups = [tr[i: i + BS] for i in range(0, len(tr) - BS + 1, BS)]
    net = ai.make_net()
    opt = torch.optim.Adam(net.parameters(), lr=LR)
    hist = dict(steps=[], train=[], val=[], n_train=len(tr), n_val=len(val), loss_times_s=list(ai.LOSS_T), stop="",
                flights_per_step=BS * N_WORK, hours=0.0, w_loss=ai.W_LOSS)
    best, step = float("inf"), 0
    rng = np.random.default_rng(0)
    last = pathlib.Path(a.resume) / "last.pt" if a.resume else None
    if last is not None and last.exists():
        ck = torch.load(last, weights_only=False)
        net.load_state_dict(ck["state"]); opt.load_state_dict(ck["opt"])
        hist, best, step = ck["hist"], ck["best"], ck["step"]
        rng = np.random.default_rng(step)
        (out / "tuner.pt").write_bytes((pathlib.Path(a.resume) / "tuner.pt").read_bytes())
        print(f"resumed at step {step}, best validation {best:.4f}", flush=True)
    order, run_tr = [], []
    resumed = last is not None and last.exists()
    with mp.Pool(N_WORK) as pool:
        if "baseline" not in hist:
            hist["baseline"] = evaluate(pool, None, val_groups)              # default filter on the validation flights
            print("default filter:", json.dumps(hist["baseline"]), flush=True)
        while not hist["stop"]:
            if step % EVAL_EVERY == 0 and not resumed:                     # (a resumed job has this evaluation already)
                state = {k: v.numpy().copy() for k, v in net.state_dict().items()}
                v = evaluate(pool, state, val_groups)
                hist["steps"].append(step); hist["val"].append(v); hist["train"].append(float(np.mean(run_tr)) if run_tr else None)
                run_tr = []
                hist["hours"] = hist.get("hours", 0.0)
                if v["loss"] < best:
                    best = v["loss"]
                    torch.save({"state": net.state_dict(), "step": step, "val": v}, out / "tuner.pt")
                torch.save({"state": net.state_dict(), "opt": opt.state_dict(), "hist": hist, "best": best, "step": step}, out / "last.pt")
                print(f"step {step:5d}  val {v['loss']:.4f} (default {hist['baseline']['loss']:.4f})  err60 {v['err'][1]:.2f} m  "
                      f"err150 {v['err'][4]:.2f} m  wind err 30/60/150 s, mean {np.round(v['werr'], 2)} m/s  factors at boundary {np.round(v['f0'], 2)}  blind {np.round(v['f1'], 2)}  "
                      f"{(time.time() - t_start) / 60:.0f} min", flush=True)
                vl, P = [x["loss"] for x in hist["val"]], PLATEAU
                if step >= P["min_steps"] and len(vl) >= P["window"] + P["back"]:
                    new, old = np.mean(vl[-P["window"]:]), np.mean(vl[-P["window"] - P["back"]: -P["back"]])
                    if new > old * (1 - P["rel"]):
                        hist["stop"] = "plateau"
                if step >= a.max_steps:
                    hist["stop"] = "max steps"
                if hist["stop"] or time.time() - t_start > a.hours * 3600:
                    break
            if len(order) < N_WORK:
                order = list(rng.permutation(len(tr_groups)))
            state = {k: v.numpy().copy() for k, v in net.state_dict().items()}
            res = pool.map(work, [(state, tr_groups[order.pop()], True) for _ in range(N_WORK)])
            opt.zero_grad()
            for p, *g in zip(net.parameters(), *[r[0] for r in res]):
                p.grad = torch.from_numpy(np.mean(g, 0))
            torch.nn.utils.clip_grad_norm_(net.parameters(), CLIP)
            opt.step()
            resumed = False
            run_tr.append(float(np.mean([r[1].mean() for r in res])))
            step += 1
    hist["hours"] = hist.get("hours", 0.0) + (time.time() - t_start) / 3600
    torch.save({"state": net.state_dict(), "opt": opt.state_dict(), "hist": hist, "best": best, "step": step}, out / "last.pt")
    (out / "train_report.json").write_text(json.dumps(hist, indent=1))
    print(f"stopped at step {step}: {hist['stop'] or 'time budget of this job'}; best validation {best:.4f}, default filter {hist['baseline']['loss']:.4f}")
