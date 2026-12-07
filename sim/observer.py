"""Block 1: batch observer for the pattern phase.

Finds theta = [w_N, w_E, k_x, k_y, b_x, b_y] (wind, drag coefficient over mass, measurement bias) that best explains
the body x/y specific force measured during the pattern:   a_i = -k_i |u| u_i + b_i,   u = R^T [v - w; 0].
Method: Gauss-Newton with a Gaussian prior (classical nonlinear least squares; not a contribution in itself).
"""
import numpy as np

from .nav import DP, K_NOM

PRIOR_MEAN = np.array([0, 0, K_NOM[0], K_NOM[1], 0, 0])
PRIOR_SIG = np.array([5.0, 5.0, 0.3 * K_NOM[0], 0.3 * K_NOM[1], 0.3, 0.3])


def _model(theta, v, Rt2):
    """Rt2: (n, 3, 2) = first two columns of R^T. Returns h (n,2), J (n,2,6), u (n,3)."""
    u = np.einsum("nij,nj->ni", Rt2, v - theta[:2])
    un = np.linalg.norm(u, axis=1) + 1e-9
    k = theta[2:4]
    g = un ** (DP - 1)
    h = -k * g[:, None] * u[:, :2] + theta[4:6]
    eye = np.zeros((2, 3)); eye[0, 0] = eye[1, 1] = 1.0
    dh_du = -k[None, :, None] * (g[:, None, None] * eye + (DP - 1) * (un ** (DP - 3))[:, None, None] * u[:, :2, None] * u[:, None, :])  # n,2,3
    J = np.zeros((len(v), 2, 6))
    J[:, :, :2] = -np.einsum("nij,njk->nik", dh_du, Rt2)
    J[:, 0, 2] = -g * u[:, 0]
    J[:, 1, 3] = -g * u[:, 1]
    J[:, 0, 4] = J[:, 1, 5] = 1.0
    return h, J, u


def solve(v, R_est, a, iters=8):
    """v: (n,2) GNSS velocity; R_est: (n,3,3) attitude estimate; a: (n,2) averaged body x/y specific force.
    Returns dict: theta, P (white-noise covariance), resid (n,2), u (n,2), rho (lag-1 autocorrelation of residuals)."""
    Rt2 = np.transpose(R_est, (0, 2, 1))[:, :, :2]
    P0i = np.diag(1.0 / PRIOR_SIG ** 2)
    theta, sig2 = PRIOR_MEAN.copy(), 0.3 ** 2
    for _ in range(iters):
        h, J, _ = _model(theta, v, Rt2)
        r = (a - h).reshape(-1)
        Jf = J.reshape(-1, 6)
        A = Jf.T @ Jf / sig2 + P0i
        step = np.linalg.solve(A, Jf.T @ r / sig2 - P0i @ (theta - PRIOR_MEAN))
        theta = theta + step
        theta[2:4] = np.clip(theta[2:4], 0.2 * K_NOM, 5 * K_NOM)
        if np.abs(step / PRIOR_SIG).max() < 1e-4:
            break
    h, J, u = _model(theta, v, Rt2)
    resid = a - h
    sig2 = float(np.mean(resid ** 2))
    Jf = J.reshape(-1, 6)
    P = np.linalg.inv(Jf.T @ Jf / sig2 + P0i)
    r0 = resid - resid.mean(0)
    rho = float(np.clip((r0[1:] * r0[:-1]).sum() / max((r0 ** 2).sum(), 1e-12), -0.99, 0.99))
    return {"theta": theta, "P": P, "resid": resid, "u": u[:, :2], "rho": rho}


def inflate(P, rho):
    """Classical correction for correlated residuals (method S3): n / n_eff = (1 + rho) / (1 - rho)."""
    return P * float(np.clip((1 + rho) / (1 - rho), 1.0, 100.0))
