# Trial grid, run of 2026-12-06

Source: workflow run https://github.com/nxbnxb1/gnss-denied-uav-wind-relearn/actions/runs/47631962372 (commit `951838c`). The second part of this file is the unedited report produced by `scripts/merge_grid.py`.

## Reading of the result (preliminary)

Scope: simulation only; 828 flights (540 Dryden, 288 measured from 3 Hartheim days with light wind); sensor errors ×1; AI trained on 2,700 Dryden flights.

1. **The pipeline checks pass.** No flight failed; the no-pattern method gave identical results on every machine (414 of 414 groups); a realistic method beat the full oracle in 0.2 % of cases.
2. **The pattern flight gave no measurable gain.** S1 vs S0: +1 % (90 % interval −2 … +4 %). By the rule set before the run (docs/GRID_PLAN.md), this means: stop and revisit the idea before running the final grid.
3. **The observer and the AI module gave no gain either.** S2 vs S1: +1 % (−4 … +4 %). S4 vs S2: −2 % (−8 … +2 %) for W = 100 m; for W = 200 m the AI was slightly harmful (−2 %, interval −9 … −1 %), and the component study points at its wind-change-rate output q (removing it: +6 %).
4. **Why (component study).** Giving the filter the true drag coefficient changed nothing (0 %), the true bias changed nothing (−2 %), but giving it the true wind at every instant of the blind leg gave +85 %. So in this simulation the blind distance is limited by how the wind changes AFTER hand-over, not by how well wind, drag coefficient and bias are known AT hand-over. The pattern flight can only improve the latter.
5. **Large head-room remains** (full oracle vs full method: +174 %), but it is head-room in knowing the future wind, which nothing measured before hand-over provides.
6. **Faster blind flight goes farther** (median 870 m at 11 m/s, 660 m at 8 m/s, 440 m at 5 m/s for S1), as the theory predicted.
7. **The AI training had not converged** (validation loss 5.1 → 3.2 → 2.1 for 675 → 1,350 → 2,700 flights). So "the AI does not help" is not established by this run; point 4 however says that better estimates of drag coefficient and bias would not help anyway.

## Limits of this run

- The navigation filter is a reduced EKF written for this study, not the PX4 code. The baseline may be better or worse than a real PX4.
- Sensor errors are design assumptions. In particular the accelerometer bias is 0.10 m/s² (1σ) and the drag coefficient is known to ±15 %. The earlier theoretical analysis, which predicted that heading changes are essential, assumed a much larger bias (0.8 m/s²) and a ±30 % drag coefficient. The conclusion in point 2 may change with larger errors; this has not been tested.
- Measured wind: only one data set (Hartheim, 3 development days, light wind). The other two sets could not be downloaded yet.
- The wind is a function of time only (a fixed-point record); the vehicle does not sample a spatial field.
- The no-pattern method still flies straight with GNSS for the same time, with the baseline filter estimating wind. A comparison against "go blind immediately" was not run.

---

# Grid report

Commit `951838c`, grid `small`. Flights finished: 828 of 828 planned in 20 shards; 6486 result rows; 0 flights raised an error.

Wind: dryden 540 flights, hartheim 288 flights.

## 1. Checks

- Placebo / determinism: S0 (no pattern) gave identical results across pattern levels and machines in 414 of 414 groups.
- Oracle: a realistic method beat the full oracle S5 by more than 2 % in 12 of 5244 cases (0.2 %; should be small).
- Censoring (still inside the corridor at the time limit), W = 100 m: S0 4 %, S1 4 %, S2 6 %, S4 5 %, S5 87 %.

