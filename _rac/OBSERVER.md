# Observer and AI module

Version 0.1, 2026-12-06. This is the core of the study. Any section marked "proposal" is not yet decided.

Notation: $v$ ground velocity (north–east frame), $w$ horizontal background wind, $R(\psi)$ body → earth rotation matrix for heading $\psi$, $u = R^\top (v - w)$ air velocity in the body frame, $a$ horizontal specific force measured by the accelerometer (body frame), $b$ accelerometer offset, $m$ mass.

## 1. Baseline filter: PX4 EKF2 (source code read, main branch, 2026-12-06)

Files `src/modules/ekf2/EKF/aid_sources/drag/drag_fusion.cpp`, `params_drag.yaml`, `params_wind.yaml`, `covariance.cpp`.

**Measurement.** For a multirotor the thrust lies along the body z axis, so the horizontal specific force in the body frame is drag only:

$$\hat a_i = -\tfrac12\,\frac{\rho}{B_i}\,u_i\,\lVert u\rVert \;-\; M\,u_i , \qquad i\in\{x,y\}$$

- $B_i$ = `EKF2_BCOEF_X/Y` (ballistic coefficient, default 100 kg/m²): body drag, quadratic.
- $M$ = `EKF2_MCOEF` (default 0.15 1/s, scaled by $\sqrt{\rho/\rho_0}$): rotor drag, linear.
- Innovation: $\hat a_i - (a_i - b_i)$; measurement noise `EKF2_DRAG_NOISE` = 2.5 (m/s²)²; 5σ rejection gate; the two axes are fused sequentially.

**Relevant states.** The wind $w$ (2 components) and the accelerometer offset $b$ are states. **The drag coefficients $B_i$, $M$ are fixed parameters and are not estimated.**

**Wind model.** Random walk: $P_{ww} \mathrel{+}= q_w^2\,\Delta t$ with $q_w$ = `EKF2_WIND_NSD` = 0.05 m/s/√s fixed, added only while the variance is below its initial level.

**Three weak points the extension targets:**
1. If the drag coefficient is wrong, the estimated wind is wrong with it and cannot correct itself.
2. The wind process noise $q_w$ is fixed and does not follow the actual turbulence level.
3. In straight flight with the heading held, wind and accelerometer offset cannot be separated (section 2).

## 2. Model used for the analysis, and observability conditions

Use linear drag along the body axes, $C = \mathrm{diag}(c_x, c_y)$ [1/s]:

$$a = -C\,R^\top(\psi)\,(v - w) + b + \varepsilon \tag{1}$$

Unknowns: $\theta = [\,w_N,\ w_E,\ c_x,\ c_y,\ b_x,\ b_y\,]$. The velocity $v$ comes from GNSS, $\psi$ from the magnetometer.

Written separately for each body axis $i$, with $r_i(\psi)$ the $i$-th row of $R^\top$:

$$a_i = -c_i\, r_i(\psi)\,v \;+\; r_i(\psi)\,\underbrace{(c_i w)}_{g_i} \;+\; b_i \tag{2}$$

The conditions can be read directly from (2):

| Motion | Consequence |
|---|---|
| $\psi$ and $v$ both constant (straight flight, heading held) | Each axis has only 1 equation for 4 unknowns. Only the sum $-c_i r_i v + r_i g_i + b_i$ is known. |
| $v$ changes, $\psi$ constant | $c_i$ can be separated. $r_i g_i + b_i$ stay stuck together: **wind and accelerometer offset cannot be separated**. |
| $\psi$ changes, $v = 0$ (hover, rotate heading) | $b_i$ and the product $g_i = c_i w$ can be separated. **$c_i$ cannot be separated from the wind magnitude.** |
| $\psi$ changes and $v$ changes | All three groups can be separated. |

So the pattern must have **both heading changes and airspeed changes**. This agrees with the papers read: Abeywardena 2014 (wind stuck to the offset), Shastry & Paley 2023 (drag coefficient unobservable at zero speed), Johansen 2015 (rank deficiency with the attitude held), Leishman 2014 (acceleration needed).

