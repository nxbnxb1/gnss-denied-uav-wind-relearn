"""Cramér–Rao bound for the pattern phase: how much information each flight pattern gives about the wind, the drag
coefficients and the accelerometer bias, and how much drift rate that error becomes during blind flight in the blind phase.
Formulas: docs/OBSERVER.md sections 2–4.

This is a theoretical bound with constant mean wind and linear drag, NOT a simulation result.
Usage: python scripts/observability.py
"""
import numpy as np

# --- parameters (config/uav.toml; values marked "assumed" have no source yet, see docs/OBSERVER.md) ----
M = 7.910
C_TRUE = np.array([2.74, 1.44]) / M      # 1/s, linear drag along body axes x, y divided by mass
SIG_GUST = 1.0                           # m/s, gust standard deviation (assumed)
TAU_GUST = 10.0                          # s, gust correlation time (assumed)
SIG_VGNSS = 0.05                         # m/s, GNSS velocity error of the NEO-M8N (Wetz 2021, Table B1)
SIG_ACC = 0.02                           # m/s^2, accelerometer noise after filtering (assumed, small)
PRIOR = np.array([10, 10, 0.3 * C_TRUE[0], 0.3 * C_TRUE[1], 0.8, 0.8])    # prior sigma: wind, c, b (b includes mounting misalignment, Wetz 2021)
FS = 5.0                                 # Hz, sample rate of the pattern phase
V_IN, W_HALF = 5.0, 50.0                 # inbound speed; corridor half-width (W = 100 m)
G0 = 9.81
D2X = 0.36                               # N s^2/m^2, quadratic drag along x (config/uav.toml), used for the tilt check
TILT_MAX = np.deg2rad(45)                # PX4 MPC_TILTMAX_AIR default
A_HOR = 3.0                              # m/s^2, maximum horizontal acceleration in autonomous flight (PX4 MPC_ACC_HOR default)
A_TURN = 2.0                             # m/s^2, centripetal acceleration used when turning


def rot(psi):
    """Body -> earth (rotation about the vertical axis only)."""
    c, s = np.cos(psi), np.sin(psi)
    return np.array([[c, -s], [s, c]])


