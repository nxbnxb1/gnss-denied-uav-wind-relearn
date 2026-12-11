# Study plan (final, 2026-12-10; AI wind step and drag-scale estimate added 2026-12-11)

This file is the single description of what is simulated and compared. Code and this file must agree; where a
number is given here, the place in the code or configuration that holds it is named. "design" marks a choice of
this study; everything else carries its source in `config/uav_solo.toml`.

## 1. Question

A quadrotor on a straight mission enters a zone without GNSS. Does it get farther into the zone if it first turns
back, flies a pattern in the GNSS zone to re-learn the wind and its sensor errors, and then flies in again? And
does a small AI module that tunes the navigation filter and tells it how the wind changes help?

## 2. Scenario (`sim/flight.py`)

1. Lead-in: 500 m straight at 8 m/s with GNSS, up to the boundary of the denied zone (a straight line across the track).
2. The vehicle crosses the boundary. GNSS exists only where the true position is on the near side.
3. After 5 s inside (`T_DET`, design) the loss is acted on: the vehicle turns back and flies out, at least 200 m (`D_OUT_MIN`).
4. In the GNSS zone it flies a pattern for 1, 2 or 4 cycles.
5. It returns to the original track, reaches the blind speed and flies at least the run-up time (30, 60 or 120 s) straight on the track.
6. It crosses the boundary at the point of the first crossing and flies straight on without GNSS, steering on the
   filter's own position. No turn is made in the denied zone.

The comparison vehicle "straight on" never turns back: it keeps flying straight with GNSS for exactly as long as
the other vehicle needs for steps 2-5, changes to the same blind speed, and then loses GNSS at the same wind time.

Measure: the distance flown without GNSS until the difference between true and estimated horizontal position
exceeds half the corridor width W (W = 100 m and 200 m). A leg that is still inside after 1200 s is counted as
censored at that time; the total flight time is not capped (the 25 min endurance of the vehicle is not enforced).

## 3. Vehicle, sensors, filter

- 3DR Solo without camera, 1.5 kg; every value and its source in `config/uav_solo.toml`; consistency checks in `scripts/check_config.py`.
- 6-DoF rigid body with a cascaded PID controller (`sim/quad.py`; the gains are design). True drag differs from the model by up to +-15 % per body axis (design).
- Sensors (`sim/nav.py`): accelerometer and gyro at 50 Hz with noise and a constant bias, magnetometer heading with a constant bias, barometer, GNSS at 5 Hz with white and slowly varying error.
- Navigation filter (`sim/nav.py`): error-state EKF with the structure and the default noise settings of ArduPilot EKF3, including wind states and multirotor drag fusion. Simplifications are listed at the top of that file.

## 4. Patterns (`sim/flight.py`, `_fly_pattern`)

All four change speed all the time between 2 and 11 m/s with the same sine (period 20 s, at most 1.4 m/s^2), so
they do not depend on the blind speed. All numbers are design.

| Pattern | One cycle | Time of 1 / 2 / 4 cycles |
|---|---|---|
| sweep | one speed period while turning at the limit (2 m/s^2) | 20 / 40 / 80 s |
| circle | one lap, radius 62 m | 60 / 120 / 240 s |
| eight | two laps in opposite directions, radius 62 m | 120 / 240 / 480 s |
| cross | out and back on two perpendicular lines, 20 s per leg | 80 / 160 / 320 s |

## 5. The AI filter (`sim/ai.py`, `sim/flight.py`)

Decided on 2026-12-11, after the first final run showed that no method noticed wind changes in blind flight
(`docs/results/final_grid_2026-12-10.md`). The AI filter is the default filter plus three things:

1. **Drag-scale estimate (no AI).** The filter has two states for the ratio true drag / model drag (body x and y).
   In the default filter they are fixed at 1. In the AI filter they are estimated from the moment the AI is switched
   on, starting with a standard deviation of 0.10 (`K_SIGMA`, design; the airframe file puts the true drag within
   15 % of the model).
2. **Noise tuning (AI).** Every 2 s the network sets the process noise of attitude, of velocity and of wind for the
   next 2 s, each as a factor between 1/10 and 10 on the EK3 default.
3. **Wind step (AI).** Without GNSS the network also gives, every 2 s, the change of the wind since its last
   decision: at most 0.3 m/s per axis (`D_MAX`), in the heading frame (forward, right). The step is added to the
   filter's wind states. With GNSS this output is not used.

The network is a small recurrent one (GRU, 32 units, 18 inputs, 5 outputs). An untrained network gives factor 1
three times and a zero wind step, i.e. the filter of point 1 alone (checked in `scripts/run_grid.py --smoke`).

