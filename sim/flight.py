"""One simulated flight: GNSS phase (cruise, loss, way out, pattern, run-up), then one blind leg per method.

Causal controls built in here:
  - every method of a flight branches from the SAME state at the boundary (copies), so the blind legs see the
    same wind, the same true vehicle and the same sensor-noise stream; only the filter settings differ;
  - the straight arm (never turns back) crosses its boundary at the same wind time as the pattern arm;
  - the AI module tunes the filter's process noise and, without GNSS, gives the filter a wind step; it never sees
    the true wind or the true position, and only data up to the current time (oracle methods are marked as such);
  - from the moment the AI is switched on, the filter it works on (and the "d" filter) also estimates the drag scale.
"""
import copy
import functools

import numpy as np

from . import ai as ai_mod
from . import quad
from .nav import EKF, IBM, IK, IP, IV, IW, K_NOM, N, Sensors, att_error
from .wind import Wind, dryden

DT = 0.01                    # s, truth and control step
ALT = 50.0                   # m
V_LEAD = 8.0                 # m/s, speed of the normal mission before anything else
T_LEAD = 62.5                # s, lead-in: 500 m of straight flight with GNSS up to the boundary, once per wind case
T_LEAD_END = 70.0            # s, wind time at which the lead-in ends = first boundary crossing (same for every flight of a case)
T_DET = 5.0                  # s, blind flight into the denied zone before the loss is acted on (design, fixed by the
                             # study plan of 2026-12-10; the ArduPilot failsafe parameters were not used to set it)
D_OUT_MIN = 200.0            # m, shortest distance flown back out of the denied zone before the pattern starts
T_APPS = (30.0, 60.0, 120.0)  # s, run-up: shortest straight flight at the entry speed before the second crossing (grid)
MARGIN = 30.0                # m, the pattern and the turn towards the boundary stay at least this far outside
A_RUN = 1.5                  # m/s^2, speed change
A_TURN = 2.0                 # m/s^2, centripetal acceleration in turns
YAW_RATE_MAX = 0.5           # rad/s, course change outside the sweep pattern
T_LATE = 300.0               # s, longest delay accepted for a vehicle that the wind holds back on the approach
T_GNSS_MAX = 950.0           # s, longest time between the two boundary crossings that the wind series must cover
T_BLIND = 1200.0             # s, technical end of the simulation only; a blind leg ends when the position error
                             # exceeds the widest corridor
T_TAIL = 10.0                # s, wind kept after the last blind time
HALF_W = (50.0, 100.0)       # m, half corridor widths (W = 100 m and 200 m)
V_LO, V_HI, SWEEP_PERIOD = 2.0, quad.CFG["flight"]["pattern_speed_max_mps"], 20.0   # period of the speed change [s] (design)
LAP_TIME = 60.0              # s, time of one circle lap at the mean pattern speed (design: sets the radius so that the
                             # turn stays within A_TURN at V_HI)
T_LEG = 20.0                 # s, one leg (turn included) of the out-and-back pattern = one speed period, so that the
                             # way out and the way back have the same length (design)
V_BLIND = (2.0, 5.0, 8.0, V_HI)   # m/s, blind speeds of the grid; the proposed procedure flies blind at V_HI
# methods: letter of the study plan -> what flies
#   S0   A  straight on, default filter (the BASELINE of every comparison)
#   S0a  B  straight on, AI filter: drag scale estimated, noise tuned and wind step given by the AI (fine-tuned in flight)
#   S1   C  pattern, default filter
#   S1a  D  pattern, AI filter as in B;  E = D at V_HI
#   S0d, S1d   default filter that also estimates the drag scale, no AI (shows what the drag estimate alone gives)
#   S0n, S1n   as S0a, S1a without the fine-tuning in flight (shows what the fine-tuning adds)
#   S0+w, S1+w ORACLE: default filter that is given the true wind at every step (reference, not a competitor)
STRAIGHT = ("S0", "S0a", "S0n", "S0d", "S0+w")
K_SIGMA = 0.10               # standard deviation given to the drag scale when its estimation is switched on (design; the
                             # airframe file states that the true drag is within 15 % of the model)
AI_METHODS = ("S0a", "S1a", "S0n", "S1n")