Note: a tilt-angle error $\delta\phi$ puts gravity into the horizontal axis by an amount $g\,\delta\phi$, which behaves like $b$. In (1), $b$ is the sum of the accelerometer offset and this part.

## 3. Classical estimate for phase C (least squares, closed form)

Equation (2) is **linear** in $\beta_i = [\,c_i,\ g_{i,N},\ g_{i,E},\ b_i\,]$. With samples $k = 1..n$ in the window:

$$a_{i,k} = \underbrace{[\,-r_i(\psi_k)v_k,\ \ r_i(\psi_k),\ \ 1\,]}_{\phi_{i,k}^\top}\,\beta_i + \varepsilon_{i,k}, \qquad \hat\beta_i = (\Phi_i^\top \Phi_i)^{-1}\Phi_i^\top a_i \tag{3}$$

Then $\hat w = \hat g_i / \hat c_i$ from each axis, with the two axes combined by inverse-variance weighting. The covariance of $\hat\theta$ follows from $\sigma^2(\Phi^\top\Phi)^{-1}$ through the transformation $g \mapsto g/c$.

Two points must be handled:
- **Non-white noise.** $\varepsilon$ is mostly gusts passing through $C$ and is correlated in time. The variance must be divided by the number of independent samples $n_\text{eff} \approx T / (2\tau)$, not by $n$.
- **Quadratic drag.** With the extra term $\lVert u\rVert u$, (3) is no longer linear; the solution of (3) is used as the starting point for Gauss–Newton.

## 4. Cramér–Rao bound and link to the blind distance

**Fisher information** of one window, from (1), with $H_k = \partial a_k/\partial\theta = [\,C R_k^\top,\ -\mathrm{diag}(u_k),\ I\,]$:

$$J = P_0^{-1} + \sum_k H_k^\top \Sigma_\varepsilon^{-1} H_k, \qquad \mathrm{cov}(\hat\theta) \succeq J^{-1} \tag{4}$$

**From parameter error to drift rate.** In phase D there is no GNSS and the velocity is inferred from drag: $\hat v = \hat w + R\,\hat u$, with $\hat u = -\hat C^{-1}(a - \hat b)$. Differentiating:

$$\delta v = \underbrace{[\,I,\ \ -R\,\mathrm{diag}(u/c),\ \ R\,C^{-1}\,]}_{G(\psi_D,\,u_D)}\ \delta\theta, \qquad \sigma_\text{drift}^2 = \mathrm{tr}\big(G\,J^{-1}G^\top\big) \tag{5}$$

**Predicted distance** when the velocity error is nearly constant: $L^*_W \approx V \cdot (W/2) / \sigma_\text{drift}$.

An important consequence of (5): what determines the distance is the **combination** $G\,\delta\theta$, not the error of each parameter on its own. The wind error and the offset error can both be large and still cancel in the inbound direction. Therefore the phase C result must be fed into the filter **with the full covariance matrix**, not just the individual variances.

**Trial calculation** (`scripts/observability.py`; background wind 5 m/s, gusts σ = 1 m/s with τ = 10 s, GNSS velocity error 0.05 m/s, prior on $b$ of 0.8 m/s², inbound at 5 m/s, W = 100 m). This is a theoretical bound with constant background wind, not a simulation:

| Pattern | Predicted L* after 30 s | 60 s | 120 s | 300 s |
|---|---|---|---|---|
| straight, heading held | 36 m | 36 | 36 | 36 |
| circle, heading fixed | 37 m | 38 | 38 | 38 |
| hover + rotate heading | 116 m | 146 | 174 | 204 |
| out-and-back on 2 perpendicular lines, 3 speeds | 103 m | 153 | 255 | 434 |
| figure-eight + heading sweep | 119 m | 166 | 228 | 357 |
| square, heading along the side | 84 m | 200 | 278 | 435 |
| circle, heading along the tangent | 118 m | 197 | 276 | 436 |