- Inputs (summary of the last 2 s): mean and spread of the body x/y accelerometer signal, spread of the gyro signal,
  mean and size of the drag innovation, size of the heading innovation, share of the time with GNSS, size of the GNSS
  velocity and position innovations, air-relative speed and air-relative velocity (body x/y) estimated by the filter,
  ground velocity estimated by the filter (heading frame), time without GNSS. No true wind, no true position.
- It is switched on when the loss has been noticed (first GNSS fix after the outage) and stays on in blind flight.
  On the straight-on vehicle it is switched on at the same moment.
- Training: Dryden wind only (`scripts/gen_train.py`, `scripts/train_ai.py`), mean wind 0-7 m/s and intensity 0.3-1.5 so that the gusts cover the range seen in the measured sets (wind statistics only). The loss is the growth of the
  position error in blind flight divided by the blind time, at 30, 60, 90, 120 and 150 s, plus 0.3 times the mean
  error of the filter's wind estimate in blind flight (`W_LOSS`; the true wind of the simulation is a training label
  only). The filter is re-implemented in PyTorch so that the gradient can be taken through it;
  `scripts/check_ai.py` checks that this copy reproduces the numpy filter (also on a full simulated flight).
  Training runs at least 250 steps and stops when the loss on the validation flights (seeds divisible by 10, never
  used for a gradient) has been flat; the learning curve is drawn by `scripts/make_fig_learning.py`.
- Approximation in training: the sensor data of the blind part were recorded without the network in the
  control loop. The evaluation flights are closed loop.
- Fine-tuning in flight (`Tuner.finetune`): at the boundary, from the flight's own GNSS-zone data. Windows of 10 s
  with GNSS followed by 30 s in which GNSS is hidden from the filter; the position is then compared with GNSS; six
  gradient steps on the output layer (noise factors and wind step). The change is kept only if it does not make the
  windows that were not used for the steps worse. No true wind is used.

All sizes and rates are design.

## 6. Groups

| Group | Code name | Flight | Filter |
|---|---|---|---|
| A (baseline of every comparison) | S0 | straight on | default |
| B | S0a | straight on | AI filter |
| C | S1 | pattern | default |
| D | S1a | pattern | AI filter |
| E (the proposal) | S1a at 11 m/s | pattern, blind flight at the highest speed | AI filter |

Extra legs, not groups: S0d and S1d (default filter with the drag-scale estimate, no AI: shows what point 1 gives
alone), S0n and S1n (AI filter without the fine-tuning in flight), S0+w and S1+w (oracle: the default filter is
given the true wind; a reference, not a competitor, and not a clean upper bound because its drag scale stays wrong).

E is compared with every cell of the groups A-D.

## 7. Grid (`scripts/run_grid.py`, grid "final")

| Factor | Levels |
|---|---|
| Wind | 15 measured cases: 5 per data set (Hartheim, MoTUS, PIANO), `config/wind_cases.json` |
| Pattern | sweep, circle, eight, cross |
| Cycles | 1, 2, 4 |
| Run-up | 30, 60, 120 s |
| Blind speed | 2, 5, 8, 11 m/s |

15 x 4 x 3 x 3 x 4 = 2160 flights, 10 blind legs each. Every leg of a flight starts from the same state at the
boundary (same wind, same true vehicle, same sensor noise); only the filter settings differ.

Wind cases (`scripts/select_wind.py`, `docs/results/wind_cases_2026-12-10.md`): chosen from the wind alone, before
any flight: per set the most typical segment, then the segments that differ most from those already chosen in mean
speed, gustiness and slow drift, never two from one day. Each wind case has one draw of the entry course, the
sensor errors and the drag error, shared by all its flights.

## 8. Analysis (`scripts/merge_grid.py`)

- Paired differences within a flight; intervals from a bootstrap that resamples wind cases, because flights in the
  same wind are not independent. With 15 wind cases the intervals are wide.
- Flights that cannot be flown (the wind holds the vehicle back) are reported and left out for all groups.
- The table of all cells is written to `cells.csv`. The "best cell" of a group is picked on the same flights it is
  scored on; this favours groups with more cells and is said so in the report.

## 9. Known limits

- Simulation only. One airframe. 15 wind cases, most of them light wind.
- Several sensor error levels, the drag error and the controller gains are design choices without a source (marked in the configuration).
- The filter assumes a much noisier heading than the simulated magnetometer delivers (EK3 default against a design value).
- All measured wind days were used in earlier diagnostic runs; there is no unseen wind left. The AI never saw measured wind.

## 10. Where it runs

Everything heavy runs on GitHub Actions, workflow `grid-final`: quick checks, 3000 training flights on 20 runners,
up to three training jobs in a row, the learning curve, the grid on 20 runners, one merged report.