## 2. Blind distance, W = 100 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at hand-over [m/s] | k error | bias error [m/s²] |
|---|---|---|---|---|---|---|---|
| S0 | 631 | 426 | 930 | 828 | 0.98 | 6 % | 0.33 |
| S1 | 627 | 432 | 1017 | 828 | 0.36 | 6 % | 0.10 |
| S2 | 655 | 421 | 1060 | 828 | 0.80 | 14 % | 0.18 |
| S3 | 632 | 416 | 1009 | 828 | 0.80 | 14 % | 0.18 |
| S4 | 651 | 416 | 981 | 828 | 0.81 | 12 % | 0.15 |
| S5 | 1913 | 1202 | 2480 | 828 | 0.80 | 0 % | 0.00 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| pattern flight vs none (baseline filter) | S1 vs S0 | +1 % | -2 % … +4 % | 828 (48) | negligible |
| observer (Block 1) vs baseline filter | S2 vs S1 | +1 % | -4 % … +4 % | 828 (48) | negligible |
| classical inflation vs plain observer | S3 vs S2 | -0 % | -2 % … +0 % | 828 (48) | negligible |
| AI vs plain observer | S4 vs S2 | -2 % | -8 % … +2 % | 828 (48) | unclear |
| AI vs classical inflation | S4 vs S3 | -1 % | -5 % … +1 % | 828 (48) | negligible |
| full method vs baseline filter after pattern | S4 vs S1 | -1 % | -8 % … +2 % | 828 (48) | unclear |
| oracle vs full method (head-room left) | S5 vs S4 | +174 % | +148 % … +217 % | 828 (48) | benefit |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| pattern flight vs none (baseline filter) | S1 vs S0 | +1 % | -0 % … +4 % | 288 (3) | negligible |
| observer (Block 1) vs baseline filter | S2 vs S1 | +1 % | -3 % … +4 % | 288 (3) | negligible |
| classical inflation vs plain observer | S3 vs S2 | -0 % | -5 % … +0 % | 288 (3) | negligible |
| AI vs plain observer | S4 vs S2 | +1 % | -2 % … +7 % | 288 (3) | unclear |
| AI vs classical inflation | S4 vs S3 | +1 % | -0 % … +9 % | 288 (3) | unclear |
| full method vs baseline filter after pattern | S4 vs S1 | +2 % | +0 % … +4 % | 288 (3) | benefit |
| oracle vs full method (head-room left) | S5 vs S4 | +161 % | +145 % … +193 % | 288 (3) | benefit |

Paired comparisons, dryden wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| pattern flight vs none (baseline filter) | S1 vs S0 | +1 % | -3 % … +6 % | 540 (45) | unclear |
| observer (Block 1) vs baseline filter | S2 vs S1 | +0 % | -6 % … +7 % | 540 (45) | unclear |
| classical inflation vs plain observer | S3 vs S2 | -0 % | -2 % … +1 % | 540 (45) | negligible |
| AI vs plain observer | S4 vs S2 | -5 % | -14 % … +0 % | 540 (45) | unclear |
| AI vs classical inflation | S4 vs S3 | -4 % | -10 % … -0 % | 540 (45) | harmful |
| full method vs baseline filter after pattern | S4 vs S1 | -5 % | -13 % … +1 % | 540 (45) | unclear |
| oracle vs full method (head-room left) | S5 vs S4 | +188 % | +144 % … +250 % | 540 (45) | benefit |