def pattern(name, T, V=5.0, R=40.0, yaw_rate=np.deg2rad(30)):
    """Return t, ground velocity v (n,2), nose heading psi (n)."""
    t = np.arange(0, T, 1 / FS)
    om = V / R
    if name == "straight, fixed heading":
        v, psi = np.tile([V, 0.0], (len(t), 1)), np.zeros_like(t)
    elif name == "hover + yaw":
        v, psi = np.zeros((len(t), 2)), yaw_rate * t
    elif name == "circle, nose along tangent":
        psi = om * t
        v = V * np.stack([np.cos(psi), np.sin(psi)], 1)
    elif name == "circle, fixed nose":
        v, psi = V * np.stack([np.cos(om * t), np.sin(om * t)], 1), np.zeros_like(t)
    elif name == "figure-eight + yaw sweep":
        ph = om * t                       # lemniscate of Gerono, nose sweeps ±180 deg
        v = V * np.stack([np.cos(ph), np.cos(2 * ph)], 1) / np.sqrt(2)
        psi = np.pi * np.sin(yaw_rate / np.pi * t)
    elif name == "square, nose along side":
        k = (np.floor(t * V / (2 * R)) % 4).astype(int)
        psi = k * np.pi / 2
        v = V * np.stack([np.cos(psi), np.sin(psi)], 1)
    elif name == "out-and-back on 2 perpendicular lines, 3 speeds":
        leg = 20.0                        # each leg 20 s: headings 0,180,90,270 x speeds 2,5,8
        k = np.floor(t / leg).astype(int)
        psi = np.array([0, np.pi, np.pi / 2, -np.pi / 2])[k % 4]
        sp = np.array([2.0, 5.0, 8.0])[(k // 4) % 3]
        v = sp[:, None] * np.stack([np.cos(psi), np.sin(psi)], 1)
    elif name == "speed sweep":
        return sweep(T, 2.0, V)
    else:
        raise ValueError(name)
    return t, v, psi


def sweep(T, v_lo, v_hi, period=40.0, FS=FS):
    """Turning loops, nose along tangent, speed oscillating sinusoidally between v_lo and v_hi.
    Heading rate = A_TURN / V so the centripetal acceleration always equals A_TURN: tight loops when slow, wide loops when fast."""
    t = np.arange(0, T, 1 / FS)
    V = (v_hi + v_lo) / 2 - (v_hi - v_lo) / 2 * np.cos(2 * np.pi * t / period)
    psi = np.cumsum(A_TURN / V) / FS
    return t, V[:, None] * np.stack([np.cos(psi), np.sin(psi)], 1), psi


def physics(v, w):
    """Physics check of a trajectory: maximum horizontal acceleration, maximum tilt [deg], maximum airspeed,
    width of the flight area [m]. Tilt: horizontal thrust = m*a + quadratic drag, vertical thrust = m*g."""
    a = np.gradient(v, 1 / FS, axis=0)
    u = v - w
    un = np.linalg.norm(u, axis=1)
    need = a + (D2X / M) * un[:, None] * u
    tilt = np.degrees(np.arctan(np.linalg.norm(need, axis=1) / G0))
    pos = np.cumsum(v, 0) / FS
    return np.linalg.norm(a, axis=1)[2:-2].max(), tilt[2:-2].max(), un.max(), np.ptp(pos, 0).max()


def sweep_feasible(T, w, v_lo=2.0, v_top=14.0):
    """Lower the peak speed until the whole trajectory is within the tilt and acceleration limits."""
    v_hi = v_top
    while v_hi > v_lo + 1:
        t, v, psi = sweep(T, v_lo, v_hi)
        a, tilt, _, _ = physics(v, w)
        if a <= A_HOR and tilt <= np.degrees(TILT_MAX):
            return v_hi, t, v, psi
        v_hi -= 0.5
    raise ValueError("wind too strong")


def fisher(v, psi, w):
    """Information matrix of theta = [wN, wE, cx, cy, bx, by] from the measurement a = -C R^T (v - w) + b."""
    C = np.diag(C_TRUE)
    # equivalent noise per sample: gusts and GNSS velocity error pass through C; gusts are correlated over TAU_GUST,
    # so the number of independent samples is reduced by a factor of 2*TAU_GUST*FS
    var = (C_TRUE ** 2) * (SIG_GUST ** 2 * max(1.0, 2 * TAU_GUST * FS) + SIG_VGNSS ** 2) + SIG_ACC ** 2
    J = np.diag(1 / PRIOR ** 2)
    for vk, pk in zip(v, psi):
        Rt = rot(pk).T
        u = Rt @ (vk - w)
        H = np.hstack([C @ Rt, -np.diag(u), np.eye(2)])
        J += H.T @ (H / var[:, None])
    return J


def drift(J, w):
    """RMS drift rate [m/s] in the blind phase, averaged over inbound heading: dv = dw + R(C^-1 db - diag(u/c) dc)."""
    P = np.linalg.inv(J)
    out = []
    for psi in np.linspace(0, 2 * np.pi, 16, endpoint=False):
        R = rot(psi)
        u = R.T @ (V_IN * np.array([np.cos(psi), np.sin(psi)]) - w)
        G = np.hstack([np.eye(2), R @ -np.diag(u / C_TRUE), R @ np.diag(1 / C_TRUE)])
        out.append(np.trace(G @ P @ G.T))
    return np.sqrt(np.mean(out)), np.sqrt(np.diag(P))


NAMES = ["straight, fixed heading", "hover + yaw", "square, nose along side", "circle, fixed nose",
         "circle, nose along tangent", "figure-eight + yaw sweep", "out-and-back on 2 perpendicular lines, 3 speeds"]

if __name__ == "__main__":
    w = 5.0 * np.array([np.cos(np.deg2rad(40)), np.sin(np.deg2rad(40))])   # mean wind 5 m/s
    print("Mean wind 5 m/s; lower bound on the error (1 sigma) after a pattern phase of length T, and the consequence in the blind phase (W = 100 m, 5 m/s)\n")
    print("| Pattern | T [s] | σ wind [m/s] | σ cx/cx | σ bx [m/s²] | drift [m/s] | predicted L* [m] |")
    print("|---|---|---|---|---|---|---|")
    for n in NAMES:
        for T in (30, 60, 120, 300):
            _, v, psi = pattern(n, T)
            d, s = drift(fisher(v, psi, w), w)
            print(f"| {n} | {T} | {np.hypot(s[0], s[1]):.2f} | {s[2] / C_TRUE[0]:.2f} | {s[4]:.2f} | {d:.2f} | {V_IN * W_HALF / d:.0f} |")
