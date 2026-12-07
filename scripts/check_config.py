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
print("RESULT:", "all passed" if ok else "some checks failed")
sys.exit(0 if ok else 1)
