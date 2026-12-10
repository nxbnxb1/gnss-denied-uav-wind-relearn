# Grid run plan (2026-12-06)

> **2026-12-07: the airframe is now the 3DR Solo (`config/uav_solo.toml`).** Numbers and results in this file that come from the earlier airframes are out of date; old results are in `_rac/`.

Status: the small grid and the final grid are implemented (`grid-small.yml`, `grid-final.yml`, `scripts/run_grid.py`); section 7 describes the final grid as built. Time figures in this file were estimates made before the code existed; see section 5 for what was measured.

## 1. Causal principles (apply to both grids)

| # | Principle | How |
|---|---|---|
| 1 | Paired comparison | Methods S0…S5 run on the SAME wind, same sensor noise, same seed. Differences in the result are due to the method only. |
| 2 | Shared pattern phase | The pattern phase is simulated once and then forked for each method at the start of the blind flight. During the pattern flight GNSS is available, so the trajectories are identical; during the blind flight each method steers by its own estimated position (closed loop). |
| 3 | No future information | The observer and the AI see data only up to handover. Only S5 (upper bound) knows the future, and it is clearly labelled as infeasible. |
| 4 | Separate development data and test data | Each real wind set: 3 development days, 7 test days (split with a fixed seed, before looking at results). The AI is trained on Dryden only. |
| 5 | Nuisance variables are randomised | Start hour, inbound heading relative to the wind, true drag coefficient (±15 %), sensor offsets: drawn at random from each flight's seed. |
| 6 | Split into 20 jobs independently of the factors | Flight i goes to job (i mod 20). Each job contains every level of every factor, so one failed job does not bias any single factor. |
| 7 | Placebo test | S0 (no return) must not depend on the pattern or on the pattern-flight duration. If it does, there is a leak. |
| 8 | Ceiling and floor tests | S5 must be better than or equal to every method. Near-ideal sensors + constant wind must fly to the time limit. |
| 9 | Reproducible | The same seed and the same code (commit hash recorded) must give exactly the same result. |
| 10 | Statistics | Median of the paired differences, bootstrap confidence interval by DAY (hours within the same day are not independent). |

Each flight writes one row: every factor, seed, commit hash, blind distance with W = 100 and 200 m (measured on the same flight), blind-flight time, wind / drag coefficient / offset errors at handover, true mean wind and turbulence, fraction of time at the tilt limit, whether the time limit was reached.

Methods: S0 no return; S1 pattern flight + baseline filter; S2 adds the observer; S3 adds uncertainty inflation by formula; S4 adds the AI; S5 upper bound (ARCHITECTURE.md section 5).

## 2. Small grid (trial, 1–2 hours, 20 parallel jobs)

Purpose: run EXACTLY the real pipeline (including the AI) at small scale, to learn what helps and where to improve.
One run consists of 3 consecutive stages.

### Stage 1: quick AI training (about 15–20 minutes)

- Architecture UNCHANGED (shared trunk + 9 branches, 33,117 parameters). Only the data and the number of epochs are reduced.
- Data: 3,000 flights with the pattern phase only, Dryden wind, background wind spread uniformly over 0–10 m/s (2,700 training + 300 test). 20 jobs, about 5–10 minutes.
- Training on 1 machine, 30 epochs, early stopping on the test set. Two control networks are trained on the same data as well: a 1-branch network, and a network that does not read the sequence (it receives only the 14 summary numbers).
- Record the learning curve at 750, 1,500, 3,000 flights. If at 3,000 the curve is still clearly going down, a conclusion "the AI does not help" is treated as NOT YET SUPPORTED (the network still lacks data), not as a conclusion.

### Stage 2: test on the real pipeline

**Part A, factor screening** (all methods, including the AI):

| Factor | Levels | Number of levels |
|---|---|---|
| Pattern | speed sweep; single-speed circle (at the blind-flight speed); straight (poor control) | 3 |
| Pattern-flight duration | 60, 120 s | 2 |
| Blind-flight speed | 5, 8, 11 m/s | 3 |
| Sensor error | ×1 | 1 |
| Method (forked from the same pattern phase) | S0, S1, S2, S3, S4, S5 | 6 |
| Real wind | 3 sets × 3 development days × 5 random start hours | 45 |
| Dryden wind (seeds different from training) | background wind 2, 5, 8 m/s × 9 seeds | 27 |

3 × 2 × 3 × 72 = **1,296 flights**, each forked 6 ways.

**Part B, isolating each component** (only for the speed-sweep pattern, 120 s, blind flight at 5 and 8 m/s, the same 72 wind segments → 144 flights, each forked 11 ways):

