"""Sensor error models and the navigation filter.

The filter is an error-state EKF written for this study, with the structure of a standard GNSS/INS filter such as
PX4 EKF2: strapdown integration of gyro and accelerometer, attitude-error states, gyro and accelerometer bias
states, GNSS position/velocity fusion, magnetometer heading fusion with a heading-bias state, barometer height,
wind states and multirotor drag fusion (body x/y specific force = drag + accelerometer bias).
Simplifications, stated openly: no innovation gates, no delayed-time horizon, no earth rotation, the magnetometer
is reduced to a heading measurement with a constant bias, the barometer has white noise only.

Nominal state: attitude R (body to NED) and x (20):
  th(3) attitude error (always zero after an update), v(3) velocity NED, p(3) position NED, bg(3) gyro bias,
  ba(3) accelerometer bias, w(2) wind NE, bmag(1) heading bias of the magnetometer, k(2) drag coefficient over
  mass for body x/y [1/m]. In the baseline k is a fixed parameter (zero variance).
All noise parameters below are design choices unless a source is given in config/uav.toml.
"""
import numpy as np

from . import quad

K_NOM = quad.DRAG[:2] / quad.M               # nominal drag coefficient over mass [1/m quadratic, 1/s linear]
DP = quad.DRAG_P                             # drag exponent: specific force = -k |u|^(DP-1) u
N = 20
ITH, IV3, IP3, IBG, IBA, IW, IMAG, IK = (slice(0, 3), slice(3, 6), slice(6, 9), slice(9, 12), slice(12, 15),
                                         slice(15, 17), slice(17, 18), slice(18, 20))
IV, IP, IBM = slice(3, 5), slice(6, 8), slice(12, 14)   # horizontal velocity, horizontal position, accel bias x/y
THETA = np.array([15, 16, 18, 19, 12, 13])   # filter indices of theta = [w(2), k(2), accel bias x/y]
Q_WIND = 0.05                                # m/s/sqrt(s), default wind process noise (PX4 EKF2_WIND_NSD default value)
R_DRAG = 0.2 ** 2                            # (m/s^2)^2, drag measurement noise per axis
R_GNSS = np.array([1.5, 1.5, 3.0, 0.1, 0.1, 0.2]) ** 2      # position NED [m], velocity NED [m/s]
R_MAG = np.deg2rad(1.0) ** 2
R_BARO = 1.0 ** 2
G3 = np.array([0.0, 0.0, quad.G])
DEG = np.pi / 180


def yaw_of(R):
    return np.arctan2(R[1, 0], R[0, 0])


def att_error(R_hat, R_true):
    """Tilt error and heading error of an attitude estimate [deg]."""
    tilt = np.degrees(np.arccos(np.clip(R_hat[:, 2] @ R_true[:, 2], -1, 1)))
    dpsi = (yaw_of(R_hat) - yaw_of(R_true) + np.pi) % (2 * np.pi) - np.pi
    return float(tilt), float(np.degrees(abs(dpsi)))


class Sensors:
    """Draws the per-flight sensor errors and produces measurements. scale multiplies every error (1, 0.1, 0.01)."""

    def __init__(self, rng, scale=1.0):
        self.rng, self.s = rng, scale
        self.ba = rng.normal(0, 0.10 * scale, 3)                              # accelerometer bias after calibration [m/s^2]
        self.bg = rng.normal(0, 0.10 * DEG * scale, 3)                        # gyro bias after calibration [rad/s]
        self.bmag = float(rng.normal(0, 1.0 * DEG * scale))                   # heading bias of the magnetometer [rad]
        self.att0 = rng.normal(0, [0.5, 0.5, 0.0]) * DEG * scale              # initial tilt error of the filter [rad]
        self.gbias = rng.normal(0, 1.5 * scale, 3) * np.array([1, 1, 2])      # correlated GNSS position error [m]
        self.sig_acc = 0.10 * scale                                           # noise of one 50 Hz accelerometer average
        self.sig_gyro = 0.05 * DEG * scale                                    # noise of one 50 Hz gyro average [rad/s]

    def accel(self, sf):
        return sf + self.rng.normal(0, self.sig_acc, 3) + self.ba

    def gyro(self, om):
        return om + self.rng.normal(0, self.sig_gyro, 3) + self.bg

    def mag(self, R):
        return yaw_of(R) + self.bmag + self.rng.normal(0, 0.5 * DEG * self.s)

    def baro(self, p):
        return p[2] + self.rng.normal(0, 0.5 * self.s)

    def gnss(self, p, v):
        phi = np.exp(-0.2 / 60.0)                                             # 5 Hz samples, 60 s correlation time
        self.gbias = phi * self.gbias + np.sqrt(1 - phi * phi) * self.rng.normal(0, 1.5 * self.s, 3) * np.array([1, 1, 2])
        return (p + self.gbias + self.rng.normal(0, 0.5 * self.s, 3),
                v + self.rng.normal(0, 0.05 * self.s, 3) * np.array([1, 1, 2]))

    def initial_attitude(self, R):
        """Attitude the filter starts with: true tilt plus a small error, heading read from the magnetometer."""
        Rt = R @ quad.expm_so3(self.att0)
        return quad.yaw_rot(self.mag(R) - yaw_of(Rt)) @ Rt


