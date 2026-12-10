# Literature read

> **2026-12-07: the airframe is now the 3DR Solo (`config/uav_solo.toml`).** Numbers and results in this file that come from the earlier airframes are out of date; old results are in `_rac/`. The current plan is `docs/PLAN.md`; design ideas mentioned below that are not in that plan (hover pattern, an AI that reports the wind, a batch observer) were dropped.

Updated 2026-12-06. All papers below were read in full. **Before quoting a number in a paper, open the PDF and check it again**, because most were read through text extracted from the PDF. Bibliographic details (title, page numbers, DOI) also need checking at writing time.

## A. Flight patterns for estimating wind, drag, sensor offsets

| Paper | Real / simulation | Takeaway |
|---|---|---|
| Shastry & Paley, IEEE L-CSS 2021, "UAV State and Parameter Estimation in Wind Using Calibration Trajectories Optimized for Observability" | Simulation | **Closest to this topic.** IMU + ground-velocity sensor; 23-state UKF including wind, drag coefficient, accelerometer and gyroscope offsets. Optimised double Lissajous trajectory, heading amplitude 2.49 rad, about 0.22 Hz, 60 s window. The filter fails 92 % of the time with a hand-designed trajectory, 4 % with the optimised one. Duration not studied, no comparison with simple patterns, no GNSS loss. |
| Shastry & Paley, IJRNC 2023 | Real indoor flight | The drag coefficient is unobservable at zero speed. 3D ellipse pattern. Estimates biased high by 50–86 %. |
| Hattenberger, Bronz, Condomines, IMAV 2022, "Evaluation of drag coefficient for a quadrotor model" | Simulation + real flight | 40 m square at 2 m/s, least squares for k/m and wind jointly. Simulation error below 4 %; outdoors 35–52 % low with gusts; the square's corners give bad results. |
| Hattenberger et al., IMAV 2021 | Real flight | Hovering in place and rotating the heading converges smoothly (10–20 s indoors); the square is less stable. |
| Bramati et al., JTECH 2024 | Real flight (hexacopter) | Out-and-back flights at several speed steps on two perpendicular lines. A pair of opposite legs separates constant wind from drag; one pair is not enough (4 unknowns, 2 equations). The drag coefficient changes with speed below about 8 m/s. RMSE about 0.65 m/s. |
| González-Rocha et al., JGCD 2019, "Sensing Wind from Quadrotor Motion" | Real flight | Drag is linear in speed and independent of sideslip angle. Calibration done only in calm air. RMSE 0.4–0.9 m/s. |
| Palomaki et al., JTECH 2017 | Real flight | Hover only. RMSE about 0.3–0.5 m/s with a 10 s mean; one flight was off by −0.77 m/s. |
| Faessler, Franchi, Scaramuzza, IEEE RA-L 2018 | Real flight | Compares a circle and a horizontal figure-eight. The drag coefficient identified on the circle transfers better. The coefficient depends on speed (0.544 at 4 m/s; 0.425 at 2.8 m/s). |
| Leishman et al., IEEE CSM 2014, "Quadrotors and Accelerometers" | Real flight | Rotor drag model. The drag coefficient is observable only when flying with acceleration. Time constant m/μ. |
| Abeywardena et al., 2014 | Real flight | Wind and accelerometer offset are lumped together in the accelerometer measurement (offset + k·wind); they can be separated only through the velocity dynamics with an external measurement. |
| Hausman et al., 2016 / RA-L 2017; Preiss et al., IJRR 2018 | Simulation + real flight | The figure-eight is nearly equal to the star (0.102 and 0.105 m), the optimised trajectory 0.055 m. For the accelerometer offset, hand-designed patterns are nearly as good as the optimum. No wind or drag; duration not studied. |
| Grebe et al., MFI 2021 | — | Camera-IMU calibration. Method reference only. |

## B. Wind estimation without an airflow sensor, fixed wing

