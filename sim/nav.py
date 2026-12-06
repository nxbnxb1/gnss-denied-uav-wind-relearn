"""Sensor error models and the navigation filter (horizontal channel).

The filter is a reduced EKF written for this study. It keeps what matters for the experiment and is modelled on
the structure of PX4 EKF2: inertial prediction, GNSS position/velocity fusion, wind states, accelerometer bias
states and multirotor drag fusion (body x/y specific force = drag). Simplifications, stated openly:
  - horizontal channel only; altitude is held by the controller on the true altitude;
  - attitude comes from a separate attitude estimator, modelled as the true attitude plus a constant tilt and
    heading error per flight (no attitude states in the filter);
  - no innovation gates, no delayed-time horizon.
State x (12): p(2) position NE, v(2) velocity NE, w(2) wind NE, bp(2) prediction bias in body x/y
(accelerometer bias + tilt error times g), bm(2) drag-measurement bias in body x/y (accelerometer bias),
k(2) drag coefficient over mass for body x/y [1/m]. In the baseline k is a fixed parameter (zero variance).
All noise parameters below are design choices unless a source is given in config/uav.toml.
"""
import numpy as np

from . import quad

K_NOM = quad.D2[:2] / quad.M                 # nominal drag coefficient over mass [1/m]
IP, IV, IW, IBP, IBM, IK = slice(0, 2), slice(2, 4), slice(4, 6), slice(6, 8), slice(8, 10), slice(10, 12)
THETA = np.array([4, 5, 10, 11, 8, 9])       # filter indices of theta = [w(2), k(2), bm(2)]
THETA8 = np.array([4, 5, 10, 11, 8, 9, 6, 7])  # the same plus the prediction bias bp(2): what the AI module reports
Q_WIND = 0.05                                # m/s/sqrt(s), default wind process noise (PX4 EKF2_WIND_NSD default value)
R_DRAG = 0.2 ** 2                            # (m/s^2)^2, drag measurement noise per axis
R_GPOS, R_GVEL = 1.5 ** 2, 0.1 ** 2


class Sensors:
    """Draws the per-flight sensor errors and produces measurements. scale multiplies every error (1, 0.1, 0.01)."""

    def __init__(self, rng, scale=1.0):
        self.rng, self.s = rng, scale
        self.ba = rng.normal(0, 0.10 * scale, 2)                              # accelerometer bias x/y after calibration [m/s^2]
        self.att_err = np.deg2rad(rng.normal(0, [0.5, 0.5, 1.0]) * scale)     # tilt x/y and heading error [rad]
        self.dR = quad.expm_so3(self.att_err)
        self.gbias = rng.normal(0, 1.5 * scale, 2)                            # correlated GNSS position error [m]
        self.sig_acc = 0.10 * scale                                           # noise of one 50 Hz accelerometer average

    def accel(self, sf):
        a = sf + self.rng.normal(0, self.sig_acc, 3)
        a[:2] += self.ba
        return a

    def attitude(self, R):
        return R @ self.dR

    def gnss(self, p, v):
        phi = np.exp(-0.2 / 60.0)                                             # 5 Hz samples, 60 s correlation time
        self.gbias = phi * self.gbias + np.sqrt(1 - phi * phi) * self.rng.normal(0, 1.5 * self.s, 2)
        return p[:2] + self.gbias + self.rng.normal(0, 0.5 * self.s, 2), v[:2] + self.rng.normal(0, 0.05 * self.s, 2)


