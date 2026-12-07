"""SK8 quadrotor: 6-DoF rigid-body dynamics and a standard cascaded PID controller.

Frames: earth NED (north, east, down), body FRD (forward, right, down). R rotates body -> earth.
The controller (position -> velocity -> thrust direction -> body rate -> 4 rotors) is only a tool to make the
vehicle follow a reference; it is not a contribution. All controller gains are design choices.
"""
import os
import pathlib
import tomllib

import numpy as np

# airframe file: config/<UAV_CONFIG>.toml. Default: the small airframe (ENAC 0.547 kg); "uav" is the large SK8 (7.9 kg)
UAV = os.environ.get("UAV_CONFIG") or "uav_small"
CFG = tomllib.loads((pathlib.Path(__file__).parent.parent / "config" / f"{UAV}.toml").read_text())
G = CFG["constants"]["g"]
M = CFG["airframe"]["mass"]
# body drag F = -DRAG * |u|^(DRAG_P - 1) * u: quadratic (DRAG_P = 2, N s^2/m^2) or linear (DRAG_P = 1, N s/m)
DRAG_P = int(CFG["drag"].get("exponent", 2))
DRAG = np.array(CFG["drag"]["D2" if DRAG_P == 2 else "D"])
D2 = DRAG                                                        # old name
ARM = CFG["airframe"]["motor_to_motor"] / 2
T_MAX = CFG["rotor"]["thrust_gf"][-1] * 1e-3 * G                 # N per rotor
K_Q = float(np.mean(np.array(CFG["rotor"]["torque_Nm"]) / (np.array(CFG["rotor"]["thrust_gf"]) * 1e-3 * G)))  # m
J = np.diag(CFG["airframe"]["inertia_kgm2"])
J_DIAG = np.diag(J).copy()
TAU_ROTOR = CFG["rotor"]["time_constant_s"]
TILT_MAX = np.deg2rad(CFG["flight"]["tilt_max_deg"])
TAN_TILT = float(np.tan(TILT_MAX))
E3 = np.array([0.0, 0.0, 1.0])

if CFG["airframe"].get("layout", "X") == "+":
    # rotors: front, back (one sense of rotation), right, left (the other)
    _X, _Y, _S = np.array([ARM, -ARM, 0.0, 0.0]), np.array([0.0, 0.0, ARM, -ARM]), np.array([1.0, 1.0, -1.0, -1.0])
else:
    # rotors: front-right, back-left (counter-clockwise), front-left, back-right (clockwise)
    _a = ARM / np.sqrt(2)
    _X, _Y, _S = np.array([_a, -_a, _a, -_a]), np.array([_a, -_a, -_a, _a]), np.array([1.0, 1.0, -1.0, -1.0])
ALLOC = np.array([np.ones(4), -_Y, _X, _S * K_Q])               # [T, tau_x, tau_y, tau_z] = ALLOC @ rotor forces
ALLOC_INV = np.linalg.inv(ALLOC)


def hat(w):
    return np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])


def expm_so3(w):
    th = np.sqrt(w @ w)
    if th < 1e-9:
        return np.eye(3) + hat(w)
    K = hat(w / th)
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * (K @ K)


def yaw_rot(psi):
    c, s = np.cos(psi), np.sin(psi)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


class Quad:
    """True vehicle state."""

    def __init__(self, p, v, psi, d2=None):
        self.p, self.v = np.array(p, float), np.array(v, float)
        self.R, self.om = yaw_rot(psi), np.zeros(3)
        self.f = np.full(4, M * G / 4)                           # force of each rotor
        self.d2 = D2.copy() if d2 is None else np.array(d2, float)

    def step(self, f_cmd, wind, dt):
        """Advance one step; returns the specific force in body axes (what an ideal accelerometer measures)."""
        self.f += (np.clip(f_cmd, 0, T_MAX) - self.f) * (dt / TAU_ROTOR)
        Tt = ALLOC @ self.f
        u = self.R.T @ (self.v - wind)                           # air-relative velocity, body axes
        sf = -self.d2 * (np.sqrt(u @ u) ** (DRAG_P - 1) / M) * u
        sf[2] -= Tt[0] / M
        self.v += (G * E3 + self.R @ sf) * dt
        self.p += self.v * dt
        self.om += (Tt[1:] - np.cross(self.om, J_DIAG * self.om)) / J_DIAG * dt
        self.R = self.R @ expm_so3(self.om * dt)
        return sf


