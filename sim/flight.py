"""One simulated flight: GNSS phase (cruise + pattern), hand-over, then one blind leg per method.

Causal controls built in here:
  - every method of a flight branches from the SAME state at hand-over (deep copies), so the blind legs see the
    same wind, the same true vehicle and the same sensor-noise stream; only the estimator differs;
  - the wind series is aligned so that hand-over happens at the same wind time for every pattern duration;
  - the AI module sees only the raw sensor log (never the true wind, never a filter or observer output), and only
    samples up to the current time (oracle methods are marked as such).
"""
import copy

import numpy as np

from . import ai as ai_mod
from . import observer, quad
from .nav import EKF, IBA, IBG, IBM, IK, IMAG, IP, IV, IW, K_NOM, THETA, Sensors, att_error
from .wind import SEEN_DAYS, Wind, dryden

DT = 0.01                    # s, truth and control step
ALT = 50.0                   # m
V_LEAD = 8.0                 # m/s, speed of the normal mission before anything else
T_LEAD = 625.0               # s, lead-in: 5000 m of straight flight with GNSS towards the boundary, once per wind case
T_LEAD_END = 630.0           # s, wind time at which the lead-in ends (the same for every flight of a wind case)
T_LEAD_TRAIN = 60.0          # s, lead-in of the AI training flights (the AI log starts after it; long enough for the
                             # filter's attitude and gyro bias to settle)
T_RUN = 30.0                 # s, run-in with GNSS after the pattern: turn to the entry heading, reach the entry speed
A_RUN = 1.5                  # m/s^2, speed change during the run-in
T_GNSS_MAX = 190.0           # s, longest time between the end of the lead-in and the boundary (pattern + run-in)
T_BLIND = 240.0              # s, longest blind leg simulated
T_TAIL = 130.0               # s, wind kept after the blind leg start for labels (longest lead time + window)
HALF_W = (50.0, 100.0)       # m, half corridor widths (W = 100 m and 200 m)
A_TURN = 2.0                 # m/s^2, centripetal acceleration in turns
V_LO, V_HI, SWEEP_PERIOD = 2.0, 14.0, 40.0
AI_PERIOD = 2.0              # s, the AI module reports once per 2 s in blind flight
AI_CORR = 10.0               # successive AI reports share most of their data: variance x (20 s / 2 s) when fused
ALT_TUNING = (0.2, 0.5 ** 2)  # wind process noise and drag measurement variance of the alternative baseline tuning
K_SIGMA = 0.15 / np.sqrt(3)  # relative 1-sigma of the drag coefficient (uniform +-15 %), used when the AI reports k


class Recorder:
    """Raw 5 Hz sensor log from the start of the pattern: the only input of the AI module."""

    def __init__(self, vg):
        self.rows, self.v_ins, self.a, self.n = [], np.array(vg[:2], float), np.zeros(2), 0

    def imu(self, a_m, R_est, dt):
        self.v_ins += (R_est @ a_m)[:2] * dt                               # plain integration, no bias correction
        self.a += a_m[:2]; self.n += 1

    def close(self, R_mid, vg=None):
        self.rows.append(ai_mod.row(self.a / self.n, R_mid, vg, self.v_ins))
        self.a[:] = 0; self.n = 0

    def array(self):
        return np.array(self.rows, np.float32)


def pattern_time(pattern, n_cycles, V_D):
    """Duration of n completed pattern cycles [s]. One cycle = one full speed sweep (low -> high -> low) for
    "sweep", one full lap for "circle". Rounded to the 0.2 s GNSS period."""
    if pattern == "sweep":
        T = SWEEP_PERIOD
    else:
        T = 2 * np.pi * max(40.0, V_D * V_D / A_TURN) / V_D
    return round(n_cycles * T / 0.2) * 0.2


