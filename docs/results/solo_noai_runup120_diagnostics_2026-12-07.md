# Grid report

Commit `9e772b9`, grid `noai`, airframe `uav_solo`, run-up 120.0 s, accelerometer bias 0.1 m/s^2. Flights finished: 520 of 520 planned in 20 shards; 3640 result rows; 0 flights raised an error.

Wind: hartheim 120 flights, motus 200 flights, piano 200 flights.

## 1. Checks

- Placebo / determinism: S0 (no pattern) gave identical results in 0 of 0 groups of flights that share the wind case, the time before the boundary and the speed.
- Same wind in blind flight: in 520 of 520 flights every method (straight arm and pattern arm) starts its blind leg at the same time of the wind series.
- Oracle: a realistic method beat the full oracle S5 by more than 2 % in 0 of 0 cases (0.0 %; should be small).
- Blind legs that reached the technical time limit before leaving the widest corridor (W = 200 m): S0 0.0 %, S1 0.0 %, S0a 0.0 %, S4 0.0 %, S2 0.4 %, S1+w 3.3 %, S5 0.0 %.

## 2. Blind distance, W = 100 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at the boundary [m/s] | k error | accel-bias error [m/s²] | tilt error [deg] | heading error [deg] |
|---|---|---|---|---|---|---|---|---|---|
| S0 | 1057 | 683 | 1564 | 520 | 0.76 | 7 % | 0.09 | 0.61 | 0.94 |
| S1 | 1033 | 684 | 1535 | 520 | 0.43 | 7 % | 0.06 | 0.39 | 0.46 |
| S0t | 924 | 648 | 1393 | 520 | 0.66 | 7 % | 0.08 | 0.51 | 0.72 |
| S1t | 911 | 648 | 1366 | 520 | 0.43 | 7 % | 0.02 | 0.20 | 0.32 |
| S2 | 1005 | 635 | 1550 | 520 | 0.60 | 7 % | 0.06 | 0.39 | 0.46 |
| S1+w | 1743 | 1105 | 3198 | 520 | 0.43 | 7 % | 0.06 | 0.39 | 0.46 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -0 % | -1 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -2 % | -4 % … +1 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -10 % | -12 % … -6 % | 520 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -8 % | -11 % … -4 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +77 % | +69 % … +88 % | 520 (26) | benefit |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | -1 % | -7 % … +4 % | 520 (26) | unclear |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -2 % | -6 % … +3 % | 520 (26) | unclear |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -0 % | -1 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -2 % | -4 % … +1 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -10 % | -12 % … -6 % | 520 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -8 % | -11 % … -4 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +77 % | +69 % … +88 % | 520 (26) | benefit |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | -1 % | -7 % … +4 % | 520 (26) | unclear |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -2 % | -6 % … +3 % | 520 (26) | unclear |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, dryden wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | – | – | too few | – |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | – | – | too few | – |
| alternative tuning vs default tuning, straight on | S0t vs S0 | – | – | too few | – |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | – | – | too few | – |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | – | – | too few | – |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | – | – | too few | – |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | – | – | too few | – |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind, only days never used in a trial grid:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -0 % | -1 % … +0 % | 380 (19) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -2 % | -5 % … +3 % | 380 (19) | unclear |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -10 % | -15 % … -6 % | 380 (19) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -10 % | -14 % … -5 % | 380 (19) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +76 % | +61 % … +90 % | 380 (19) | benefit |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | -6 % | -12 % … +2 % | 380 (19) | unclear |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -1 % | -6 % … +5 % | 380 (19) | unclear |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

