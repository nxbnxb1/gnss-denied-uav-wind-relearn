"""Wind time series for the simulator: Dryden turbulence (training and reference) and measured wind (evaluation).

All series are (n, 3) arrays of the wind velocity vector in NED [m/s] at FS Hz. The wind is taken as a function of time
only (the value a fixed sensor measured); spatial structure along the flight path is not modelled.
"""
import pathlib
import random

import numpy as np

FS = 10                      # Hz, common sampling rate of all wind series used by the simulator
MISSING = -32768
SEED = 20261206
N_DEV = 3                    # development days per measured data set; the remaining days are test days
# Days that were used in the trial grids of 2026-12-06 (design decisions were taken after looking at them).
# Fixed by name so that downloading more days later cannot move a seen day into the unseen group.
SEEN_DAYS = {"hartheim": ("2025-05-12", "2025-05-23", "2025-05-31"), "motus": ("2018-11-02", "2018-11-13", "2018-11-18"),
             "piano": ("2017-09-07",)}


def dryden(rng, T, mean_speed, direction, intensity=1.0, alt=50.0, v_ref=None):
    """MIL-F-8785C low-altitude Dryden model, horizontal components only.
    Longitudinal: first-order filter; lateral: second-order filter; both driven by white noise.
    intensity scales the standard deviations. v_ref is the speed that converts length scale to time scale
    (default: max(mean wind, 5 m/s))."""
    n = int(round(T * FS)) + 1
    h = alt / 0.3048                                             # ft
    w20 = max(mean_speed, 0.5)                                   # stands in for the 20 ft wind
    sig_w = 0.1 * w20
    sig_uv = intensity * sig_w / (0.177 + 0.000823 * h) ** 0.4
    L = h / (0.177 + 0.000823 * h) ** 1.2 * 0.3048               # m
    tau = L / (v_ref or max(mean_speed, 5.0))
    dt = 1.0 / FS
    m = int(5 * tau * FS)                                        # warm-up so both filters start stationary
    nz = rng.standard_normal((n + m, 2)) / np.sqrt(dt)
    a = dt / tau
    ku, kv = sig_uv * np.sqrt(2 * tau), sig_uv * np.sqrt(tau)
    u, v = np.empty(n), np.empty(n)
    xu = z1 = z2 = 0.0
    for i in range(n + m):
        xu += a * (-xu + ku * nz[i, 0])
        z1 += a * (-z1 + nz[i, 1])
        z2 += a * (z1 - z2)
        if i >= m:
            u[i - m] = xu
            v[i - m] = kv * (z2 + np.sqrt(3.0) * (z1 - z2))
    c, s = np.cos(direction), np.sin(direction)
    out = np.zeros((n, 3))
    out[:, 0] = c * (mean_speed + u) - s * v
    out[:, 1] = s * (mean_speed + u) + c * v
    return out


class Measured:
    """Measured wind days produced by scripts/get_wind.py (<root>/<set>/<yyyy-mm-dd>.npz)."""

    def __init__(self, root="data/wind"):
        self.root = pathlib.Path(root)
        self._cache = {}

    def sets(self):
        return sorted(d.name for d in self.root.iterdir() if d.is_dir() and any(d.glob("*.npz"))) if self.root.exists() else []

    def days(self, name, split):
        """split = 'dev' or 'test'. The split is a fixed-seed shuffle of the usable days, made before any result exists."""
        ok = [f.stem for f in sorted((self.root / name).glob("*.npz")) if self._valid_fraction(name, f.stem) > 0.5]
        random.Random(f"{SEED}-split-{name}").shuffle(ok)
        if split == "all":
            return sorted(ok)
        return sorted(ok[:N_DEV]) if split == "dev" else sorted(ok[N_DEV:])

    def _load(self, name, day):
        if (name, day) not in self._cache:
            z = np.load(self.root / name / f"{day}.npz")
            g, fs = z["ned_cms"], int(z["fs"])
            x = g.astype(np.float32) / 100.0
            bad = (g[:, 0] == MISSING) | (np.abs(x) > 40.0).any(axis=1)          # missing or spike
            x[bad] = np.nan
            k = fs // FS
            if k > 1:                                                             # block-average to FS
                with np.errstate(invalid="ignore"):
                    x = np.nanmean(x[: len(x) // k * k].reshape(-1, k, 3), axis=1)
            self._cache = {(name, day): x}                                        # keep one day in memory
        return self._cache[(name, day)]

    def _valid_fraction(self, name, day):
        z = np.load(self.root / name / f"{day}.npz")
        return float((z["ned_cms"][:, 0] != MISSING).mean())

    def segment(self, name, day, start_s, T):
        """Wind from start_s for T seconds, or None if more than 1 % is missing or a gap is longer than 2 s."""
        x = self._load(name, day)[int(start_s * FS): int((start_s + T) * FS) + 1].astype(float)
        if len(x) < int(T * FS) + 1:
            return None
        nan = np.isnan(x[:, 0])
        if nan.mean() > 0.01:
            return None
        if nan.any():
            run = 0
            for b in nan:
                run = run + 1 if b else 0
                if run > 2 * FS:
                    return None
            idx = np.arange(len(x))
            for c in range(3):
                x[nan, c] = np.interp(idx[nan], idx[~nan], x[~nan, c])
        return x

    def random_segment(self, rng, name, day, T, tries=50):
        for _ in range(tries):
            s = float(rng.integers(0, 86400 - int(T) - 1))
            x = self.segment(name, day, s, T)
            if x is not None:
                return s, x
        return None, None


class Wind:
    """Callable wind(t) with linear interpolation of a series."""

    def __init__(self, series):
        self.x = np.ascontiguousarray(series, dtype=float)
        self.n = len(self.x) - 2

    def __call__(self, t):
        s = t * FS
        i = min(int(s), self.n)
        f = s - i
        return self.x[i] * (1 - f) + self.x[i + 1] * f

    def mean(self, t0, t1):
        return self.x[int(t0 * FS): max(int(t1 * FS), int(t0 * FS) + 1)].mean(axis=0)
