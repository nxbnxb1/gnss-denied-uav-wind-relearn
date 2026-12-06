"""One simulated flight: GNSS phase (cruise + pattern), hand-over, then one blind leg per method.

Causal controls built in here:
  - every method of a flight branches from the SAME state at hand-over (deep copies), so the blind legs see the
    same wind, the same true vehicle and the same sensor-noise stream; only the estimator differs;
  - the wind series is aligned so that hand-over happens at the same wind time for every pattern duration;
  - nothing after hand-over is visible to the observer or the AI module (oracle methods are marked as such).
"""
import copy

import numpy as np

from . import ai as ai_mod
from . import observer, quad
from .nav import EKF, IBM, IK, IP, IV, IW, K_NOM, Q_WIND, Sensors
from .wind import Wind, dryden

DT = 0.01                    # s, truth and control step
ALT = 50.0                   # m
T_CRUISE = 20.0              # s, straight flight with GNSS before the pattern
T_ALIGN = 320.0              # s, wind time of hand-over (cruise + longest pattern)
T_BLIND = 240.0              # s, longest blind leg simulated
T_TAIL = 130.0               # s, wind kept after the blind leg start for labels (longest lead time + window)
HALF_W = (50.0, 100.0)       # m, half corridor widths (W = 100 m and 200 m)
A_TURN = 2.0                 # m/s^2, centripetal acceleration in turns
V_LO, V_HI, SWEEP_PERIOD = 2.0, 14.0, 40.0


def gnss_reference(pattern, T_C, V_D, psi0):
    """Velocity reference for the GNSS phase, sampled at DT: v (n,2), a (n,2), psi (n)."""
    n1, n2 = int(round(T_CRUISE / DT)), int(round(T_C / DT))
    t = np.arange(n2) * DT
    if pattern == "straight":
        V, dpsi = np.full(n2, V_D), np.zeros(n2)
    elif pattern == "circle":
        V = np.full(n2, V_D)
        dpsi = np.cumsum(V / np.maximum(40.0, V * V / A_TURN)) * DT
    elif pattern == "sweep":
        V = (V_HI + V_LO) / 2 - (V_HI - V_LO) / 2 * np.cos(2 * np.pi * t / SWEEP_PERIOD)
        dpsi = np.cumsum(A_TURN / V) * DT
    else:
        raise ValueError(pattern)
    V = np.concatenate([np.full(n1, V_D), V])
    psi = psi0 + np.concatenate([np.zeros(n1), dpsi])
    v = V[:, None] * np.stack([np.cos(psi), np.sin(psi)], 1)
    return v, np.gradient(v, DT, axis=0), psi


def make_wind(rng, case, measured=None):
    """Wind series covering [0, T_ALIGN + T_BLIND + T_TAIL]. Returns (series or None, info dict)."""
    T = T_ALIGN + T_BLIND + T_TAIL
    if case["kind"] == "dryden":
        direction = rng.uniform(0, 2 * np.pi)
        return dryden(rng, T, case["mean"], direction, case.get("intensity", 1.0)), {"wind_start": -1.0}
    start, x = measured.random_segment(rng, case["set"], case["day"], T)
    return x, {"wind_start": -1.0 if start is None else start}


class Truth:
    """Per-flight draws that are common to every method and every design cell of a wind case."""

    def __init__(self, rng, scale):
        self.k = K_NOM * (1 + rng.uniform(-0.15, 0.15, 2))                 # true drag coefficient over mass
        self.d2 = np.array([self.k[0] * quad.M, self.k[1] * quad.M, quad.D2[2]])
        self.psi0 = rng.uniform(0, 2 * np.pi)
        self.psi_d = rng.uniform(0, 2 * np.pi)
        self.sensors = Sensors(np.random.default_rng(rng.integers(2 ** 31)), scale)