## 2. Blind distance, W = 200 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at the boundary [m/s] | k error | accel-bias error [m/s²] | tilt error [deg] | heading error [deg] |
|---|---|---|---|---|---|---|---|---|---|
| S0 | 1820 | 1218 | 2692 | 520 | 0.76 | 7 % | 0.09 | 0.61 | 0.94 |
| S1 | 1878 | 1261 | 2655 | 520 | 0.43 | 7 % | 0.06 | 0.39 | 0.46 |
| S0t | 1603 | 1147 | 2494 | 520 | 0.66 | 7 % | 0.08 | 0.51 | 0.72 |
| S1t | 1689 | 1130 | 2404 | 520 | 0.43 | 7 % | 0.02 | 0.20 | 0.32 |
| S2 | 1906 | 1256 | 2860 | 520 | 0.60 | 7 % | 0.06 | 0.39 | 0.46 |
| S1+w | 3252 | 2179 | 5597 | 520 | 0.43 | 7 % | 0.06 | 0.39 | 0.46 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | +0 % | -0 % … +1 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -1 % | -4 % … +1 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -9 % | -13 % … -6 % | 520 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -7 % | -11 % … -3 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +95 % | +75 % … +108 % | 520 (26) | benefit |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | +4 % | -2 % … +9 % | 520 (26) | unclear |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | +3 % | -1 % … +6 % | 520 (26) | unclear |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | +0 % | -0 % … +1 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -1 % | -4 % … +1 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -9 % | -13 % … -6 % | 520 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -7 % | -11 % … -3 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +95 % | +75 % … +108 % | 520 (26) | benefit |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | +4 % | -2 % … +9 % | 520 (26) | unclear |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | +3 % | -1 % … +6 % | 520 (26) | unclear |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, dryden wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | – | – | too few | – |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | – | – | too few | – |
| alternative tuning vs default tuning, straight on | S0t vs S0 | – | – | too few | – |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | – | – | too few | – |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | – | – | too few | – |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | – | – | too few | – |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | – | – | too few | – |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind, only days never used in a trial grid:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | +0 % | -1 % … +1 % | 380 (19) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -0 % | -3 % … +2 % | 380 (19) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -10 % | -13 % … -5 % | 380 (19) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -9 % | -13 % … -3 % | 380 (19) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +88 % | +72 % … +107 % | 380 (19) | benefit |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | -0 % | -6 % … +7 % | 380 (19) | unclear |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | +3 % | +0 % … +8 % | 380 (19) | benefit |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

## 2a. Diagnostics: position error grown since the boundary (median of the absolute value [m]; along / across the track)

| Method | velocity error at the boundary [m/s] | 10 s | 30 s | 60 s | flights |
|---|---|---|---|---|---|
| S0 | 0.10 | 1.2 / 1.3 | 4.7 / 4.9 | 11.0 / 9.9 | 520 |
| S1 | 0.11 | 1.3 / 1.4 | 4.9 / 4.9 | 11.5 / 10.3 | 520 |
| S0+w | 0.10 | 1.2 / 1.0 | 4.0 / 3.0 | 8.3 / 6.2 | 520 |
| S1+w | 0.11 | 1.2 / 0.8 | 4.5 / 2.5 | 9.2 / 5.2 | 520 |

## 2b. Which pattern, how many cycles, which speed (paired change of blind distance, W = 100 m; 90 % interval)

| pattern | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| circle | -0 % (-2 % … +2 %) | – | – | +3 % (-3 % … +11 %) | 104 |
| cross | +1 % (-1 % … +2 %) | – | – | +0 % (-7 % … +7 %) | 104 |
| eight | +0 % (-1 % … +1 %) | – | – | +0 % (-4 % … +7 %) | 104 |
| hover | -1 % (-3 % … +0 %) | – | – | -6 % (-8 % … -4 %) | 104 |
| sweep | -0 % (-1 % … +0 %) | – | – | +2 % (-4 % … +8 %) | 104 |

| N_C | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| 2 | -0 % (-1 % … +0 %) | – | – | -2 % (-4 % … +1 %) | 520 |

| V_D | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| 8.0 | -0 % (-1 % … +0 %) | – | – | -2 % (-4 % … +1 %) | 520 |

| pattern × cycles | S1 vs S0 | S4 vs S0 |
|---|---|---|
| circle × 2 | -0 % (-2 % … +2 %) | – |
| cross × 2 | +1 % (-1 % … +2 %) | – |
| eight × 2 | +0 % (-1 % … +1 %) | – |
| hover × 2 | -1 % (-3 % … +0 %) | – |
| sweep × 2 | -0 % (-1 % … +0 %) | – |

## 3. Factors (median blind distance [m], W = 100 m)

