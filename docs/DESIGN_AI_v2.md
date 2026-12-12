# AI filter, second design (proposal, 2026-12-12; nothing of it is built or trained)

Status: a proposal for approval. Every size and rate below is design. Sources are named where an idea is taken
from the literature.

## 1. What the probes say (three single flights each, `docs/probes/`)

| Blind leg at 11 m/s, corridor 100 m | Distance |
|---|---|
| Default filter | 1.6 - 2.8 km |
| Everything at the boundary right (bias, attitude, drag scale, wind at that moment), then no help | 2.2 - 4.0 km |
| The same with the wind process noise x10 | 2.5 - 3.4 km (better in 4 of 6 legs, worse in 2) |
| The same with the true wind given all the way | > 13 km (time limit) |

- The accelerometer bias is the part of the boundary state that matters most (`entry_2026-12-11.md`).
- Correcting one quantity alone (wind, or drag scale) often makes the leg shorter: the errors of the default filter
  make up for each other (`ladder_2026-12-11.md`, `best_2026-12-12.md`).
- In blind flight the filter can see part of the wind change (follow ratio 0.1 - 0.3 with the noise x10), not most
  of it; carrying the trend of the last 60 s forward is harmful (`follow_2026-12-12.md`).

Consequence: without a new source of information the reachable gain is of the order of tens of percent, not a
factor. The design aims at that and says so.

## 2. Parts

**A. Calibration during the pattern (no AI).** The filter estimates the drag scale together with wind and
accelerometer bias while GNSS is available (the "drag-scale estimate" filter of the 2026-12-11 run: on the pattern
it brought the drag-scale error from 7.4 % to 2.6 % and the bias error from 0.064 to 0.024 m/s^2).

**B. Wind-change measurement in blind flight (AI).** A small recurrent network (GRU, about 10 000 parameters).
- Input, every 0.2 s: drag innovation (2), air-relative velocity and ground velocity estimated by the filter, in
  the heading frame (4), tilt and collective thrust (3), vibration level of accelerometer and gyro (2), heading and
  height innovation (2); plus a fixed "wind profile of this flight" from the pattern: mean wind relative to the
  track (2), size and rate of its fluctuation (2), calibration reached (2). No true wind, no true position, no
  time since the loss, no filter covariance.
- Output, every 1 s: the change of the wind over that second in the heading frame (2) and its standard deviation (2).
- Coupling: the output is fused into the filter's wind states as a measurement with that variance (a Kalman
  update, `EKF.fuse`), never added directly. A network that is unsure changes nothing. The idea of a learned
  measurement with a learned uncertainty in an EKF is from AirIO (Qiu et al., arXiv 2501.15659) and, with a
  constant uncertainty, from Cioffi et al. (arXiv 2210.15287); there the measurement is velocity or displacement,
  here it is the wind change, because the probes show the wind change is what is missing.

**C. Adaptation in flight (AI).** While GNSS is available, a copy of the filter that is denied GNSS runs alongside
(from the return into the GNSS zone to the boundary, about 300 s). The network runs on the copy; its target is the
wind of the filter that has GNSS. Only the linear output layer is adapted, by recursive least squares with
forgetting (closed form, no gradient steps, no window length to choose), and one scale factor on the reported
standard deviation is set from the errors seen. In blind flight the output layer is frozen. The split into a
learned basis and a few linear coefficients adapted online is from Neural-Fly (O'Connell et al., Science Robotics
2022), where it is used for control with full state feedback, not for navigation during an outage.

## 3. Training (Dryden wind only)

- Target: the wind of a teacher filter that has GNSS on the same flight, not the true wind (the true wind alone
  made the blind leg shorter in the probes).
- Stage 1: flights are simulated once and recorded; the network is trained on the records (Gaussian negative
  log-likelihood, so that the reported uncertainty is honest). No gradient through the filter.
- Stage 2: flights are simulated again with the network in the loop and recorded, and training continues; two
  rounds.
- Size proposed: 600 training flights, pattern and cycles drawn at random, blind at 11 m/s. Time: unknown until
  measured; the estimate is under one hour per round on GitHub Actions.
- To check first: whether the Dryden series used for training contain the slow change seen in the measured
  wind (0.3 - 0.8 m/s over minutes). If not, the training wind does not contain what the network must learn.

## 4. What it must beat, decided before any training

Reference without AI: part A plus a fixed wind process noise x10 in blind flight ("calibrated, open wind"). It
costs no training. The AI (parts B and C) is worth having only if it flies farther than this reference.

Order of work, each step a short run:
0. Reference without AI on the 15 measured wind cases, one configuration (circle x2, run-up 60 s, 11 m/s), both
   arms: default filter, part A alone, part A with wind noise x3 and x10. 15 flights, no training.
1. The Dryden check of section 3.
2. Training (only after approval of the numbers measured in step 0 and 1).
3. The same 15 flights with the AI.

## 5. Risks

- The information may be too weak for any network: the probe gives a follow ratio of 0.1 - 0.3 for the filter in
  the most favourable case.
- Probes are three flights; step 0 is the first test on all 15 wind cases.
- The calibration of part A gave no gain in blind distance by itself in the 2026-12-11 run; its value is expected
  only together with the open wind noise, which is not yet tested on a real (not oracle) calibration.
