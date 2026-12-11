"""The AI extension: a small recurrent network next to the navigation filter. It does two things:

  1. it TUNES the filter: every 2 s it sets the process noise of attitude, of velocity and of wind, each as a factor
     between 1/10 and 10 on the EK3 default;
  2. without GNSS it also says how the wind has CHANGED in the last 2 s: a step of at most D_MAX m/s per axis, given in
     the heading frame (forward, right), that is added to the filter's wind states. The filter's own wind model
     assumes that the wind does not change on average; the network supplies that missing mean change. With GNSS this
     output is not used (GNSS lets the filter see the wind itself).

The filter (sim/nav.py) keeps its equations. In the filter the AI works on, the drag scale (true drag / model drag,
body x and y) is an estimated state from the moment the AI is switched on (sim/flight.py, K_SIGMA).
Every 2 s the network reads a summary of the last 2 s (accelerometer, gyro, the filter's innovations, whether GNSS
is there, air-relative velocity and ground velocity as the filter sees them, time without GNSS). An untrained
network gives factor 1 three times and a wind step of zero, i.e. the filter runs as without it.

It is switched on when the GNSS loss is noticed (first GNSS fix after the outage) and stays on in blind flight.
Training (scripts/train_ai.py): Dryden wind only. The filter is re-implemented here in PyTorch (same equations,
checked against sim/nav.py to round-off) so that the gradient of the blind position error with respect to the
network can be computed through the filter. A recorded flight is replayed: the sensor data of the blind part were
recorded with the default filter in the control loop (open-loop approximation, stated in the report). The true wind
of the simulation is used as a training label only (never as an input, never in flight).
Fine-tuning in flight (Tuner.finetune): while GNSS is there the vehicle hides GNSS from itself on recorded
windows, compares the resulting position with GNSS and takes a few gradient steps on the output layer (noise
factors and wind step). The change is kept only if it does not make windows that were not used for the steps worse.
All numbers below are own design choices.
"""
import copy

import numpy as np

from . import nav, quad

TICK = 10                       # IMU samples (50 Hz) per 0.2 s tick
BLOCK = 10                      # ticks per decision of the network (2 s)
DT2 = 0.02                      # s, IMU sample period
N_F, N_H = 18, 32               # inputs and hidden units of the network
D_MAX = 0.3                     # m/s, largest wind step per axis and decision (2 s) the network can give
W_LOSS = 0.3                    # weight of the wind error [m/s] next to the position drift [m/s] in the training loss
M_MAX = float(np.log(10.0))     # the factors stay within 1/10 .. 10
SNAP = 50                       # ticks (10 s) between stored filter states (fine-tuning windows start there)
FT_GNSS, FT_HIDE = 50, 150      # fine-tuning window: 10 s with GNSS, then 30 s with GNSS hidden
FT_T = (50, 100, 150)           # hidden ticks at which the position is compared with GNSS
FT_MAX_WIN, FT_STEPS, FT_LR = 16, 6, 3e-3
TRAIN_BLIND = 150.0             # s of blind flight in a training flight
LOSS_T = (30.0, 60.0, 90.0, 120.0, 150.0)   # blind times at which the position error is penalised
GRAD_TICKS = 250                # gradient is taken through the last 50 s before the boundary and the blind part (memory)
Q0 = np.array([nav.Q_ATT, nav.Q_VEL, nav.Q_WIND])   # EK3 defaults, per sqrt(second)
N = nav.N