def gnss_reference(pattern, T_C, V_D, psi_d):
    """Velocity reference from the end of the lead-in to the boundary, sampled at DT: v (n,2), a (n,2), psi (n).
    GNSS is lost at a fixed boundary in space, so the vehicle must cross it already flying straight on the entry
    heading psi_d at the entry speed V_D: pattern -> run-in (turn and speed change, still with GNSS).
    "straight" is the vehicle that never turns back: it flies on psi_d all the time. All references start at the
    mission speed V_LEAD, where the lead-in ends."""
    n2, n3 = int(round(T_C / DT)), int(round(T_RUN / DT)) if T_C > 0 else 0
    t = np.arange(n2) * DT
    if pattern == "straight":
        V = V_LEAD + np.clip(V_D - V_LEAD, -A_RUN * np.arange(n2 + n3) * DT, A_RUN * np.arange(n2 + n3) * DT)
        psi = np.full(n2 + n3, psi_d)
    else:
        if pattern == "circle":
            Vp = V_LEAD + np.clip(V_D - V_LEAD, -A_RUN * t, A_RUN * t)       # from the mission speed to the lap speed
            dpsi = np.cumsum(Vp / np.maximum(40.0, Vp * Vp / A_TURN)) * DT
        elif pattern == "sweep":
            Vp = (V_HI + V_LO) / 2 + (V_HI - V_LO) / 2 * np.sin(2 * np.pi * t / SWEEP_PERIOD)   # starts at V_LEAD = 8
            dpsi = np.cumsum(A_TURN / Vp) * DT
        else:
            raise ValueError(pattern)
        Vr, pr = np.empty(n3), np.empty(n3)
        v_now, p_now = Vp[-1], psi_d + dpsi[-1]
        for k in range(n3):                                                # run-in: shortest turn, limited rates
            v_now += np.clip(V_D - v_now, -A_RUN * DT, A_RUN * DT)
            err = (psi_d - p_now + np.pi) % (2 * np.pi) - np.pi
            rate = min(0.5, A_TURN / max(v_now, 1.0))
            p_now += np.clip(err, -rate * DT, rate * DT)
            Vr[k], pr[k] = v_now, p_now
        V = np.concatenate([Vp, Vr])
        psi = np.concatenate([psi_d + dpsi, pr])
    v = V[:, None] * np.stack([np.cos(psi), np.sin(psi)], 1)
    return v, np.gradient(v, DT, axis=0), psi


def make_wind(rng, case, measured=None):
    """Wind series covering lead-in, pattern, run-in, blind leg and label tail. Returns (series or None, info dict)."""
    T = T_LEAD_END + T_GNSS_MAX + T_BLIND + T_TAIL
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


def _advance(st, ref, wind, t0, record):
    """Fly the reference with GNSS from wind time t0. Updates st in place; with record=True also returns the
    observer samples and the AI sensor log. The attitude used for the log is the main filter's own estimate."""
    v_ref, a_ref, psi_ref = ref
    q, c, sensors = st["q"], st["c"], st["sensors"]
    main = st["ekf"]
    filters = [f for f in (st["ekf"], st["aug"], st["alt"]) if f is not None]
    p_sp, v_sp, a_sp = np.array([0, 0, -ALT]), np.zeros(3), np.zeros(3)
    acc = np.zeros(3); gyr = np.zeros(3); a_win = np.zeros(2); n_win = 0
    vg_prev, R_mid = st["vg"], main.R
    S_v, S_R, S_a, S_psi = [], [], [], []
    n_sat = 0
    rec = Recorder(st["vg"]) if record else None
    for k in range(len(v_ref)):
        v_sp[:2], a_sp[:2] = v_ref[k], a_ref[k]
        f_cmd, sat = c(q, p_sp, v_sp, a_sp, psi_ref[k], DT)
        n_sat += sat
        acc += q.step(f_cmd, wind(t0 + k * DT), DT)
        gyr += q.om
        if k % 2 == 1:                                                     # 50 Hz IMU sample
            a_m, w_m = sensors.accel(acc / 2), sensors.gyro(gyr / 2)
            acc[:] = 0; gyr[:] = 0
            for f in filters:
                f.predict(a_m, w_m, 2 * DT)
            if record:
                rec.imu(a_m, main.R, 2 * DT)
            a_win += a_m[:2]; n_win += 1
            if k % 10 == 9:                                                # 10 Hz drag and heading fusion
                z_mag = sensors.mag(q.R)
                for f in filters:
                    f.update_drag(a_m[:2])
                    f.update_mag(z_mag)
            if k % 20 == 9:
                R_mid = main.R                                             # attitude at the centre of the 0.2 s window
            if k % 20 == 19:                                               # 5 Hz GNSS
                pg, vg = sensors.gnss(q.p, q.v)
                for f in filters:
                    f.update_gnss(pg, vg)
                if record:
                    S_v.append((vg[:2] + vg_prev[:2]) / 2); S_R.append(R_mid); S_a.append(a_win / n_win)
                    S_psi.append(np.arctan2(R_mid[1, 0], R_mid[0, 0]))
                    rec.close(R_mid, vg[:2])
                vg_prev = vg; a_win[:] = 0; n_win = 0
    st["vg"] = vg_prev
    if record:
        st.update(obs_in=(np.array(S_v), np.array(S_R), np.array(S_a)), psi=np.array(S_psi),
                  sat_frac=n_sat / len(v_ref), rec=rec)


