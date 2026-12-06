"""Train the AI module (Block 2) on Dryden samples. Short by design: the architecture is the full one, only the
amount of data and the number of epochs are small.

Trains three networks on the same data: full (9 wind-band heads), 1h (single head), noseq (no sequence input),
and a learning curve of the full network on 25 %, 50 %, 100 % of the training set.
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
TAUS = torch.tensor(ai.TAUS, dtype=torch.float32)


def load(folder):
    parts = [np.load(f) for f in sorted(glob.glob(f"{folder}/**/*.npz", recursive=True))]
    d = {k: np.concatenate([p[k] for p in parts]) for k in parts[0].files}
    order = np.argsort(d["seed"])                                # fixed order whatever the shard layout
    return {k: torch.from_numpy(v[order]) for k, v in d.items()}


def nll(net, d, idx):
    """Mean Gaussian negative log-likelihood (eq. A2 of docs/ARCHITECTURE.md) over samples idx."""
    total, count = 0.0, 0
    for n in torch.unique(d["n"][idx]):
        i = idx[d["n"][idx] == n]
        raw = net(d["seq"][i, : int(n)], d["side"][i])
        delta, s, q = ai.decode(raw)
        W = torch.linalg.norm(d["theta"][i, :2], dim=1)
        a = ai.blend_weights(W, raw.shape[1])
        delta, s, q = (a[:, :, None] * delta).sum(1), (a[:, :, None] * s).sum(1), (a * q).sum(1)
        P = d["P"][i]
        sig = torch.sqrt(torch.diagonal(P, dim1=1, dim2=2))
        theta = d["theta"][i] + 2 * sig * delta
        D = torch.exp(s) / SC                                    # inflation and normalisation in one diagonal
        Sn = D[:, :, None] * P * D[:, None, :] + 1e-6 * torch.eye(6)
        e_kb = (d["kb"][i] - theta[:, 2:]) / SC[2:]
        L = torch.linalg.cholesky(Sn[:, 2:, 2:])
        z = torch.linalg.solve_triangular(L, e_kb[:, :, None], upper=False)[:, :, 0]
        loss = (z ** 2).sum(1) + 2 * torch.log(torch.diagonal(L, dim1=1, dim2=2)).sum(1)
        e_w = d["w_lab"][i] - theta[:, None, :2]                 # (B, 5, 2)
        S = Sn[:, None, :2, :2] + (q[:, None] ** 2 * TAUS[None, :])[:, :, None, None] * torch.eye(2)
        Lw = torch.linalg.cholesky(S)
        zw = torch.linalg.solve_triangular(Lw, e_w[..., None], upper=False)[..., 0]
        loss = loss + ((zw ** 2).sum(2) + 2 * torch.log(torch.diagonal(Lw, dim1=2, dim2=3)).sum(2)).mean(1)
        total, count = total + loss.sum(), count + len(i)
    return total / count


def train(d, tr, va, n_heads, use_seq, epochs, seed=0):
    torch.manual_seed(seed)
    net = ai.make_net(n_heads, use_seq)
    opt = torch.optim.Adam(net.parameters(), lr=2e-3)
    g = torch.Generator().manual_seed(seed)
    best, best_state, hist = float("inf"), None, []
    for ep in range(epochs):
        net.train()
        perm = tr[torch.randperm(len(tr), generator=g)]
        for b in range(0, len(perm), 64):
            opt.zero_grad()
            loss = nll(net, d, perm[b: b + 64])
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 5.0)
            opt.step()
        net.eval()
        with torch.no_grad():
            v = float(nll(net, d, va))
        hist.append(v)
        if v < best:                                             # early stopping on the validation split
            best, best_state = v, {k: t.clone() for k, t in net.state_dict().items()}
    return best, best_state, hist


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
        base = float(nll(ai.make_net(), d, va))                     # zero-output network = Block 1 alone
    rep = {"n_train": len(tr), "n_val": len(va), "val_nll_block1_only": base, "models": {}, "curve": {}}
    for name, (h, s) in {"full": (ai.N_BANDS, True), "1h": (1, True), "noseq": (ai.N_BANDS, False)}.items():
        best, state, hist = train(d, tr, va, h, s, a.epochs)
        torch.save({"state": state, "n_heads": h, "use_seq": s}, out / f"{name}.pt")
        rep["models"][name] = {"val_nll": best, "params": sum(p.numel() for p in ai.make_net(h, s).parameters()), "history": hist}
        print(name, f"val nll {best:.3f} (Block 1 only: {base:.3f})", flush=True)
    for frac in (0.25, 0.5):
        best, _, _ = train(d, tr[: int(len(tr) * frac)], va, ai.N_BANDS, True, a.epochs)
        rep["curve"][str(int(len(tr) * frac))] = best
    rep["curve"][str(len(tr))] = rep["models"]["full"]["val_nll"]
    (out / "train_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps(rep["curve"]))
