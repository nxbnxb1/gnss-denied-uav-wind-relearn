"""Speed grid (theory): pattern flight fast or slow, blind flight fast or slow.

Uses the Cramér–Rao bound of scripts/observability.py for the pattern phase (circle, nose along tangent, 120 s), then computes
the blind-flight distance L* = V_D * T*, where T* is the time at which the RMS position error reaches W/2:

    e(T)^2 = T^2 * tr(G P G^T)  +  2 * q^2 * T^3 / 3
             (parameter error)     (slowly varying wind, random walk q per axis)

Assumed: first-order drag, constant mean wind during the pattern phase, q = 0.05 m/s/sqrt(s) (PX4 EKF2_WIND_NSD default).
This is NOT a simulation. Usage: python scripts/speed_grid.py
"""
import numpy as np

import observability as ob

Q_SLOW = 0.05          # m/s/sqrt(s)
V_AIR_MAX = 14.7       # m/s, 45 deg tilt limit (docs/CONFIG_CHECK.md)
T_PAT = 120
SPEEDS = (2.0, 5.0, 8.0, 11.0, 14.0)   # from 2 m/s up to near v_max = 14.7 m/s


def lstar(P, w, v_d, half_w):
    out, parts = [], []
    for psi in np.linspace(0, 2 * np.pi, 16, endpoint=False):
        R = ob.rot(psi)
        vg = v_d * np.array([np.cos(psi), np.sin(psi)])
        u = R.T @ (vg - w)
        if np.linalg.norm(u) > V_AIR_MAX:
            return None, None                      # some inbound heading exceeds the airspeed limit
        blocks = [np.eye(2), R @ -np.diag(u / ob.C_TRUE), R @ np.diag(1 / ob.C_TRUE)]
        G = np.hstack(blocks)
        s2 = np.trace(G @ P @ G.T)
        lo, hi = 0.0, 1e5
        for _ in range(60):
            T = (lo + hi) / 2
            lo, hi = (T, hi) if T * T * s2 + 2 * Q_SLOW ** 2 * T ** 3 / 3 < half_w ** 2 else (lo, T)
        out.append(v_d * lo)
        Gc = np.hstack([0 * blocks[0], blocks[1], 0 * blocks[2]])      # drag-coefficient part only
        parts.append(np.trace(Gc @ P @ Gc.T) / s2)
    return np.median(out), np.mean(parts)


if __name__ == "__main__":
    for half_w, name in ((50.0, "W = 100 m"), (100.0, "W = 200 m")):
        print(f"\n### {name}: predicted L* [m]\n")
        print("| Mean wind | Pattern flight speed | Blind flight 2 m/s | 5 m/s | 8 m/s | 11 m/s | 14 m/s |")
        print("|---|---|---|---|---|---|---|")
        for wind in (0.0, 2.0, 5.0, 8.0):
            w = wind * np.array([np.cos(0.7), np.sin(0.7)])
            for v_pat in SPEEDS:
                if v_pat + wind > V_AIR_MAX:
                    continue
                _, v, psi = ob.pattern("circle, nose along tangent", T_PAT, V=v_pat, R=max(40.0, v_pat ** 2 / 2))  # centripetal acceleration <= 2 m/s^2
                P = np.linalg.inv(ob.fisher(v, psi, w))
                cells = []
                for v_d in SPEEDS:
                    L, share = lstar(P, w, v_d, half_w)
                    cells.append("–" if L is None else f"{L:.0f}")
                print(f"| {wind:.0f} m/s | {v_pat:.0f} m/s | " + " | ".join(cells) + " |")
            v_hi, _, v, psi = ob.sweep_feasible(T_PAT, w)
            P = np.linalg.inv(ob.fisher(v, psi, w))
            cells = ["–" if (L := lstar(P, w, v_d, half_w)[0]) is None else f"{L:.0f}" for v_d in SPEEDS]
            print(f"| {wind:.0f} m/s | sweep 2–{v_hi:g} m/s | " + " | ".join(cells) + " |")
    print("\n### Physics check of the speed sweep pattern (120 s)\n")
    print("| Mean wind | Ground speed range | Max horizontal acceleration [m/s²] | Max tilt [deg] | Max airspeed [m/s] | Flight area width [m] |")
    print("|---|---|---|---|---|---|")
    for wind in (0.0, 2.0, 5.0, 8.0):
        w = wind * np.array([np.cos(0.7), np.sin(0.7)])
        v_hi, _, v, _ = ob.sweep_feasible(T_PAT, w)
        a, tilt, um, ext = ob.physics(v, w)
        print(f"| {wind:.0f} m/s | 2–{v_hi:g} | {a:.1f} | {tilt:.0f} | {um:.1f} | {ext:.0f} |")
