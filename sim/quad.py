"""Mô phỏng quadrotor SK8: động lực học 6 bậc tự do + bộ điều khiển PID nhiều tầng.

Hệ trục: đất NED (bắc, đông, xuống), thân FRD (trước, phải, xuống). R xoay thân -> đất.
Bộ điều khiển là loại chuẩn (vị trí -> vận tốc -> hướng lực đẩy -> tốc độ quay -> 4 rotor); nó chỉ là công cụ
để máy bay bám quỹ đạo, không phải đóng góp của nghiên cứu. Hệ số điều khiển là lựa chọn thiết kế (design).
"""
import pathlib
import tomllib

import numpy as np

CFG = tomllib.loads((pathlib.Path(__file__).parent.parent / "config" / "uav.toml").read_text())
G = CFG["constants"]["g"]
M = CFG["airframe"]["mass"]
D2 = np.array(CFG["drag"]["D2"])
ARM = CFG["airframe"]["motor_to_motor"] / 2
T_MAX = CFG["rotor"]["thrust_gf"][-1] * 1e-3 * G                 # N mỗi rotor
K_Q = float(np.mean(np.array(CFG["rotor"]["torque_Nm"]) / (np.array(CFG["rotor"]["thrust_gf"]) * 1e-3 * G)))  # m
J = np.diag(CFG["airframe"]["inertia_kgm2"])
TAU_ROTOR = CFG["rotor"]["time_constant_s"]
TILT_MAX = np.deg2rad(CFG["flight"]["tilt_max_deg"])
E3 = np.array([0.0, 0.0, 1.0])

# rotor: trước-phải, sau-trái (quay ngược kim), trước-trái, sau-phải (quay thuận kim)
_a = ARM / np.sqrt(2)
_X, _Y, _S = np.array([_a, -_a, _a, -_a]), np.array([_a, -_a, -_a, _a]), np.array([1.0, 1.0, -1.0, -1.0])
ALLOC = np.array([np.ones(4), -_Y, _X, _S * K_Q])               # [T, tau_x, tau_y, tau_z] = ALLOC @ lực 4 rotor
ALLOC_INV = np.linalg.inv(ALLOC)


def hat(w):
    return np.array([[0, -w[2], w[1]], [w[2], 0, -w[0]], [-w[1], w[0], 0]])


def expm_so3(w):
    th = np.linalg.norm(w)
    if th < 1e-9:
        return np.eye(3) + hat(w)
    K = hat(w / th)
    return np.eye(3) + np.sin(th) * K + (1 - np.cos(th)) * K @ K


def yaw_rot(psi):
    c, s = np.cos(psi), np.sin(psi)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


class Quad:
    """Trạng thái thật của máy bay."""

    def __init__(self, p, v, psi):
        self.p, self.v = np.array(p, float), np.array(v, float)
        self.R, self.om = yaw_rot(psi), np.zeros(3)
        self.f = np.full(4, M * G / 4)                           # lực từng rotor

    def step(self, f_cmd, wind, dt):
        """Tiến một bước; trả về lực riêng trong hệ thân (thứ gia tốc kế lý tưởng đo được)."""
        self.f += (np.clip(f_cmd, 0, T_MAX) - self.f) * (dt / TAU_ROTOR)
        T, tau = (ALLOC @ self.f)[0], (ALLOC @ self.f)[1:]
        u = self.R.T @ (self.v - wind)                           # vận tốc so với không khí, hệ thân
        sf = np.array([0, 0, -T]) / M - D2 * np.linalg.norm(u) * u / M
        self.v += (G * E3 + self.R @ sf) * dt
        self.p += self.v * dt
        self.om += np.linalg.solve(J, tau - np.cross(self.om, J @ self.om)) * dt
        self.R = self.R @ expm_so3(self.om * dt)
        return sf


class Controller:
    """PID nhiều tầng. Mọi hệ số: design."""
    KP_POS = np.array([0.95, 0.95, 1.0])       # 1/s
    KP_VEL = np.array([1.8, 1.8, 4.0])         # 1/s
    KI_VEL = np.array([0.4, 0.4, 2.0])         # 1/s^2
    KP_ATT = np.array([5.0, 5.0, 2.5])         # 1/s
    KP_RATE = np.array([12.0, 12.0, 6.0])      # 1/s
    RATE_MAX = np.deg2rad(220)

    def __init__(self, hold_xy=True):
        self.i_vel = np.zeros(3)
        if not hold_xy:                                          # chỉ bám vận tốc ngang, không kéo về vị trí
            self.KP_POS = np.array([0.0, 0.0, 1.0])

    def __call__(self, q, p_sp, v_sp, a_sp, psi_sp, dt):
        v_cmd = v_sp + self.KP_POS * (p_sp - q.p)
        e_v = v_cmd - q.v
        f = a_sp + self.KP_VEL * e_v + self.i_vel - G * E3       # lực riêng mong muốn, hệ đất
        f[2] = min(f[2], -0.3 * G)
        lim = -f[2] * np.tan(TILT_MAX)
        h = np.hypot(f[0], f[1])
        sat = h > lim
        if sat:
            f[:2] *= lim / h
        if not sat:                                              # chống tích phân tràn khi chạm giới hạn nghiêng
            self.i_vel = np.clip(self.i_vel + self.KI_VEL * e_v * dt, -6, 6)
        zb = -f / np.linalg.norm(f)
        yb = np.cross(zb, [np.cos(psi_sp), np.sin(psi_sp), 0.0])
        yb /= np.linalg.norm(yb)
        Rd = np.column_stack([np.cross(yb, zb), yb, zb])
        E = Rd.T @ q.R - q.R.T @ Rd
        e_R = 0.5 * np.array([E[2, 1], E[0, 2], E[1, 0]])
        om_sp = np.clip(-self.KP_ATT * e_R, -self.RATE_MAX, self.RATE_MAX)
        tau = J @ (self.KP_RATE * (om_sp - q.om)) + np.cross(q.om, J @ q.om)
        T = max(0.0, -M * f @ q.R[:, 2])
        return ALLOC_INV @ np.concatenate([[T], tau]), sat


def fly(ref, wind, T, dt=0.004, alt=50.0, hold_xy=True):
    """Bay theo quỹ đạo ref(t) -> (p, v, a, psi) ngang 2 chiều, giữ độ cao alt. wind(t) -> vectơ 3 chiều NED.
    Trả về nhật kí (mỗi bước): t, p, v, v_ref, p_ref, psi, tilt, tốc độ khí, lực riêng hệ thân, lực rotor, chạm giới hạn."""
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
