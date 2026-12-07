"""Pattern flight of the "speed sweep" pattern in the full simulation (sim/quad.py) when the wind is NOT known in advance.

The flight command is the same on every wind day: speed setpoint swept 2 -> 14 m/s, velocity tracking only (no pull back to position).
On the upwind stretch the vehicle hits the 45 deg tilt limit and slows down by itself; the wind need not be known to build the command.
Then the theoretical L* (scripts/speed_grid.py) is computed on the trajectory actually flown.
Usage: python scripts/fly_pattern.py"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import observability as ob
import speed_grid as sg
from sim import quad

DT, T, V_TOP = 0.004, 120.0, 14.0


def make_ref(v_hi):
    t, v, psi = ob.sweep(T + 1, 2.0, v_hi, FS=1 / DT)
    p = np.cumsum(v, 0) * DT
    a = np.gradient(v, DT, axis=0)
    return lambda s: (p[k := int(round(s / DT))], v[k], a[k], psi[k])


if __name__ == "__main__":
    rows = []
    print("| Mean wind | Speed setpoint | Ground speed achieved | Airspeed achieved | Max tilt [deg] | Time at tilt limit | Flight area width [m] | Max rotor |")
    print("|---|---|---|---|---|---|---|---|")
    for wind in (0.0, 2.0, 5.0, 8.0):
        w2 = wind * np.array([np.cos(0.7), np.sin(0.7)])
        log = quad.fly(make_ref(V_TOP), lambda t: np.array([*w2, 0.0]), T, DT, hold_xy=False)
        s = log["t"] > 5                                     # drop the first 5 s (start-up transient)
        sp = np.linalg.norm(log["v"][s, :2], axis=1)
        print(f"| {wind:.0f} m/s | 2–{V_TOP:g} | {sp.min():.1f}–{sp.max():.1f} | {log['airspeed'][s].min():.1f}–{log['airspeed'][s].max():.1f} | "
              f"{log['tilt'][s].max():.0f} | {100 * log['sat'][s].mean():.0f} % | {np.ptp(log['p'][:, :2], 0).max():.0f} | {100 * log['f'][s].max() / quad.T_MAX:.0f} % |")
        k = slice(0, None, int(round(1 / (DT * ob.FS))))     # sample at 5 Hz for the observer
        P = np.linalg.inv(ob.fisher(log["v"][k, :2], log["psi"][k], w2))
        v_cap = ob.sweep_feasible(T, w2)[0]                  # for comparison: pattern built with the wind known in advance
        _, vv, pp = ob.sweep(T, 2.0, v_cap)
        P0 = np.linalg.inv(ob.fisher(vv, pp, w2))
        for name, PP in ((f"wind unknown (setpoint 2–{V_TOP:g})", P), (f"wind known in advance (setpoint 2–{v_cap:g})", P0)):
            cells = ["–" if (L := sg.lstar(PP, w2, v, 50.0)[0]) is None else f"{L:.0f}" for v in sg.SPEEDS]
            rows.append(f"| {wind:.0f} m/s | {name} | " + " | ".join(cells) + " |")
    print("\n| Mean wind | How the pattern is built | Blind flight 2 m/s | 5 | 8 | 11 | 14 |\n|---|---|---|---|---|---|---|")
    print("\n".join(rows))
