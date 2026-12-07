# Architecture v1 (SUPERSEDED on 2026-12-06 by ARCHITECTURE.md): observer + AI correction

Status: DESIGN, not implemented, no results. Replaces the proposal in OBSERVER.md section 5 (small network, branches by wind band, simpler outputs).

## 0. Overview

```
Normal flight ──GNSS lost──> Return to GNSS zone ──> Pattern flight (30–300 s) ──> Blind flight into GNSS-denied zone
 baseline filter only         baseline filter only     + Block 1 (every sample)       + Block 4 (extended baseline filter)
                                                       end of pattern: Blocks 2, 3
```

The extension has four blocks. With all four off, the system is exactly the baseline filter.

| Block | Name | When it runs | Job |
|---|---|---|---|
| 1 | Observer | throughout the pattern flight, 5 Hz | estimate the wind, drag coefficient, measurement offset |
| 2 | AI module | once, at the end of the pattern flight | slightly correct the estimate, give a correct confidence, give the wind change rate |
| 3 | Handover | once, at the start of the blind flight | load the result into the baseline filter |
| 4 | Blind flight | throughout the blind flight | baseline filter runs without GNSS, uses drag to hold the velocity |

Notation: $v$ ground velocity; $w$ wind; $u = R^\top (v - w)$ air-relative velocity in the body frame; $a$ specific force measured by the accelerometer (body x, y axes).

## 1. Block 1: observer

**Measurement model** (each body axis $i \in \{x, y\}$):

$$a_i = -k_i\,\lVert u\rVert\,u_i + b_i + \varepsilon_i \tag{A1}$$

**Unknowns** (6 numbers): $\theta = [\,w_N,\ w_E,\ k_x,\ k_y,\ b_x,\ b_y\,]$.
$k$ is the drag coefficient divided by the mass. $b$ lumps the accelerometer offset and the mounting-angle error (a tilt error $\delta$ gives $b \approx g\,\delta$).

**Input** (every 0.2 s, when a GNSS sample arrives):

| Signal | Size | Taken from |
|---|---|---|
| ground velocity $v$ | 2 | GNSS |
| attitude $R$ (body -> earth) | 3×3 | baseline filter |
| specific force $a_x, a_y$, averaged over 0.2 s | 2 | accelerometer |

**Algorithm** (the whole window is stored: at most 1500 samples × 7 numbers, very small):

1. Starting point: closed-form least squares with linear drag (OBSERVER.md section 3).
2. Gauss–Newton, 5 iterations on (A1), with a prior:
   $\hat\theta = \arg\min \sum_k \lVert a_k - h_k(\theta)\rVert^2/\sigma_a^2 + (\theta - \theta_0)^\top P_0^{-1} (\theta - \theta_0)$.
   Prior $\theta_0$: wind taken from the baseline filter; $k$ at its nominal value, $\sigma$ = 30 %; $b = 0$, $\sigma$ = 0.8 m/s².
3. Covariance $P_{LS} = \hat\sigma_a^2\,(J^\top J + P_0^{-1})^{-1}$, with $\hat\sigma_a^2$ from the residual.

**Output:**

| Signal | Size |
|---|---|
| $\hat\theta_{LS}$ | 6 |
| $P_{LS}$ | 6×6 |
| residual sequence $r_k = a_k - h_k(\hat\theta_{LS})$ | n×2 |
| sequence $\hat u_k$ (estimated airspeed, body frame) | n×2 |

**Origin and degree of novelty.**
- The solution method (nonlinear least squares, Gauss–Newton with a prior) is classical and very common; it is not a contribution.
- The measurement model (drag -> airspeed -> wind) already exists in PX4 EKF2 and in Chen, Revard, Bai, Jacob (same SK8 vehicle). Both keep the drag coefficient FIXED and estimate continuously, sample by sample.
- The idea of "estimating the current from the offset between the true position and the dead-reckoned position" exists for underwater gliders (Merckelbach 2016).
- What differs here: (1) the wind, drag coefficient and measurement offset are solved for jointly; (2) they are solved in batch over a flight pattern chosen to separate those three; (3) a full 6×6 covariance and the residual are returned for the next block. This is an improvement in how the method is used, not a new algorithm.

**Known weakness** (the reason for Block 2): steps 2–3 treat the wind as constant and the noise as independent between samples. Real wind has gusts lasting many seconds and drifts slowly, so $P_{LS}$ is overconfident and $\hat w$ is the mean wind during the pattern flight, not necessarily the wind during the blind flight.

## 2. Block 2: AI module

**Its job.** Read the residual that Block 1 cannot explain, then answer three questions:
1. By how much should the Block 1 solution be shifted? (e.g. the wind is drifting during the pattern flight)
2. By what factor is that solution actually less certain?
3. How fast will today's wind change in the next minute?

