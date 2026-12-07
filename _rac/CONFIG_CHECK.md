# UAV configuration check

Date 2026-12-06. The configuration in `config/uav.toml` uses **values with published sources** (the SK8 airframe of Chen & Bai, the Pixhawk 4 sensor set).

## Checked by calculation (`scripts/check_config.py`)

| Item | Result |
|---|---|
| Hover thrust per rotor | 19.39 N, inside the rotor table, corresponding to 56.0 % throttle |
| Thrust-to-weight ratio | 2.72 |
| Rotor table: T / ω² | nearly constant, 6.5 % spread between rows |
| Equilibrium tilt angle in wind | 6.6° at 5 m/s; 12.8° at 7 m/s; 24.9° at 10 m/s |
| The two drag fits at 7 m/s | x axis: 17.6 N and 19.2 N; y axis: 13.7 N and 10.1 N; z axis: 17.1 N and 18.7 N |
| Maximum airspeed (45° tilt) | 14.7 m/s |
| GNSS | CEP 2.5 m corresponds to a standard deviation of 2.12 m per axis |

The values are physically consistent with each other.

## Not yet checked against the original source

The values below were copied from secondary notes and have not yet been checked against the original source. The original sources must be opened and compared before use in a paper.

| Source | Values | To do |
|---|---|---|
| CB: Chen & Bai, IEEE TAES 62 (2026) 528–537, doi:10.1109/TAES.2025.3623086 | mass, motor distance, D2, D1, sensor rates, calibration wind speeds | PDF needed (paywalled paper) |
| ICM: ICM-20689 DS-000114 rev 2.2 | the whole `[imu]` section | compare with Tables 1 and 2 |
| UBX: u-blox NEO-M8 UBX-15031086 | CEP 2.5 m | compare with Table 1 |
| IST, MS: IST8310 v1.5, MS5611-01BA03 | sections `[mag]`, `[baro]` | compare |
| TM: T-Motor MN505-S KV320 test table | the whole `[rotor]` section | compare with the product page |

## Points to note for this study

1. **Airspeed limit 14.7 m/s.** Wind plus upwind flight speed must stay below this. With an inbound speed of 5 m/s, the maximum headwind is about 9.7 m/s. The strong-wind class of the real data must be chosen within this limit.
2. **Drag was calibrated only at 6.13–8.49 m/s.** The 2–8 m/s speed grid plus wind goes outside that range. The papers read show that the drag coefficient changes with speed (Faessler 2018; Bramati 2024), so the truth model of the simulation should not use exactly the one fixed coefficient that the estimator also uses.
3. **The y axis differs by 26 % between the two fits** at 7 m/s. This is the real uncertainty of the drag model, larger than the 15 % currently set.
4. **GNSS velocity error is missing.** The estimation phase uses GNSS velocity, but the configuration only has the position error. It must be taken from the NEO-M8 datasheet.
5. **The moments of inertia have no source.** They are an estimate from the frame geometry with assumed masses. A source must be found, or a sensitivity sweep run.
6. **In-flight accelerometer offset.** Only the initial tolerance and the temperature coefficient are available. There is no sourced model of drift over time.
7. **The 1° heading error is a design choice**; there is no measured source for a quadrotor in flight.
8. **The airframe weighs 7.9 kg.** The time constant m/D1 is about 2.9 s. Most of the pattern-calibration papers read used much smaller vehicles; adding a small airframe should be considered so that conclusions about the pattern do not depend on one vehicle.

## Addendum 2026-12-06 (after reading the conference paper by Chen, Revard, Bai, Jacob)

9. **Doubt about the ½ρ factor in the drag.** The conference paper by the same group, on the same SK8 vehicle (same thrust polynomial 78.2270; 1.0525; …), writes $f_d = -\tfrac12\rho\,D\,\lVert v_r\rVert v_r$ with $D = \mathrm{diag}(0.36,\ 0.28,\ 0.35)$. Written that way, $D$ has units of m² and the drag at 7 m/s is only 10.8 N (x axis), not 17.6 N as `config/uav.toml` currently reads it (treating 0.36 as N·s²/m²). The two readings differ by a factor of 1.63. The TAES 2026 paper must be read to know which is right; until then the drag coefficient of this airframe is to be treated as uncertain.
10. **GNSS velocity error now has a provisional source:** 0.05 m/s for the NEO-M8N (Wetz et al. 2021, Table B1). To be compared with the datasheet.
11. The conference paper does not print the mass, air density, Q or R.