def lead_in(truth, wind, scale, with_aug=False, T_lead=T_LEAD, with_alt=False):
    """Normal mission before anything else: straight flight with GNSS towards the boundary at V_LEAD, ending at
    wind time T_LEAD_END. It depends only on the wind case, so it is flown ONCE per wind case; every pattern,
    cycle count, entry speed and method starts from a copy of its end state (vehicle, sensors, filter)."""
    sensors = copy.deepcopy(truth.sensors)
    v0 = V_LEAD * np.array([np.cos(truth.psi_d), np.sin(truth.psi_d)])
    q = quad.Quad([0, 0, -ALT], [*v0, 0.0], truth.psi_d, truth.d2)
    pg, vg = sensors.gnss(q.p, q.v)
    R0 = sensors.initial_attitude(q.R)
    st = {"q": q, "c": quad.Controller(hold_xy=False), "sensors": sensors, "ekf": EKF(pg, vg, R0, scale),
          "aug": EKF(pg, vg, R0, scale, k_sigma_rel=0.3) if with_aug else None, "alt": None, "vg": vg,
          "t": T_LEAD_END - T_lead}
    if with_alt:
        st["alt"] = EKF(pg, vg, R0, scale)
        st["alt"].q_wind, st["alt"].r_drag = ALT_TUNING
    _advance(st, _straight(T_lead, V_LEAD, truth.psi_d), wind, st["t"], False)
    st["t"] = T_LEAD_END
    return st


def _straight(T, V_D, psi_d):
    n = int(round(T / DT))
    v = np.tile(V_D * np.array([np.cos(psi_d), np.sin(psi_d)]), (n, 1))
    return v, np.zeros((n, 2)), np.full(n, psi_d)


def gnss_phase(pattern, T_C, V_D, truth, wind, st):
    """From the end of the lead-in to the boundary: pattern (or straight) + run-in, with GNSS. st: state from
    lead_in (modified in place). Returns the state at the boundary with the observer samples and the AI log."""
    _advance(st, gnss_reference(pattern, T_C, V_D, truth.psi_d), wind, st["t"], True)
    st.update(t_h=st["t"] + T_C + T_RUN, T_pat=T_C + T_RUN)
    return st


def blind_leg(state, ekf, wind, V_D, psi_d, model=None, rec=None, t_max=T_BLIND, stop=True, turn=None):
    """Fly straight without GNSS, steering on the filter's own position. Returns distances and times at which the
    true position error first exceeds each half corridor width (censored at T_BLIND).
    model: AI module that keeps reporting the wind from the sensor log; rec: Recorder to continue (a copy is made
    by the caller when it must not be shared). turn = (time [s], heading change [rad], new speed [m/s]): one change
    of heading and speed inside the denied zone; the distance is then the path length flown."""
    q, c, sensors = copy.deepcopy(state["q"]), copy.deepcopy(state["c"]), copy.deepcopy(state["sensors"])
    c.hold_xy = True
    d = np.array([np.cos(psi_d), np.sin(psi_d)])
    p0_est, p0_true = ekf.x[IP].copy(), q.p[:2].copy()
    p_sp, v_sp, a_sp = np.array([0, 0, -ALT]), np.array([V_D * d[0], V_D * d[1], 0.0]), np.zeros(3)
    acc = np.zeros(3); gyr = np.zeros(3)
    out = {}
    path0, t0b = 0.0, 0.0
    t_h = state["t_h"]
    n = int(round(t_max / DT))
    if model is not None:
        rec = copy.deepcopy(state["rec"])
    R_mid = None
    for k in range(n):
        tb = k * DT
        if turn is not None and k == int(round(turn[0] / DT)):
            p0_est, path0, t0b = p0_est + V_D * tb * d, V_D * tb, tb
            psi_d, V_D = psi_d + turn[1], turn[2]
            d = np.array([np.cos(psi_d), np.sin(psi_d)])
            v_sp[:2] = V_D * d
        p_sp[:2] = p0_est + V_D * (tb - t0b) * d
        f_cmd, _ = c(q, p_sp, v_sp, a_sp, psi_d, DT, nav=(ekf.x[IP], ekf.x[IV]))
        acc += q.step(f_cmd, wind(t_h + tb), DT)
        gyr += q.om
        if k % 2 == 1:
            a_m, w_m = sensors.accel(acc / 2), sensors.gyro(gyr / 2)
            acc[:] = 0; gyr[:] = 0
            ekf.predict(a_m, w_m, 2 * DT)
            if k % 20 == 19:
                ekf.update_baro(sensors.baro(q.p))                         # height without GNSS
            if rec is not None:
                rec.imu(a_m, ekf.R, 2 * DT)
                if k % 20 == 9:
                    R_mid = ekf.R
                if k % 20 == 19:
                    rec.close(R_mid)
                    if model is not None and (k + 1) % int(round(AI_PERIOD / DT)) == 0:
                        th, sig, _ = model.run(rec.array(), tb + DT, state["T_pat"])
                        ekf.fuse(THETA[:2], th[:2], AI_CORR * sig[:2] ** 2)
            if k % 10 == 9:
                ekf.update_drag(a_m[:2])
                ekf.update_mag(sensors.mag(q.R))
                e = ekf.x[IP] - q.p[:2]
                err = np.sqrt(e @ e)
                for hw in HALF_W:
                    if hw not in out and err > hw:
                        out[hw] = (float((q.p[:2] - p0_true) @ d), tb, 0)
                if stop and len(out) == len(HALF_W):
                    break
    for hw in HALF_W:
        if hw not in out:
            out[hw] = (float((q.p[:2] - p0_true) @ d), t_max, 1)         # censored: still inside at the time limit
    return out


