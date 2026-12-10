"""One simulated flight: GNSS phase (cruise + pattern), hand-over, then one blind leg per method.

Causal controls built in here:
  - every method of a flight branches from the SAME state at hand-over (deep copies), so the blind legs see the
    same wind, the same true vehicle and the same sensor-noise stream; only the estimator differs;
  - the wind series is aligned so that hand-over happens at the same wind time for every pattern duration;
  - the AI module sees only the raw sensor log (never the true wind, never a filter or observer output), and only
    samples up to the current time (oracle methods are marked as such).
"""
import copy
import functools

import os

import numpy as np

from . import ai as ai_mod
from . import observer, quad
from .nav import EKF, IBA, IBG, IBM, IK, IMAG, IP, IV, IW, K_NOM, THETA, Sensors, att_error
from .wind import SEEN_DAYS, Wind, dryden

DT = 0.01                    # s, truth and control step
ALT = 50.0                   # m
V_LEAD = 8.0                 # m/s, speed of the normal mission before anything else
T_LEAD = 62.5                # s, lead-in: 500 m of straight flight with GNSS up to the boundary, once per wind case
T_LEAD_END = 70.0            # s, wind time at which the lead-in ends = first boundary crossing (same for every flight of a case)
T_LEAD_TRAIN = 60.0          # s, lead-in of the AI training flights (the AI log starts later; long enough for the filter to settle)
T_DET = 5.0                  # s, blind flight into the denied zone before the loss is acted on (design; equal to the PX4 EKF2_NOAID_TOUT default)
D_OUT_MIN = 200.0            # m, shortest distance flown back out of the denied zone before the pattern starts
T_APP = float(os.environ.get("T_APP") or 30.0)  # env T_APP: sensitivity runs only
#                # s, shortest straight flight at the entry speed before the second crossing (run-up)
MARGIN = 30.0                # m, the pattern and the turn towards the boundary stay at least this far outside
A_RUN = 1.5                  # m/s^2, speed change
A_TURN = 2.0                 # m/s^2, centripetal acceleration in turns
YAW_RATE_MAX = 0.5           # rad/s, course change outside the sweep pattern
T_LATE = 300.0               # s, longest delay accepted for a vehicle that the wind holds back on the approach
T_GNSS_MAX = 950.0           # s, longest time between the two boundary crossings that the wind series must cover
T_BLIND = 1200.0             # s, technical end of the simulation only (flight endurance); a blind leg ends when the
                             # position error exceeds the widest corridor
T_TAIL = 10.0                # s, wind kept after the last blind time (training labels are +-2 s means)
HALF_W = (50.0, 100.0)       # m, half corridor widths (W = 100 m and 200 m)
V_LO, V_HI, SWEEP_PERIOD = 2.0, quad.CFG["flight"]["pattern_speed_max_mps"], 20.0   # period of the speed change [s] (design)
LAP_TIME = 60.0              # s, time of one circle lap at the mean pattern speed (design: sets the radius so that the
                             # turn stays within A_TURN at V_HI)
T_LEG = 20.0                 # s, one leg (turn included) of the out-and-back pattern = one speed period, so that the
                             # way out and the way back have the same length (design)
AI_PERIOD = 2.0              # s, the AI module reports once per 2 s in blind flight
AI_CORR = 10.0               # successive AI reports share most of their data: variance x (20 s / 2 s) when fused
ALT_TUNING = (0.2, 0.5 ** 2)  # wind process noise and drag measurement variance of the alternative baseline tuning
# "real-time" filter (methods S0r, S1r; own design): same filter, but (1) the process noise of attitude and velocity is
# set from the noise of the IMU fitted (config [imu]) times a margin instead of the EK3 defaults, and (2) the wind
# process noise is learnt in flight, while GNSS is there, from how fast the wind estimate changed
RT_MARGIN = 2.0              # design: margin on the IMU noise
RT_LAG = 100                 # 5 Hz samples = 20 s: lag at which the change of the wind estimate is measured (design)
RT_Q_RANGE = (0.5, 5.0)      # design: learnt wind process noise is kept within this range times the EK3 default