## 2. Blind distance, W = 200 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at hand-over [m/s] | k error | bias error [m/s²] |
|---|---|---|---|---|---|---|---|
| S0 | 1029 | 695 | 1406 | 828 | 0.98 | 6 % | 0.33 |
| S1 | 1046 | 719 | 1565 | 828 | 0.36 | 6 % | 0.10 |
| S2 | 1061 | 694 | 1590 | 828 | 0.80 | 14 % | 0.18 |
| S3 | 1034 | 673 | 1513 | 828 | 0.80 | 14 % | 0.18 |
| S4 | 991 | 628 | 1392 | 828 | 0.81 | 12 % | 0.15 |
| S5 | 1918 | 1203 | 2616 | 828 | 0.80 | 0 % | 0.00 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| pattern flight vs none (baseline filter) | S1 vs S0 | +1 % | -1 % … +4 % | 828 (48) | negligible |
| observer (Block 1) vs baseline filter | S2 vs S1 | +0 % | -1 % … +2 % | 828 (48) | negligible |
| classical inflation vs plain observer | S3 vs S2 | -0 % | -1 % … +0 % | 828 (48) | negligible |
| AI vs plain observer | S4 vs S2 | -2 % | -9 % … -1 % | 828 (48) | harmful |
| AI vs classical inflation | S4 vs S3 | -1 % | -7 % … -0 % | 828 (48) | harmful |
| full method vs baseline filter after pattern | S4 vs S1 | -4 % | -12 % … -1 % | 828 (48) | harmful |
| oracle vs full method (head-room left) | S5 vs S4 | +84 % | +63 % … +113 % | 828 (48) | benefit |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| pattern flight vs none (baseline filter) | S1 vs S0 | +0 % | -0 % … +1 % | 288 (3) | negligible |
| observer (Block 1) vs baseline filter | S2 vs S1 | +0 % | -0 % … +1 % | 288 (3) | negligible |
| classical inflation vs plain observer | S3 vs S2 | -1 % | -4 % … -0 % | 288 (3) | harmful |
| AI vs plain observer | S4 vs S2 | -1 % | -2 % … +0 % | 288 (3) | negligible |
| AI vs classical inflation | S4 vs S3 | -0 % | -0 % … +1 % | 288 (3) | negligible |
| full method vs baseline filter after pattern | S4 vs S1 | -1 % | -2 % … +0 % | 288 (3) | negligible |
| oracle vs full method (head-room left) | S5 vs S4 | +69 % | +57 % … +87 % | 288 (3) | benefit |

Paired comparisons, dryden wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| pattern flight vs none (baseline filter) | S1 vs S0 | +1 % | -1 % … +8 % | 540 (45) | unclear |
| observer (Block 1) vs baseline filter | S2 vs S1 | +1 % | -2 % … +4 % | 540 (45) | negligible |
| classical inflation vs plain observer | S3 vs S2 | -0 % | -1 % … +0 % | 540 (45) | negligible |
| AI vs plain observer | S4 vs S2 | -6 % | -15 % … -1 % | 540 (45) | harmful |
| AI vs classical inflation | S4 vs S3 | -6 % | -12 % … -1 % | 540 (45) | harmful |
| full method vs baseline filter after pattern | S4 vs S1 | -9 % | -17 % … -1 % | 540 (45) | harmful |
| oracle vs full method (head-room left) | S5 vs S4 | +93 % | +62 % … +142 % | 540 (45) | benefit |

## 3. Factors (median blind distance [m], W = 100 m)

| Method | pattern=circle | pattern=sweep |
|---|---|---|
| S0 | 631 | 631 |
| S1 | 641 | 616 |
| S2 | 623 | 684 |
| S3 | 588 | 654 |
| S4 | 658 | 637 |
| S5 | 1913 | 1913 |

| Method | T_C=120.0 | T_C=60.0 |
|---|---|---|
| S0 | 634 | 629 |
| S1 | 626 | 628 |
| S2 | 655 | 657 |
| S3 | 614 | 645 |
| S4 | 636 | 656 |
| S5 | 1913 | 1913 |

| Method | V_D=11.0 | V_D=5.0 | V_D=8.0 |
|---|---|---|---|
| S0 | 841 | 448 | 674 |
| S1 | 873 | 435 | 657 |
| S2 | 869 | 456 | 694 |
| S3 | 864 | 451 | 672 |
| S4 | 788 | 487 | 690 |
| S5 | 2629 | 1199 | 1917 |

| Method | wind_set=dryden | wind_set=hartheim |
|---|---|---|
| S0 | 599 | 700 |
| S1 | 589 | 734 |
| S2 | 643 | 680 |
| S3 | 602 | 674 |
| S4 | 606 | 734 |
| S5 | 1911 | 1915 |

Wind speed class (mean wind during the pattern):

