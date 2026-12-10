# Architecture v2: baseline filter + AI module on raw sensor data (2026-12-06)

> **2026-12-07: the airframe is now the 3DR Solo (`config/uav_solo.toml`).** Numbers and results in this file that come from the earlier airframes are out of date; old results are in `_rac/`.

Status: implemented in `sim/ai.py`, `sim/flight.py`; first trial results pending. Replaces
[ARCHITECTURE_v1.md](../_rac/ARCHITECTURE_v1.md).

## Why v1 was dropped

In v1 the AI module took the output of a batch observer as input and could only shift it within twice the
observer's own stated uncertainty. The trial grid showed the observer was worse than the baseline filter (wind error
at hand-over 0.80 against 0.36 m/s) and over-confident, so the AI inherited the observer's error and had almost no
room to correct it (switching the shift off changed the blind distance by 0 %). The observer also duplicated the
baseline filter: both estimate the same quantities from the same data.

In v2 there are two parts only. The batch observer is kept in the code as a classical competitor (method S2), not
as part of the system.

## 1. The two parts

| Part | Runs when | Job |
|---|---|---|
| Baseline filter | always | position and velocity; also its own estimate of wind and biases |
| AI module | off in normal flight; on from the start of the pattern until the end of blind flight | reads the raw sensor log and reports wind, drag coefficient and biases, each with an uncertainty |

The filter treats the AI report as one more measurement with variance σ². With the AI off, the system is exactly the
baseline filter.

## 2. Sensors and the log the AI reads

| Sensor | Value | Rate | Available |
|---|---|---|---|
| GNSS receiver | position and ground velocity (north, east) | 5 Hz | GNSS zone only |
| Accelerometer | specific force in body axes | 50 Hz | always |
| Gyro | body rates | 50 Hz | always |
| Magnetometer | heading | 10 Hz | always |
| Barometer | height | 5 Hz | always |

There is no wind sensor and no airspeed sensor. Attitude (roll, pitch, heading) is not measured by any sensor; it
is the navigation filter's own estimate from gyro, accelerometer, magnetometer and GNSS.

The log has one line per 0.2 s from the start of the pattern, 11 numbers per line:

| Channels | Content |
|---|---|
| 1–2 | mean body x/y specific force over the last 0.2 s |
| 3–4 | sine and cosine of the heading (autopilot attitude estimate) |
| 5–6 | tilt (two elements of the autopilot attitude matrix) |
| 7–9 | GNSS velocity north/east and a flag "GNSS available" (all zero in blind flight) |
| 10–11 | time-integral of the accelerometer signal rotated to north/east, started at the GNSS velocity at the start of the pattern, never corrected |

Channels 10–11 are a fixed formula applied to sensor data, not an estimate from a filter. They let the network see
velocity changes when there is no GNSS. The attitude estimate is the only filter product in the log (nothing else
gives attitude); no wind, bias or position estimate of the filter or of the observer enters it. The true wind never enters it.

## 3. Network

![AI architecture](figures/ai_architecture.pdf)

- Trunk: three 1-D convolutions (11→16, kernel 7; 16→24, kernel 5; 24→32, kernel 5; stride 2 each), ReLU.
- Pooling over time: mean (32), maximum (32), mean of the last 16 trunk steps ≈ last 26 s (32); plus 2 numbers
  (time since the start of blind flight / 150 s, time with GNSS in the log / 150 s) → 98 features.
- Coarse wind: one linear layer 98→2 gives a first wind guess; its speed W selects the wind band.
- Nine wind-band heads (band j covers j−1 … j+1 m/s), each 98→32→16; the two bands next to W are blended with
  weights α_j = max(0, 1 − |W − c_j|). The band is chosen from the network's own guess because wind speed is not
  measured.
- Output: θ̂ (6 numbers: wind N/E, drag coefficient over mass x/y, accelerometer bias x/y) and log σ (6 numbers).
- Size: about 39,300 parameters.

## 4. Training (Dryden wind only)

Each training flight: pattern with GNSS (sweep or circle, 60 or 120 s), a 30 s run-in with GNSS to the entry
heading and speed, then 150 s of blind flight steered by the
baseline filter. The log is cut at blind times 0, 10, 20, 40, 60, 90, 120, 150 s. Labels: true wind at the cut
(4 s mean), true drag coefficient, true biases. Loss: Gaussian negative log-likelihood of the 8 outputs plus the
squared error of the coarse wind. The true wind is a label only.

## 5. Use in flight

1. Hand-over (end of pattern): the filter fuses all 6 numbers with variances σ². For this the filter's drag
   coefficient gets a prior uncertainty (uniform ±15 %); in the baseline it is a fixed parameter.
2. Blind flight: every 2 s the network reads the log up to now and the filter fuses the reported wind with variance
   10 σ². The factor 10 is a design choice: successive reports share most of their data (assumed correlation time
   20 s).

## 6. Methods compared

| Method | Meaning |
|---|---|
| S0 | no pattern: straight flight with GNSS for the same time, baseline filter |
| S1 | pattern, baseline filter |
| S2 | pattern, classical batch observer handed to the filter (competitor) |
| S4 | pattern, baseline filter + AI (hand-over and blind flight) |
| S5 | oracle: true wind, coefficients and biases |
| S4-hand / S4-blind | AI at hand-over only / in blind flight only |
| S4-rep | AI report overwrites the filter states instead of being fused |
| S4-1h | one head instead of nine wind bands |
| S4-noins | no integrated-accelerometer channels |
| S1+w, S1+kb | oracle parts: true wind; true coefficients and biases |

## 7. Known weak points

- The AI and the filter use the same sensor data, so their errors are correlated; fusing them as independent makes
  the filter somewhat over-confident. S4-rep and S4-hand/S4-blind show how much this matters.
- In blind flight nothing measures the wind directly. The network can only use the integrated accelerometer against
  the drag signal, plus what it learned about how Dryden wind behaves. Measured wind may behave differently.
- The network must learn the physics from data, so it needs more training flights than v1.