def _rt_filter(pg, vg, R0, scale):
    from . import nav
    e, i = EKF(pg, vg, R0, scale), quad.CFG["imu"]
    e.Q = e.Q.copy()
    e.Q[0:3] = (RT_MARGIN * i["gyro_noise_dps_rtHz"] * np.pi / 180) ** 2                  # rad^2/s
    e.Q[3:6] = (RT_MARGIN * i["acc_sample_noise_mps2"] * np.sqrt(2 * DT)) ** 2    # (m/s)^2/s, one sample per 2 DT
    return e


def learnt_wind_noise(w_hist):
    """Wind process noise [m/s/sqrt(s)] from the wind estimates logged at 5 Hz while GNSS was there."""
    from . import nav
    w = np.asarray(w_hist)
    if len(w) <= 2 * RT_LAG:
        return nav.Q_WIND
    q = np.sqrt(np.mean((w[RT_LAG:] - w[:-RT_LAG]) ** 2) / (RT_LAG / 5.0))
    return float(np.clip(q, RT_Q_RANGE[0] * nav.Q_WIND, RT_Q_RANGE[1] * nav.Q_WIND))


K_SIGMA = 0.15 / np.sqrt(3)  # relative 1-sigma of the drag coefficient (uniform +-15 %), used when the AI reports k


def nav_acc_bias():
    from . import nav
    return nav.ACC_BIAS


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


# Every pattern changes its speed all the time between V_LO and V_HI (same sine, period SWEEP_PERIOD), slowly enough
# for the vehicle to follow (1.4 m/s^2 at most, below A_RUN). The pattern therefore does not depend on the blind speed.
PATTERNS = ("sweep", "circle", "eight", "cross")
R_CIRCLE = (V_HI + V_LO) / 2 * LAP_TIME / (2 * np.pi)      # m, radius of the circle and of each loop of the eight


def _wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def pattern_speed(t):
    """Speed reference of every pattern at time t since its start [m/s]."""
    return (V_HI + V_LO) / 2 + (V_HI - V_LO) / 2 * np.sin(2 * np.pi * t / SWEEP_PERIOD)


class _Ref:
    """Kinematic reference built step by step: ground speed V, course chi, yaw psi, position (boundary point = 0)."""

    def __init__(self, V, chi):
        self.V, self.chi, self.psi, self.pos = V, chi, chi, np.zeros(2)
        self.p, self.v, self.yaw = [], [], []

    def step(self, V_t, chi_t=None, rate=None, yaw=None):
        self.V += np.clip(V_t - self.V, -A_RUN * DT, A_RUN * DT)
        if rate is not None:
            self.chi += rate * DT                                          # turn rate prescribed by the pattern
        elif chi_t is not None:
            if self.V < 0.3:
                self.chi = chi_t                                           # (almost) at rest: any course is free
            else:
                lim = min(YAW_RATE_MAX, A_TURN / max(self.V, 1.0))
                self.chi += np.clip(_wrap(chi_t - self.chi), -lim * DT, lim * DT)
        self.psi = yaw if yaw is not None else self.psi + np.clip(_wrap(self.chi - self.psi), -1.5 * DT, 1.5 * DT)
        vel = self.V * np.array([np.cos(self.chi), np.sin(self.chi)])
        self.pos = self.pos + vel * DT
        self.p.append(self.pos); self.v.append(vel); self.yaw.append(self.psi)


def _fly_pattern(r, pattern, n_cycles):
    """Append n_cycles completed cycles of a pattern to the reference r. One cycle: sweep = one speed period while
    turning at the limit; circle = one full lap; eight = two laps in opposite directions; cross = out and back on
    two perpendicular lines. The pattern ends on a 0.2 s tick (GNSS period)."""
    assert R_CIRCLE >= V_HI * V_HI / A_TURN - 1e-9, "circle radius too small for the turn limit"
    chi0, k, turned, sign = r.chi, 0, 0.0, 1.0
    laps = {"circle": n_cycles, "eight": 2 * n_cycles}.get(pattern)
    n_time = {"sweep": SWEEP_PERIOD, "cross": 4 * T_LEG}.get(pattern, 0.0) * n_cycles / DT
    while True:
        done = turned >= 2 * np.pi * laps - 1e-9 if laps else k >= int(round(n_time))
        if done and k % 20 == 0:
            return
        V = pattern_speed(k * DT)
        if pattern == "sweep":
            r.step(V, rate=A_TURN / max(r.V, 1.0))
        elif pattern in ("circle", "eight"):
            w = r.V / R_CIRCLE
            if pattern == "eight" and int((turned + w * DT) / (2 * np.pi)) > int(turned / (2 * np.pi)):
                sign = -sign                                               # next loop of the eight: other direction
            turned += w * DT
            r.step(V, rate=sign * w)
        elif pattern == "cross":
            r.step(V, chi_t=chi0 + (0.0, np.pi, np.pi / 2, -np.pi / 2)[int(k * DT / T_LEG) % 4])
        else:
            raise ValueError(pattern)
        k += 1