| Method | < 3 m/s | 3–6 m/s | ≥ 6 m/s |
|---|---|---|---|
| S0 | 807 (n=408) | 576 (n=228) | 430 (n=192) |
| S1 | 881 (n=408) | 546 (n=228) | 430 (n=192) |
| S2 | 891 (n=408) | 511 (n=228) | 460 (n=192) |
| S3 | 890 (n=408) | 536 (n=228) | 408 (n=192) |
| S4 | 868 (n=408) | 554 (n=228) | 378 (n=192) |
| S5 | 1920 (n=408) | 1914 (n=228) | 1629 (n=192) |

## 4. Component study (sweep pattern, 120 s; W = 100 m)

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| AI without shift | S4-noD vs S4 | +0 % | +0 % … +0 % | 138 (48) | benefit |
| AI without inflation | S4-noS vs S4 | +1 % | -0 % … +2 % | 138 (48) | negligible |
| AI with default q, no re-selection | S4-noQ vs S4 | +2 % | -0 % … +12 % | 138 (48) | unclear |
| AI without branch re-selection in blind flight | S4-noSw vs S4 | -0 % | -1 % … +1 % | 138 (48) | negligible |
| single head instead of 9 wind bands | S4-1h vs S4 | -1 % | -3 % … -0 % | 138 (48) | harmful |
| no sequence input (14 summary numbers only) | S4-noseq vs S4 | +0 % | -0 % … +1 % | 138 (48) | negligible |
| baseline filter with k as online states | S1k vs S1 | -0 % | -2 % … +1 % | 138 (48) | negligible |
| hand over k and b only, keep the filter's wind | S2kb vs S2 | -1 % | -8 % … +2 % | 138 (48) | unclear |
| ORACLE true wind | S2+w vs S2 | +85 % | +64 % … +105 % | 138 (48) | benefit |
| ORACLE true drag coefficient | S2+k vs S2 | -0 % | -1 % … +1 % | 138 (48) | negligible |
| ORACLE true bias | S2+b vs S2 | -2 % | -4 % … -1 % | 138 (48) | harmful |

Same, W = 200 m:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| AI without shift | S4-noD vs S4 | +0 % | -0 % … +0 % | 138 (48) | negligible |
| AI without inflation | S4-noS vs S4 | +1 % | -0 % … +1 % | 138 (48) | negligible |
| AI with default q, no re-selection | S4-noQ vs S4 | +6 % | +3 % … +14 % | 138 (48) | benefit |
| AI without branch re-selection in blind flight | S4-noSw vs S4 | +0 % | +0 % … +1 % | 138 (48) | benefit |
| single head instead of 9 wind bands | S4-1h vs S4 | -1 % | -2 % … -0 % | 138 (48) | harmful |
| no sequence input (14 summary numbers only) | S4-noseq vs S4 | +1 % | +0 % … +1 % | 138 (48) | benefit |
| baseline filter with k as online states | S1k vs S1 | -0 % | -1 % … +0 % | 138 (48) | negligible |
| hand over k and b only, keep the filter's wind | S2kb vs S2 | -2 % | -7 % … -1 % | 138 (48) | harmful |
| ORACLE true wind | S2+w vs S2 | +47 % | +32 % … +66 % | 138 (48) | benefit |
| ORACLE true drag coefficient | S2+k vs S2 | +0 % | -0 % … +1 % | 138 (48) | negligible |
| ORACLE true bias | S2+b vs S2 | -1 % | -2 % … -1 % | 138 (48) | harmful |

## 5. AI training (Dryden only)

Training flights 2700, validation flights 300. Validation loss of Block 1 alone (network output zero): 690.36.

| Network | Parameters | Validation loss |
|---|---|---|
| full | 33117 | 2.14 |
| 1h | 9461 | 1.72 |
| noseq | 33117 | 1.97 |

Learning curve of the full network (validation loss by number of training flights): 675: 5.14, 1350: 3.24, 2700: 2.14.
