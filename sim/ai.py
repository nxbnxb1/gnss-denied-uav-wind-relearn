"""Block 2: the small AI module. Shared 1-D convolutional trunk + one small head per wind band.

It runs once, at the end of the pattern phase. Input: what Block 1 could not explain (residual sequence) plus a
summary of the Block 1 solution. Output (13 numbers): a bounded shift of the Block 1 solution, an inflation of its
uncertainty, and the wind change rate q. A network that outputs zeros reproduces Block 1 exactly.
torch is imported only inside the functions that need it.
"""
import numpy as np

from .nav import K_NOM, Q_WIND

N_BANDS = 9
CENTRES = np.arange(1.0, 10.0)                      # band j covers [c_j - 1, c_j + 1] m/s
SCALE = np.array([1.0, 1.0, K_NOM[0], K_NOM[1], 0.1, 0.1])     # units used to normalise theta errors
TAUS = np.array([0.0, 15.0, 30.0, 60.0, 120.0])     # lead times of the wind labels [s]
S_LO, S_HI = np.log(0.5), np.log(8.0)
C_S = np.log(0.25 / 0.75)                           # raw 0 -> s = 0 (no inflation)
C_Q = np.log(np.exp(Q_WIND - 0.01) - 1.0)           # raw 0 -> q = default wind process noise
N_PARAMS_FULL = 33117


def gate(W):
    """Blend weights of the wind bands for an estimated wind speed W (two neighbouring bands are active)."""
    a = np.maximum(0.0, 1.0 - np.abs(np.clip(W, 1.0, 9.0) - CENTRES))
    return a / a.sum()


def features(obs, psi, T):
    """obs: output of observer.solve; psi: (n,) heading. Returns seq (n,6) float32 and side (14,) float32."""
    seq = np.concatenate([obs["resid"] / 0.3, obs["u"] / 10.0, np.sin(psi)[:, None], np.cos(psi)[:, None]], axis=1)
    th, sig = obs["theta"], np.sqrt(np.diag(obs["P"]))
    side = np.concatenate([th[:2] / 10.0, th[2:4] / K_NOM - 1.0, th[4:6] / 0.2,
                           np.log(sig / SCALE), [T / 300.0, np.sqrt(np.mean(obs["resid"] ** 2)) / 0.3]])
    return seq.astype(np.float32), side.astype(np.float32)


def make_net(n_heads=N_BANDS, use_seq=True):
    import torch
    from torch import nn

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.use_seq = use_seq
            self.c1, self.c2, self.c3 = nn.Conv1d(6, 16, 7, 2), nn.Conv1d(16, 24, 5, 2), nn.Conv1d(24, 32, 5, 2)
            self.f1 = nn.ModuleList([nn.Linear(78, 32) for _ in range(n_heads)])
            self.f2 = nn.ModuleList([nn.Linear(32, 13) for _ in range(n_heads)])
            for l in self.f2:                                   # start as "no AI": zero output
                nn.init.zeros_(l.weight); nn.init.zeros_(l.bias)

        def forward(self, seq, side):
            """seq (B, n, 6), side (B, 14) -> raw head outputs (B, n_heads, 13)."""
            z = torch.relu(self.c3(torch.relu(self.c2(torch.relu(self.c1(seq.transpose(1, 2)))))))
            pooled = torch.cat([z.mean(2), z.amax(2)], 1)
            if not self.use_seq:
                pooled = pooled * 0.0
            x = torch.cat([pooled, side], 1)
            return torch.stack([f2(torch.relu(f1(x))) for f1, f2 in zip(self.f1, self.f2)], 1)

    return Net()


def decode(raw):
    """raw (..., 13) torch tensor -> (delta in [-1, 1] (6), s = log inflation (6), q (1))."""
    import torch
    delta = torch.tanh(raw[..., :6])
    s = S_LO + (S_HI - S_LO) * torch.sigmoid(raw[..., 6:12] + C_S)
    q = torch.clamp(0.01 + torch.nn.functional.softplus(raw[..., 12] + C_Q), max=0.5)
    return delta, s, q


def blend_weights(W, n_heads):
    import torch
    if n_heads == 1:
        return torch.ones(len(W), 1)
    Wc = torch.clamp(torch.as_tensor(W, dtype=torch.float32), 1.0, 9.0)
    a = torch.clamp(1.0 - (Wc[:, None] - torch.as_tensor(CENTRES, dtype=torch.float32)[None, :]).abs(), min=0.0)
    return a / a.sum(1, keepdim=True)


class Module:
    """Inference wrapper used in the flight pipeline."""

    def __init__(self, path):
        import torch
        torch.set_num_threads(1)
        ck = torch.load(path, map_location="cpu", weights_only=True)
        self.n_heads, self.use_seq = int(ck["n_heads"]), bool(ck["use_seq"])
        self.net = make_net(self.n_heads, self.use_seq)
        self.net.load_state_dict(ck["state"])
        self.net.eval()

    def run(self, obs, psi, T):
        """Returns per-head arrays: delta (H,6), s (H,6), q (H,)."""
        import torch
        seq, side = features(obs, psi, T)
        with torch.no_grad():
            d, s, q = decode(self.net(torch.from_numpy(seq)[None], torch.from_numpy(side)[None])[0])
        return d.numpy().astype(float), s.numpy().astype(float), q.numpy().astype(float)

    def weights(self, W):
        return np.ones(1) if self.n_heads == 1 else gate(W)


def apply(obs, delta, s, use_delta=True, use_s=True):
    """Blended delta (6), s (6) -> corrected theta and covariance (Block 2 output handed to Block 3)."""
    th, P = obs["theta"], obs["P"]
    sig = np.sqrt(np.diag(P))
    theta = th + (2.0 * sig * delta if use_delta else 0.0)
    D = np.diag(np.exp(s)) if use_s else np.eye(6)
    return theta, D @ P @ D