class Controller:
    """Cascaded PID. Every gain is a design choice."""
    KP_POS = np.array([0.95, 0.95, 1.0])       # 1/s
    KP_VEL = np.array([1.8, 1.8, 4.0])         # 1/s
    KI_VEL = np.array([0.4, 0.4, 2.0])         # 1/s^2
    KP_ATT = np.array([5.0, 5.0, 2.5])         # 1/s
    KP_RATE = np.array([12.0, 12.0, 6.0])      # 1/s
    RATE_MAX = np.deg2rad(220)

    def __init__(self, hold_xy=True):
        self.i_vel = np.zeros(3)
        self.hold_xy = hold_xy                 # False: track horizontal velocity only, do not pull back to a position

    def __call__(self, q, p_sp, v_sp, a_sp, psi_sp, dt, nav=None):
        """nav = (p_xy, v_xy): horizontal navigation estimate used by the outer loops instead of the truth."""
        p, v = q.p, q.v
        if nav is not None:
            p = np.array([nav[0][0], nav[0][1], q.p[2]])
            v = np.array([nav[1][0], nav[1][1], q.v[2]])
        kp = self.KP_POS if self.hold_xy else self.KP_POS * E3
        e_v = v_sp + kp * (p_sp - p) - v
        f = a_sp + self.KP_VEL * e_v + self.i_vel - G * E3       # desired specific force, earth axes
        f[2] = min(f[2], -0.3 * G)
        lim = -f[2] * TAN_TILT
        h = np.hypot(f[0], f[1])
        sat = h > lim
        if sat:
            f[:2] *= lim / h
        else:                                                    # anti-windup while the tilt limit is active
            self.i_vel = np.clip(self.i_vel + self.KI_VEL * e_v * dt, -6, 6)
        zb = -f / np.sqrt(f @ f)
        yb = np.cross(zb, [np.cos(psi_sp), np.sin(psi_sp), 0.0])
        yb /= np.sqrt(yb @ yb)
        Rd = np.column_stack([np.cross(yb, zb), yb, zb])
        E = Rd.T @ q.R - q.R.T @ Rd
        e_R = 0.5 * np.array([E[2, 1], E[0, 2], E[1, 0]])
        om_sp = np.clip(-self.KP_ATT * e_R, -self.RATE_MAX, self.RATE_MAX)
        tau = J_DIAG * (self.KP_RATE * (om_sp - q.om)) + np.cross(q.om, J_DIAG * q.om)
        T = max(0.0, -M * (f @ q.R[:, 2]))
        return ALLOC_INV @ np.array([T, tau[0], tau[1], tau[2]]), sat


def fly(ref, wind, T, dt=0.004, alt=50.0, hold_xy=True):
    """Follow ref(t) -> (p, v, a, psi) in the horizontal plane at constant altitude. wind(t) -> NED 3-vector.
    Returns a log per step: t, p, v, p_ref, v_ref, psi, tilt, airspeed, body specific force, rotor forces, saturation."""
    p0, v0, _, psi0 = ref(0.0)
    q, c = Quad([*p0, -alt], [*v0, 0.0], psi0), Controller(hold_xy)
    n = int(T / dt)
    log = {k: [] for k in ("t", "p", "v", "p_ref", "v_ref", "psi", "tilt", "airspeed", "sf", "f", "sat")}
    for k in range(n):
        t = k * dt
        p, v, a, psi = ref(t)
        w = wind(t)
        f_cmd, sat = c(q, np.array([*p, -alt]), np.array([*v, 0.0]), np.array([*a, 0.0]), psi, dt)
        sf = q.step(f_cmd, w, dt)
        for key, val in zip(log, (t, q.p.copy(), q.v.copy(), p, v, np.arctan2(q.R[1, 0], q.R[0, 0]),
                                  np.degrees(np.arccos(np.clip(q.R[2, 2], -1, 1))), np.linalg.norm(q.v - w),
                                  sf, q.f.copy(), sat or bool(np.any(f_cmd > T_MAX) or np.any(f_cmd < 0)))):
            log[key].append(val)
    return {k: np.array(v) for k, v in log.items()}