@functools.lru_cache(maxsize=None)
def _mission(pattern, n_cycles, V_D):
    """Reference of the pattern arm in the frame where the entry course is 0 and the boundary is the line x = 0:
    fly T_DET into the denied zone (loss noticed), turn back, fly out to x = -D_OUT, fly the pattern, return to
    the ORIGINAL mission track (the line y = 0), reach the entry speed and cross the boundary on that track, at the
    point of the first crossing. D_OUT is the smallest distance (steps of 50 m from D_OUT_MIN) that keeps the whole
    pattern and the return to the track outside the denied zone and leaves at least T_APP of straight flight on
    the track at the entry speed before the boundary. Returns positions, velocities, yaw (per DT),
    the step at which the approach starts, D_OUT and the pattern duration."""
    D = D_OUT_MIN
    while True:
        r = _Ref(V_LEAD, 0.0)
        for _ in range(int(round(T_DET / DT))):
            r.step(V_LEAD, chi_t=0.0)
        while r.pos[0] > -D or abs(_wrap(r.chi - np.pi)) > 1e-3:
            r.step(V_LEAD, chi_t=np.pi)
        k_pat = len(r.v)
        _fly_pattern(r, pattern, n_cycles)
        T_C = (len(r.v) - k_pat) * DT
        k_app, x_max, n_ok = len(r.v), max(p[0] for p in r.p[k_pat:]), 0
        L_d = max(40.0, 4.0 * V_D)                                         # look-ahead distance of the track following
        while r.pos[0] < 60.0 and len(r.v) < k_app + int(900 / DT):
            # back onto the ORIGINAL mission track (the line y = 0), then along it towards the boundary
            r.step(V_D, chi_t=np.arctan2(-r.pos[1], L_d))
            on_track = abs(r.pos[1]) < 1.0 and abs(_wrap(r.chi)) < 0.02
            if not on_track:                                               # still joining the track: must stay outside
                x_max = max(x_max, r.pos[0])
            elif r.pos[0] < 0 and abs(_wrap(r.psi)) < 0.03 and abs(r.V - V_D) < 1e-3:
                n_ok += 1
        if x_max < -MARGIN and n_ok * DT >= T_APP and r.pos[0] >= 60.0:
            p, v, yaw = np.array(r.p), np.array(r.v), np.array(r.yaw)
            return p, v, np.gradient(v, DT, axis=0), yaw, k_pat, k_app, D, T_C
        D += 50.0
        if D > 3000:
            raise RuntimeError(f"no feasible mission for {pattern} {n_cycles} {V_D}")


def _rot(x, psi):
    c, s = np.cos(psi), np.sin(psi)
    return x @ np.array([[c, s], [-s, c]])


def straight_reference(T, V_D, psi_d):
    """The vehicle that never turns back: straight on the entry course for T seconds, changing to the entry speed."""
    n = int(round(T / DT))
    V = V_LEAD + np.clip(V_D - V_LEAD, -A_RUN * np.arange(n) * DT, A_RUN * np.arange(n) * DT)
    v = V[:, None] * np.array([np.cos(psi_d), np.sin(psi_d)])
    return None, v, np.gradient(v, DT, axis=0), np.full(n, psi_d)


def make_wind(rng, case, measured=None):
    """Wind series covering lead-in, the way out, pattern, approach, blind leg. Returns (series or None, info dict)."""
    T = T_LEAD_END + T_GNSS_MAX + T_BLIND + T_TAIL
    if case["kind"] == "dryden":
        direction = rng.uniform(0, 2 * np.pi)
        return dryden(rng, T, case["mean"], direction, case.get("intensity", 1.0)), {"wind_start": -1.0}
    if "start" in case:                                                    # chosen segment (config/wind_cases.json)
        start, x = case["start"], measured.segment(case["set"], case["day"], case["start"], T)
        if x is None:
            start = None
    else:
        start, x = measured.random_segment(rng, case["set"], case["day"], T)
    return x, {"wind_start": -1.0 if start is None else start}