def configure(method, state, obs, truth, wind, models):
    """Build the filter each method starts the blind leg with. Returns (ekf, AI module used in blind flight or None).
    S0, S1  baseline filter as it is            S1k  baseline with the drag coefficient as online states
    S0t, S1t  baseline filter with the alternative tuning (larger wind process noise and drag measurement noise)
    S2      batch observer (classical competitor, not part of the proposed system)
    S4      baseline filter + AI module: AI report fused at hand-over and every 2 s in blind flight
    S0a     the same AI on the vehicle that never turns back (no pattern): comparison arm, the AI is on before the boundary
    S4-hand AI at hand-over only    S4-blind AI in blind flight only    S4-rep AI report overwrites the filter states
    S4-1h   one head instead of 9 wind bands    S4-noins  AI without the integrated-accelerometer channels
    S1+w, S1+kb, S5  ORACLE: true wind / true drag coefficient and sensor biases / both."""
    e = state[{"S1k": "aug", "S0t": "alt", "S1t": "alt"}.get(method, "ekf")].copy()
    e.t = state["t_h"]                                                     # filter clock = wind time from here on
    if method in ("S0", "S1", "S1k", "S0t", "S1t"):
        return e, None
    if method == "S2":
        e.set_theta(obs["theta"], obs["P"])
        return e, None
    if method.startswith("S4") or method == "S0a":
        var = method[3:]
        m = models[{"1h": "1h", "noins": "noins"}.get(var, "full")]
        if var != "blind":
            theta, sig, _ = m.run(state["rec"].array(), 0.0, state["T_pat"])
            if var == "rep":
                e.replace(THETA, theta, sig ** 2)
            else:
                e.P[IK, IK] = np.diag((K_SIGMA * e.x[IK]) ** 2)            # let the filter accept a report on k
                e.fuse(THETA, theta, sig ** 2)
        return e, (None if var == "hand" else m)
    if method in ("S5", "S1+kb"):
        e.fix(IK, truth.k)
        e.fix(IBA, truth.sensors.ba)
        e.fix(IBG, truth.sensors.bg)
        e.fix(IMAG, truth.sensors.bmag)
    if method in ("S5", "S1+w"):
        e.wind_truth = wind                                                # ORACLE: true wind at every step
    return e, None


def run_case(specs, measured=None, models=None):
    """All flights of ONE wind case (same case id and sensor scale). The 5000 m lead-in is flown once; every flight
    starts from a copy of its end state. spec: dict with flight_id, case (wind case dict with 'id'), pattern,
    N_C (completed pattern cycles), V_D, scale, methods. Returns a list of result rows (one per flight and method)."""
    case, scale = specs[0]["case"], specs[0]["scale"]
    assert all(sp["case"]["id"] == case["id"] and sp["scale"] == scale for sp in specs)
    rng = np.random.default_rng([20261206, case["id"]])                   # same draws for every cell of a wind case
    series, info = make_wind(rng, case, measured)
    if series is None:
        return []
    wind = Wind(series)
    truth = Truth(rng, scale)
    lead = lead_in(truth, wind, scale, with_aug=any("S1k" in sp["methods"] for sp in specs),
                   with_alt=any("S1t" in sp["methods"] or "S0t" in sp["methods"] for sp in specs))
    rows = []
    for spec in specs:
        rows += _one_flight(spec, case, info, series, wind, truth, lead, models)
    return rows


def run_flight(spec, measured=None, models=None):
    return run_case([spec], measured, models)