Reading the table:
- Without heading changes almost nothing is learned, however long the flight.
- Hovering and rotating the heading is good at first but levels off, because the drag coefficient cannot be separated.
- The circle with heading along the tangent is the simplest pattern that reaches the top level.
- The absolute values depend on unsourced assumptions (gust σ, τ, priors). Only the ranking should be trusted, and it must be checked in simulation.

## 4b. Theoretical speed grid (2026-12-06)

`scripts/speed_grid.py`. Phase C is a circle with heading along the tangent, 120 s. In phase D the position error has two parts: parameter error (growing with $T$) and slowly changing wind (random walk $q$ = 0.05 m/s/√s, growing with $T^{1.5}$):

$$e(T)^2 = T^2\,\mathrm{tr}(G J^{-1} G^\top) + \tfrac{2}{3}\,q^2 T^3, \qquad L^* = V_D \cdot T^*,\ \ e(T^*) = W/2$$

### W = 100 m: predicted L* [m]

| Background wind | Pattern-flight speed | Blind flight 2 m/s | 5 m/s | 8 m/s | 11 m/s | 14 m/s |
|---|---|---|---|---|---|---|
| 0 m/s | 2 m/s | 115 | 203 | 205 | 199 | 194 |
| 0 m/s | 5 m/s | 89 | 286 | 341 | 311 | 284 |
| 0 m/s | 8 m/s | 68 | 241 | 459 | 502 | 449 |
| 0 m/s | 11 m/s | 58 | 192 | 407 | 629 | 673 |
| 0 m/s | 14 m/s | 53 | 165 | 338 | 582 | 801 |
| 2 m/s | 2 m/s | 110 | 211 | 227 | 225 | – |
| 2 m/s | 5 m/s | 90 | 271 | 343 | 329 | – |
| 2 m/s | 8 m/s | 70 | 238 | 441 | 500 | – |
| 2 m/s | 11 m/s | 60 | 194 | 399 | 604 | – |
| 5 m/s | 2 m/s | 106 | 217 | 246 | – | – |
| 5 m/s | 5 m/s | 91 | 262 | 348 | – | – |
| 5 m/s | 8 m/s | 72 | 236 | 426 | – | – |
| 8 m/s | 2 m/s | 106 | 218 | – | – | – |
| 8 m/s | 5 m/s | 91 | 260 | – | – | – |

### W = 200 m: predicted L* [m]

| Background wind | Pattern-flight speed | Blind flight 2 m/s | 5 m/s | 8 m/s | 11 m/s | 14 m/s |
|---|---|---|---|---|---|---|
| 0 m/s | 2 m/s | 218 | 397 | 408 | 398 | 388 |
| 0 m/s | 5 m/s | 173 | 542 | 666 | 617 | 567 |
| 0 m/s | 8 m/s | 134 | 466 | 870 | 976 | 889 |
| 0 m/s | 11 m/s | 115 | 377 | 783 | 1194 | 1302 |
| 0 m/s | 14 m/s | 105 | 326 | 661 | 1114 | 1519 |
| 2 m/s | 2 m/s | 209 | 412 | 450 | 449 | – |
| 2 m/s | 5 m/s | 176 | 518 | 669 | 652 | – |
| 2 m/s | 8 m/s | 138 | 461 | 840 | 972 | – |
| 2 m/s | 11 m/s | 118 | 381 | 769 | 1151 | – |
| 5 m/s | 2 m/s | 204 | 422 | 488 | – | – |
| 5 m/s | 5 m/s | 177 | 502 | 679 | – | – |
| 5 m/s | 8 m/s | 142 | 456 | 816 | – | – |
| 8 m/s | 2 m/s | 203 | 424 | – | – | – |
| 8 m/s | 5 m/s | 177 | 498 | – | – | – |

Speed grid: 2, 5, 8, 11, 14 m/s, i.e. from 2 m/s to near the maximum speed of 14.7 m/s (see below). A "–" means there is an inbound heading for which the air-relative speed exceeds 14.7 m/s. The circle radius grows with speed so that the centripetal acceleration does not exceed 2 m/s².