| Group | Variants | Tells us | Retraining needed? |
|---|---|---|---|
| AI: outputs | full; shift Δ off; inflation factor s off; q fixed at 0.05 | which AI output is actually useful | no (outputs forced to 0 at run time) |
| AI: architecture | 9 branches versus 1 branch | whether wind-band branches help | yes (done in stage 1) |
| AI: inputs | with the sequence versus only the 14 summary numbers | whether the sequence-reading part (convolutions) is needed | yes (done in stage 1) |
| AI: during blind flight | branch switching versus keeping the branch fixed | whether branch switching during blind flight helps | no |
| Partial ceilings | only the wind known exactly; only the drag coefficient known exactly; only the offset known exactly | which quantity's error limits the distance → which block to improve | no |

### Stage 3: aggregate and report (1 job, a few minutes)

Paired tables for each comparison, posted to the run's summary page. Nothing is stored on a personal machine.

### Controls that keep the run short but still conclusive

| Measure | Effect |
|---|---|
| Paired comparison on the same wind and the same noise | removes almost all variation due to different wind; needs far fewer flights than comparing two independent groups |
| Forking from one shared pattern phase | 6–11 methods cost only 1 pattern flight |
| Two tiers of metrics | cheap tier: wind / drag coefficient / offset errors right at handover (no blind flight needed), computed for every variant; expensive tier: actual blind distance |
| Step 0 (5 minutes, 1 job, 20 flights) | measures the real run time and runs tests 7–9 before launching the 20 jobs; stop on failure |
| Hard time budget: 75 minutes per job | each job processes flights in shuffled order; when time is up it stops and submits what is done. Because the order is random and balanced, a partial result is still unbiased |
| Blind flight at most 150 s; stop as soon as the error exceeds 100 m | no further computation on a flight that already has its result |
| Three conclusion levels for each comparison | "helps" (the 90 % confidence interval of the paired difference lies above 0), "negligible" (lies entirely within ±5 %), "unclear" (the rest → carried to the final grid) |

Time (estimate, step 0 will measure it): part A about 31 machine-hours, part B about 5 machine-hours; 20 jobs × 2 cores → about 55 minutes; plus stage 1 about 20 minutes. Total **about 1 hour 15 minutes**, hard limit 2 hours.

Expected sensitivity (assumption, to be checked against data): with 72 paired wind segments, if the standard deviation of the paired difference is about 30 %, a difference of about 7–10 % can be detected.

Questions the small grid must answer, and the decisions that follow:

| Question | Decision |
|---|---|
| Is S1 better than S0? | If not: stop, revisit the idea before running the final grid |
| How much better is S2 than S1? S5 than S2? | The S2→S5 gap is what the AI can gain; if it is below 10 %, the AI is unlikely to help |
| Is S4 better than S3? | If "helps": keep the AI, train it fully. If "unclear": look at the learning curve. If "negligible" and the curve is flat: the AI is not needed |
| Partial ceilings: which quantity matters most? | Focus improvement effort on the block that estimates that quantity |
| Switching off which output makes the AI worse? | Keep that output; drop outputs with no effect to keep it light |
| Are 9 branches better than 1 branch? Does branch switching during blind flight help? | Keep or drop that part |
| Is the sweep pattern better than the circle? How much do 60 s and 120 s differ? Which speed is good? | Trim levels for the final grid |
| Do Dryden and real wind give the same ranking? | If they differ: this is a risk for the AI, record it |

## 3. Full AI training round (between the two grids, only if the small grid does not rule out the AI)

- Generate 22,000 flights with the pattern phase only, Dryden wind, background wind spread uniformly over 0–10 m/s (20,000 training + 2,000 test). About 30–60 machine-hours → 20 jobs, 1–1.5 hours.
- Training on 1 machine. Learning curve with 2,000, 5,000, 10,000, 20,000 flights.
- Select every hyperparameter on the 3 development days; do not touch the 7 test days.

## 4. Final grid

Not every combination is run (that would be 135,000 flights). It is split into a full-factorial core and side arms that change one factor at a time.

**Core** (answers: which pattern, how long, which speed, which method):

| Factor | Levels | Number of levels |
|---|---|---|
| Pattern | speed sweep; single-speed circle; figure-eight; out-and-back on two perpendicular lines; hover + rotate heading; straight (control) | 6 |
| Pattern-flight duration | 30, 60, 120, 300 s | 4 |
| Blind-flight speed | 2, 5, 8, 11, 14 m/s | 5 |
| Sensor error | ×1 | 1 |
| Method | S0, S1, S2, S3, S4, S5 | 6 |
| Real wind | 3 sets × 7 test days × 5 start hours | 105 |

6 × 4 × 5 × 105 = **12,600 flights**, about 250 machine-hours → 20 jobs × 2 cores about 6.5 hours; split into 2 batches, each under 4 hours (a job on GitHub runs at most 6 hours). The levels will be trimmed according to the small-grid results.