def _one_flight(spec, case, info, series, wind, truth, lead, models):
    methods = spec["methods"]
    rows = []
    base = {k: spec[k] for k in ("flight_id", "pattern", "N_C", "V_D", "scale")}
    T_C = pattern_time(spec["pattern"], spec["N_C"], spec["V_D"])        # S0 flies straight for this same time
    t_h = T_LEAD_END + T_C + T_RUN                                        # wind time of the boundary crossing
    base.update(T_C=T_C, case_id=case["id"], wind_kind=case["kind"], wind_set=case.get("set", "dryden"),
                wind_day=case.get("day", ""), wind_start=info["wind_start"], intensity=case.get("intensity", ""),
                wind_seen=int(case["kind"] == "measured" and case["day"] in SEEN_DAYS.get(case["set"], ())))
    w_h = wind.mean(t_h - 5, t_h + 5)[:2]
    w_pat = series[int((t_h - T_C) * 10): int(t_h * 10), :2]
    base.update(wind_speed=float(np.linalg.norm(w_pat.mean(0))), wind_sigma=float(np.sqrt(w_pat.var(0).sum())),
                wind_blind_change=float(np.linalg.norm(wind.mean(t_h + 55, t_h + 65)[:2] - w_h)))

    def leg(method, state, obs):
        ekf, model = configure(method, state, obs, truth, wind, models)
        est = ekf.x.copy()
        tilt, yaw = att_error(ekf.R, state["q"].R)
        res = blind_leg(state, ekf, wind, spec["V_D"], truth.psi_d, model)
        row = dict(base, method=method, sat_frac=state["sat_frac"],
                   err_w=float(np.linalg.norm(est[IW] - w_h)),
                   err_k=float(np.abs(est[IK] / truth.k - 1).mean()),
                   err_b=float(np.linalg.norm(est[IBM] - truth.sensors.ba[:2])),
                   err_tilt=tilt, err_yaw=yaw)
        for hw, (L, tb, cens) in res.items():
            W = int(2 * hw)
            row[f"L{W}"], row[f"t{W}"], row[f"cens{W}"] = L, tb, cens
        rows.append(row)

    straight = [m for m in methods if m in ("S0", "S0t", "S0a")]                  # never turn back: straight on to the boundary
    if straight:
        st0 = gnss_phase("straight", T_C, spec["V_D"], truth, wind, copy.deepcopy(lead))
        for m in straight:
            leg(m, st0, None)
    rest = [m for m in methods if m not in straight]
    if rest:
        state = gnss_phase(spec["pattern"], T_C, spec["V_D"], truth, wind, copy.deepcopy(lead))
        obs = observer.solve(*state["obs_in"]) if "S2" in rest else None
        for m in rest:
            leg(m, state, obs)
    return rows


T_TRAIN_BLIND = max(ai_mod.CUTS)


def training_sample(seed):
    """One training flight in Dryden wind: pattern with GNSS, then blind flight on the baseline filter.
    Returns the raw sensor log (AI input) and the labels. The true wind is a label only, never an input."""
    rng = np.random.default_rng([977, seed])
    case = {"kind": "dryden", "mean": float(rng.uniform(0, 10)), "intensity": float(rng.uniform(0.5, 2.0)), "id": seed}
    series, _ = make_wind(rng, case)
    wind = Wind(series)
    truth = Truth(rng, 1.0)
    n_c = int(rng.choice([1, 2, 3]))
    pattern = str(rng.choice(["sweep", "circle", "straight"]))             # straight: for the no-pattern arm S0a
    V_D = float(rng.choice([5.0, 8.0, 11.0]))
    T_C = pattern_time("sweep" if pattern == "straight" else pattern, n_c, V_D)
    state = gnss_phase(pattern, T_C, V_D, truth, wind, lead_in(truth, wind, 1.0, T_lead=T_LEAD_TRAIN))
    ekf, rec = state["ekf"].copy(), state["rec"]
    ekf.t = state["t_h"]
    blind_leg(state, ekf, wind, V_D, truth.psi_d, rec=rec, t_max=T_TRAIN_BLIND, stop=False)
    w_lab = np.array([wind.mean(state["t_h"] + c - 2, state["t_h"] + c + 2)[:2] for c in ai_mod.CUTS])
    return {"log": rec.array(), "n_pat": int(round((T_C + T_RUN) * ai_mod.FS)), "w_lab": w_lab.astype(np.float32),
            "kb": np.concatenate([truth.k, truth.sensors.ba[:2]]).astype(np.float32),
            "mean": np.float32(case["mean"])}