**Maximum speed of the SK8 airframe** (computed from `config/uav.toml`):
- 45° tilt limit (PX4 default): the maximum horizontal force equals the weight, 77.6 N, which balances the drag at **14.7 m/s** relative to the air.
- Counting thrust only (using 80 % of 210.7 N, 63° tilt): 20.4 m/s.
- If the drag coefficient follows the form with ½ρ (the doubt in CONFIG_CHECK item 9): 18.8 m/s instead of 14.7 m/s.
- Maximum ground speed = 14.7 minus the headwind.
- Drag has been calibrated only at 6.13–8.49 m/s; above that it is extrapolation.

Reading the tables:
- **Flying blind faster goes farther**, if phase C is flown at that same speed.
- **In each column, the best cell is in the row whose pattern-flight speed equals the blind-flight speed.** The errors of the drag coefficient, wind and offset cancel best at exactly the calibrated airspeed.
- Flying the pattern slowly and then flying blind fast brings almost no gain (wind 2 m/s, 2 m/s row: 211 → 227 → 225 m).
- No wind: 115 m at 2 m/s, 286 m at 5, 459 m at 8, 629 m at 11, 801 m at 14 m/s.
- The speed ceiling is set by the wind: with 2 m/s wind the blind flight is at most about 11 m/s; with 5 m/s wind about 8 m/s; with 8 m/s wind about 5 m/s.
- This is theory with linear drag. Real drag has an additional quadratic part, which may change the gain; it must be checked in simulation.

## 4c. Speed-sweep pattern, with physical checks (2026-12-06)

The pattern should not hold a single speed. The new "speed-sweep pattern" (`sweep()` in `scripts/observability.py`):

- continuous turning, heading along the tangent;
- ground speed oscillates sinusoidally between 2 m/s and the peak speed, period 40 s;
- centripetal acceleration held at 2 m/s², so slow means tight turns and fast means wide turns;
- the peak speed is lowered step by step until the whole trajectory satisfies: horizontal acceleration ≤ 3 m/s² (PX4 `MPC_ACC_HOR` default, quoted from memory, to be checked against the source code) and tilt angle ≤ 45° (horizontal thrust = m·a + quadratic drag).

| Background wind | Ground-speed range | Max horizontal acceleration | Max tilt angle | Max airspeed | Width of the flight area |
|---|---|---|---|---|---|
| 0 m/s | 2–14 m/s | 2.2 m/s² | 43° | 14.0 m/s | 195 m |
| 2 m/s | 2–13 | 2.2 | 45° | 14.4 | 148 m |
| 5 m/s | 2–10.5 | 2.1 | 44° | 14.3 | 110 m |
| 8 m/s | 2–6.5 | 2.0 | 44° | 14.2 | 48 m |

Predicted L* [m], W = 100 m, 120 s of pattern flight, compared with the single-speed circle (the best of the fixed speeds in that column):

| Background wind | Pattern | Blind flight 2 m/s | 5 | 8 | 11 | 14 |
|---|---|---|---|---|---|---|
| 0 | sweep 2–14 | 100 | 277 | 459 | 602 | 685 |
| 0 | single speed, best | 115 | 286 | 459 | 629 | 801 |
| 2 | sweep 2–13 | 98 | 269 | 441 | 569 | – |
| 2 | single speed, best | 110 | 271 | 441 | 604 | – |
| 5 | sweep 2–10.5 | 96 | 263 | 414 | – | – |
| 5 | single speed, best | 106 | 262 | 426 | – | – |
| 8 | sweep 2–6.5 | 100 | 260 | – | – | – |
| 8 | single speed, best | 106 | 260 | – | – | – |

Observation: a single sweep pattern reaches 85–100 % of the best level at every blind-flight speed, without knowing in advance at which speed the blind flight will be. A single-speed pattern is good only when it matches the blind-flight speed; a mismatch costs up to half. Limitation: the Fisher information still uses linear drag; simulation is needed to confirm.

The table above lowers the peak speed according to a known wind. In practice the wind is not known in advance: one 2–14 m/s command is used for every day and the vehicle slows down by itself when flying upwind; the result is nearly equal (docs/SIM.md).

## 5. AI module (proposal)