class Truth:
    """Per-flight draws that are common to every method and every design cell of a wind case."""

    def __init__(self, rng, scale):
        rel = quad.CFG["drag"]["truth_vs_model_rel"]
        self.k = K_NOM * (1 + rng.uniform(-rel, rel, 2))                   # true drag / nominal drag, body x and y
        self.d2 = np.array([self.k[0], self.k[1], 1.0])
        self.psi0 = rng.uniform(0, 2 * np.pi)
        self.psi_d = rng.uniform(0, 2 * np.pi)
        self.sensors = Sensors(np.random.default_rng(rng.integers(2 ** 31)), scale)


def _advance(st, ref, wind, t0, boundary=None, k_rec=None, k_stop=None):
    """Fly a reference from wind time t0. Updates st in place and returns the number of steps flown.
    ref = (p or None, v, a, yaw) per DT; with positions the vehicle holds the reference path, otherwise it tracks
    the velocity only.
    boundary = (point, unit vector of the entry course): GNSS exists only where the TRUE position is on the near
    side of the boundary; without GNSS the vehicle steers on the main filter's own position and velocity.
    Recording (observer samples and the AI sensor log) starts at step k_rec, or, with k_rec = "gnss", at the first
    GNSS fix after an outage (the AI module is switched on only once the vehicle is back in the GNSS zone).
    k_stop: from this step on, stop at the first 0.2 s tick at which the vehicle is across the boundary."""
    p_ref, v_ref, a_ref, psi_ref = ref
    q, c, sensors = st["q"], st["c"], st["sensors"]
    main = st["ekf"]
    filters = [f for f in (st["ekf"], st["alt"], st.get("rt")) if f is not None]
    W_h = []
    c.hold_xy = p_ref is not None
    p0 = q.p[:2].copy()
    p_sp, v_sp, a_sp = np.array([0, 0, -ALT]), np.zeros(3), np.zeros(3)
    acc = np.zeros(3); gyr = np.zeros(3); a_win = np.zeros(2); n_win = 0
    vg_prev, R_mid = st["vg"], main.R
    S_v, S_R, S_a = [], [], []
    rec, lost, gnss, n_sat, k_first = None, False, True, 0, None
    n_ref = len(v_ref)
    # a vehicle that cannot keep the reference speed against the wind arrives late: the last (straight) piece of
    # the reference is then continued for at most T_LATE
    for k in range(n_ref + (int(T_LATE / DT) if k_stop is not None else 0)):
        i = min(k, n_ref - 1)
        if boundary is not None:
            gnss = (q.p[:2] - boundary[0]) @ boundary[1] < 0.0
            lost = lost or not gnss
        v_sp[:2], a_sp[:2] = v_ref[i], a_ref[i] * (k < n_ref)
        if p_ref is not None:
            p_sp[:2] = p0 + p_ref[i] + v_ref[i] * ((k - i) * DT)
        f_cmd, sat = c(q, p_sp, v_sp, a_sp, psi_ref[i], DT, nav=None if gnss else (main.x[IP], main.x[IV]))
        n_sat += sat
        acc += q.step(f_cmd, wind(t0 + k * DT), DT)
        gyr += q.om
        if k % 2 == 1:                                                     # 50 Hz IMU sample
            a_m, w_m = sensors.accel(acc / 2), sensors.gyro(gyr / 2)
            acc[:] = 0; gyr[:] = 0
            for f in filters:
                f.predict(a_m, w_m, 2 * DT)
            if rec is not None:
                rec.imu(a_m, main.R, 2 * DT)
            a_win += a_m[:2]; n_win += 1
            if k % 10 == 9:                                                # 10 Hz drag and heading fusion
                z_mag = sensors.mag(q.R)
                for f in filters:
                    f.update_drag(a_m[:2])
                    f.update_mag(z_mag)
            if k % 20 == 9:
                R_mid = main.R                                             # attitude at the centre of the 0.2 s window
            if k % 20 == 19 and "path" in st:                              # figures only: true and estimated position
                st["path"].append((q.p[0], q.p[1], main.x[6], main.x[7], float(gnss)))
            if k % 20 == 19:                                               # 5 Hz tick: GNSS if there is any
                across = boundary is not None and (q.p[:2] - boundary[0]) @ boundary[1] >= 0.0
                if across:
                    z_baro = sensors.baro(q.p)
                    for f in filters:
                        f.update_baro(z_baro)                              # height without GNSS
                    if rec is not None:
                        rec.close(R_mid)
                    if k_stop is not None and k >= k_stop:
                        st["vg"] = vg_prev
                        break
                else:
                    pg, vg = sensors.gnss(q.p, q.v)
                    for f in filters:
                        f.update_gnss(pg, vg)
                    if rec is None and (k_rec == "gnss" and lost or k_rec not in (None, "gnss") and k >= k_rec):
                        rec, k_first = Recorder(vg), k                     # AI switched on: log starts here
                    elif rec is not None:
                        S_v.append((vg[:2] + vg_prev[:2]) / 2); S_R.append(R_mid); S_a.append(a_win / n_win)
                        rec.close(R_mid, vg[:2])
                    if rec is not None and st.get("rt") is not None:
                        W_h.append(st["rt"].x[IW].copy())
                    vg_prev = vg
                a_win[:] = 0; n_win = 0
    else:
        st["vg"] = vg_prev
        if k_stop is not None:
            raise RuntimeError("the vehicle did not reach the boundary")
    if rec is not None:
        st.update(obs_in=(np.array(S_v), np.array(S_R), np.array(S_a)), sat_frac=float(n_sat / (k + 1)), rec=rec,
                  n_gnss=len(rec.rows), k_rec=k_first, w_hist=W_h)
    return k + 1


