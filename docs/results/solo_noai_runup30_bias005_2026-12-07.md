# Grid report

Commit `84b9308`, grid `noai`, airframe `uav_solo`, run-up 30.0 s, accelerometer bias 0.05 m/s^2. Flights finished: 520 of 520 planned in 20 shards; 3120 result rows; 0 flights raised an error.

Wind: hartheim 120 flights, motus 200 flights, piano 200 flights.

## 1. Checks

- Placebo / determinism: S0 (no pattern) gave identical results in 0 of 0 groups of flights that share the wind case, the time before the boundary and the speed.
- Same wind in blind flight: in 520 of 520 flights every method (straight arm and pattern arm) starts its blind leg at the same time of the wind series.
- Oracle: a realistic method beat the full oracle S5 by more than 2 % in 0 of 0 cases (0.0 %; should be small).
- Blind legs that reached the technical time limit before leaving the widest corridor (W = 200 m): S0 0.4 %, S1 0.0 %, S0a 0.0 %, S4 0.0 %, S2 0.4 %, S1+w 3.7 %, S5 0.0 %.

## 2. Blind distance, W = 100 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at the boundary [m/s] | k error | accel-bias error [m/s²] | tilt error [deg] | heading error [deg] |
|---|---|---|---|---|---|---|---|---|---|
| S0 | 1006 | 613 | 1576 | 520 | 0.65 | 7 % | 0.07 | 0.45 | 0.75 |
| S1 | 977 | 603 | 1596 | 520 | 0.43 | 7 % | 0.05 | 0.37 | 0.45 |
| S0t | 869 | 605 | 1384 | 520 | 0.60 | 7 % | 0.06 | 0.41 | 0.66 |
| S1t | 885 | 620 | 1357 | 520 | 0.43 | 7 % | 0.02 | 0.18 | 0.29 |
| S2 | 952 | 578 | 1499 | 520 | 0.53 | 6 % | 0.05 | 0.37 | 0.45 |
| S1+w | 1635 | 1131 | 2603 | 520 | 0.43 | 7 % | 0.05 | 0.37 | 0.45 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -2 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | +0 % | -2 % … +3 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -5 % | -10 % … +1 % | 520 (26) | unclear |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -6 % | -10 % … -0 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +87 % | +65 % … +102 % | 520 (26) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -2 % | -4 % … +0 % | 520 (26) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -2 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | +0 % | -2 % … +3 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -5 % | -10 % … +1 % | 520 (26) | unclear |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -6 % | -10 % … -0 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +87 % | +65 % … +102 % | 520 (26) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -2 % | -4 % … +0 % | 520 (26) | negligible |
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
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -0 % | -2 % … +2 % | 380 (19) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -3 % | -11 % … +2 % | 380 (19) | unclear |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -6 % | -10 % … -2 % | 380 (19) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +74 % | +53 % … +98 % | 380 (19) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -1 % | -2 % … +1 % | 380 (19) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

## 2. Blind distance, W = 200 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at the boundary [m/s] | k error | accel-bias error [m/s²] | tilt error [deg] | heading error [deg] |
|---|---|---|---|---|---|---|---|---|---|
| S0 | 1836 | 1143 | 2978 | 520 | 0.65 | 7 % | 0.07 | 0.45 | 0.75 |
| S1 | 1909 | 1132 | 2836 | 520 | 0.43 | 7 % | 0.05 | 0.37 | 0.45 |
| S0t | 1578 | 1059 | 2565 | 520 | 0.60 | 7 % | 0.06 | 0.41 | 0.66 |
| S1t | 1617 | 1045 | 2393 | 520 | 0.43 | 7 % | 0.02 | 0.18 | 0.29 |
| S2 | 1817 | 1128 | 2864 | 520 | 0.53 | 6 % | 0.05 | 0.37 | 0.45 |
| S1+w | 3200 | 2215 | 4913 | 520 | 0.43 | 7 % | 0.05 | 0.37 | 0.45 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -1 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -0 % | -3 % … +2 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -6 % | -12 % … -1 % | 520 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -7 % | -11 % … -5 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +80 % | +64 % … +105 % | 520 (26) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -1 % | -2 % … +1 % | 520 (26) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -1 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -0 % | -3 % … +2 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -6 % | -12 % … -1 % | 520 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -7 % | -11 % … -5 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +80 % | +64 % … +105 % | 520 (26) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -1 % | -2 % … +1 % | 520 (26) | negligible |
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
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | – | – | too few | – |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind, only days never used in a trial grid:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -0 % | -1 % … +1 % | 380 (19) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -1 % | -4 % … +1 % | 380 (19) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -5 % | -12 % … +1 % | 380 (19) | unclear |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -9 % | -13 % … -5 % | 380 (19) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +80 % | +61 % … +103 % | 380 (19) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | +1 % | -2 % … +2 % | 380 (19) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