> A newer version, with full inputs/outputs of each block: [ARCHITECTURE.md](ARCHITECTURE.md). The part below is kept as history.

**Role.** The least squares of section 3 treats the background wind as constant and the noise as Gaussian. Real wind is neither. The AI module corrects three things the closed-form solution cannot:
1. correct the estimate $\hat\theta_{LS}$ when the wind has a trend within the window;
2. give an honest covariance (accounting for correlation and turbulence level);
3. give the wind process noise $q_w$ for the filter to use in phase D, instead of the fixed value 0.05.

**Prediction target.** Not the mean wind within the window, but the mean wind **over the coming interval $T_D$**, because that is what determines the drift. When training with Dryden this value is known in advance.

**Input** (5 Hz, window up to 300 s, normalised with fixed constants):
- $a_x, a_y$; $R^\top v$ (2); $\sin\psi, \cos\psi$;
- the least-squares residual $e_k = a_k - \phi_k^\top\hat\beta$ (2);
- global vector: $\hat\theta_{LS}$, diagonal of $J^{-1}$, window length.

**Architecture.** 3-layer 1D-CNN (16–32 channels) → mean and standard-deviation pooling over time → concatenate the global vector → 2-layer MLP. Target below 50 thousand parameters. Inference runs only once, at the end of phase C.

**Output** as a residual around the physical solution:

$$\hat\theta = \hat\theta_{LS} + S\,\Delta_\text{NN}, \qquad \Sigma = L L^\top, \qquad q_w = \mathrm{softplus}(\cdot) \tag{6}$$

$S$ is a fixed scale per parameter; $L$ is a 6×6 lower-triangular matrix (diagonal through softplus). When $\Delta_\text{NN} = 0$ the module returns exactly the classical solution, so the worst case is no worse than the classical baseline if $\Sigma$ is right.

**Loss function** (Gaussian maximum likelihood, plus a term for the drift):

$$\mathcal L = \tfrac12 (\theta - \hat\theta)^\top \Sigma^{-1} (\theta - \hat\theta) + \tfrac12 \log\det\Sigma \;+\; \lambda\,\Big[\tfrac{\lVert \delta v_D\rVert^2}{s_D^2} + \log s_D^2\Big] \tag{7}$$

Here $\delta v_D$ is the true velocity error in phase D computed from (5) with $\hat\theta$, and $s_D^2 = \mathrm{tr}(G\Sigma G^\top) + q_w^2 T_D$ is the variance the module predicts itself. The second term forces the module to optimise exactly what is needed: the combination $G\,\delta\theta$ and its uncertainty.

**Training.** Simulation data with Dryden wind only. Wide randomisation: background wind, turbulence intensity and length scale, drag coefficient (±30 %), sensor offsets, pattern, speed, duration. No real measured wind.

**Feeding into the filter.** One Kalman update with the pseudo-measurement $z = \hat\theta$, $R = \Sigma$, $H$ selecting the states $[w, b]$ and the drag coefficient (the drag coefficient is added as a state of the baseline filter). Then the wind process noise is set to $q_w$.

**Comparison that isolates the AI contribution:** same pattern, same data; (a) $\hat\theta_{LS}$ only, with the formula covariance; (b) $\hat\theta_{LS}$ with hand-tuned $n_\text{eff}$; (c) the AI module.

## 6. Comparison with the literature (read in full, 2026-12-06)

The numbers below must be checked against the PDFs before being cited.