def lead_in(truth, wind, scale, T_lead=T_LEAD, with_alt=False, with_rt=False):
    """Normal mission before anything else: straight flight with GNSS up to the boundary at V_LEAD, ending at wind
    time T_LEAD_END. It depends only on the wind case, so it is flown ONCE per wind case; every pattern, cycle
    count, entry speed and method starts from a copy of its end state (vehicle, sensors, filter)."""
    sensors = copy.deepcopy(truth.sensors)
    v0 = V_LEAD * np.array([np.cos(truth.psi_d), np.sin(truth.psi_d)])
    q = quad.Quad([0, 0, -ALT], [*v0, 0.0], truth.psi_d, truth.d2)
    pg, vg = sensors.gnss(q.p, q.v)
    R0 = sensors.initial_attitude(q.R)
    st = {"q": q, "c": quad.Controller(hold_xy=False), "sensors": sensors, "ekf": EKF(pg, vg, R0, scale),
          "alt": None, "vg": vg,
          "t": T_LEAD_END - T_lead}
    if with_rt:
        st["rt"] = _rt_filter(pg, vg, R0, scale)
    if with_alt:
        st["alt"] = EKF(pg, vg, R0, scale)
        st["alt"].q_wind, st["alt"].r_drag = ALT_TUNING
    n = int(round(T_lead / DT))
    _advance(st, (None, np.tile(v0, (n, 1)), np.zeros((n, 2)), np.full(n, truth.psi_d)), wind, st["t"])
    st["t"] = T_LEAD_END
    return st


def pattern_arm(pattern, n_cycles, V_D, truth, wind, st):
    """The proposed procedure from the first boundary crossing (end of the lead-in) to the second one: into the
    denied zone, loss noticed, back out, pattern, approach. st: state from lead_in (modified in place).
    Returns the state at the second crossing with the observer samples and the AI log."""
    p, v, a, yaw, k_pat, k_app, D_out, T_C = _mission(pattern, n_cycles, V_D)
    psi_d = truth.psi_d
    d = np.array([np.cos(psi_d), np.sin(psi_d)])
    ref = (_rot(p, psi_d), _rot(v, psi_d), _rot(a, psi_d), yaw + psi_d)
    n = _advance(st, ref, wind, st["t"], boundary=(st["q"].p[:2].copy(), d), k_rec="gnss", k_stop=k_app)
    st.update(t_h=st["t"] + n * DT, n_steps=n, D_out=D_out, T_C=T_C, T_pat=st["n_gnss"] / ai_mod.FS)
    return st