def _features(sa, saa, sw, sww, n, sd, sdd, smm, nd, ng, sgv, sgp, un, nb, uxy, vxy, xp):
    """Network input from the sums of one block. Works on numpy arrays (last axis) and on torch tensors (batch first)."""
    sq = xp.sqrt
    ma = sa / n
    sda = sq(xp.clip(saa / n - ma * ma, 0.0, None)) if xp is np else sq(xp.clamp(saa / n - ma * ma, min=0.0))
    gy = sww / n - ((sw / n) ** 2).sum(-1, keepdims=True) if xp is np else sww / n - ((sw / n) ** 2).sum(-1, keepdim=True)
    gy = sq(xp.clip(gy, 0.0, None)) if xp is np else sq(xp.clamp(gy, min=0.0))
    g1 = xp.maximum(ng, xp.ones_like(ng))
    parts = [ma / 5.0, sda, gy / 0.1, sd / nd / 0.5, sq(sdd / nd) / 0.5, sq(smm / nd) / 0.05, ng / BLOCK,
             sq(sgv / g1) / 0.3, sq(sgp / g1), un / 10.0, xp.minimum(nb * 0.002, 3.0 * xp.ones_like(nb)), uxy / 10.0, vxy / 10.0]
    f = np.concatenate(parts, -1) if xp is np else xp.cat(parts, -1)
    return np.clip(f, -10.0, 10.0) if xp is np else xp.clamp(f, -10.0, 10.0)


def make_net():
    import torch
    from torch import nn

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.gru, self.head = nn.GRUCell(N_F, N_H), nn.Linear(N_H, 5)
            nn.init.zeros_(self.head.weight); nn.init.zeros_(self.head.bias)   # start without any effect on the filter

        def forward(self, f, h):
            h = self.gru(f, h)
            o = torch.tanh(self.head(h))
            return M_MAX * o[:, 0:3], D_MAX * o[:, 3:5], h                    # log noise factors, wind step, memory

    return Net().double()


def load_net(path):
    import torch
    torch.set_num_threads(1)
    net = make_net()
    net.load_state_dict(torch.load(path, map_location="cpu", weights_only=True)["state"])
    return net.eval()


# ---------------------------------------------------------------------------------------------------------------
# the navigation filter of sim/nav.py in PyTorch, batched (B flights at once), float64
_C = {}


def _const():
    import torch
    if not _C:
        e = nav.EKF(np.zeros(3), np.zeros(3), np.eye(3))
        qb = e.Q.copy(); qb[nav.IW] = nav.Q_WIND ** 2
        Hg = np.zeros((6, N)); Hg[np.arange(3), np.arange(6, 9)] = 1.0; Hg[np.arange(3, 6), np.arange(3, 6)] = 1.0
        Hb = np.zeros((1, N)); Hb[0, 8] = 1.0
        _C.update(I3=torch.eye(3, dtype=torch.float64), IN=torch.eye(N, dtype=torch.float64), QB=torch.tensor(qb),
                  G3=torch.tensor(nav.G3), HG=torch.tensor(Hg), HB=torch.tensor(Hb), RG=torch.tensor(nav.R_GNSS),
                  E23=torch.eye(2, 3, dtype=torch.float64))
    return _C


def _hat(w):
    import torch
    z = torch.zeros_like(w[:, 0])
    return torch.stack([torch.stack([z, -w[:, 2], w[:, 1]], 1), torch.stack([w[:, 2], z, -w[:, 0]], 1),
                        torch.stack([-w[:, 1], w[:, 0], z], 1)], 1)


def _expm(w):
    import torch
    I3 = _const()["I3"]
    th2 = (w * w).sum(1)
    small = th2 < 1e-18
    th = torch.sqrt(torch.where(small, torch.ones_like(th2), th2))
    K = _hat(w / th[:, None])
    E = I3 + torch.sin(th)[:, None, None] * K + (1 - torch.cos(th))[:, None, None] * (K @ K)
    return torch.where(small[:, None, None], I3 + _hat(w), E)


def _qd(m):
    """Process noise per second (diagonal, B x N) for the log-factors m (B x 3)."""
    import torch
    qb, e = _const()["QB"], torch.exp(2.0 * m)
    B = m.shape[0]
    return torch.cat([qb[0:3] * e[:, 0:1], qb[3:6] * e[:, 1:2], qb[6:15].expand(B, 9), qb[15:17] * e[:, 2:3],
                      qb[17:20].expand(B, 3)], 1)


