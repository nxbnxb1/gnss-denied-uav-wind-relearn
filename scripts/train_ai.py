"""Train the AI module on Dryden flights. Short by design: the architecture is the full one, only the amount of
data and the number of epochs are small.

Trains three networks on the same data: full (9 wind-band heads), 1h (single head), noins (no integrated-
accelerometer channels), and a learning curve of the full network on 25 %, 50 %, 100 % of the training set.
The report holds the training and validation loss per epoch and the errors in physical units.
Usage: python scripts/train_ai.py --data train --out models [--epochs 30]"""
import argparse
import glob
import json
import pathlib
import sys

import numpy as np
import torch

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from sim import ai

SC = torch.tensor(ai.SCALE, dtype=torch.float32)
M0 = torch.tensor(ai.MEAN0, dtype=torch.float32)
N_CUT = len(ai.CUTS)


def load(folder):
    parts = [np.load(f) for f in sorted(glob.glob(f"{folder}/**/*.npz", recursive=True))]
    d = {k: np.concatenate([p[k] for p in parts]) for k in parts[0].files}
    order = np.argsort(d["seed"])                                # fixed order whatever the shard layout
    return {k: torch.from_numpy(v[order]) for k, v in d.items()}


def run(net, d, idx, cuts):
    """Forward over flights idx at the blind times cuts. Returns mean, log sigma, coarse wind, labels (SCALE units)."""
    M, LS, C, Y = [], [], [], []
    for n in torch.unique(d["n_pat"][idx]):
        i = idx[d["n_pat"][idx] == n]
        for c in cuts:
            m = int(n) + int(ai.CUTS[c] * ai.FS)
            side = torch.tensor([ai.CUTS[c] / ai.T_BLIND_REF, int(n) / ai.FS / ai.T_PAT_REF]).repeat(len(i), 1)
            out, coarse = net(d["log"][i, :m], side)
            mean, ls = ai.split(out)
            y = (torch.cat([d["w_lab"][i, c], d["kb"][i]], 1) - M0) / SC
            M.append(mean); LS.append(ls); C.append(coarse); Y.append(y)
    return torch.cat(M), torch.cat(LS), torch.cat(C), torch.cat(Y)


def loss_fn(net, d, idx, cuts):
    """Gaussian negative log-likelihood of the 8 outputs + squared error of the coarse wind (band selector)."""
    m, ls, coarse, y = run(net, d, idx, cuts)
    nll = (0.5 * ((y - m) / torch.exp(ls)) ** 2 + ls).sum(1).mean()
    return nll + 0.5 * ((coarse - y[:, :2]) ** 2).sum(1).mean(), nll


def errors(net, d, idx):
    """RMS errors in physical units on flights idx, per blind time for the wind."""
    out = {"wind_rmse_by_blind_time": {}, "wind_rmse_if_zero": {}}
    with torch.no_grad():
        for c in range(N_CUT):
            m, ls, _, y = run(net, d, idx, [c])
            e = (m - y) * SC
            out["wind_rmse_by_blind_time"][str(int(ai.CUTS[c]))] = float(torch.sqrt((e[:, :2] ** 2).sum(1).mean()))
            out["wind_rmse_if_zero"][str(int(ai.CUTS[c]))] = float(torch.sqrt(((y[:, :2] * SC[:2]) ** 2).sum(1).mean()))
            if c == 0:
                rel = torch.tensor(ai.MEAN0[2:4], dtype=torch.float32)
                out["k_rel_rmse"] = float(torch.sqrt(((e[:, 2:4] / rel) ** 2).mean()))
                out["bm_rmse"] = float(torch.sqrt((e[:, 4:6] ** 2).mean()))
                out["bp_rmse"] = float(torch.sqrt((e[:, 6:8] ** 2).mean()))
                out["sigma_ratio_wind"] = float(torch.sqrt((((m - y)[:, :2] / torch.exp(ls[:, :2])) ** 2).mean()))
    return out


def train(d, tr, va, n_heads, use_ins, epochs, seed=0):
    torch.manual_seed(seed)
    net = ai.make_net(n_heads, use_ins)
    opt = torch.optim.Adam(net.parameters(), lr=2e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    g = torch.Generator().manual_seed(seed)
    best, best_state, hist_va, hist_tr = float("inf"), None, [], []
    for ep in range(epochs):
        net.train()
        perm = tr[torch.randperm(len(tr), generator=g)]
        tot, cnt = 0.0, 0
        for b in range(0, len(perm), 64):
            cuts = torch.randperm(N_CUT, generator=g)[:3].tolist()   # 3 random blind times per batch
            opt.zero_grad()
            loss, nll = loss_fn(net, d, perm[b: b + 64], cuts)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 5.0)
            opt.step()
            tot, cnt = tot + nll.item(), cnt + 1
        sched.step()
        net.eval()
        with torch.no_grad():
            v = float(loss_fn(net, d, va, range(N_CUT))[1])
        hist_va.append(v); hist_tr.append(tot / cnt)
        if v < best:                                             # early stopping on the validation split
            best, best_state = v, {k: t.clone() for k, t in net.state_dict().items()}
    net.load_state_dict(best_state)
    return best, best_state, hist_va, hist_tr, net


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="train")
    ap.add_argument("--out", default="models")
    ap.add_argument("--epochs", type=int, default=30)
    a = ap.parse_args()
    torch.set_num_threads(4)
    d = load(a.data)
    N = len(d["seed"])
    n_va = max(N // 10, 1)
    va, tr = torch.arange(N - n_va, N), torch.arange(0, N - n_va)   # split by seed order: fixed and disjoint
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    with torch.no_grad():
        base = float(loss_fn(ai.make_net(), d, va, range(N_CUT))[1])   # untrained network: prior mean, sigma = scale
    rep = {"n_train": len(tr), "n_val": len(va), "val_nll_untrained": base, "models": {}, "curve": {}}
    for name, (h, s) in {"full": (ai.N_BANDS, True), "1h": (1, True), "noins": (ai.N_BANDS, False)}.items():
        best, state, hv, ht, net = train(d, tr, va, h, s, a.epochs)
        torch.save({"state": state, "n_heads": h, "use_ins": s}, out / f"{name}.pt")
        rep["models"][name] = {"val_nll": best, "params": sum(p.numel() for p in net.parameters()), "history": hv,
                               "train_history": ht, "errors": errors(net, d, va)}
        print(name, f"val nll {best:.3f} (untrained: {base:.3f})", json.dumps(rep["models"][name]["errors"]), flush=True)
    for frac in (0.25, 0.5):
        best, _, _, _, _ = train(d, tr[: int(len(tr) * frac)], va, ai.N_BANDS, True, a.epochs)
        rep["curve"][str(int(len(tr) * frac))] = best
    rep["curve"][str(len(tr))] = rep["models"]["full"]["val_nll"]
    (out / "train_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep["curve"]))
