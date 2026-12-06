"""The AI extension: a small network that reads RAW sensor data and acts as a virtual sensor for the filter.

Input: the 5 Hz sensor log since the start of the pattern (GNSS velocity while available, accelerometer, the autopilot's attitude,
and the plain time-integral of the accelerometer). It does not see any output of the navigation filter or of the
batch observer. Output: wind, drag coefficient, accelerometer bias and how sure it is of each.
The filter fuses these numbers like any other measurement, weighted by the stated uncertainty.

Structure: shared 1-D convolutional trunk, a coarse wind estimate that selects the wind band, and one small head
per wind band (two neighbouring bands are blended). torch is imported only inside the functions that need it.
"""
import numpy as np

from .nav import K_NOM

FS = 5.0                                            # Hz, rate of the sensor log
N_CH = 11                                           # channels of the sensor log
N_BANDS = 9
CENTRES = np.arange(1.0, 10.0)                      # band j covers [c_j - 1, c_j + 1] m/s
N_LAST = 16                                         # trunk steps (about 26 s) pooled as "recent" features
N_OUT = 6                                           # theta = [w_N, w_E, k_x, k_y, accel bias x, accel bias y]
MEAN0 = np.array([0, 0, K_NOM[0], K_NOM[1], 0, 0])                                  # output of an untrained net
SCALE = np.array([5.0, 5.0, 0.15 * K_NOM[0], 0.15 * K_NOM[1], 0.1, 0.1])            # units of the outputs
LS_LO, LS_HI = -4.0, 1.5                            # limits of log sigma (in SCALE units)
CUTS = (0.0, 10.0, 20.0, 40.0, 60.0, 90.0, 120.0, 180.0, 240.0, 300.0, 420.0, 600.0)   # blind times [s] at which training labels are taken
N_GNSS_MAX = 1200                                   # rows (240 s) of the log before the boundary that the module reads at most
N_BUCKET = 50                                       # the part before the boundary is cut to a multiple of 10 s
T_BLIND_REF, T_PAT_REF = 150.0, 150.0             # scaling of the two scalar inputs
N_FEAT = 32 * 3 + 2


def row(a_xy, R, vg, v_ins):
    """One 5 Hz line of the sensor log. a_xy: mean body x/y specific force; R: estimated attitude;
    vg: GNSS velocity NE or None (no GNSS); v_ins: time-integral of the rotated accelerometer signal (NE)."""
    n = np.hypot(R[0, 0], R[1, 0])
    g = (0.0, 0.0, 0.0) if vg is None else (vg[0] / 10.0, vg[1] / 10.0, 1.0)
    return (a_xy[0] / 5.0, a_xy[1] / 5.0, R[1, 0] / n, R[0, 0] / n, R[2, 0], R[2, 1], *g, v_ins[0] / 10.0, v_ins[1] / 10.0)


def gate(W):
    """Blend weights of the wind bands for a wind speed W (two neighbouring bands are active)."""
    a = np.maximum(0.0, 1.0 - np.abs(np.clip(W, 1.0, 9.0) - CENTRES))
    return a / a.sum()


def make_net(n_heads=N_BANDS, use_ins=True):
    import torch
    from torch import nn

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.n_heads, self.use_ins = n_heads, use_ins
            self.c1, self.c2, self.c3 = nn.Conv1d(N_CH, 16, 7, 2), nn.Conv1d(16, 24, 5, 2), nn.Conv1d(24, 32, 5, 2)
            self.coarse = nn.Linear(N_FEAT, 2)
            self.f1 = nn.ModuleList([nn.Linear(N_FEAT, 32) for _ in range(n_heads)])
            self.f2 = nn.ModuleList([nn.Linear(32, 2 * N_OUT) for _ in range(n_heads)])
            for l in self.f2:                                   # start as "knows nothing": prior mean, wide sigma
                nn.init.zeros_(l.weight); nn.init.zeros_(l.bias)

        def forward(self, seq, side):
            """seq (B, n, N_CH), side (B, 2) -> blended output (B, 12) and coarse wind (B, 2), both in SCALE units."""
            if not self.use_ins:
                seq = torch.cat([seq[:, :, :9], seq[:, :, 9:] * 0.0], 2)
            z = torch.relu(self.c3(torch.relu(self.c2(torch.relu(self.c1(seq.transpose(1, 2)))))))
            x = torch.cat([z.mean(2), z.amax(2), z[:, :, -N_LAST:].mean(2), side], 1)
            coarse = self.coarse(x)
            raw = torch.stack([f2(torch.relu(f1(x))) for f1, f2 in zip(self.f1, self.f2)], 1)
            if self.n_heads == 1:
                return raw[:, 0], coarse
            W = torch.clamp(SCALE[0] * torch.linalg.norm(coarse.detach(), dim=1), 1.0, 9.0)   # band chosen by its own estimate
            a = torch.clamp(1.0 - (W[:, None] - torch.as_tensor(CENTRES, dtype=torch.float32)[None, :]).abs(), min=0.0)
            return ((a / a.sum(1, keepdim=True))[:, :, None] * raw).sum(1), coarse

    return Net()


def split(out):
    """Network output (..., 12) -> mean and log sigma, both in SCALE units."""
    import torch
    return out[..., :N_OUT], torch.clamp(out[..., N_OUT:], LS_LO, LS_HI)


class Module:
    """Inference wrapper used in the flight pipeline."""

    def __init__(self, path):
        import torch
        torch.set_num_threads(1)
        ck = torch.load(path, map_location="cpu", weights_only=True)
        self.net = make_net(int(ck["n_heads"]), bool(ck["use_ins"]))
        self.net.load_state_dict(ck["state"])
        self.net.eval()

    def run(self, log, t_blind, T_pat):
        """log: (n, N_CH) sensor log. Returns theta (6) and sigma (6) in physical units, and the coarse wind speed."""
        import torch
        # the module stays on for the whole blind leg; beyond the longest trained blind time the time input is held
        side = torch.tensor([[min(t_blind, max(CUTS)) / T_BLIND_REF, T_pat / T_PAT_REF]], dtype=torch.float32)
        with torch.no_grad():
            out, coarse = self.net(torch.from_numpy(log)[None], side)
            m, ls = split(out[0])
        m, ls = m.numpy().astype(float), ls.numpy().astype(float)
        return MEAN0 + SCALE * m, SCALE * np.exp(ls), float(SCALE[0] * np.linalg.norm(coarse[0].numpy()))
