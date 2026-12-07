# Study design

> **2026-12-07: the airframe is now the 3DR Solo (`config/uav_solo.toml`).** Numbers and results in this file that come from the earlier airframes are out of date; old results are in `_rac/`.

Version 0.1, 2026-12-06. Items marked "open" are not yet decided.

## 1. Flight procedure

| Phase | What the UAV does | Extension |
|---|---|---|
| A. Normal | Flies the mission with GNSS | Off, collects no data |
| B. GNSS lost | Detects the loss of signal, turns back out | Off |
| C. GNSS regained | Flies the estimation pattern for a time T | On |
| D. Flying in | Flies straight into the GNSS-denied zone, heading held | Finished, result already fed into the filter |

Only leg D is scored. The error on the return leg (phase B) is not a criterion.

## 2. Metrics

- **Primary:** the distance L*_W, the distance flown in phase D until the horizontal position error first exceeds W/2. W = 100 m and 200 m.
- **Secondary:** errors of the wind, drag coefficient and accelerometer offset at the end of phase C; covariance consistency (NEES); total time and distance spent on phase C.
- Report the median and confidence interval, clustered by day of the wind data.
- Report separately by how much the wind changes after GNSS loss, because the benefit of re-learning shrinks when the wind changes (see LITERATURE.md, Gallo & Barrientos; Merckelbach).

## 3. Contributions to demonstrate

1. Flying out to estimate and then flying in, versus flying straight in (no fly-out).
2. Which pattern, speed and duration is best.
3. The small AI module versus the classical estimate on the same data.

## 4. Experiment grid

| Dimension | Planned values |
|---|---|
| Pattern | speed-sweep pattern from 2 m/s to the feasible peak speed (main pattern, OBSERVER.md section 4c); circle; figure-eight with wide heading sweep; out-and-back on two perpendicular lines at several speeds; hover in place and rotate the heading; star; square and straight line with heading held (poor controls) |
| Size | radius or side 20, 40, 60 m (open) |
| Speed | blind flight: 2, 5, 8, 11, 14 m/s (up to near the maximum speed of 14.7 m/s; cells whose airspeed exceeds this are dropped). Pattern flight: spans the whole feasible speed range, the command does not depend on the wind (the wind is not yet known), the vehicle slows down by itself when it hits the 45° tilt limit; single-speed patterns serve only as controls |
| Duration T | 30, 60, 120, 180, 300 s |
| Wind class | light, moderate, strong |
| Sensor error | nominal (x1); x0.1; near ideal (every error below 1 % of the nominal value, i.e. x0.01) |

To save runs: each pattern is flown once for 300 s, then forked into phase D at T = 30, 60, 120, 180, 300 s.

Reasons for the choice of patterns and duration range: see docs/LITERATURE.md, section "Takeaways for the grid".

## 5. Wind

- **Test:** real measured wind at 20 Hz. Each run takes one segment with a random start point in the data set; segments do not overlap, so that there are many seeds.
- **Planned data sets:** MoTUS (EPFL, doi:10.5281/zenodo.1033386, CC BY 4.0), WFIP2 (tower met.z21). Other sets: open. Data must be downloaded from the original source.
- **AI training:** Dryden wind only (MIL-F-8785C low altitude) with widely randomised parameters. No real wind.
- **Seed split:** a development set to select the grid configuration, a separate test set for reporting.

## 6. Baseline filter and extension

- **Baseline:** a PX4 EKF2 style EKF with drag fusion and wind states.
- **Extension in phase C:** reads the data window of the pattern (GNSS velocity, accelerometer, tilt angle, heading, sampled at 5–10 Hz) and outputs the wind, drag coefficient, accelerometer offset and the uncertainty of each. The result is fed into the EKF as a pseudo-measurement.
- **AI module:** a small network (1D-CNN or GRU, a few tens of thousands of parameters), inference only on board.
- **Stopping rule:** stop phase C when a self-check against GNSS shows there is enough information, or when all headings have been swept (open).
- **Open:** what the AI does while it is on (inference only, or fine-tuning the last layer); whether the AI uncertainty may be calibrated on a separate set of real-wind seeds.

## 7. Comparisons

| Group | Method |
|---|---|
| No fly-out | PX4 style EKF, flying straight in with the estimate available at GNSS loss |
| Fly-out, classical | PX4 style EKF + pattern + least squares |
| Fly-out, AI | PX4 style EKF + pattern + AI module |
| Related work | adaptive Kalman (IAE, VB); observability-optimised trajectory (Shastry & Paley 2021); least-squares square pattern (Hattenberger 2022) |
| Upper bound | State known exactly at GNSS loss; wind after the loss known exactly |

Each comparison method must be re-implemented in this repository from the original paper, read in full.

## 8. Order of work

1. 6-degree-of-freedom simulation, sensor models, Dryden wind; test each block.
2. Baseline EKF; test with no wind and with constant wind.
3. Pattern generator and phase D; metric L*_W.
4. Least-squares estimate in phase C.
5. Experiment grid on the development set.
6. AI module and the comparisons.
7. Test set with real wind.
