# Grid report

Commit `84b9308`, grid `noai`, airframe `uav_solo`, run-up 60.0 s, accelerometer bias 0.1 m/s^2. Flights finished: 520 of 520 planned in 20 shards; 3120 result rows; 0 flights raised an error.

Wind: hartheim 120 flights, motus 200 flights, piano 200 flights.

## 1. Checks

- Placebo / determinism: S0 (no pattern) gave identical results in 0 of 0 groups of flights that share the wind case, the time before the boundary and the speed.
- Same wind in blind flight: in 520 of 520 flights every method (straight arm and pattern arm) starts its blind leg at the same time of the wind series.
- Oracle: a realistic method beat the full oracle S5 by more than 2 % in 0 of 0 cases (0.0 %; should be small).
- Blind legs that reached the technical time limit before leaving the widest corridor (W = 200 m): S0 0.6 %, S1 0.4 %, S0a 0.0 %, S4 0.0 %, S2 0.2 %, S1+w 2.9 %, S5 0.0 %.

## 2. Blind distance, W = 100 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at the boundary [m/s] | k error | accel-bias error [m/s²] | tilt error [deg] | heading error [deg] |
|---|---|---|---|---|---|---|---|---|---|
| S0 | 1026 | 649 | 1650 | 520 | 0.76 | 7 % | 0.10 | 0.59 | 0.76 |
| S1 | 1015 | 642 | 1624 | 520 | 0.47 | 7 % | 0.05 | 0.36 | 0.45 |
| S0t | 890 | 633 | 1318 | 520 | 0.66 | 7 % | 0.08 | 0.51 | 0.68 |
| S1t | 922 | 640 | 1351 | 520 | 0.44 | 7 % | 0.02 | 0.18 | 0.28 |
| S2 | 1001 | 582 | 1609 | 520 | 0.57 | 6 % | 0.05 | 0.36 | 0.45 |
| S1+w | 1663 | 1109 | 2779 | 520 | 0.47 | 7 % | 0.05 | 0.36 | 0.45 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -0 % | -1 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | +1 % | -2 % … +3 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -9 % | -13 % … -5 % | 520 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -8 % | -12 % … -3 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +74 % | +52 % … +95 % | 520 (26) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -2 % | -5 % … +3 % | 520 (26) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -0 % | -1 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | +1 % | -2 % … +3 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -9 % | -13 % … -5 % | 520 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -8 % | -12 % … -3 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +74 % | +52 % … +95 % | 520 (26) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -2 % | -5 % … +3 % | 520 (26) | negligible |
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
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -0 % | -1 % … +0 % | 380 (19) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | +1 % | -2 % … +3 % | 380 (19) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -9 % | -13 % … -3 % | 380 (19) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -8 % | -13 % … -2 % | 380 (19) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +74 % | +47 % … +97 % | 380 (19) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | +0 % | -5 % … +3 % | 380 (19) | unclear |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

## 2. Blind distance, W = 200 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at the boundary [m/s] | k error | accel-bias error [m/s²] | tilt error [deg] | heading error [deg] |
|---|---|---|---|---|---|---|---|---|---|
| S0 | 1809 | 1143 | 2998 | 520 | 0.76 | 7 % | 0.10 | 0.59 | 0.76 |
| S1 | 1859 | 1145 | 2896 | 520 | 0.47 | 7 % | 0.05 | 0.36 | 0.45 |
| S0t | 1580 | 1076 | 2298 | 520 | 0.66 | 7 % | 0.08 | 0.51 | 0.68 |
| S1t | 1631 | 1109 | 2477 | 520 | 0.44 | 7 % | 0.02 | 0.18 | 0.28 |
| S2 | 1813 | 1194 | 3013 | 520 | 0.57 | 6 % | 0.05 | 0.36 | 0.45 |
| S1+w | 3255 | 2209 | 5113 | 520 | 0.47 | 7 % | 0.05 | 0.36 | 0.45 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | +0 % | -1 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | +1 % | -1 % … +4 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -13 % | -17 % … -9 % | 520 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -10 % | -14 % … -6 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +79 % | +53 % … +111 % | 520 (26) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | +1 % | -2 % … +5 % | 520 (26) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | +0 % | -1 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | +1 % | -1 % … +4 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -13 % | -17 % … -9 % | 520 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -10 % | -14 % … -6 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +79 % | +53 % … +111 % | 520 (26) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | +1 % | -2 % … +5 % | 520 (26) | negligible |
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
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -0 % | -1 % … +0 % | 380 (19) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | +1 % | -1 % … +4 % | 380 (19) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -13 % | -17 % … -7 % | 380 (19) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -10 % | -15 % … -5 % | 380 (19) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +83 % | +53 % … +115 % | 380 (19) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | +1 % | -2 % … +5 % | 380 (19) | unclear |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