def _predict(x, P, R, Qd, a_m, w_m):
    import torch
    c = _const()
    B = x.shape[0]
    a, om = a_m - x[:, 12:15], w_m - x[:, 9:12]
    v = x[:, 3:6]
    x = torch.cat([x[:, 0:3], v + ((R @ a[:, :, None])[:, :, 0] + c["G3"]) * DT2, x[:, 6:9] + v * DT2, x[:, 9:]], 1)
    F = c["IN"].repeat(B, 1, 1)
    F[:, 0:3, 0:3] = c["I3"] - _hat(om) * DT2
    F[:, 0:3, 9:12] = -c["I3"] * DT2
    F[:, 3:6, 0:3] = -(R @ _hat(a)) * DT2
    F[:, 3:6, 12:15] = -R * DT2
    F[:, 6:9, 3:6] = c["I3"] * DT2
    P = F @ P @ F.transpose(1, 2) + torch.diag_embed(Qd * DT2)
    return x, P, R @ _expm(om * DT2)


def _upd(x, P, R, H, r, Rd):
    import torch
    HP = H @ P
    S = HP @ H.transpose(1, 2) + torch.diag_embed(Rd)
    K = torch.linalg.solve(S, HP).transpose(1, 2)
    x = x + (K @ r[:, :, None])[:, :, 0]
    A = _const()["IN"] - K @ H
    P = A @ P @ A.transpose(1, 2) + (K * Rd[:, None, :]) @ K.transpose(1, 2)
    R = R @ _expm(x[:, 0:3])
    return torch.cat([torch.zeros_like(x[:, 0:3]), x[:, 3:]], 1), P, R


def _gnss(x, P, R, z):
    import torch
    c = _const()
    B = x.shape[0]
    r = torch.cat([z[:, 0:3] - x[:, 6:9], z[:, 3:6] - x[:, 3:6]], 1)
    return (*_upd(x, P, R, c["HG"].expand(B, 6, N), r, c["RG"].expand(B, 6)), r)


def _baro(x, P, R, z):
    c = _const()
    B = x.shape[0]
    return _upd(x, P, R, c["HB"].expand(B, 1, N), (z - x[:, 8])[:, None], x.new_full((B, 1), nav.R_BARO))


def _mag(x, P, R, z):
    import torch
    B = x.shape[0]
    R00, R10, R20 = R[:, 0, 0], R[:, 1, 0], R[:, 2, 0]
    n2 = R00 ** 2 + R10 ** 2
    row = torch.stack([-R20 * R00 / n2, -R20 * R10 / n2, torch.ones_like(n2)], 1)
    H = x.new_zeros((B, 1, N))
    H[:, 0, 0:3] = (row[:, None, :] @ R)[:, 0, :]
    H[:, 0, 17] = 1.0
    r = torch.remainder(z - torch.atan2(R10, R00) - x[:, 17] + np.pi, 2 * np.pi) - np.pi
    return (*_upd(x, P, R, H, r[:, None], x.new_full((B, 1), nav.R_MAG)), r)


def _drag(x, P, R, a_xy):
    import torch
    c = _const()
    B = x.shape[0]
    Rt = R.transpose(1, 2)
    vw = x[:, 3:6] - torch.cat([x[:, 15:17], torch.zeros_like(x[:, 0:1])], 1)
    u = (Rt @ vw[:, :, None])[:, :, 0]
    un = torch.sqrt((u * u).sum(1)) + 1e-9
    k, g = x[:, 18:20], quad.KB * un + quad.KM
    h = -k * g[:, None] * u[:, 0:2] + x[:, 12:14]
    dh = -k[:, :, None] * (g[:, None, None] * c["E23"] + (quad.KB / un)[:, None, None] * (u[:, 0:2, None] * u[:, None, :]))
    H = x.new_zeros((B, 2, N))
    dR = dh @ Rt
    H[:, :, 0:3] = dh @ _hat(u)
    H[:, :, 3:6] = dR
    H[:, :, 15:17] = -dR[:, :, 0:2]
    H[:, 0, 12] = 1.0
    H[:, 1, 13] = 1.0
    H[:, 0, 18] = -g * u[:, 0]
    H[:, 1, 19] = -g * u[:, 1]
    r = a_xy - h
    return (*_upd(x, P, R, H, r, x.new_full((B, 2), nav.R_DRAG)), r)