def straight_arm(V_D, truth, wind, st, n_steps, k_rec):
    """The vehicle that never turns back: straight on with GNSS for exactly the time the pattern arm needs, so
    that both cross their boundary at the same wind time. Its AI log starts at the same moment as the other arm's."""
    _advance(st, straight_reference(n_steps * DT, V_D, truth.psi_d), wind, st["t"], k_rec=k_rec)
    st.update(t_h=st["t"] + n_steps * DT, T_pat=st["n_gnss"] / ai_mod.FS)
    return st


def ai_input(state, rec):
    """Sensor log handed to the AI module: at most the last N_GNSS_MAX rows before the boundary (cut to a multiple
    of N_BUCKET rows) plus everything since. Returns (log, seconds of GNSS data in it)."""
    log, n = rec.array(), state["n_gnss"]
    keep = min(n, ai_mod.N_GNSS_MAX) // ai_mod.N_BUCKET * ai_mod.N_BUCKET or n
    return log[n - keep:], keep / ai_mod.FS


def blind_leg(state, ekf, wind, V_D, psi_d, model=None, rec=None, t_max=T_BLIND, stop=True, turn=None, trace=None, early=None, path=None):
    """Fly straight without GNSS, steering on the filter's own position. Returns distances and times at which the
    true position error first exceeds each half corridor width (censored at T_BLIND).
    model: AI module that keeps reporting the wind from the sensor log; rec: Recorder to continue (a copy is made
    by the caller when it must not be shared). turn = (time [s], heading change [rad], new speed [m/s]): one change
    of heading and speed inside the denied zone; the distance is then the path length flown."""
    q, c, sensors = copy.deepcopy(state["q"]), copy.deepcopy(state["c"]), copy.deepcopy(state["sensors"])
    c.hold_xy = True
    d = np.array([np.cos(psi_d), np.sin(psi_d)])
    p0_est, p0_true = ekf.x[IP].copy(), q.p[:2].copy()
    p0_est0, win = p0_est.copy(), np.zeros(10)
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
        w_now = wind(t_h + tb)
        acc += q.step(f_cmd, w_now, DT)
        gyr += q.om
        if early is not None and k < 6000 and k % 3000 >= 2500 or early is not None and k < 500:
            # diagnostics: 5 s means of true wind, wind estimate, true and estimated velocity, thrust tilt (the control signal)
            win += np.concatenate([w_now[:2], ekf.x[IW], q.v[:2], ekf.x[IV], -q.R[:2, 2]])
            if k % 500 == 499:
                early[f"win{(k + 1) // 100}"] = win / 500
                win = np.zeros(10)
        if k % 2 == 1:
            a_m, w_m = sensors.accel(acc / 2), sensors.gyro(gyr / 2)
            acc[:] = 0; gyr[:] = 0
            ekf.predict(a_m, w_m, 2 * DT)
            if k % 20 == 19:
                ekf.update_baro(sensors.baro(q.p))                         # height without GNSS
                if path is not None:                                       # figures only
                    path.append((q.p[0], q.p[1], ekf.x[6], ekf.x[7]))
            if rec is not None:
                rec.imu(a_m, ekf.R, 2 * DT)
                if k % 20 == 9:
                    R_mid = ekf.R
                if k % 20 == 19:
                    rec.close(R_mid)
                    if model is not None and (k + 1) % int(round(AI_PERIOD / DT)) == 0:
                        log, T_g = ai_input(state, rec)
                        th, sig, _ = model.run(log, tb + DT, T_g)
                        ekf.fuse(THETA[:2], th[:2], AI_CORR * sig[:2] ** 2)
            if k % 10 == 9:
                ekf.update_drag(a_m[:2])
                ekf.update_mag(sensors.mag(q.R))
                e = ekf.x[IP] - q.p[:2]
                err = np.sqrt(e @ e)
                if trace is not None and k % 500 == 499:                   # diagnostics only: errors in the track frame
                    n_ = np.array([-d[1], d[0]])
                    ev, ew = ekf.x[IV] - q.v[:2], ekf.x[IW] - wind(t_h + tb)[:2]
                    trace.append((tb + DT, e @ d, e @ n_, ev @ d, ev @ n_, ew @ d, ew @ n_, *att_error(ekf.R, q.R)))
                if early is not None and (k + 1) in (1000, 3000, 6000):   # diagnostics: error growth since the boundary
                    de = e - (p0_est0 - p0_true)
                    early[(k + 1) // 100] = (float(de @ d), float(de[1] * d[0] - de[0] * d[1]))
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
    S0, S1  baseline filter as it is
    S0r, S1r  "real-time" filter: process noise from the IMU fitted, wind process noise learnt in flight (straight on / pattern)
    S0t, S1t  baseline filter with the alternative tuning (larger wind process noise and drag measurement noise)
    S2      batch observer (classical competitor, not part of the proposed system)
    S4      baseline filter + AI module: AI report fused at hand-over and every 2 s in blind flight
    S0a     the same AI on the vehicle that never turns back (no pattern): comparison arm, the AI is on before the boundary
    S4-hand AI at hand-over only    S4-blind AI in blind flight only    S4-rep AI report overwrites the filter states
    S4-1h   one head instead of 9 wind bands    S4-noins  AI without the integrated-accelerometer channels
    S1+w, S1+kb, S5  ORACLE: true wind / true drag coefficient and sensor biases / both.
    S0+w    ORACLE: true wind on the vehicle that never turns back (diagnostic: what is left when the wind is known)."""
    e = state[{"S0t": "alt", "S1t": "alt", "S0r": "rt", "S1r": "rt"}.get(method, "ekf")].copy()
    e.t = state["t_h"]                                                     # filter clock = wind time from here on
    if method in ("S0r", "S1r"):
        e.q_wind = learnt_wind_noise(state["w_hist"])
        return e, None
    if method in ("S0", "S1", "S0t", "S1t"):
        return e, None
    if method == "S2":
        e.set_theta(obs["theta"], obs["P"])
        return e, None
    if method.startswith("S4") or method == "S0a":
        var = method[3:]
        m = models[{"1h": "1h", "noins": "noins"}.get(var, "full")]
        if var != "blind":
            theta, sig, _ = m.run(*ai_input(state, state["rec"])[:1], 0.0, ai_input(state, state["rec"])[1])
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
    if method in ("S5", "S1+w", "S0+w"):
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
    lead = lead_in(truth, wind, scale,
                   with_alt=any("S1t" in sp["methods"] or "S0t" in sp["methods"] for sp in specs),
                   with_rt=any("S1r" in sp["methods"] or "S0r" in sp["methods"] for sp in specs))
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
    # the pattern arm is always flown: it fixes the wind time of the (second) boundary crossing for both arms
    try:
        state = pattern_arm(spec["pattern"], spec["N_C"], spec["V_D"], truth, wind, copy.deepcopy(lead))
    except RuntimeError as e:                                              # the wind is too strong to get back to the boundary
        return [dict(base, case_id=case["id"], method="ERROR", error=str(e))]
    t_h, T_C = state["t_h"], state["T_C"]
    base.update(T_C=T_C, T_out=t_h - T_LEAD_END, D_out=state["D_out"], case_id=case["id"], wind_kind=case["kind"],
                wind_set=case.get("set", "dryden"), wind_day=case.get("day", ""), wind_start=info["wind_start"],
                intensity=case.get("intensity", ""),
                wind_seen=int(case["kind"] == "measured" and case["day"] in SEEN_DAYS.get(case["set"], ())))
    w_h = wind.mean(t_h - 5, t_h + 5)[:2]
    w_pat = series[int(T_LEAD_END * 10): int(t_h * 10), :2]
    base.update(wind_speed=float(np.linalg.norm(w_pat.mean(0))), wind_sigma=float(np.sqrt(w_pat.var(0).sum())),
                wind_blind_change=float(np.linalg.norm(wind.mean(t_h + 55, t_h + 65)[:2] - w_h)))

    def leg(method, state, obs):
        ekf, model = configure(method, state, obs, truth, wind, models)
        est = ekf.x.copy()
        tilt, yaw = att_error(ekf.R, state["q"].R)
        early = {}
        ev = est[IV] - state["q"].v[:2]
        res = blind_leg(state, ekf, wind, spec["V_D"], truth.psi_d, model, early=early)
        row = dict(base, method=method, sat_frac=state["sat_frac"], t_blind=round(state["t_h"], 2),   # wind time at which this arm goes blind
                  
                   err_w=float(np.linalg.norm(est[IW] - w_h)),
                   err_k=float(np.abs(est[IK] / truth.k - 1).mean()),
                   err_b=float(np.linalg.norm(est[IBM] - truth.sensors.ba[:2])),
                   err_tilt=tilt, err_yaw=yaw, err_v=float(np.linalg.norm(ev)), q_wind=float(ekf.q_wind))
        d_ = np.array([np.cos(truth.psi_d), np.sin(truth.psi_d)])
        for T_e in (10, 30, 60):                                           # position error grown since the boundary: along, across
            if T_e in early:
                row[f"ea{T_e}"], row[f"ec{T_e}"] = early[T_e]
        for T_e in (30, 60):                                               # change from the first 5 s of blind flight to the 5 s before T_e
            if f"win{T_e}" in early and "win5" in early:
                dw = (early[f"win{T_e}"] - early["win5"]).reshape(5, 2)
                for name, x in zip(("wt", "we", "vt", "ve", "ti"), dw):    # true wind, wind estimate, true velocity, velocity estimate, tilt
                    row[f"d{name}_a{T_e}"], row[f"d{name}_c{T_e}"] = float(x @ d_), float(x[1] * d_[0] - x[0] * d_[1])
        for hw, (L, tb, cens) in res.items():
            W = int(2 * hw)
            row[f"L{W}"], row[f"t{W}"], row[f"cens{W}"] = L, tb, cens
        rows.append(row)

    straight = [m for m in methods if m in ("S0", "S0t", "S0a", "S0+w", "S0r")]                  # never turn back: straight on to the boundary
    if straight:
        st0 = straight_arm(spec["V_D"], truth, wind, copy.deepcopy(lead), state["n_steps"], state["k_rec"])
        for m in straight:
            leg(m, st0, None)
    rest = [m for m in methods if m not in straight]
    if rest:
        obs = observer.solve(*state["obs_in"]) if "S2" in rest else None
        for m in rest:
            leg(m, state, obs)
    return rows


T_TRAIN_BLIND = max(ai_mod.CUTS)


def training_sample(seed):
    """One training flight in Dryden wind: the full procedure (or the straight arm), then blind flight on the
    baseline filter. Returns the raw sensor log (AI input) and the labels. The true wind is a label only."""
    rng = np.random.default_rng([977, seed])
    case = {"kind": "dryden", "mean": float(rng.uniform(0, 10)), "intensity": float(rng.uniform(0.5, 2.0)), "id": seed}
    series, _ = make_wind(rng, case)
    wind = Wind(series)
    truth = Truth(rng, 1.0)
    n_c = int(rng.choice([1, 2, 4]))
    pattern = str(rng.choice(PATTERNS))
    V_D = float(rng.choice([2.0, 5.0, 8.0, 11.0]))
    lead = lead_in(truth, wind, 1.0, T_lead=T_LEAD_TRAIN)
    try:
        state = pattern_arm(pattern, n_c, V_D, truth, wind, copy.deepcopy(lead))
    except RuntimeError:                                                   # the wind is too strong to get back to the boundary
        return None
    if rng.random() < 1 / 6:                                               # the no-pattern arm (S0a) is trained too
        state = straight_arm(V_D, truth, wind, lead, state["n_steps"], state["k_rec"])
    ekf, rec = state["ekf"].copy(), state["rec"]
    ekf.t = state["t_h"]
    blind_leg(state, ekf, wind, V_D, truth.psi_d, rec=rec, t_max=T_TRAIN_BLIND, stop=False)
    log, T_g = ai_input(state, rec)
    w_lab = np.array([wind.mean(state["t_h"] + c - 2, state["t_h"] + c + 2)[:2] for c in ai_mod.CUTS])
    return {"log": log, "n_pat": int(round(T_g * ai_mod.FS)), "w_lab": w_lab.astype(np.float32),
            "kb": np.concatenate([truth.k, truth.sensors.ba[:2]]).astype(np.float32),
            "mean": np.float32(case["mean"])}