class EKF:
    def __init__(self, p, v, scale=1.0, k=None, k_sigma_rel=0.0):
        self.x = np.zeros(12)
        self.x[IP], self.x[IV] = p, v
        self.x[IK] = K_NOM if k is None else k
        sb = 0.15 * max(scale, 0.05)
        self.P = np.diag(np.array([2, 2, 0.2, 0.2, 3, 3, sb, sb, sb, sb, 0, 0], float) ** 2)
        self.P[IK, IK] = np.diag((k_sigma_rel * self.x[IK]) ** 2)
        self.q_wind = Q_WIND
        self.r_drag = R_DRAG
        self.wind_truth = None                 # oracle only: callable giving the true wind
        self.t = 0.0

    def predict(self, a_body, R_est, dt):
        x = self.x
        psi_c, psi_s = R_est[0, 0], R_est[1, 0]
        n = np.hypot(psi_c, psi_s)
        Ry = np.array([[psi_c, -psi_s], [psi_s, psi_c]]) / n
        a_e = (R_est @ a_body)[:2] - Ry @ x[IBP]
        x[IP] += x[IV] * dt
        x[IV] += a_e * dt
        P = self.P
        # F = I + dt * [p<-v] + (-Ry dt) * [v<-bp]
        P[IP, :] += dt * P[IV, :]
        P[:, IP] += dt * P[:, IV]
        P[IV, :] -= dt * (Ry @ P[IBP, :])
        P[:, IV] -= dt * (P[:, IBP] @ Ry.T)
        d = np.arange(12)
        P[d[IV], d[IV]] += (0.05 ** 2) * dt
        P[d[IW], d[IW]] += (self.q_wind ** 2) * dt
        P[d[IBP], d[IBP]] += (1e-3 ** 2) * dt
        P[d[IBM], d[IBM]] += (1e-3 ** 2) * dt
        self.t += dt
        if self.wind_truth is not None:
            self.fix(IW, self.wind_truth(self.t)[:2])

    def _update(self, H, r, Rd):
        P = self.P
        S = H @ P @ H.T + np.diag(Rd)
        K = np.linalg.solve(S, H @ P).T
        self.x += K @ r
        A = np.eye(12) - K @ H
        self.P = A @ P @ A.T + (K * Rd) @ K.T

    def update_gnss(self, p, v):
        H = np.zeros((4, 12)); H[0, 0] = H[1, 1] = H[2, 2] = H[3, 3] = 1.0
        self._update(H, np.concatenate([p - self.x[IP], v - self.x[IV]]), np.array([R_GPOS, R_GPOS, R_GVEL, R_GVEL]))

    def drag_model(self, R_est):
        """Predicted body x/y specific force and its Jacobian wrt (v or -w), k."""
        x = self.x
        Rt2 = R_est.T[:, :2]                                   # d u / d v_NE  (3x2)
        u = Rt2 @ (x[IV] - x[IW])
        un = np.sqrt(u @ u) + 1e-9
        k = x[IK]
        h = -k * un * u[:2] + x[IBM]
        dh_du = -(k[:, None]) * (un * np.eye(2, 3) + np.outer(u[:2], u) / un)   # 2x3
        return h, dh_du @ Rt2, -un * u[:2]

    def update_drag(self, a_xy, R_est):
        h, Hv, hk = self.drag_model(R_est)
        H = np.zeros((2, 12))
        H[:, IV], H[:, IW] = Hv, -Hv
        H[0, 8] = H[1, 9] = 1.0
        H[0, 10], H[1, 11] = hk
        self._update(H, a_xy - h, np.array([self.r_drag, self.r_drag]))

    def fix(self, idx, val, var=1e-10):
        """Set states to known values with (almost) zero variance."""
        i = np.arange(12)[idx]
        self.x[i] = val
        self.P[i, :] = 0.0; self.P[:, i] = 0.0
        self.P[i, i] = var

    def fuse(self, idx, z, var):
        """Fuse direct measurements z of the states idx with variances var (used for the AI module's outputs)."""
        idx = np.asarray(idx)
        H = np.zeros((len(idx), 12)); H[np.arange(len(idx)), idx] = 1.0
        self._update(H, np.asarray(z) - self.x[idx], np.asarray(var, float))

    def replace(self, idx, z, var):
        """Overwrite the states idx and their variances; cross terms to other states are cleared."""
        idx = np.asarray(idx)
        self.x[idx] = z
        self.P[idx, :] = 0.0; self.P[:, idx] = 0.0
        self.P[idx, idx] = var

    def set_theta(self, theta, cov):
        """Hand-over (Block 3): load theta = [w, k, bm] and its 6x6 covariance; cross terms to other states are cleared."""
        self.x[THETA] = theta
        self.P[THETA, :] = 0.0; self.P[:, THETA] = 0.0
        self.P[np.ix_(THETA, THETA)] = cov

    def copy(self):
        e = EKF.__new__(EKF)
        e.x, e.P, e.q_wind, e.wind_truth, e.t = self.x.copy(), self.P.copy(), self.q_wind, self.wind_truth, self.t
        e.r_drag = self.r_drag
        return e