def nav_acc_bias():
    from . import nav
    return nav.ACC_BIAS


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
def _mission(pattern, n_cycles, V_D, T_app=30.0):
    """Reference of the pattern arm in the frame where the entry course is 0 and the boundary is the line x = 0:
    fly T_DET into the denied zone (loss noticed), turn back, fly out to x = -D_OUT, fly the pattern, return to
    the ORIGINAL mission track (the line y = 0), reach the entry speed and cross the boundary on that track, at the
    point of the first crossing. D_OUT is the smallest distance (steps of 50 m from D_OUT_MIN) that keeps the whole
    pattern and the return to the track outside the denied zone and leaves at least T_app of straight flight on
    the track at the entry speed before the boundary. Returns positions, velocities, accelerations, yaw (per DT),
    the steps at which the pattern and the approach start, D_OUT and the pattern duration."""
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
        if x_max < -MARGIN and n_ok * DT >= T_app and r.pos[0] >= 60.0:
            p, v, yaw = np.array(r.p), np.array(r.v), np.array(r.yaw)
            return p, v, np.gradient(v, DT, axis=0), yaw, k_pat, k_app, D, T_C
        D += 50.0
        if D > 3000:
            raise RuntimeError(f"no feasible mission for {pattern} {n_cycles} {V_D} {T_app}")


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

    def __init__(self, rng, scale=1.0):
        rel = quad.CFG["drag"]["truth_vs_model_rel"]
        self.k = K_NOM * (1 + rng.uniform(-rel, rel, 2))                   # true drag / nominal drag, body x and y
        self.d2 = np.array([self.k[0], self.k[1], 1.0])
        self.psi0 = rng.uniform(0, 2 * np.pi)
        self.psi_d = rng.uniform(0, 2 * np.pi)
        self.sensors = Sensors(np.random.default_rng(rng.integers(2 ** 31)), scale)
        self.seed = int(rng.integers(2 ** 31))                             # for the AI module's own random stream


def _advance(st, ref, wind, t0, boundary=None, k_rec=None, k_stop=None):
    """Fly a reference from wind time t0. Updates st in place and returns the number of steps flown.
    ref = (p or None, v, a, yaw) per DT; with positions the vehicle holds the reference path, otherwise it tracks
    the velocity only.
    boundary = (point, unit vector of the entry course): GNSS exists only where the TRUE position is on the near
    side of the boundary; without GNSS the vehicle steers on the default filter's own position and velocity.
    Three filters run side by side: the default one ("ekf"), the one the AI works on ("ai") and the default one with
    drag-scale estimation ("kd"); they are identical until the AI is switched on. From then on "ai" and "kd" estimate
    the drag scale. That happens at step k_rec, or, with k_rec = "gnss", at the first GNSS fix after an
    outage (the loss has been noticed and the vehicle is back in the GNSS zone).
    k_stop: from this step on, stop at the first 0.2 s tick at which the vehicle is across the boundary."""
    p_ref, v_ref, a_ref, psi_ref = ref
    q, c, sensors = st["q"], st["c"], st["sensors"]
    main, aif, kd, tuner = st["ekf"], st["ai"], st["kd"], st.get("tuner")
    filters = (main, aif, kd)
    c.hold_xy = p_ref is not None
    p0 = q.p[:2].copy()
    p_sp, v_sp, a_sp = np.array([0, 0, -ALT]), np.zeros(3), np.zeros(3)
    acc = np.zeros(3); gyr = np.zeros(3)
    lost, gnss, n_sat, k_first = False, True, 0, None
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
            if tuner is not None:
                tuner.imu(a_m, w_m)
            if k % 10 == 9:                                                # 10 Hz drag and heading fusion
                z_mag = sensors.mag(q.R)
                for f in filters:
                    f.update_drag(a_m[:2])
                    f.update_mag(z_mag)
                if tuner is not None:
                    tuner.drag_mag(aif, z_mag)
            if k % 20 == 19 and "path" in st:                              # figures only: true and estimated position
                st["path"].append((q.p[0], q.p[1], main.x[6], main.x[7], float(gnss)))
            if k % 20 == 19:                                               # 5 Hz tick: GNSS if there is any
                across = boundary is not None and (q.p[:2] - boundary[0]) @ boundary[1] >= 0.0
                if across:
                    z_baro = sensors.baro(q.p)
                    for f in filters:
                        f.update_baro(z_baro)                              # height without GNSS
                    if tuner is not None:
                        tuner.tick(aif, 1, None, None, z_baro, q.p, wind(t0 + k * DT))
                    if k_stop is not None and k >= k_stop:
                        break
                else:
                    pg, vg = sensors.gnss(q.p, q.v)
                    for f in filters:
                        f.update_gnss(pg, vg)
                    if tuner is None and (k_rec == "gnss" and lost or k_rec not in (None, "gnss") and k >= k_rec):
                        ik = np.arange(N)[IK]
                        for f in (aif, kd):                                # the drag scale becomes an estimated state
                            f.P[ik, ik] = K_SIGMA ** 2
                        tuner, k_first = ai_mod.Tuner(st["net"], aif, sensors.sig_baro, st["seed"]), k   # AI switched on
                    elif tuner is not None:
                        tuner.tick(aif, 0, pg, vg, None, q.p, wind(t0 + k * DT))
    else:
        if k_stop is not None:
            raise RuntimeError("the vehicle did not reach the boundary")
    if tuner is not None:
        st.update(sat_frac=float(n_sat / (k + 1)), tuner=tuner, k_rec=k_first if k_first is not None else st.get("k_rec"))
    return k + 1