| Paper | States and measurements | Drag model | Drag coefficient | Accelerometer offset | Uncertainty | Result |
|---|---|---|---|---|---|---|
| PX4 EKF2 (source code) | wind and offset are states; measures horizontal specific force | quadratic + linear | fixed parameter | state | EKF covariance, fixed $q_w$ | – |
| Chen, Revard, Bai, Jacob, "Comparison of Nonlinear Filters for Quadcopter Wind Estimation" | $(x, v_r, q, v_w)$; measures GPS position, accelerometer, magnetometer; GPS velocity not used | quadratic, body frame: $f_d = -\tfrac12\rho D\lVert v_r\rVert v_r$ | calibrated beforehand by regression, needs an anemometer | assumed fully calibrated | EKF covariance | real flight, hover: horizontal wind RMSE 1.0–1.5 m/s; the invariant EKF is best on average |
| Wetz, Wildmann, Beyrich, AMT 14 (2021) | no filter; algebraic inversion from the pitch angle | quadratic, drag area depends on pitch angle: $c_dA = 0.03 - 0.047\,\theta$ | calibrated against a wind mast | not considered; mounting-angle error up to ±4.3° | none | hover: 0.25 m/s (10-minute mean), 0.35 m/s (2 minutes) |
| van Baasbank, TU Delft thesis 2023 | 15-state particle filter, drag coefficient is a state | linear is good at low airspeed, quadratic is good from about 13 m/s | re-tuned against an anemometer; differs between hover and flight (0.14 / 0.55 / 1.70) | none | particle filter | 0.4–3.0 m/s; poor when flying downwind |
| Schiano et al., IMAV 2014 | no estimator | quadratic, measured in a wind tunnel, propellers not spinning | $c_dA$ 0.012–0.015 m², changes with heading | – | – | drag measurements only |
| Allison, Bai, Jayaraman, arXiv:1907.05720 | LSTM 2×100 (about 122 thousand parameters), stand-alone; input: position, tilt angles, 1 s window | hidden in the weights | hidden in the weights | none | none | simulation; trained on piecewise-constant wind, tested on Dryden and LES; each trajectory type needs its own network |
| Revach et al., KalmanNet, arXiv:2107.10043 | GRU replaces the Kalman gain computation | – | – | – | **covariance dropped entirely** | equal to or better than the EKF under model mismatch; the small version has about 25 thousand parameters |

**Gaps that the design of sections 3–5 fills:**
1. No paper estimates wind, drag coefficient and accelerometer offset **jointly** without a reference anemometer. All of them fix the drag coefficient beforehand or ignore the offset.
2. No machine-learning module **returns an uncertainty**. Allison runs stand-alone, KalmanNet drops the covariance. The design here keeps the EKF unchanged and only feeds in one pseudo-measurement with a covariance.
3. No paper links parameter error to **drift in blind flight** as in formula (5).

**Design adjustments drawn from the literature:**
- **The drag model must have both terms** $c_1 u + c_2\lVert u\rVert u$ (van Baasbank; PX4 does the same). Sections 2–4 use only the linear term to get a closed-form solution; the next step must extend this.
- **The prior on $b$ must be wide.** A mounting-angle error of 4.3° is equivalent to $g\sin 4.3° \approx 0.74$ m/s² (Wetz), larger than the accelerometer tolerance. Set to 0.8 m/s².
- **GNSS velocity error** of the NEO-M8N: 0.05 m/s (Wetz, Table B1). Used in the calculations.
- **No thrust model for the horizontal channel.** The PWM → thrust map is accurate only to about 10 % (van Baasbank). With the horizontal specific force of the accelerometer as in (1), thrust does not appear.
- **Input features for the network:** use residuals and differences instead of raw values (KalmanNet shows this is what lets the network work on sequences longer than in training). Section 5 already uses the least-squares residual.
- **Training on simple synthetic wind does transfer to other wind** (Allison: piecewise-constant wind → Dryden, LES), but the network depends on the trajectory type. Therefore the pattern, speed and duration must be randomised in training, or one network trained per pattern.
- **Reference level to compare against:** a filter with a pre-calibrated drag coefficient reaches a wind RMSE of 1.0–1.5 m/s in hover (Chen).

## 7. Next steps

- Check the ranking of section 4 with the 6-degree-of-freedom simulation.
- Extend (1)–(5) to the two-term drag model; see whether the pattern ranking changes.
- Find a source for the gust σ and τ (taken from the 3 real measured wind sets themselves, development part).
- Read Klein et al. (ICASSP 2022) on obtaining a covariance from KalmanNet; read the invariant-EKF paper by Chen, Bai, Taylor (ACC 2022).
- Implement Chen's invariant EKF as a comparison method.