| Method | pattern=circle | pattern=cross | pattern=eight | pattern=hover | pattern=sweep |
|---|---|---|---|---|---|
| S0 | 921 | 1117 | 1093 | 1057 | 1040 |
| S1 | 883 | 1143 | 1106 | 1013 | 1048 |
| S0a | nan | nan | nan | nan | nan |
| S4 | nan | nan | nan | nan | nan |
| S0t | 900 | 866 | 930 | 957 | 938 |
| S1t | 883 | 944 | 946 | 907 | 892 |
| S2 | 930 | 926 | 1023 | 1043 | 1163 |
| S1+w | 1632 | 2446 | 1667 | 1171 | 2019 |
| S5 | nan | nan | nan | nan | nan |

| Method | N_C=2 |
|---|---|
| S0 | 1057 |
| S1 | 1033 |
| S0a | nan |
| S4 | nan |
| S0t | 924 |
| S1t | 911 |
| S2 | 1005 |
| S1+w | 1743 |
| S5 | nan |

| Method | V_D=8.0 |
|---|---|
| S0 | 1057 |
| S1 | 1033 |
| S0a | nan |
| S4 | nan |
| S0t | 924 |
| S1t | 911 |
| S2 | 1005 |
| S1+w | 1743 |
| S5 | nan |

| Method | wind_set=hartheim | wind_set=motus | wind_set=piano |
|---|---|---|---|
| S0 | 1133 | 892 | 1182 |
| S1 | 1108 | 904 | 1166 |
| S0a | nan | nan | nan |
| S4 | nan | nan | nan |
| S0t | 946 | 822 | 994 |
| S1t | 1044 | 856 | 935 |
| S2 | 962 | 925 | 1127 |
| S1+w | 1769 | 1599 | 1834 |
| S5 | nan | nan | nan |

Wind speed class (mean wind during the pattern):

| Method | < 3 m/s | 3–6 m/s | ≥ 6 m/s |
|---|---|---|---|
| S0 | 1160 (n=436) | 666 (n=84) | – |
| S1 | 1148 (n=436) | 695 (n=84) | – |
| S0a | – | – | – |
| S4 | – | – | – |
| S0t | 997 (n=436) | 619 (n=84) | – |
| S1t | 1006 (n=436) | 631 (n=84) | – |
| S2 | 1134 (n=436) | 593 (n=84) | – |
| S1+w | 1893 (n=436) | 1135 (n=84) | – |
| S5 | – | – | – |

## 4. Component study (sweep pattern, 2 cycles, 8 m/s; W = 100 m)

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| AI at hand-over only vs baseline | S4-hand vs S1 | – | – | too few | – |
| AI in blind flight only vs baseline | S4-blind vs S1 | – | – | too few | – |
| AI switched off in blind flight | S4-hand vs S4 | – | – | too few | – |
| AI not used at hand-over | S4-blind vs S4 | – | – | too few | – |
| AI report overwrites the filter instead of being fused | S4-rep vs S4 | – | – | too few | – |
| single head instead of 9 wind bands | S4-1h vs S4 | – | – | too few | – |
| AI without the integrated-accelerometer channels | S4-noins vs S4 | – | – | too few | – |
| ORACLE true wind | S1+w vs S1 | +77 % | +69 % … +88 % | 520 (26) | benefit |
| ORACLE true drag coefficient and biases | S1+kb vs S1 | – | – | too few | – |

Same, W = 200 m:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| AI at hand-over only vs baseline | S4-hand vs S1 | – | – | too few | – |
| AI in blind flight only vs baseline | S4-blind vs S1 | – | – | too few | – |
| AI switched off in blind flight | S4-hand vs S4 | – | – | too few | – |
| AI not used at hand-over | S4-blind vs S4 | – | – | too few | – |
| AI report overwrites the filter instead of being fused | S4-rep vs S4 | – | – | too few | – |
| single head instead of 9 wind bands | S4-1h vs S4 | – | – | too few | – |
| AI without the integrated-accelerometer channels | S4-noins vs S4 | – | – | too few | – |
| ORACLE true wind | S1+w vs S1 | +95 % | +75 % … +108 % | 520 (26) | benefit |
| ORACLE true drag coefficient and biases | S1+kb vs S1 | – | – | too few | – |