def lead_in(truth, wind, scale=1.0, T_lead=T_LEAD, net=None):
    """Normal mission before anything else: straight flight with GNSS up to the boundary at V_LEAD, ending at wind
    time T_LEAD_END. It depends only on the wind case, so it is flown ONCE per wind case; every pattern, cycle
    count, entry speed and method starts from a copy of its end state (vehicle, sensors, filters)."""
    sensors = copy.deepcopy(truth.sensors)
    v0 = V_LEAD * np.array([np.cos(truth.psi_d), np.sin(truth.psi_d)])
    q = quad.Quad([0, 0, -ALT], [*v0, 0.0], truth.psi_d, truth.d2)
    pg, vg = sensors.gnss(q.p, q.v)
    R0 = sensors.initial_attitude(q.R)
    st = {"q": q, "c": quad.Controller(hold_xy=False), "sensors": sensors, "ekf": EKF(pg, vg, R0, scale),
          "ai": EKF(pg, vg, R0, scale), "kd": EKF(pg, vg, R0, scale), "net": net, "seed": truth.seed, "t": T_LEAD_END - T_lead}
    n = int(round(T_lead / DT))
    _advance(st, (None, np.tile(v0, (n, 1)), np.zeros((n, 2)), np.full(n, truth.psi_d)), wind, st["t"])
    st["t"] = T_LEAD_END
    return st


def _branch(st):
    """Copy of a flight state; the network itself is shared (it is never changed in place)."""
    net = st.pop("net")
    try:
        new = copy.deepcopy(st)
    finally:
        st["net"] = net
    new["net"] = net
    return new


def pattern_arm(pattern, n_cycles, V_D, T_app, truth, wind, st):
    """The proposed procedure from the first boundary crossing (end of the lead-in) to the second one: into the
    denied zone, loss noticed, back out, pattern, run-up. st: state from lead_in (modified in place)."""
    p, v, a, yaw, k_pat, k_app, D_out, T_C = _mission(pattern, n_cycles, V_D, T_app)
    psi_d = truth.psi_d
    d = np.array([np.cos(psi_d), np.sin(psi_d)])
    ref = (_rot(p, psi_d), _rot(v, psi_d), _rot(a, psi_d), yaw + psi_d)
    n = _advance(st, ref, wind, st["t"], boundary=(st["q"].p[:2].copy(), d), k_rec="gnss", k_stop=k_app)
    st.update(t_h=st["t"] + n * DT, n_steps=n, D_out=D_out, T_C=T_C)
    return st


def straight_arm(V_D, truth, wind, st, n_steps, k_rec):
    """The vehicle that never turns back: straight on with GNSS for exactly the time the pattern arm needs, so
    that both cross their boundary at the same wind time. Its AI is switched on at the same moment as the other arm's."""
    _advance(st, straight_reference(n_steps * DT, V_D, truth.psi_d), wind, st["t"], k_rec=k_rec)
    st.update(t_h=st["t"] + n_steps * DT)
    return st