def replay(net, d, grad_from=0, grad=True):
    """Run the filter (with the network, or the default filter if net is None) over recorded ticks.
    d: x0 (B,N), P0, R0, imu (B,T,10,6), mag (B,T,2), mode (B,T), gnss (B,T,6), baro (B,T), optionally h0, m0, nb0.
    mode per tick: 0 GNSS update, 1 height update after the drag update (GNSS hidden / boundary tick),
    2 height update before the drag update (blind leg), 3 nothing (padding: the state is held).
    Returns the horizontal position estimate at the end of every tick (B,T,2), the log-factors used (B,T,3) and
    the wind estimate at the end of every tick (B,T,2)."""
    import torch
    x, P, R = d["x0"], d["P0"], d["R0"]
    B, T = d["mode"].shape
    z1 = lambda k: x.new_zeros((B, k))                                     # noqa: E731
    h = d["h0"] if "h0" in d else z1(N_H)
    m = d["m0"] if "m0" in d else z1(3)
    nb = d["nb0"] if "nb0" in d else z1(1)
    has = np.stack([(d["mode"].numpy() == j).any(0) for j in range(4)], 1)
    Qd = _qd(m)
    acc = None
    pos, ms, ws = [], [], []
    for t in range(T):
        with torch.set_grad_enabled(grad and t >= grad_from):
            md = d["mode"][:, t]
            xs, Ps, Rs = x, P, R
            if acc is None:
                acc = dict(sa=z1(2), saa=z1(2), sw=z1(3), sww=z1(1), sd=z1(2), sdd=z1(1), smm=z1(1), ng=z1(1), sgv=z1(1), sgp=z1(1))
            for i in range(TICK):
                s = d["imu"][:, t, i]
                x, P, R = _predict(x, P, R, Qd, s[:, 0:3], s[:, 3:6])
                acc["sa"] = acc["sa"] + s[:, 0:2]; acc["saa"] = acc["saa"] + s[:, 0:2] ** 2
                acc["sw"] = acc["sw"] + s[:, 3:6]; acc["sww"] = acc["sww"] + (s[:, 3:6] ** 2).sum(1, keepdim=True)
                if i == TICK - 1 and has[t, 2]:
                    k2 = md == 2
                    x2, P2, R2 = _baro(x, P, R, d["baro"][:, t])
                    x, P, R = torch.where(k2[:, None], x2, x), torch.where(k2[:, None, None], P2, P), torch.where(k2[:, None, None], R2, R)
                if i % 5 == 4:
                    x, P, R, rd = _drag(x, P, R, s[:, 0:2])
                    x, P, R, rm = _mag(x, P, R, d["mag"][:, t, i // 5])
                    rd, rm = rd.detach(), rm.detach()
                    acc["sd"] = acc["sd"] + rd; acc["sdd"] = acc["sdd"] + (rd ** 2).sum(1, keepdim=True)
                    acc["smm"] = acc["smm"] + (rm ** 2)[:, None]
            if has[t, 0]:
                k0 = md == 0
                x2, P2, R2, rg = _gnss(x, P, R, d["gnss"][:, t])
                x, P, R = torch.where(k0[:, None], x2, x), torch.where(k0[:, None, None], P2, P), torch.where(k0[:, None, None], R2, R)
                rg, f0 = rg.detach(), k0[:, None].double()
                acc["ng"] = acc["ng"] + f0
                acc["sgv"] = acc["sgv"] + f0 * (rg[:, 3:5] ** 2).sum(1, keepdim=True)
                acc["sgp"] = acc["sgp"] + f0 * (rg[:, 0:2] ** 2).sum(1, keepdim=True)
            if has[t, 1]:
                k1 = md == 1
                x2, P2, R2 = _baro(x, P, R, d["baro"][:, t])
                x, P, R = torch.where(k1[:, None], x2, x), torch.where(k1[:, None, None], P2, P), torch.where(k1[:, None, None], R2, R)
            if has[t, 3]:
                k3 = md == 3
                x, P, R = torch.where(k3[:, None], xs, x), torch.where(k3[:, None, None], Ps, P), torch.where(k3[:, None, None], Rs, R)
            nb = nb + ((md == 1) | (md == 2))[:, None].double()
            pos.append(x[:, 6:8]); ms.append(m); ws.append(x[:, 15:17])
            if (t + 1) % BLOCK == 0:
                if net is not None:
                    with torch.no_grad():
                        vw = x[:, 3:6] - torch.cat([x[:, 15:17], torch.zeros_like(x[:, 0:1])], 1)
                        u = (R.transpose(1, 2) @ vw[:, :, None])[:, :, 0]
                        un = torch.sqrt((u * u).sum(1, keepdim=True))
                        psi = torch.atan2(R[:, 1, 0], R[:, 0, 0])
                        cs, sn = torch.cos(psi)[:, None], torch.sin(psi)[:, None]
                        vx, vy = x[:, 3:4], x[:, 4:5]
                        vxy = torch.cat([cs * vx + sn * vy, -sn * vx + cs * vy], 1)          # ground velocity, heading frame
                        n_i, n_d = float(BLOCK * TICK), float(BLOCK * 2)
                        f = _features(acc["sa"], acc["saa"], acc["sw"], acc["sww"], n_i, acc["sd"], acc["sdd"], acc["smm"], n_d,
                                      acc["ng"], acc["sgv"], acc["sgp"], un, nb, u[:, 0:2], vxy, torch)
                    m, dw, h = net(f, h)
                    Qd = _qd(m)
                    dw = dw * ((md == 1) | (md == 2))[:, None].double()                    # wind step: only without GNSS
                    x = torch.cat([x[:, 0:15], x[:, 15:16] + cs * dw[:, 0:1] - sn * dw[:, 1:2],
                                   x[:, 16:17] + sn * dw[:, 0:1] + cs * dw[:, 1:2], x[:, 17:]], 1)
                acc = None
    return torch.stack(pos, 1), torch.stack(ms, 1), torch.stack(ws, 1)


def drift_loss(pos, ref, i0, ticks):
    """Mean over the given tick offsets of |position error grown since tick i0| / time [m/s], per flight.
    pos, ref (B,T,2); i0 (B) long: last tick before GNSS is gone; ticks: offsets after i0."""
    import torch
    b = torch.arange(pos.shape[0])
    e = pos - ref
    e0 = e[b, i0]
    out = 0.0
    for k in ticks:
        de = e[b, i0 + k] - e0
        out = out + torch.sqrt((de ** 2).sum(1) + 1e-12) / (k * 0.2)
    return out / len(ticks)


# ---------------------------------------------------------------------------------------------------------------
# in flight (numpy filter in the loop)
class Tuner:
    """Runs next to ONE filter from the moment the AI is switched on: records the sensor data, and (if a network is
    given) every 2 s sets the filter's three process-noise values and, without GNSS, adds the wind step.
    Without a network it only records."""

    def __init__(self, net, ekf, sig_baro, seed):
        self.net, self.sig_baro = net, sig_baro
        self.rng = np.random.default_rng([4242, int(seed)])                # own stream: the filter sensors are untouched
        self.h, self.m, self.nb, self.n = np.zeros(N_H), np.zeros(3), 0, 0
        self.rec = {k: [] for k in ("imu", "mag", "mode", "gnss", "baro", "truth", "est", "m", "west", "wtrue")}
        self.cur_imu, self.cur_mag, self.snaps = [], [], []
        self._reset()
        self._snap(ekf)

    def _reset(self):
        self.a = dict(sa=np.zeros(2), saa=np.zeros(2), sw=np.zeros(3), sww=0.0, n=0, sd=np.zeros(2), sdd=0.0, smm=0.0,
                      nd=0, ng=0, sgv=0.0, sgp=0.0)

    def _snap(self, ekf):
        self.snaps.append(dict(t=self.n, x=ekf.x.copy(), P=ekf.P.copy(), R=ekf.R.copy(), h=self.h.copy(), m=self.m.copy()))

    def fork(self):
        """Copy for one blind leg: the past is shared (read only), everything that changes is separate."""
        t = copy.copy(self)
        t.rng = copy.deepcopy(self.rng)
        t.h, t.m = self.h.copy(), self.m.copy()
        t.rec = {k: list(v) for k, v in self.rec.items()}
        t.cur_imu, t.cur_mag, t.snaps = list(self.cur_imu), list(self.cur_mag), list(self.snaps)
        t.a = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in self.a.items()}
        return t

    def apply(self, ekf):
        f = np.exp(self.m)
        ekf.Q[0:3], ekf.Q[3:6], ekf.q_wind = (Q0[0] * f[0]) ** 2, (Q0[1] * f[1]) ** 2, Q0[2] * f[2]

    def imu(self, a_m, w_m):
        a = self.a
        self.cur_imu.append(np.concatenate([a_m, w_m]))
        a["sa"] += a_m[:2]; a["saa"] += a_m[:2] ** 2; a["sw"] += w_m; a["sww"] += float(w_m @ w_m); a["n"] += 1

    def drag_mag(self, ekf, z_mag):
        a = self.a
        self.cur_mag.append(z_mag)
        a["sd"] += ekf.inn_drag; a["sdd"] += float(ekf.inn_drag @ ekf.inn_drag); a["smm"] += ekf.inn_mag ** 2; a["nd"] += 1

    def tick(self, ekf, mode, pg, vg, z_baro, p_true, w_true=None):
        """End of a 0.2 s tick. mode 0: GNSS was fused (pg, vg); 1 or 2: no GNSS, the barometer height z_baro was fused.
        p_true and w_true (true position and wind) are only stored as labels for training and for the figures."""
        a, r = self.a, self.rec
        if mode == 0:
            a["ng"] += 1; a["sgv"] += float(ekf.inn_gnss[3:5] @ ekf.inn_gnss[3:5]); a["sgp"] += float(ekf.inn_gnss[0:2] @ ekf.inn_gnss[0:2])
            z_baro = p_true[2] + self.rng.normal(0, self.sig_baro)         # not used by the filter here; kept for fine-tuning
            r["gnss"].append(np.concatenate([pg, vg]))
        else:
            self.nb += 1
            r["gnss"].append(np.zeros(6))
        r["imu"].append(np.array(self.cur_imu)); r["mag"].append(np.array(self.cur_mag)); r["mode"].append(mode)
        r["baro"].append(z_baro); r["truth"].append(np.array(p_true[:2])); r["est"].append(ekf.x[6:8].copy()); r["m"].append(self.m.copy())
        r["west"].append(ekf.x[15:17].copy()); r["wtrue"].append(np.zeros(2) if w_true is None else np.array(w_true[:2]))
        self.cur_imu, self.cur_mag = [], []
        self.n += 1
        if self.n % BLOCK == 0:
            if self.net is not None:
                import torch
                u = ekf.R.T @ (ekf.x[3:6] - np.array([ekf.x[15], ekf.x[16], 0.0]))
                psi = nav.yaw_of(ekf.R)
                cs, sn = np.cos(psi), np.sin(psi)
                vxy = np.array([cs * ekf.x[3] + sn * ekf.x[4], -sn * ekf.x[3] + cs * ekf.x[4]])
                f = _features(a["sa"], a["saa"], a["sw"], np.array([a["sww"]]), float(a["n"]), a["sd"], np.array([a["sdd"]]),
                              np.array([a["smm"]]), float(a["nd"]), np.array([float(a["ng"])]), np.array([a["sgv"]]),
                              np.array([a["sgp"]]), np.array([np.sqrt(u @ u)]), np.array([float(self.nb)]), u[:2], vxy, np)
                with torch.no_grad():
                    m, dw, h = self.net(torch.from_numpy(f)[None], torch.from_numpy(self.h)[None])
                self.m, self.h = m[0].numpy().copy(), h[0].numpy().copy()
                self.apply(ekf)
                if mode != 0:                                              # wind step: only without GNSS
                    dw = dw[0].numpy()
                    ekf.x[15] += cs * dw[0] - sn * dw[1]
                    ekf.x[16] += sn * dw[0] + cs * dw[1]
            self._reset()
        if mode == 0 and self.n % SNAP == 0:
            self._snap(ekf)

    def record(self, dtype=np.float64):
        r, s = self.rec, self.snaps[0]
        return dict(imu=np.array(r["imu"], dtype), mag=np.array(r["mag"], dtype), mode=np.array(r["mode"], np.int8),
                    gnss=np.array(r["gnss"], dtype), baro=np.array(r["baro"], dtype), truth=np.array(r["truth"], dtype),
                    est=np.array(r["est"]), m=np.array(r["m"]), west=np.array(r["west"]), wtrue=np.array(r["wtrue"], dtype),
                    x0=s["x"], P0=s["P"], R0=s["R"])

    def finetune(self):
        """Gradient steps on the output layer from windows of this flight's own GNSS-zone data. Returns a report dict."""
        import torch
        r = self.rec
        n_g = next((i for i, md in enumerate(r["mode"]) if md != 0), len(r["mode"]))
        L = FT_GNSS + FT_HIDE
        cand = [s for s in self.snaps if s["t"] + L <= n_g]
        rep = dict(ft_n=len(cand), ft_ok=0, ft_before=float("nan"), ft_after=float("nan"))
        if self.net is None or len(cand) < 4:
            return rep
        if len(cand) > FT_MAX_WIN:
            cand = [cand[int(round(i))] for i in np.linspace(0, len(cand) - 1, FT_MAX_WIN)]

        def batch(wins):
            sl = lambda key: torch.tensor(np.array([np.array(r[key][s["t"]: s["t"] + L]) for s in wins]))   # noqa: E731
            st = lambda key: torch.tensor(np.array([s[key] for s in wins]))                                    # noqa: E731
            mode = torch.tensor([[0] * FT_GNSS + [1] * FT_HIDE] * len(wins))
            return dict(x0=st("x"), P0=st("P"), R0=st("R"), h0=st("h"), m0=st("m"), imu=sl("imu"), mag=sl("mag"),
                        gnss=sl("gnss"), baro=sl("baro"), mode=mode)

        def loss(net, b, grad):
            pos, _, _ = replay(net, b, grad=grad)
            i0 = torch.full((pos.shape[0],), FT_GNSS - 1, dtype=torch.long)
            return drift_loss(pos, b["gnss"][:, :, 0:2], i0, FT_T).mean()

        fit, chk = batch(cand[0::2]), batch(cand[1::2])
        net = copy.deepcopy(self.net)
        opt = torch.optim.Adam(net.head.parameters(), lr=FT_LR)
        before = float(loss(net, chk, False))
        for _ in range(FT_STEPS):
            opt.zero_grad()
            l = loss(net, fit, True)
            l.backward()
            torch.nn.utils.clip_grad_norm_(net.head.parameters(), 1.0)
            opt.step()
        after = float(loss(net, chk, False))
        rep.update(ft_before=before, ft_after=after, ft_ok=int(after <= before))
        if after <= before:
            self.net = net.eval()
        return rep
