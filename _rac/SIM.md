# Flight simulation

Code: `sim/quad.py`. Test flight: `python scripts/fly_pattern.py` (120 s of flight takes about 3 s to compute).

## Vehicle

- 6 degrees of freedom: position, velocity, attitude (rotation matrix), angular rate.
- Forces: gravity, thrust of 4 rotors along the body vertical axis, quadratic drag in the body frame `F = -D2 |u| u` with `u` the air-relative velocity.
- Rotors: thrust responds with a first-order lag of 0.05 s, limited to 0 to 52.7 N per rotor (T-Motor table).
- Time step 10 ms (100 Hz) in the grid pipeline (4 ms and 10 ms give the same pattern-flight result).

Two values are ESTIMATES with no source: the moments of inertia (0.35, 0.35, 0.60 kg m²) and the rotor time constant. They affect how fast the attitude changes and have little effect on steady-state drag.

## Controller

A standard cascaded PID, only a tool for tracking the trajectory:

1. position error -> desired velocity;
2. velocity error (proportional + integral) + trajectory acceleration -> desired force; tilt limit 45°;
3. force direction + heading -> desired attitude -> desired angular rate (at most 220°/s);
4. angular-rate error -> moment -> forces of the 4 rotors.

All controller gains are design choices. With GNSS the outer loops use the true state; in blind flight they use the position and velocity of the navigation filter, so the vehicle really drifts off its intended line.

## Pattern flight without knowing the wind in advance (120 s, first 5 s dropped)

The wind is random and the vehicle does not know it when the pattern flight starts, so the command must be THE SAME for every wind day:
the speed setpoint sweeps 2 -> 14 m/s, velocity tracking only (no pull back to a position). On the upwind part the vehicle hits the 45° tilt limit
and slows down by itself; on the downwind part it flies the full speed setpoint.

| Background wind | Speed setpoint | Ground speed achieved | Airspeed achieved | Max tilt | Time at the tilt limit | Width of the flight area | Max rotor |
|---|---|---|---|---|---|---|---|
| 0 m/s | 2–14 m/s | 2.2–12.5 | 2.2–12.5 | 37° | 0 % | 187 m | 46 % |
| 2 m/s | 2–14 | 1.9–12.8 | 0.0–14.1 | 44° | 0 % | 187 m | 51 % |
| 5 m/s | 2–14 | 1.4–13.1 | 1.1–14.7 | 45° | 6 % | 182 m | 52 % |
| 8 m/s | 2–14 | 1.1–13.2 | 3.7–15.0 | 45° | 10 % | 182 m | 54 % |

Theoretical L* [m] (W = 100 m) computed on the trajectory actually flown, compared with the pattern planned with the wind known in advance (OBSERVER.md section 4c):

| Background wind | How the pattern is planned | Blind flight 2 m/s | 5 | 8 | 11 | 14 |
|---|---|---|---|---|---|---|
| 0 m/s | wind unknown | 100 | 277 | 451 | 573 | 635 |
| 0 m/s | wind known in advance | 100 | 277 | 459 | 602 | 685 |
| 2 m/s | wind unknown | 98 | 268 | 441 | 562 | – |
| 2 m/s | wind known in advance | 98 | 269 | 441 | 569 | – |
| 5 m/s | wind unknown | 98 | 262 | 429 | – | – |
| 5 m/s | wind known in advance | 96 | 263 | 414 | – | – |
| 8 m/s | wind unknown | 98 | 259 | – | – | – |
| 8 m/s | wind known in advance | 100 | 260 | – | – | – |

Conclusion: the wind does not need to be known to plan the pattern; the results are nearly equal. With no wind the vehicle only reaches 12.5 of the 14 m/s
setpoint (the velocity-tracking controller lags and has no drag feed-forward yet), so the 11 and 14 m/s columns are 5–7 % lower.

## Not yet available

Sensors with errors, the EKF, the observer, real wind, the GNSS-loss phase and the blind flight.

## Full pipeline (sim/flight.py)

One flight = 20 s straight cruise with GNSS, the pattern (or straight flight for the no-pattern method S0), hand-over, then one blind leg per method. Every method branches from the same state at hand-over, so the blind legs share the wind, the true vehicle and the sensor-noise stream.

**Sensors (sim/nav.py), all values design choices scaled by the sensor-error factor (1, 0.1, 0.01):** accelerometer bias 0.10 m/s² (1σ, per flight) and noise 0.10 m/s² per 50 Hz sample; attitude estimate = true attitude with a constant error of 0.5° tilt and 1° heading (1σ, per flight); GNSS velocity noise 0.05 m/s; GNSS position error 1.5 m correlated over 60 s plus 0.5 m white. The true drag coefficient differs from the nominal one by up to ±15 % per axis.

**Navigation filter:** a reduced EKF written for this study and modelled on the structure of PX4 EKF2 (inertial prediction, GNSS fusion, wind states, accelerometer-bias states, multirotor drag fusion). Simplifications: horizontal channel only, attitude taken from a separate estimator with the error above, no innovation gates. It is NOT the PX4 code.

**Wind:** a time series at 10 Hz, either Dryden (MIL-F-8785C low-altitude, horizontal components) or measured. It is a function of time only; spatial structure along the path is not modelled. Hand-over happens at the same wind time for every pattern duration.

**Blind leg:** ends when the true position error exceeds 100 m or after 240 s. The blind distance for W = 100 m and W = 200 m is the along-track distance flown when the error first exceeds 50 m and 100 m. Flights still inside at 240 s are marked as censored.