def gnss_phase(pattern, T_C, V_D, truth, wind, scale, with_aug=False):
    """Fly cruise + pattern with GNSS. Returns the state at hand-over and the observer samples."""
    v_ref, a_ref, psi_ref = gnss_reference(pattern, T_C, V_D, truth.psi0)
    off = T_ALIGN - (T_CRUISE + T_C)                                       # wind time of sim time 0
    sensors = copy.deepcopy(truth.sensors)
    q = quad.Quad([0, 0, -ALT], [*v_ref[0], 0.0], truth.psi0, truth.d2)
    c = quad.Controller(hold_xy=False)
    pg, vg = sensors.gnss(q.p, q.v)
    ekf = EKF(pg, vg, scale)
    aug = EKF(pg, vg, scale, k_sigma_rel=0.3) if with_aug else None
    filters = [f for f in (ekf, aug) if f is not None]
    p_sp, v_sp, a_sp = np.array([0, 0, -ALT]), np.zeros(3), np.zeros(3)
    acc = np.zeros(3); a_win = np.zeros(2); n_win = 0
    vg_prev, R_mid = vg, sensors.attitude(q.R)
    S_v, S_R, S_a, S_psi = [], [], [], []
    n_sat = 0
    for k in range(len(v_ref)):
        t = k * DT
        v_sp[:2], a_sp[:2] = v_ref[k], a_ref[k]
        f_cmd, sat = c(q, p_sp, v_sp, a_sp, psi_ref[k], DT)
        n_sat += sat
        acc += q.step(f_cmd, wind(off + t), DT)
        if k % 2 == 1:                                                     # 50 Hz IMU sample
            a_m = sensors.accel(acc / 2); acc[:] = 0
            R_est = sensors.attitude(q.R)
            for f in filters:
                f.predict(a_m, R_est, 2 * DT)
            a_win += a_m[:2]; n_win += 1
            if k % 10 == 9:                                                # 10 Hz drag fusion
                for f in filters:
                    f.update_drag(a_m[:2], R_est)
            if k % 20 == 9:
                R_mid = R_est                                              # attitude at the centre of the 0.2 s window
            if k % 20 == 19:                                               # 5 Hz GNSS
                pg, vg = sensors.gnss(q.p, q.v)
                for f in filters:
                    f.update_gnss(pg, vg)
                if t >= T_CRUISE:
                    S_v.append((vg + vg_prev) / 2); S_R.append(R_mid); S_a.append(a_win / n_win)
                    S_psi.append(np.arctan2(R_mid[1, 0], R_mid[0, 0]))
                vg_prev = vg; a_win[:] = 0; n_win = 0
    return {"q": q, "c": c, "ekf": ekf, "aug": aug, "sensors": sensors, "t_h": T_ALIGN,
            "obs_in": (np.array(S_v), np.array(S_R), np.array(S_a)), "psi": np.array(S_psi),
            "sat_frac": n_sat / len(v_ref)}


def blind_leg(state, ekf, wind, V_D, psi_d, q_sched=None):
    """Fly straight without GNSS, steering on the filter's own position. Returns distances and times at which the
    true position error first exceeds each half corridor width (censored at T_BLIND)."""
    q, c, sensors = copy.deepcopy(state["q"]), copy.deepcopy(state["c"]), copy.deepcopy(state["sensors"])
    c.hold_xy = True
    d = np.array([np.cos(psi_d), np.sin(psi_d)])
    p0_est, p0_true = ekf.x[IP].copy(), q.p[:2].copy()
    p_sp, v_sp, a_sp = np.array([0, 0, -ALT]), np.array([V_D * d[0], V_D * d[1], 0.0]), np.zeros(3)
    acc = np.zeros(3)
    out = {}
    t_h = state["t_h"]
    n = int(round(T_BLIND / DT))
    for k in range(n):
        tb = k * DT
        p_sp[:2] = p0_est + V_D * tb * d
        f_cmd, _ = c(q, p_sp, v_sp, a_sp, psi_d, DT, nav=(ekf.x[IP], ekf.x[IV]))
        acc += q.step(f_cmd, wind(t_h + tb), DT)
        if k % 2 == 1:
            a_m = sensors.accel(acc / 2); acc[:] = 0
            R_est = sensors.attitude(q.R)
            ekf.predict(a_m, R_est, 2 * DT)
            if k % 10 == 9:
                ekf.update_drag(a_m[:2], R_est)
                e = ekf.x[IP] - q.p[:2]
                err = np.sqrt(e @ e)
                for hw in HALF_W:
                    if hw not in out and err > hw:
                        out[hw] = (float((q.p[:2] - p0_true) @ d), tb, 0)
                if len(out) == len(HALF_W):
                    break
            if q_sched is not None and k % 100 == 99:                      # once per second
                ekf.q_wind = q_sched(ekf)
    for hw in HALF_W:
        if hw not in out:
            out[hw] = (float((q.p[:2] - p0_true) @ d), T_BLIND, 1)         # censored: still inside at the time limit
    return out


def configure(method, state, obs, truth, wind, models):
    """Block 3: build the filter each method starts the blind leg with. Returns (ekf, q_sched)."""
    e, sched = state["ekf"].copy(), None
    e.t = state["t_h"]                                                     # filter clock = wind time from here on
    if method in ("S0", "S1"):
        return e, None
    if method == "S1k":                                                    # baseline filter with k as online states
        e = state["aug"].copy()
        e.t = state["t_h"]
        return e, None
    if method == "S3":
        e.set_theta(obs["theta"], observer.inflate(obs["P"], obs["rho"]))
        return e, None
    if method.startswith("S4"):
        var = method[3:]                                                   # "", noD, noS, noQ, noSw, 1h, noseq
        m = models[{"1h": "1h", "noseq": "noseq"}.get(var, "full")]
        d, s, qh = m.run(obs, state["psi"], len(state["psi"]) / 5.0)
        a = m.weights(float(np.hypot(*obs["theta"][:2])))
        theta, cov = ai_mod.apply(obs, a @ d, a @ s, use_delta=var != "noD", use_s=var != "noS")
        e.set_theta(theta, cov)
        if var == "noQ":
            e.q_wind = Q_WIND
        else:
            e.q_wind = float(a @ qh)
            if var != "noSw" and m.n_heads > 1:                            # re-select the band on the filter's own wind
                sched = lambda f: float(m.weights(float(np.hypot(*f.x[IW]))) @ qh)
        return e, sched
    if method == "S2kb":                                                   # hand over k and b only; keep the filter's own wind
        i = np.array([10, 11, 8, 9])
        e.x[i] = obs["theta"][2:]
        e.P[i, :] = 0.0; e.P[:, i] = 0.0
        e.P[np.ix_(i, i)] = obs["P"][2:, 2:]
        return e, None
    e.set_theta(obs["theta"], obs["P"])                                    # S2 and the oracle variants built on it
    if method in ("S5", "S2+k"):
        e.fix(IK, truth.k)
    if method in ("S5", "S2+b"):
        e.fix(IBM, truth.sensors.ba)
    if method in ("S5", "S2+w"):
        e.wind_truth = wind                                                # ORACLE: true wind at every step
    return e, None


