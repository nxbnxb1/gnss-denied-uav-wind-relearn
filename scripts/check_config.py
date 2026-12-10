"""Consistency check of the airframe file config/uav_solo.toml (3DR Solo). Standard library only (Python >= 3.11)."""
import math
import os
import pathlib
import sys
import tomllib

name = os.environ.get("UAV_CONFIG") or "uav_solo"
cfg = tomllib.loads((pathlib.Path(__file__).parent.parent / "config" / f"{name}.toml").read_text())
g, rho = cfg["constants"]["g"], cfg["constants"]["rho"]
m = cfg["airframe"]["mass"]
dr, fl, rot, ek = cfg["drag"], cfg["flight"], cfg["rotor"], cfg["ekf3"]
ok = True


def check(name, cond, detail):
    global ok
    ok &= bool(cond)
    print(f"{'PASS' if cond else 'FAIL'} {name}: {detail}")


def drag(v):
    return 0.5 * rho * dr["body_CdA"] * v * v + dr["rotor_k"] * v


def tilt(v):
    return math.degrees(math.atan(drag(v) / (m * g)))


# the drag model must give back the wind-tunnel trim point it was derived from (NASA: pitch -6 deg at q = 0.48 lb/ft^2)
v_trim = math.sqrt(2 * 22.98 / rho)
check("trim tilt at the NASA point (6.1 m/s) is 6 deg", abs(tilt(v_trim) - 6.0) < 0.2, f"{tilt(v_trim):.2f} deg at {v_trim:.2f} m/s")
a, b, c = 0.5 * rho * dr["body_CdA"], dr["rotor_k"], -m * g * math.tan(math.radians(fl["tilt_max_deg"]))
v_lim = (-b + math.sqrt(b * b - 4 * a * c)) / (2 * a)
check("airspeed at the tilt limit agrees with the speed the autopilot is allowed to command (LOIT_SPEED_MS)",
      fl["loiter_speed_mps"] <= v_lim <= fl["loiter_speed_mps"] + 3, f"{v_lim:.1f} m/s at {fl['tilt_max_deg']} deg versus {fl['loiter_speed_mps']} m/s")
check("fastest pattern speed inside the wind-tunnel range", fl["pattern_speed_max_mps"] <= dr["measured_airspeed_max_mps"],
      f"{fl['pattern_speed_max_mps']} <= {dr['measured_airspeed_max_mps']} m/s")
twr = 4 * rot["thrust_max_N"] / (m * g)
check("thrust-to-weight ratio >= 1.5", twr >= 1.5, f"{twr:.2f} (hover command {1 / twr:.2f})")
lift = twr * m * g * math.cos(math.radians(fl["tilt_max_deg"]))
check("weight can be carried at the tilt limit", lift > m * g, f"{lift / (m * g):.2f} x weight available")
check("rotor layout matches the measured rotor-to-rotor distance (NASA 0.292 m)",
      abs(2 * cfg["airframe"]["rotor_x"] - 0.292) < 0.01 and abs(2 * cfg["airframe"]["rotor_y"] - 0.292) < 0.01,
      f"{2 * cfg['airframe']['rotor_x']:.3f} x {2 * cfg['airframe']['rotor_y']:.3f} m")
sig = cfg["gnss"]["cep_m"] / math.sqrt(2 * math.log(2))
tot = math.hypot(cfg["gnss"]["corr_m"], cfg["gnss"]["white_m"])
check("simulated GNSS position error not larger than the data-sheet CEP", tot <= sig, f"{tot:.2f} m per axis versus {sig:.2f} m")
print(f"EK3 drag parameters for this vehicle: EK3_DRAG_BCOEF_X = {m / dr['body_CdA']:.1f} kg/m^2, EK3_DRAG_MCOEF = {dr['rotor_k'] / m:.3f} 1/s")
rt = math.sqrt(ek["step_s"])
print(f"EK3 process noise per sqrt(second): attitude {ek['GYRO_P_NSE'] * rt:.2e} rad, velocity {ek['ACC_P_NSE'] * rt:.3f} m/s, wind {ek['WIND_P_NSE'] * rt:.3f} m/s")
for v in (2, 5, 8, 11):
    print(f"  {v:>2} m/s airspeed: drag {drag(v):.2f} N, tilt {tilt(v):.1f} deg, rotor part {100 * dr['rotor_k'] * v / drag(v):.0f} %")

# pattern geometry (kinematic reference only, no flight): every pattern, cycle count and blind speed must be feasible
import pathlib  # noqa: E402

import numpy as np  # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from sim import flight  # noqa: E402

print("\npattern  cycles  V_blind  time [s]  D_out [m]  speed min..max [m/s]  max turn accel [m/s^2]  size along x across [m]")
t_max = 0.0
for pat in flight.PATTERNS:
    for n_c in (1, 2, 4):
        for v_d in flight.V_BLIND:
            for t_app in flight.T_APPS:
                p, v, a, yaw, k_pat, k_app, D, T_C = flight._mission(pat, n_c, v_d, t_app)
                x_cross = np.argmax((p[k_app:, 0] >= 0.0)) + k_app                 # step of the second boundary crossing
                t_max = max(t_max, x_cross * flight.DT)
                if t_app != 30.0:
                    continue
                vp, pp = v[k_pat:k_app], p[k_pat:k_app]
                sp = np.linalg.norm(vp, axis=1)
                chi = np.unwrap(np.arctan2(vp[:, 1], vp[:, 0]))
                lat = np.abs(np.gradient(chi, flight.DT)) * sp
                if v_d == 8.0:
                    print(f"{pat:7s}  {n_c:6d}  {v_d:7.0f}  {T_C:8.1f}  {D:9.0f}  {sp.min():5.1f} .. {sp.max():4.1f}"
                          f"         {lat.max():6.2f}               {np.ptp(pp[:, 0]):5.0f} x {np.ptp(pp[:, 1]):4.0f}")
                check(f"{pat} x{n_c} at {v_d:.0f} m/s: speed within {flight.V_LO:.0f}..{flight.V_HI:.0f} m/s after the first 10 s, turn within the limit",
                      sp[1000:].min() > flight.V_LO - 0.05 and sp.max() < max(flight.V_HI, flight.V_LEAD) + 0.05 and lat.max() <= flight.A_TURN + 0.05,
                      f"{sp[1000:].min():.2f}..{sp.max():.2f} m/s, {lat.max():.2f} m/s^2")
check("longest time between the two boundary crossings (no wind) is covered by the wind series", t_max <= flight.T_GNSS_MAX,
      f"{t_max:.0f} s of {flight.T_GNSS_MAX:.0f} s")

print("RESULT:", "all passed" if ok else "some checks failed")
sys.exit(0 if ok else 1)