It does NOT estimate position, does not replace the filter, and does not run in normal flight. During the blind flight it does not run inference again; the only thing done is re-selecting the branch to get $q_w$ (section 4).

Interpretation: offline training with Dryden gives the network GENERAL knowledge of how wind fluctuates; the pattern flight is the step that TUNES TO TODAY (wind, drag coefficient, offset, branch selection). The network weights do not change in flight.

**Input:**

| Part | Contents | Size |
|---|---|---|
| Sequence (5 Hz) | $r_x, r_y, \hat u_x, \hat u_y, \sin\psi, \cos\psi$ | n×6, n = 150…1500 |
| Summary vector | $\hat\theta_{LS}$ (6), square root of the diagonal of $P_{LS}$ (6), pattern-flight duration (1), RMS residual magnitude (1) | 14 |

Normalised with fixed constants (not per flight).

Figure: [figures/ai_architecture.pdf](figures/ai_architecture.pdf), generated by `scripts/make_fig_ai.py` (requires matplotlib).

**Architecture: shared trunk + wind-band branches** (author's idea, 2026-12-06).

The shared trunk reads the sequence; the decision part is split into 9 branches, each covering a background-wind band 2 m/s wide, with bands overlapping by 1 m/s:

| Branch | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| Background-wind band [m/s] | 0–2 | 1–3 | 2–4 | 3–5 | 4–6 | 5–7 | 6–8 | 7–9 | 8–10 |

The branch is selected by the wind speed $W = \lVert\hat w_{LS}\rVert$ measured by Block 1, NOT guessed by the network. Because the bands overlap, $W$ always lies in two adjacent branches; the output is the weighted mean of those two branches, with triangular weights by distance to the band centre:

$$y = \sum_j \alpha_j(W)\,y_j, \qquad \alpha_j(W) = \max\big(0,\ 1 - |W - c_j|\big), \quad c_j = 1, 2, \dots, 9$$

Example $W$ = 4.3 m/s: branch 3–5 (centre 4) has weight 0.7; branch 4–6 (centre 5) has weight 0.3. This way the result does not jump when the wind is at a band edge, and a small error in $W$ does not select an entirely wrong branch. $W$ < 1 uses branch 1, $W$ > 9 uses branch 9.

| Part | Layer | In -> out | Parameters |
|---|---|---|---|
| Shared trunk | 1-D convolution, kernel 7, stride 2, ReLU | 6 -> 16 channels | 688 |
| | 1-D convolution, kernel 5, stride 2, ReLU | 16 -> 24 | 1,944 |
| | 1-D convolution, kernel 5, stride 2, ReLU | 24 -> 32 | 3,872 |
| | Pooling over time: mean and max; concatenate the summary vector | 32 -> 78 | 0 |
| Each branch | Fully connected layer, ReLU | 78 -> 32 | 2,528 |
| | Output layer | 32 -> 13 | 429 |
| **Total** | trunk 6,504 + 9 branches × 2,957 | | **33,117** |

In flight only the trunk and 2 branches are evaluated. Memory about 130 kB. Pooling over time allows sequences of any length; the receptive field of the last convolution layer is about 7 s, enough to see one gust.

Training: the whole network at once, with exactly the blending above; each branch receives a correction signal only from flights with wind in its band, the shared trunk learns from every flight.

**Output** (13 numbers) and safety constraints:

| Output | Size | Formula | Limit |
|---|---|---|---|
| shift $\Delta$ | 6 | $\hat\theta = \hat\theta_{LS} + 2\,\sigma_{LS} \odot \tanh(\Delta)$ | never shifts by more than 2 times Block 1's own uncertainty |
| inflation factor $s$ | 6 | $\Sigma = D\,P_{LS}\,D,\ D = \mathrm{diag}(e^{s})$, $s \in [\ln 0.5,\ \ln 8]$ | keeps the correlations of Block 1 |
| wind change rate $q_w$ | 1 | $q_w = 0.01 + \mathrm{softplus}(\cdot)$, capped at 0.5 m/s/√s | |

When the network returns 0 on every output, $\hat\theta = \hat\theta_{LS}$, $\Sigma = P_{LS}$: exactly the same as no AI.

**Safety gate.** If the input falls outside the range seen in training (RMS residual, airspeed range, duration), skip the AI and use Block 1 with a fixed inflation factor.

**Training** (offline, Dryden wind only, in the simulation `sim/quad.py`):
- Randomisation: background wind 0–10 m/s, turbulence intensity and length scale, drag coefficient ±30 %, sensor offsets, duration 30–300 s, flight pattern.
- Labels: true $k, b$; true wind (10 s mean) at times $\tau \in \{0, 15, 30, 60, 120\}$ s after the end of the pattern flight.
- Loss function (Gaussian maximum likelihood), $e_\tau = w(\tau) - \hat w$:

$$\mathcal L = \sum_\tau \Big[ e_\tau^\top S_\tau^{-1} e_\tau + \log\det S_\tau \Big] + e_{kb}^\top \Sigma_{kb}^{-1} e_{kb} + \log\det\Sigma_{kb}, \qquad S_\tau = \Sigma_{w} + q_w^2\,\tau\,I \tag{A2}$$

  $\Sigma_w$ is the wind uncertainty at the moment of handover, $q_w$ is the rate at which it grows. The network is penalised both for being overconfident and for being too cautious.
- Real measured wind (MoTUS, PIANO, Hartheim) is used for testing only.
- Sample count: planned 20,000 training flights + 2,000 test flights, background wind spread uniformly over 0–10 m/s so each branch sees about 4,000 flights; to be fixed with a learning curve (2,000, 5,000, 10,000, 20,000).
- Background-wind range: each flight has one background-wind level and the wind fluctuates around it; the level varies between flights (0–10 m/s). The network receives the wind level measured by Block 1 as an input, so it does not have to guess whether the wind is strong or weak that day.
- Architecture test: compare the network with wind-band branches against a single-branch network (same data, same trunk), per wind band. If branching is no better, report exactly that.

**In-flight cost:** one inference (trunk + 2 branches), on the order of a few tens of milliseconds on a microcontroller (estimate, not measured); memory about 130 kB.

## 3. Block 3: handover to the baseline filter

At the start of the blind flight, done exactly once:

| Action | Detail |
|---|---|
| Add 4 constant states to the filter | $k_x, k_y, b_x, b_y$, process noise 0 |
| Set the values | $[w, k, b] \leftarrow \hat\theta$ |
| Set the covariance of this 6-state block | $\leftarrow \Sigma$ (full 6×6, because the wind and drag-coefficient errors compensate each other) |
| Set the wind process noise | $\leftarrow q_w$ (the baseline filter uses a fixed 0.05) |
| Drag measurement of the filter | switched to (A1), with $k, b$ as states |

**Input:** $\hat\theta$ (6), $\Sigma$ (6×6), $q_w$ (1). **Output:** loaded baseline filter, 4 extra states.

## 4. Block 4: blind flight

The baseline filter runs as usual but without GNSS:
- prediction with the accelerometer and gyroscope;
- the barometer holds altitude, the compass holds heading;
- the **drag measurement (A1)** corrects the velocity: $u$ is inferred from $a$, and adding the wind $\hat w$ gives the ground velocity;
- the wind remains a filter state and keeps being updated. The accelerometer gives two things at once: integrating the acceleration tells how much the ground velocity changes (short term), and the drag tells the airspeed. The difference between the two is the wind. So **fast wind changes (a few seconds to a few tens of seconds) can still be tracked**; **slow wind changes (on the order of minutes)** are mixed with the accelerometer drift and cannot be separated. The fast/slow boundary depends on sensor quality and must be measured in simulation.

**Branch switching during blind flight** (author's idea, 2026-12-06). Each branch of Block 2 also has a $q_w$ value characteristic of its wind band. When the wind estimated by the filter, $\lVert\hat w(t)\rVert$, moves to another band, the two adjacent branches are re-blended with the same formula $\alpha_j(W)$ and $q_w$ is updated. The solution shift $\Delta$ and the inflation factor $s$ are used only once at handover and are not recomputed. Limitation: the longer the blind flight, the less reliable $\hat w$ is, so branch switching is trustworthy only in the first part; whether it helps must be tested (against keeping the branch fixed).

**Output:** estimated position $\hat p(t)$ and uncertainty $\sigma_p(t)$. From $\sigma_p$ the vehicle knows by itself when the error may exceed half the corridor.

## 5. Comparisons to separate the contributions

| Label | Configuration | Question answered |
|---|---|---|
| S0 | baseline filter, no return | lowest reference |
| S1 | return, pattern flight, baseline filter only (2 wind states, fixed drag coefficient) | does the pattern flight help |
| S2 | S1 + Blocks 1, 3, 4 (no AI, $q_w$ = 0.05) | what the observer adds |
| S3 | S2 + inflating $P_{LS}$ by the residual correlation (formula, no AI) | classical competitor of the AI |
| S4 | S2 + Block 2 | what the AI adds over S3 |
| S5 | $\theta$ and the future wind known exactly | upper bound |

## 6. Known risks

- The benefit of the AI module is unproven. If S4 does not clearly beat S3, the honest conclusion is that the AI is not needed, and the main contribution is S1–S2.
- Dryden is stationary wind around a mean value; real wind drifts over hours. This gap is what the test on real wind measures.
- (A1) uses quadratic drag following the SK8 paper; at low speed quadrotor drag is close to linear (van Baasbank). A fixed linear term may have to be added.
