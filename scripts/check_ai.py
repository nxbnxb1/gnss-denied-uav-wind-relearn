"""Checks of the AI module without any flight: the PyTorch filter must reproduce the numpy filter (sim/nav.py),
with the default settings and with a network that changes the process noise, and fine-tuning must run.
Synthetic sensor data (not a flight): only the arithmetic is compared."""
import pathlib
import sys
import time

import numpy as np
import torch

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from sim import ai, nav, quad


def fake_flight(net, seed, n_gnss=460, n_blind=60):
    rng = np.random.default_rng(seed)
    R0 = quad.yaw_rot(rng.uniform(0, 6)) @ quad.expm_so3(rng.normal(0, 0.05, 3))
    p, v = np.array([10.0, -20.0, -50.0]), np.array([6.0, 2.0, 0.0])
    ekf = nav.EKF(p, v, R0)
    ekf.P[[18, 19], [18, 19]] = 0.1 ** 2                           # drag scale estimated, as in flight
    tun = ai.Tuner(net, ekf, 0.5, seed)
    for t in range(n_gnss + n_blind):
        mode = 0 if t < n_gnss - 1 else 1 if t == n_gnss - 1 else 2
        for i in range(ai.TICK):
            a_m = np.array([0.8 * np.sin(0.05 * t), 0.5 * np.cos(0.03 * t), -9.81]) + rng.normal(0, 0.1, 3)
            w_m = np.array([0.02 * np.sin(0.1 * t), 0.01, 0.05 * np.cos(0.02 * t)]) + rng.normal(0, 0.01, 3)
            ekf.predict(a_m, w_m, ai.DT2)
            tun.imu(a_m, w_m)
            if i == ai.TICK - 1 and mode == 2:
                zb = -50 + rng.normal(0, 0.5); ekf.update_baro(zb)
            if i % 5 == 4:
                zm = nav.yaw_of(ekf.R) + rng.normal(0, 0.05)
                ekf.update_drag(a_m[:2]); ekf.update_mag(zm)
                tun.drag_mag(ekf, zm)
        p = p + v * 0.2
        if mode == 0:
            pg, vg = p + rng.normal(0, 0.5, 3), v + rng.normal(0, 0.1, 3)
            ekf.update_gnss(pg, vg)
            tun.tick(ekf, 0, pg, vg, None, p)
        elif mode == 1:
            zb = -50 + rng.normal(0, 0.5); ekf.update_baro(zb)
            tun.tick(ekf, 1, None, None, zb, p)
        else:
            tun.tick(ekf, 2, None, None, zb, p)
    return tun


def to_batch(recs):
    T = max(len(r["mode"]) for r in recs)
    def pad(key, fill=0.0):                                        # noqa: E306
        out = []
        for r in recs:
            a = np.asarray(r[key], np.float64 if key != "mode" else np.int64)
            out.append(np.concatenate([a, np.full((T - len(a),) + a.shape[1:], fill, a.dtype)]))
        return torch.tensor(np.array(out))
    d = {k: pad(k) for k in ("imu", "mag", "gnss", "baro", "truth", "wtrue")}
    d["mode"] = pad("mode", 3)
    for k in ("x0", "P0", "R0"):
        d[k] = torch.tensor(np.array([r[k] for r in recs]))
    return d


if __name__ == "__main__":
    torch.manual_seed(0)
    net = ai.make_net()
    with torch.no_grad():                                          # a network that really changes the noise
        net.head.weight.normal_(0, 0.3); net.head.bias.normal_(0, 0.3)
    for name, n in (("default filter", None), ("filter + network", net)):
        tuns = [fake_flight(n, 1), fake_flight(n, 2, n_gnss=230, n_blind=50)]
        recs = [t.record() for t in tuns]
        t0 = time.time()
        pos, ms, ws = ai.replay(n, to_batch(recs), grad=False)
        dt = time.time() - t0
        err = max(float(np.abs(pos[b, : len(r["est"])].numpy() - r["est"]).max()) for b, r in enumerate(recs))
        ew = max(float(np.abs(ws[b, : len(r["west"])].numpy() - r["west"]).max()) for b, r in enumerate(recs))
        assert ew < 1e-6, f"wind estimate torch vs numpy {ew:.2e}"
        em = max(float(np.abs(ms[b, : len(r["m"])].numpy() - r["m"]).max()) for b, r in enumerate(recs))
        rng_m = float(np.abs(recs[0]["m"]).max())
        print(f"{name}: largest position difference torch vs numpy {err:.2e} m, factor difference {em:.2e} "
              f"(largest log-factor {rng_m:.2f}); {1000 * dt / pos.shape[1]:.1f} ms per tick")
        assert err < 1e-6 and em < 1e-8, "the PyTorch filter does not reproduce the numpy filter"
        assert (n is None) == (rng_m == 0.0)
    # gradient through the filter and fine-tuning
    b = to_batch(recs)
    i0 = torch.tensor([459, 229])
    pos, _, ws = ai.replay(net, b, grad_from=100)
    loss = ai.drift_loss(pos, b["truth"], i0, (25, 50)).mean() + (ws[:, -1] ** 2).sum()
    loss.backward()
    g = float(sum((p.grad ** 2).sum() for p in net.parameters() if p.grad is not None) ** 0.5)
    assert np.isfinite(g) and g > 0, "no gradient through the filter"
    t0 = time.time()
    rep = tuns[0].fork().finetune()
    print(f"gradient norm {g:.3e}; fine-tuning report {rep}; {time.time() - t0:.1f} s")
    assert rep["ft_n"] >= 4 and np.isfinite(rep["ft_after"])
    if "--flight" in sys.argv:                                     # a real simulated flight with the network in the loop
        from sim import flight
        t0 = time.time()
        rec = flight.training_sample(3, net=net, t_blind=40.0)
        pos, ms, ws = ai.replay(net, to_batch([rec]), grad=False)
        err = float(np.abs(pos[0].numpy() - rec["est"]).max())
        assert float(np.abs(ws[0].numpy() - rec["west"]).max()) < 1e-5, "wind estimate: the replay does not reproduce the flight"
        print(f"flight ({rec['pattern']} x{rec['N_C']}, {rec['V_D']:.0f} m/s, {len(rec['mode'])} ticks, {rec['n_g']} before the boundary): "
              f"largest position difference torch replay vs the filter in flight {err:.2e} m; log-factors up to {np.abs(rec['m']).max():.2f}; "
              f"{time.time() - t0:.0f} s")
        assert err < 1e-5, "the replay does not reproduce the flight"
    print("check_ai OK")