## 2b. Which pattern, how many cycles, which speed (paired change of blind distance, W = 100 m; 90 % interval)

| pattern | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| circle | -3 % (-5 % … +1 %) | – | – | +1 % (-5 % … +5 %) | 104 |
| cross | +0 % (-3 % … +2 %) | – | – | -2 % (-8 % … +4 %) | 104 |
| eight | -3 % (-4 % … -0 %) | – | – | -1 % (-7 % … +4 %) | 104 |
| hover | -1 % (-3 % … +0 %) | – | – | +1 % (-2 % … +8 %) | 104 |
| sweep | +1 % (-0 % … +3 %) | – | – | +1 % (-2 % … +9 %) | 104 |

| N_C | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| 2 | -1 % (-2 % … +0 %) | – | – | +0 % (-2 % … +3 %) | 520 |

| V_D | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| 8.0 | -1 % (-2 % … +0 %) | – | – | +0 % (-2 % … +3 %) | 520 |

| pattern × cycles | S1 vs S0 | S4 vs S0 |
|---|---|---|
| circle × 2 | -3 % (-5 % … +1 %) | – |
| cross × 2 | +0 % (-3 % … +2 %) | – |
| eight × 2 | -3 % (-4 % … -0 %) | – |
| hover × 2 | -1 % (-3 % … +0 %) | – |
| sweep × 2 | +1 % (-0 % … +3 %) | – |

## 3. Factors (median blind distance [m], W = 100 m)

| Method | pattern=circle | pattern=cross | pattern=eight | pattern=hover | pattern=sweep |
|---|---|---|---|---|---|
| S0 | 1096 | 917 | 1088 | 947 | 958 |
| S1 | 1062 | 877 | 1049 | 934 | 973 |
| S0a | nan | nan | nan | nan | nan |
| S4 | nan | nan | nan | nan | nan |
| S0t | 901 | 903 | 826 | 826 | 880 |
| S1t | 965 | 905 | 876 | 810 | 882 |
| S2 | 943 | 908 | 1046 | 921 | 924 |
| S1+w | 1654 | 2001 | 1687 | 1138 | 1717 |
| S5 | nan | nan | nan | nan | nan |

| Method | N_C=2 |
|---|---|
| S0 | 1006 |
| S1 | 977 |
| S0a | nan |
| S4 | nan |
| S0t | 869 |
| S1t | 885 |
| S2 | 952 |
| S1+w | 1635 |
| S5 | nan |

| Method | V_D=8.0 |
|---|---|
| S0 | 1006 |
| S1 | 977 |
| S0a | nan |
| S4 | nan |
| S0t | 869 |
| S1t | 885 |
| S2 | 952 |
| S1+w | 1635 |
| S5 | nan |

| Method | wind_set=hartheim | wind_set=motus | wind_set=piano |
|---|---|---|---|
| S0 | 927 | 999 | 1042 |
| S1 | 934 | 966 | 1043 |
| S0a | nan | nan | nan |
| S4 | nan | nan | nan |
| S0t | 815 | 841 | 961 |
| S1t | 832 | 869 | 929 |
| S2 | 849 | 938 | 1027 |
| S1+w | 1685 | 1349 | 1835 |
| S5 | nan | nan | nan |

Wind speed class (mean wind during the pattern):

| Method | < 3 m/s | 3–6 m/s | ≥ 6 m/s |
|---|---|---|---|
| S0 | 1123 (n=429) | 629 (n=91) | – |
| S1 | 1110 (n=429) | 568 (n=91) | – |
| S0a | – | – | – |
| S4 | – | – | – |
| S0t | 971 (n=429) | 593 (n=91) | – |
| S1t | 966 (n=429) | 528 (n=91) | – |
| S2 | 1077 (n=429) | 495 (n=91) | – |
| S1+w | 1808 (n=429) | 1131 (n=91) | – |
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
| ORACLE true wind | S1+w vs S1 | +87 % | +65 % … +102 % | 520 (26) | benefit |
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
| ORACLE true wind | S1+w vs S1 | +80 % | +64 % … +105 % | 520 (26) | benefit |
| ORACLE true drag coefficient and biases | S1+kb vs S1 | – | – | too few | – |