def blind_leg(state, ekf, wind, V_D, psi_d, tuner=None, t_max=T_BLIND, stop=True, early=None, path=None):
    """Fly straight without GNSS, steering on the filter's own position. Returns distances and times at which the
    true position error first exceeds each half corridor width (censored at t_max).
    tuner: the AI module that keeps tuning (or only recording for) this filter."""
    q, c, sensors = copy.deepcopy(state["q"]), copy.deepcopy(state["c"]), copy.deepcopy(state["sensors"])
    c.hold_xy = True
    d = np.array([np.cos(psi_d), np.sin(psi_d)])
    p0_est, p0_true = ekf.x[IP].copy(), q.p[:2].copy()
    win = np.zeros(10)
    p_sp, v_sp, a_sp = np.array([0, 0, -ALT]), np.array([V_D * d[0], V_D * d[1], 0.0]), np.zeros(3)
    acc = np.zeros(3); gyr = np.zeros(3)
    out = {}
    t_h = state["t_h"]
    n = int(round(t_max / DT))
    for k in range(n):
        tb = k * DT
        p_sp[:2] = p0_est + V_D * tb * d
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
            if tuner is not None:
                tuner.imu(a_m, w_m)
            if k % 20 == 19:
                z_baro = sensors.baro(q.p)
                ekf.update_baro(z_baro)                                    # height without GNSS
                if path is not None:                                       # figures only
                    path.append((q.p[0], q.p[1], ekf.x[6], ekf.x[7], w_now[0], w_now[1], ekf.x[15], ekf.x[16]))
            if k % 10 == 9:
                z_mag = sensors.mag(q.R)
                ekf.update_drag(a_m[:2])
                ekf.update_mag(z_mag)
                if tuner is not None:
                    tuner.drag_mag(ekf, z_mag)
                    if k % 20 == 19:
                        tuner.tick(ekf, 2, None, None, z_baro, q.p, w_now)
                e = ekf.x[IP] - q.p[:2]
                err = np.sqrt(e @ e)
                if early is not None and (k + 1) in (1000, 3000, 6000):   # diagnostics: error growth since the boundary
                    de = e - (p0_est - p0_true)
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


def configure(method, state, wind):
    """Filter and AI module a method starts the blind leg with (see the list of methods at the top).
    Returns (filter, tuner or None, fine-tuning report)."""
    if method in AI_METHODS:
        e = state["ai"].copy()
        e.t = state["t_h"]
        tuner = state["tuner"].fork()
        rep = {}
        if method in ("S0a", "S1a") and tuner.net is not None:
            if "ft" not in state:                                          # once per arm: the same fine-tuned network
                rep = tuner.finetune()
                state["ft"] = (tuner.net, rep)
            tuner.net, rep = state["ft"]
        return e, tuner, rep
    e = state["kd" if method in ("S0d", "S1d") else "ekf"].copy()
    e.t = state["t_h"]                                                     # filter clock = wind time from here on
    if method in ("S0+w", "S1+w"):
        e.wind_truth = wind                                                # ORACLE: true wind at every step
    elif method not in ("S0", "S1", "S0d", "S1d"):
        raise ValueError(method)
    return e, None, {}


def run_case(specs, measured=None, net=None):
    """All flights of ONE wind case. The 500 m lead-in is flown once; every flight starts from a copy of its end
    state. spec: dict with flight_id, case (wind case dict with 'id'), pattern, N_C (completed pattern cycles),
    V_D, T_app, methods. Returns a list of result rows (one per flight and method)."""
    case = specs[0]["case"]
    assert all(sp["case"]["id"] == case["id"] for sp in specs)
    rng = np.random.default_rng([20261206, case["id"]])                   # same draws for every cell of a wind case
    series, info = make_wind(rng, case, measured)
    if series is None:
        return []
    wind = Wind(series)
    truth = Truth(rng)
    lead = lead_in(truth, wind, net=net)
    rows = []
    for spec in specs:
        rows += _one_flight(spec, case, info, series, wind, truth, lead)
    return rows


def run_flight(spec, measured=None, net=None):
    return run_case([spec], measured, net)


