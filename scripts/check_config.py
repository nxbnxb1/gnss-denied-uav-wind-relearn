"""Consistency check of the airframe file config/<UAV_CONFIG>.toml (default uav_small). Standard library only (Python >= 3.11)."""
import math
import os
import pathlib
import sys
import tomllib

name = os.environ.get("UAV_CONFIG") or "uav_small"
cfg = tomllib.loads((pathlib.Path(__file__).parent.parent / "config" / f"{name}.toml").read_text())
g = cfg["constants"]["g"]
m = cfg["airframe"]["mass"]
rot = cfg["rotor"]
ok = True


def check(name, cond, detail):
    global ok
    ok &= bool(cond)
    print(f"{'PASS' if cond else 'FAIL'} {name}: {detail}")


if "throttle" not in rot:
    # airframe without a rotor table (estimated rotor limits): only the checks that need no table
    D = cfg["drag"]["D"]
    lo, hi = cfg["flight"]["calibrated_airspeed_mps"]
    check("drag exponent is 1 (linear) with D given", cfg["drag"]["exponent"] == 1 and len(D) == 3, f"D = {D} N s/m")
    twr = 4 * rot["thrust_gf"][-1] * 1e-3 * g / (m * g)
    hover = 1 / twr
    check("thrust-to-weight ratio >= 1.5", twr >= 1.5, f"{twr:.2f}; hover command {hover:.2f} (airframe file of the vehicle: 0.61)")
    tilt = math.degrees(math.atan(D[0] * hi / (m * g)))
    check(f"equilibrium tilt angle at {hi:.0f} m/s airspeed (end of the calibrated range) below the limit",
          tilt < cfg["flight"]["tilt_max_deg"], f"{tilt:.1f} deg")
    v_lim = m * g * math.tan(math.radians(cfg["flight"]["tilt_max_deg"])) / D[0]
    print(f"Airspeed at the bank limit of {cfg['flight']['tilt_max_deg']} deg with the linear drag model: {v_lim:.1f} m/s (extrapolated above {hi} m/s)")
    print(f"Drag over mass: {D[0] / m:.3f} 1/s; drag was calibrated only at {lo}-{hi} m/s, outside is extrapolation.")
    print(f"Linear-drag time constant m/D: {m / D[0]:.1f} s")
    print("RESULT:", "all passed" if ok else "some checks failed")
    sys.exit(0 if ok else 1)

n = len(rot["throttle"])
check("rotor table columns have equal length", all(len(rot[k]) == n for k in ("thrust_gf", "torque_Nm", "rpm")), f"{n} rows")
for k in ("throttle", "thrust_gf", "torque_Nm", "rpm"):
    check(f"{k} increasing", all(a < b for a, b in zip(rot[k], rot[k][1:])), "")

thrust_N = [t * 1e-3 * g for t in rot["thrust_gf"]]
hover = m * g / 4
check("hover thrust inside the table", thrust_N[0] <= hover <= thrust_N[-1], f"{hover:.2f} N per rotor")
i = next(j for j, t in enumerate(thrust_N) if t >= hover)
f = (hover - thrust_N[i - 1]) / (thrust_N[i] - thrust_N[i - 1])
u_hover = rot["throttle"][i - 1] + f * (rot["throttle"][i] - rot["throttle"][i - 1])
check("hover throttle plausible (40-65 %)", 0.40 <= u_hover <= 0.65, f"{100 * u_hover:.1f} %")
twr = 4 * thrust_N[-1] / (m * g)
check("thrust-to-weight ratio >= 2", twr >= 2, f"{twr:.2f}")

# kT = T / w^2 must be nearly constant if the table is consistent
kT = [t / (r * math.pi / 30) ** 2 for t, r in zip(thrust_N, rot["rpm"])]
spread = (max(kT) - min(kT)) / (sum(kT) / n)
check("T / w^2 nearly constant (spread < 15 %)", spread < 0.15, f"spread {100 * spread:.1f} %")

D2 = cfg["drag"]["D2"]
D1 = cfg["drag"]["D1_linear_fit"]
tilt_max = cfg["flight"]["tilt_max_deg"]
for v in (5.0, 7.0, 10.0):
    tilt = math.degrees(math.atan(D2[0] * v * v / (m * g)))
    check(f"equilibrium tilt angle in {v:.0f} m/s wind below the limit", tilt < tilt_max, f"{tilt:.1f} deg")
# the two drag fits must give similar forces at the calibration speed 7 m/s (CB Table III)
for ax, name in enumerate("xyz"):
    fq, fl = D2[ax] * 49, D1[ax] * 7
    rel = abs(fq - fl) / fq
    check(f"{name}-axis drag: quadratic and linear fits close at 7 m/s (< 30 %)", rel < 0.30, f"{fq:.1f} N versus {fl:.1f} N")

v_lim = math.sqrt(m * g * math.tan(math.radians(tilt_max)) / D2[0])
print(f"Maximum airspeed at which position can be held ({tilt_max} deg tilt, x axis): {v_lim:.1f} m/s")
print("  Note: drag was calibrated only at 6.13-8.49 m/s (CB Table III); outside that range it is extrapolation.")
sig = cfg["gnss"]["cep_m"] / math.sqrt(2 * math.log(2))
print(f"GNSS: standard deviation per axis {sig:.2f} m from CEP {cfg['gnss']['cep_m']} m")
print(f"Linear-drag time constant m/D1: {m / D1[0]:.1f} s (x axis)")
print("RESULT:", "all passed" if ok else "some checks failed")
sys.exit(0 if ok else 1)