## 2b. Which pattern, how many cycles, which speed (paired change of blind distance, W = 100 m; 90 % interval)

| pattern | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| circle | -0 % (-1 % … +1 %) | – | – | +1 % (-4 % … +3 %) | 104 |
| cross | -0 % (-3 % … +1 %) | – | – | +2 % (-2 % … +5 %) | 104 |
| eight | +0 % (-1 % … +1 %) | – | – | +3 % (-1 % … +15 %) | 104 |
| hover | -0 % (-2 % … +2 %) | – | – | -1 % (-4 % … +6 %) | 104 |
| sweep | -0 % (-1 % … +1 %) | – | – | -2 % (-6 % … +3 %) | 104 |

| N_C | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| 2 | -0 % (-1 % … +0 %) | – | – | +1 % (-2 % … +3 %) | 520 |

| V_D | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| 8.0 | -0 % (-1 % … +0 %) | – | – | +1 % (-2 % … +3 %) | 520 |

| pattern × cycles | S1 vs S0 | S4 vs S0 |
|---|---|---|
| circle × 2 | -0 % (-1 % … +1 %) | – |
| cross × 2 | -0 % (-3 % … +1 %) | – |
| eight × 2 | +0 % (-1 % … +1 %) | – |
| hover × 2 | -0 % (-2 % … +2 %) | – |
| sweep × 2 | -0 % (-1 % … +1 %) | – |

## 3. Factors (median blind distance [m], W = 100 m)

| Method | pattern=circle | pattern=cross | pattern=eight | pattern=hover | pattern=sweep |
|---|---|---|---|---|---|
| S0 | 1024 | 1103 | 977 | 1050 | 1014 |
| S1 | 1078 | 1057 | 928 | 1004 | 1005 |
| S0a | nan | nan | nan | nan | nan |
| S4 | nan | nan | nan | nan | nan |
| S0t | 848 | 928 | 818 | 863 | 964 |
| S1t | 901 | 966 | 925 | 913 | 908 |
| S2 | 1037 | 1062 | 917 | 970 | 879 |
| S1+w | 1734 | 2067 | 1482 | 1169 | 1864 |
| S5 | nan | nan | nan | nan | nan |

| Method | N_C=2 |
|---|---|
| S0 | 1026 |
| S1 | 1015 |
| S0a | nan |
| S4 | nan |
| S0t | 890 |
| S1t | 922 |
| S2 | 1001 |
| S1+w | 1663 |
| S5 | nan |

| Method | V_D=8.0 |
|---|---|
| S0 | 1026 |
| S1 | 1015 |
| S0a | nan |
| S4 | nan |
| S0t | 890 |
| S1t | 922 |
| S2 | 1001 |
| S1+w | 1663 |
| S5 | nan |

| Method | wind_set=hartheim | wind_set=motus | wind_set=piano |
|---|---|---|---|
| S0 | 915 | 937 | 1176 |
| S1 | 903 | 928 | 1170 |
| S0a | nan | nan | nan |
| S4 | nan | nan | nan |
| S0t | 829 | 826 | 955 |
| S1t | 862 | 818 | 1032 |
| S2 | 909 | 881 | 1086 |
| S1+w | 1814 | 1386 | 1929 |
| S5 | nan | nan | nan |

Wind speed class (mean wind during the pattern):

| Method | < 3 m/s | 3–6 m/s | ≥ 6 m/s |
|---|---|---|---|
| S0 | 1163 (n=437) | 534 (n=83) | – |
| S1 | 1147 (n=437) | 548 (n=83) | – |
| S0a | – | – | – |
| S4 | – | – | – |
| S0t | 955 (n=437) | 615 (n=83) | – |
| S1t | 985 (n=437) | 633 (n=83) | – |
| S2 | 1081 (n=437) | 538 (n=83) | – |
| S1+w | 1861 (n=437) | 1046 (n=83) | – |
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
| ORACLE true wind | S1+w vs S1 | +74 % | +52 % … +95 % | 520 (26) | benefit |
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
| ORACLE true wind | S1+w vs S1 | +79 % | +53 % … +111 % | 520 (26) | benefit |
| ORACLE true drag coefficient and biases | S1+kb vs S1 | – | – | too few | – |