def _one_flight(spec, case, info, series, wind, truth, lead):
    methods = spec["methods"]
    rows = []
    base = {k: spec[k] for k in ("flight_id", "pattern", "N_C", "V_D", "T_app")}
    # the pattern arm is always flown: it fixes the wind time of the (second) boundary crossing for both arms
    try:
        state = pattern_arm(spec["pattern"], spec["N_C"], spec["V_D"], spec["T_app"], truth, wind, _branch(lead))
    except RuntimeError as e:                                              # the wind is too strong to get back to the boundary
        return [dict(base, case_id=case["id"], method="ERROR", error=str(e))]
    t_h, T_C = state["t_h"], state["T_C"]
    base.update(T_C=T_C, T_out=t_h - T_LEAD_END, D_out=state["D_out"], case_id=case["id"], wind_kind=case["kind"],
                wind_set=case.get("set", "dryden"), wind_day=case.get("day", ""), wind_start=info["wind_start"])
    w_h = wind.mean(t_h - 5, t_h + 5)[:2]
    w_pat = series[int(T_LEAD_END * 10): int(t_h * 10), :2]
    base.update(wind_speed=float(np.linalg.norm(w_pat.mean(0))), wind_sigma=float(np.sqrt(w_pat.var(0).sum())),
                wind_blind_change=float(np.linalg.norm(wind.mean(t_h + 55, t_h + 65)[:2] - w_h)))

    def leg(method, state):
        ekf, tuner, rep = configure(method, state, wind)
        est = ekf.x.copy()
        tilt, yaw = att_error(ekf.R, state["q"].R)
        early = {}
        ev = est[IV] - state["q"].v[:2]
        res = blind_leg(state, ekf, wind, spec["V_D"], truth.psi_d, tuner, early=early)
        row = dict(base, method=method, sat_frac=state["sat_frac"], t_blind=round(state["t_h"], 2),
                   err_w=float(np.linalg.norm(est[IW] - w_h)),
                   err_k=float(np.abs(est[IK] / truth.k - 1).mean()),
                   err_b=float(np.linalg.norm(est[IBM] - truth.sensors.ba[:2])),
                   err_tilt=tilt, err_yaw=yaw, err_v=float(np.linalg.norm(ev)), **rep)
        if tuner is not None:                                              # what the AI set: at the boundary, and on average in blind flight
            m_b = np.array(tuner.rec["m"][len(state["tuner"].rec["m"]):] or [tuner.m])
            for j, name in enumerate(("att", "vel", "wind")):
                row[f"f_{name}_0"], row[f"f_{name}_blind"] = float(np.exp(state["tuner"].m[j])), float(np.exp(m_b[:, j].mean()))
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

    straight = [m for m in methods if m in STRAIGHT]                       # never turn back: straight on to the boundary
    if straight:
        st0 = straight_arm(spec["V_D"], truth, wind, _branch(lead), state["n_steps"], state["k_rec"])
        for m in straight:
            leg(m, st0)
    for m in methods:
        if m not in straight:
            leg(m, state)
    return rows


def training_sample(seed, net=None, t_blind=ai_mod.TRAIN_BLIND):
    """One training flight in Dryden wind (never measured wind): the full procedure, or the straight arm, then
    blind flight for t_blind seconds. Returns the record of the AI module (sensor data from the moment the AI is
    switched on, true position as the label) and the number of ticks before GNSS is gone.
    With net = None the default filter flies the blind part and the AI only records."""
    rng = np.random.default_rng([977, seed])
    # mean wind 0-7 m/s and intensity 0.3-1.5 (design): gust standard deviation up to about 1.7 m/s per axis, the range
    # of the measured sets (docs/results/wind_cases_2026-12-10.md); wind statistics only, no flight result was used
    case = {"kind": "dryden", "mean": float(rng.uniform(0, 7)), "intensity": float(rng.uniform(0.3, 1.5)), "id": seed}
    series, _ = make_wind(rng, case)
    wind = Wind(series)
    truth = Truth(rng)
    n_c = int(rng.choice([1, 2, 4]))
    pattern = str(rng.choice(PATTERNS))
    V_D = float(rng.choice(V_BLIND))
    T_app = float(rng.choice(T_APPS))
    straight = rng.random() < 0.25                                         # the vehicle that never turns back is trained too
    lead = lead_in(truth, wind, net=net)
    try:
        state = pattern_arm(pattern, n_c, V_D, T_app, truth, wind, _branch(lead))
    except RuntimeError:                                                   # the wind is too strong to get back to the boundary
        return None
    if straight:
        state = straight_arm(V_D, truth, wind, lead, state["n_steps"], state["k_rec"])
    ekf, tuner = state["ai"].copy(), state["tuner"].fork()
    ekf.t = state["t_h"]
    n_g = tuner.n
    blind_leg(state, ekf, wind, V_D, truth.psi_d, tuner, t_max=t_blind, stop=False)
    rec = tuner.record()
    rec.update(n_g=n_g, seed=seed, straight=int(straight), V_D=V_D, pattern=pattern, N_C=n_c, T_app=T_app)
    return rec