| Paper | Takeaway |
|---|---|
| Rautenberg et al., 2018 | The circle is best. Standard deviation 0.22 m/s with 240 s, 0.41 m/s with 60 s. Two circles are not enough. |
| Bonin et al., 2013 | One circle of about 30 s gives an error of about 1.1–1.2 m/s and 15°. |
| Mayer et al., IJMAV 2012 | A long window is worse when the wind changes fast (2.62 versus 0.84 m/s) and better when it changes slowly (0.22 versus 0.27). A small radius is better. Binning by heading angle is more robust. |
| Cho et al., IEEE TAES 2011 | One circle is enough (about 60 s in simulation, 30 s in real flight). Gusts are the main failure mode. |
| Johansen et al., ICUAS 2015 | With the attitude held, the observability matrix has only rank 2 of 4; the heading must change to see the crosswind. |

## C. Observability

| Paper | Takeaway |
|---|---|
| van Breugel, CDC 2021 (arXiv:2106.03974) | Analytical study. In straight flight the wind direction is unobservable. An airflow-angle sensor is needed. |
| Cellini et al., 2026 (arXiv:2511.08766) | Simulation for the wind; heading changes needed; assumes an airflow sensor; real flight for altitude only. AI-assisted Kalman filter (AI-KF). |

## D. Novelty check of the idea "GNSS lost → fly out → estimate → fly in"

| Paper | Real / simulation | Overlap |
|---|---|---|
| Rigoni, Scremin, Conti, arXiv:2410.02442 (2024) | Real flight data, return phase only simulated from logs | No. Returns to the take-off point, wind measured by an added anemometer, no re-entry. |
| Lee et al., arXiv:1901.09513 (2019) | Simulation + 2 real glider missions | Partial overlap in mechanism. Surfaces to get GPS, uses the drift to estimate the current field. No pattern design, no stopping rule, the estimate is not used for the next leg. |
| Merckelbach, Biogeosciences 13 (2016) 6637–6649, doi:10.5194/bg-13-6637-2016 | Real | Partial overlap in mechanism. Adds a Kalman filter for the tidal current. Warning: using the freshly estimated current for the next leg helps only when the current changes slowly compared with the duration of that leg. |
| Prentice & Roy, "The Belief Roadmap" | Simulation | No. Chooses a path through well-localised regions to reduce position error; does not estimate wind or parameters. |
| Gallo & Barrientos, arXiv:2108.05188 (2021) | Simulation, 100 runs per scenario | No. Fixed wing with a Pitot tube; holds the wind at its last value and then flies blind. Error 1.52 % of the distance with constant wind, 7.18 % with changing wind; the wind change after GNSS loss accounts for almost all of the error (7121 of 7428 m). |

**Novelty conclusion:** among the papers read, none does the full loop of GNSS loss, flying out, flying a pattern to estimate the wind together with the drag coefficient and sensor offsets, then flying back in and measuring by blind distance. When writing, only "to the best of our knowledge" should be used.

## Takeaways for the grid

These were the takeaways when the papers were read. What was finally adopted is in `docs/PLAN.md`: four patterns (sweep, circle, eight, cross) whose speed changes all the time between 2 and 11 m/s; the hover pattern, the star and the stopping rule were not adopted.

- **Candidate patterns:** circle; figure-eight with wide heading sweep; out-and-back at several speeds on two perpendicular lines; hover in place and rotate the heading; star.
- **Poor controls:** square; straight line with heading held.
- **Duration:** 30–300 s, with a stopping rule based on heading coverage.
- **Speed:** calibrate at the very speed that will be flown inbound, because the drag coefficient changes with speed.
- **Heading changes and acceleration are required**, otherwise the crosswind and the drag coefficient are unobservable.
- **Report by level of wind change**, because a long window helps only when the wind changes slowly.

## Not yet read

- Vanegas & Gonzalez, Sensors 2016 (UBNAV): could not be downloaded; of little relevance.
- Merckelbach, Briggs, Smeed, Griffiths 2008, "Current measurements from autonomous underwater gliders": original paper of the glider method.
- Chen & Bai, IEEE TAES 2026: source of an earlier airframe (SK8) that is no longer used.