class EKF:
    def __init__(self, p, v, R0, scale=1.0, k=None):
        self.R = np.array(R0, float)
        self.x = np.zeros(N)
        self.x[IP3], self.x[IV3] = p, v
        self.x[IK] = K_NOM if k is None else k
        s = max(scale, 0.05)
        sig = np.concatenate([np.array([1.0, 1.0, 3.0]) * DEG * s, [0.2, 0.2, 0.3], [2, 2, 4],
                              np.full(3, 0.15 * DEG * s), np.full(3, 0.15 * s), [3, 3], [2.0 * DEG * s], [0, 0]])
        self.P = np.diag(sig ** 2)
        self.q_wind = Q_WIND
        self.r_drag = R_DRAG
        self.wind_truth = None                 # oracle only: callable giving the true wind
        self.t = 0.0
        # velocity: 0.015 m/s/sqrt(s) = the accelerometer sample noise (0.10 m/s^2 per 0.02 s sample), not inflated
        self.Q = np.concatenate([np.full(3, 2e-4 ** 2), np.full(3, 0.015 ** 2), np.zeros(3), np.full(3, 1e-5 ** 2),
                                 np.full(3, 1e-3 ** 2), np.zeros(2), [1e-5 ** 2], np.zeros(2)])   # per second

    def predict(self, a_m, w_m, dt):
        x, R = self.x, self.R
        a, om = a_m - x[IBA], w_m - x[IBG]
        x[IP3] += x[IV3] * dt
        x[IV3] += (R @ a + G3) * dt
        F = np.eye(N)
        F[ITH, ITH] -= quad.hat(om) * dt
        F[ITH, IBG] = -np.eye(3) * dt
        F[IV3, ITH] = -R @ quad.hat(a) * dt
        F[IV3, IBA] = -R * dt
        F[IP3, IV3] = np.eye(3) * dt
        self.P = F @ self.P @ F.T
        d = np.arange(N)
        self.P[d, d] += self.Q * dt
        self.P[d[IW], d[IW]] += (self.q_wind ** 2) * dt
        self.R = R @ quad.expm_so3(om * dt)
        self.t += dt
        if self.wind_truth is not None:
            self.fix(IW, self.wind_truth(self.t)[:2])

    def _update(self, H, r, Rd):
        P = self.P
        S = H @ P @ H.T + np.diag(Rd)
        K = np.linalg.solve(S, H @ P).T
        self.x += K @ r
        A = np.eye(N) - K @ H
        self.P = A @ P @ A.T + (K * Rd) @ K.T
        self.R = self.R @ quad.expm_so3(self.x[ITH])       # move the attitude error into the nominal attitude
        self.x[ITH] = 0.0

    def update_gnss(self, p, v):
        H = np.zeros((6, N))
        H[np.arange(3), np.arange(6, 9)] = 1.0
        H[np.arange(3, 6), np.arange(3, 6)] = 1.0
        self._update(H, np.concatenate([p - self.x[IP3], v - self.x[IV3]]), R_GNSS)

    def update_baro(self, z):
        H = np.zeros((1, N)); H[0, 8] = 1.0
        self._update(H, np.array([z - self.x[8]]), np.array([R_BARO]))

    def update_mag(self, z):
        R = self.R
        n2 = R[0, 0] ** 2 + R[1, 0] ** 2
        row = np.array([-R[2, 0] * R[0, 0] / n2, -R[2, 0] * R[1, 0] / n2, 1.0])   # d yaw / d (world rotation vector)
        H = np.zeros((1, N))
        H[0, ITH] = row @ R
        H[0, 17] = 1.0
        r = (z - yaw_of(R) - self.x[17] + np.pi) % (2 * np.pi) - np.pi
        self._update(H, np.array([r]), np.array([R_MAG]))

    def update_drag(self, a_xy):
        x, Rt = self.x, self.R.T
        u = Rt @ (x[IV3] - np.array([x[15], x[16], 0.0]))
        un = np.sqrt(u @ u) + 1e-9
        k = x[IK]
        g = un ** (DP - 1)
        h = -k * g * u[:2] + x[IBM]
        dh_du = -(k[:, None]) * (g * np.eye(2, 3) + (DP - 1) * un ** (DP - 3) * np.outer(u[:2], u))      # 2x3
        H = np.zeros((2, N))
        H[:, ITH] = dh_du @ quad.hat(u)
        H[:, IV3] = dh_du @ Rt
        H[:, IW] = -(dh_du @ Rt)[:, :2]
        H[0, 12] = H[1, 13] = 1.0
        H[0, 18], H[1, 19] = -g * u[:2]
        self._update(H, a_xy - h, np.array([self.r_drag, self.r_drag]))

    def fix(self, idx, val, var=1e-10):
        """Set states to known values with (almost) zero variance."""
        i = np.arange(N)[idx]
        self.x[i] = val
        self.P[i, :] = 0.0; self.P[:, i] = 0.0
        self.P[i, i] = var

    def fuse(self, idx, z, var):
        """Fuse direct measurements z of the states idx with variances var (used for the AI module's outputs)."""
        idx = np.asarray(idx)
        H = np.zeros((len(idx), N)); H[np.arange(len(idx)), idx] = 1.0
        self._update(H, np.asarray(z) - self.x[idx], np.asarray(var, float))

    def replace(self, idx, z, var):
        """Overwrite the states idx and their variances; cross terms to other states are cleared."""
        idx = np.asarray(idx)
        self.x[idx] = z
        self.P[idx, :] = 0.0; self.P[:, idx] = 0.0
        self.P[idx, idx] = var

    def set_theta(self, theta, cov):
        """Load theta = [w, k, accel bias x/y] and its 6x6 covariance; cross terms to other states are cleared."""
        self.x[THETA] = theta
        self.P[THETA, :] = 0.0; self.P[:, THETA] = 0.0
        self.P[np.ix_(THETA, THETA)] = cov

    def copy(self):
        e = EKF.__new__(EKF)
        e.R, e.x, e.P, e.Q = self.R.copy(), self.x.copy(), self.P.copy(), self.Q
        e.q_wind, e.r_drag, e.wind_truth, e.t = self.q_wind, self.r_drag, self.wind_truth, self.t
        return e