**Side arms** (only for the 2 best patterns, the best duration, 5 speeds):

| Arm | What changes | Number of flights |
|---|---|---|
| Sensors | errors ×0.1 and ×0.01 (near ideal) | 2 × 5 × 2 × 105 = 2,100 |
| Dryden | background wind 2, 4, 6, 8, 10 × 3 turbulence levels × 5 seeds | 2 × 5 × 75 = 750 |
| AI: architecture | 9 branches versus 1 branch | 2 × 5 × 105 = 1,050 |
| AI: branch switching during blind flight | with versus without | 1,050 |
| Drag coefficient | true value off by ±30 %; second reading of the formula (drag 1.63 times smaller) | 2,100 |

Final grid total about 19,600 flights, roughly 400 machine-hours, 3 batches.

**Main result table of the paper:** blind distance (median, confidence interval) by method × wind set × W; paired differences S1−S0, S2−S1, S4−S3; pattern × speed for the best method.

## 5. Small grid as implemented

Differences from the plan above, decided while writing the code:

- **S0 (no pattern)** flies straight with GNSS for the same time the others spend on the pattern, then goes blind at the same moment. So S0 and the other methods see the same wind in the blind leg, and "straight" is no longer a separate pattern level.
- Patterns: speed sweep and circle; durations 60 and 120 s; blind speeds 5, 8, 11 m/s; sensor errors ×1.
- Wind cases: Dryden 3 mean speeds × 15 seeds = 45; measured: every available set × 3 development days × 8 random start times. A wind case fixes the wind segment and every per-flight random draw, so all design cells and all methods of a case are paired.
- One extra component-study method: **S2kb** (hand over drag coefficient and bias only, keep the filter's own wind).
- Blind leg limit 240 s instead of 150 s.
- Measured speed: about 2 s of computing per training flight and about 15 s per flight with 9 methods on one core.
- Jobs: `smoke` (determinism, oracle and near-ideal checks) → `gen` (20 shards of training flights) → `train` (three networks + learning curve) → `fly` (20 shards) → `merge` (report).

## 5b. Second trial (architecture v2, 2026-12-06)

Same wind cases, patterns, durations, speeds and causal controls as the first trial. Changes:

- Methods: S0, S1, S2, S4, S5 on every flight; component study S4-hand, S4-blind, S4-rep, S4-1h, S4-noins,
  S1+w, S1+kb on sweep, 120 s, 5 and 8 m/s (see [ARCHITECTURE.md](ARCHITECTURE.md) section 6). S3 and the v1
  ablations are gone with the v1 design.
- Training: 10,000 Dryden flights (pattern + 150 s blind), 30 epochs, three networks (full, 1h, noins) and the
  learning curve at 25/50/100 %. Training and validation loss are both recorded.
- Oracles are built on the baseline filter (S1), no longer on the observer.

## 5c. Boundary fix (2026-12-06)

GNSS is lost at a fixed boundary in space, not at a moment in time. Up to commit `1be0f12` the simulation cut GNSS
the instant the pattern ended, so the turn to the entry heading and the speed change happened without GNSS, and
the no-pattern vehicle (S0) also changed heading at the cut. Results of the first trial carry this flaw.

Now every flight has a 30 s run-in with GNSS after the pattern: turn to the entry heading (shortest way, at most
0.5 rad/s and 2 m/s² lateral), reach the entry speed (1.5 m/s²), then cross the boundary flying straight. S0 flies
straight on the entry heading all the time and never turns. Blind distance is counted from the boundary.

## 5d. Lead-in, pattern cycles, baseline tuning (2026-12-06)

- **Lead-in.** Every wind case starts with 5000 m of straight flight with GNSS towards the boundary at 8 m/s (the
  normal mission), so the baseline filter has settled. It depends only on the wind case, so it is flown once per
  wind case; every pattern, cycle count, entry speed and method starts from a copy of its end state. Consequence:
  flights with a longer pattern cross the boundary later and meet slightly later wind. Inside a flight the straight
  arm and the pattern arm still cross at the same moment. AI training flights keep a 20 s lead-in, because the AI
  log only starts at the pattern.
- **Pattern length in completed cycles**, not seconds: 1 or 3 cycles. One cycle = one full speed sweep
  (8 → 14 → 2 → 8 m/s, 40 s) for "sweep", one full lap for "circle" (31–50 s depending on speed). The straight arm
  flies straight for the same time.
- **Work unit = wind case.** Shards receive whole wind cases (shuffled), not single flights.
- **Baseline tuning.** In long straight flight with gusts the baseline filter cannot separate wind from the
  drag-measurement bias; with the default tuning (wind process noise 0.05, drag noise 0.2 m/s²) its wind error at
  the boundary reached 1–2.5 m/s in spot checks. Because the pattern-vs-straight comparison depends on this, the
  grid also runs S0t/S1t with an alternative tuning (0.2 and 0.5 m/s²). The alternative values come from one spot
  check, they are not optimised.

## 5e. Navigation filter v2 (2026-12-06)

The second trial showed that the reduced filter punished the pattern unfairly: it took the attitude from outside
with a constant error and modelled the resulting acceleration error as one constant, which is wrong during
manoeuvres (see [results](../_rac/results/small_grid_2026-12-06_v2.md)). The filter is now an error-state GNSS/INS filter
with its own attitude: gyro and accelerometer integration, attitude-error, gyro-bias and accelerometer-bias states,
magnetometer heading with a heading-bias state, barometer height, wind and drag fusion (`sim/nav.py`). New sensor
models: gyro (bias 0.1 °/s, noise 0.05 °/s per 50 Hz sample), magnetometer heading (bias 1°, noise 0.5°),
barometer (0.5 m); all design values. The AI module now reports 6 numbers (wind, drag coefficient, accelerometer
bias x/y); the attitude channels of its log come from the autopilot's attitude estimate.

Grid `noai` (workflow `grid-noai`): the same design without the AI module (S0, S1, S0t, S1t, S2, S1+w, S1+kb,
S5 on every flight). No training, about 20–30 minutes. It is run first after any change of the filter.

## 7. Final grid as implemented (2026-12-06)

Full description with sources: [method/method.pdf](method/method.pdf). Summary of what changed after the trials:

- **Scenario.** The lead-in ends at the boundary. The vehicle crosses it, flies blind for 5 s before it reacts
  (PX4 `EKF2_NOAID_TOUT` default), turns back, flies out of the denied zone (GNSS returns by true position; the AI
  module is switched on there), continues to a distance D_out (the smallest that keeps the pattern
  30 m outside and leaves 60 s of straight run-up on the track), flies the pattern, turns to the entry course and crosses the
  boundary again flying straight at the entry speed. The straight arm (S0, S0t, S0a) keeps GNSS and flies straight
  for exactly the same time, so both arms start their blind leg at the same wind time.
- **Patterns** (section 4 of this plan): circle, figure-eight, out-and-back on two perpendicular lines, hover and
  rotate the heading, speed sweep. Cycles 1, 2, 4. Entry speeds 2, 5, 8, 11, 14 m/s.
- **Blind leg** has no 240 s limit any more: it ends when the position error exceeds 100 m. A technical limit of
  1200 s only bounds the simulation; the full oracle S5 always reaches it and is flown only in the component cell.
- **AI log** starts when GNSS returns; at most the last 240 s before the boundary are read; labels up to 600 s of
  blind flight; the module stays on for the whole blind leg.
- **Same track.** The mission is one straight line: after the pattern the vehicle returns to the original track
  and crosses the boundary at the point of the first crossing (D_out 200–750 m).
- **Size.** 132 measured cases (11 days × 12 starts) + 45 Dryden cases; 75 flights per case at sensor scale 1 plus
  10 at scales 0.1 and 0.01 (sweep, 2 cycles) = 15,045 flights, 8 methods each, component study on sweep / 2
  cycles / 8 m/s.

## 6. Cost on GitHub

- Private repository: the free plan has 2,000 minutes per month. The small grid costs about 800–1,800 minutes, nearly the whole quota; the final grid costs about 24,000 minutes, which is not enough.
- Public repository: free with unlimited minutes on standard runners, and the runners have 4 cores instead of 2 (twice as fast).
- So the repository must be made public before the final grid, or the grid must run on another machine.
- Keep runs short: split into batches and avoid pointless re-runs.

- 2026-12-07 diagnosis (single flights, sweep, 2 cycles, 8 m/s): (1) with standard Dryden gusts every method that enters with one wind value leaves the 100 m corridor after 70-180 s, even with the true mean wind and the true drag coefficient, so the methods cannot be told apart there; (2) the 20 s run-up was too short compared with the hundreds of seconds of steady flight of the straight arm, `T_APP` is now 60 s (D_out 200-1300 m, at most about 710 s between the crossings); The filter variant that estimated the drag coefficient online (S0k, S1k) gave no gain and was removed. The `check` grid has a low-gust case (intensity 0.1) next to the standard one.
- 2026-12-07 (3DR Solo): entry speeds are 2, 5, 8, 11 m/s (14 m/s removed: the Solo reaches about 14.5 m/s at its 20 deg tilt limit and its drag was measured only up to 12.2 m/s); lead-in 500 m (62.5 s at 8 m/s); run-up 30 s.