def run_flight(spec, measured=None, models=None):
    """spec: dict with flight_id, case (wind case dict with 'id'), pattern, T_C, V_D, scale, methods.
    Returns a list of result rows (one per method)."""
    case = spec["case"]
    rng = np.random.default_rng([20261206, case["id"]])                   # same draws for every cell of a wind case
    series, info = make_wind(rng, case, measured)
    if series is None:
        return []
    wind = Wind(series)
    truth = Truth(rng, spec["scale"])
    methods = spec["methods"]
    rows = []
    base = {k: spec[k] for k in ("flight_id", "pattern", "T_C", "V_D", "scale")}
    base.update(case_id=case["id"], wind_kind=case["kind"], wind_set=case.get("set", "dryden"), wind_day=case.get("day", ""),
                wind_start=info["wind_start"])
    w_h = wind.mean(T_ALIGN - 5, T_ALIGN + 5)[:2]
    w_pat = series[int((T_ALIGN - spec["T_C"]) * 10): int(T_ALIGN * 10), :2]
    base.update(wind_speed=float(np.linalg.norm(w_pat.mean(0))), wind_sigma=float(np.sqrt(w_pat.var(0).sum())),
                wind_blind_change=float(np.linalg.norm(wind.mean(T_ALIGN + 55, T_ALIGN + 65)[:2] - w_h)))

    def leg(method, state, obs):
        ekf, sched = configure(method, state, obs, truth, wind, models)
        est = ekf.x.copy()
        res = blind_leg(state, ekf, wind, spec["V_D"], truth.psi_d, sched)
        row = dict(base, method=method, sat_frac=state["sat_frac"],
                   err_w=float(np.linalg.norm(est[IW] - w_h)),
                   err_k=float(np.abs(est[IK] / truth.k - 1).mean()),
                   err_b=float(np.linalg.norm(est[IBM] - truth.sensors.ba)), q_wind=float(ekf.q_wind))
        for hw, (L, tb, cens) in res.items():
            W = int(2 * hw)
            row[f"L{W}"], row[f"t{W}"], row[f"cens{W}"] = L, tb, cens
        rows.append(row)

    if "S0" in methods:                                                    # no pattern: straight flight for the same time
        leg("S0", gnss_phase("straight", spec["T_C"], spec["V_D"], truth, wind, spec["scale"]), None)
    rest = [m for m in methods if m != "S0"]
    if rest:
        state = gnss_phase(spec["pattern"], spec["T_C"], spec["V_D"], truth, wind, spec["scale"], with_aug="S1k" in rest)
        obs = observer.solve(*state["obs_in"])
        for m in rest:
            leg(m, state, obs)
    return rows


def training_sample(seed):
    """One pattern-only flight in Dryden wind for the AI module: inputs of Block 2 and the labels."""
    rng = np.random.default_rng([977, seed])
    case = {"kind": "dryden", "mean": float(rng.uniform(0, 10)), "intensity": float(rng.uniform(0.5, 2.0)), "id": seed}
    series, _ = make_wind(rng, case)
    wind = Wind(series)
    truth = Truth(rng, 1.0)
    T_C = float(rng.choice([60.0, 120.0]))
    pattern = str(rng.choice(["sweep", "circle"]))
    V_D = float(rng.choice([5.0, 8.0, 11.0]))
    state = gnss_phase(pattern, T_C, V_D, truth, wind, 1.0)
    obs = observer.solve(*state["obs_in"])
    seq, side = ai_mod.features(obs, state["psi"], T_C)
    w_lab = np.array([wind.mean(T_ALIGN + tau - 5, T_ALIGN + tau + 5)[:2] for tau in ai_mod.TAUS])
    return {"seq": seq, "side": side, "theta": obs["theta"].astype(np.float32), "P": obs["P"].astype(np.float32),
            "kb": np.concatenate([truth.k, truth.sensors.ba]).astype(np.float32), "w_lab": w_lab.astype(np.float32),
            "mean": np.float32(case["mean"])}
