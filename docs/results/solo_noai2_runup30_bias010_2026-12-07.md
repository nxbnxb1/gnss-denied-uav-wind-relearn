# Grid report

Commit `84b9308`, grid `noai2`, airframe `uav_solo`, run-up 30.0 s, accelerometer bias 0.1 m/s^2. Flights finished: 1040 of 1040 planned in 20 shards; 6240 result rows; 0 flights raised an error.

Wind: hartheim 240 flights, motus 400 flights, piano 400 flights.

## 1. Checks

- Placebo / determinism: S0 (no pattern) gave identical results in 0 of 0 groups of flights that share the wind case, the time before the boundary and the speed.
- Same wind in blind flight: in 1040 of 1040 flights every method (straight arm and pattern arm) starts its blind leg at the same time of the wind series.
- Oracle: a realistic method beat the full oracle S5 by more than 2 % in 0 of 0 cases (0.0 %; should be small).
- Blind legs that reached the technical time limit before leaving the widest corridor (W = 200 m): S0 0.4 %, S1 0.0 %, S0a 0.0 %, S4 0.0 %, S2 0.4 %, S1+w 3.2 %, S5 0.0 %.

## 2. Blind distance, W = 100 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at the boundary [m/s] | k error | accel-bias error [m/s²] | tilt error [deg] | heading error [deg] |
|---|---|---|---|---|---|---|---|---|---|
| S0 | 773 | 481 | 1304 | 1040 | 0.78 | 7 % | 0.10 | 0.63 | 0.78 |
| S1 | 760 | 463 | 1333 | 1040 | 0.43 | 7 % | 0.05 | 0.33 | 0.48 |
| S0t | 695 | 477 | 1103 | 1040 | 0.65 | 7 % | 0.08 | 0.51 | 0.68 |
| S1t | 709 | 471 | 1064 | 1040 | 0.39 | 7 % | 0.02 | 0.18 | 0.31 |
| S2 | 769 | 453 | 1250 | 1040 | 0.53 | 6 % | 0.04 | 0.33 | 0.48 |
| S1+w | 1482 | 1001 | 2362 | 1040 | 0.43 | 7 % | 0.05 | 0.33 | 0.48 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -1 % … +0 % | 1040 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -1 % | -2 % … +1 % | 1040 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -7 % | -9 % … -2 % | 1040 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -6 % | -9 % … -3 % | 1040 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +104 % | +87 % … +130 % | 1040 (26) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -3 % | -6 % … -0 % | 1040 (26) | harmful |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -1 % … +0 % | 1040 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -1 % | -2 % … +1 % | 1040 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -7 % | -9 % … -2 % | 1040 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -6 % | -9 % … -3 % | 1040 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +104 % | +87 % … +130 % | 1040 (26) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -3 % | -6 % … -0 % | 1040 (26) | harmful |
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
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -0 % | -1 % … +1 % | 760 (19) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -0 % | -2 % … +1 % | 760 (19) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -5 % | -8 % … -1 % | 760 (19) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -5 % | -8 % … -2 % | 760 (19) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +99 % | +76 % … +120 % | 760 (19) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -2 % | -4 % … +0 % | 760 (19) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

## 2. Blind distance, W = 200 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at the boundary [m/s] | k error | accel-bias error [m/s²] | tilt error [deg] | heading error [deg] |
|---|---|---|---|---|---|---|---|---|---|
| S0 | 1390 | 903 | 2296 | 1040 | 0.78 | 7 % | 0.10 | 0.63 | 0.78 |
| S1 | 1381 | 890 | 2282 | 1040 | 0.43 | 7 % | 0.05 | 0.33 | 0.48 |
| S0t | 1261 | 824 | 1976 | 1040 | 0.65 | 7 % | 0.08 | 0.51 | 0.68 |
| S1t | 1242 | 831 | 1975 | 1040 | 0.39 | 7 % | 0.02 | 0.18 | 0.31 |
| S2 | 1473 | 899 | 2310 | 1040 | 0.53 | 6 % | 0.04 | 0.33 | 0.48 |
| S1+w | 2835 | 1944 | 4202 | 1040 | 0.43 | 7 % | 0.05 | 0.33 | 0.48 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -0 % | -1 % … +0 % | 1040 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -0 % | -2 % … +1 % | 1040 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -9 % | -12 % … -4 % | 1040 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -7 % | -10 % … -4 % | 1040 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +105 % | +87 % … +124 % | 1040 (26) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -1 % | -3 % … +2 % | 1040 (26) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -0 % | -1 % … +0 % | 1040 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -0 % | -2 % … +1 % | 1040 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -9 % | -12 % … -4 % | 1040 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -7 % | -10 % … -4 % | 1040 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +105 % | +87 % … +124 % | 1040 (26) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -1 % | -3 % … +2 % | 1040 (26) | negligible |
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
| pattern flight vs straight on (baseline filter) | S1 vs S0 | +0 % | -1 % … +0 % | 760 (19) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -0 % | -2 % … +1 % | 760 (19) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -6 % | -11 % … -3 % | 760 (19) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -7 % | -10 % … -3 % | 760 (19) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +109 % | +90 % … +127 % | 760 (19) | benefit |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -0 % | -2 % … +3 % | 760 (19) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

## 2b. Which pattern, how many cycles, which speed (paired change of blind distance, W = 100 m; 90 % interval)

| pattern | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| circle | -2 % (-2 % … -1 %) | – | – | +1 % (-2 % … +4 %) | 208 |
| cross | +0 % (-3 % … +1 %) | – | – | -2 % (-7 % … +2 %) | 208 |
| eight | -1 % (-2 % … +1 %) | – | – | -3 % (-6 % … +1 %) | 208 |
| hover | -0 % (-1 % … +1 %) | – | – | -0 % (-3 % … +3 %) | 208 |
| sweep | +0 % (-1 % … +2 %) | – | – | -1 % (-4 % … +3 %) | 208 |

| N_C | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| 2 | -1 % (-1 % … +0 %) | – | – | -1 % (-2 % … +1 %) | 1040 |

| V_D | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| 5.0 | -0 % (-1 % … +1 %) | – | – | -1 % (-5 % … +1 %) | 520 |
| 8.0 | -1 % (-2 % … +0 %) | – | – | -0 % (-2 % … +1 %) | 520 |

| pattern × cycles | S1 vs S0 | S4 vs S0 |
|---|---|---|
| circle × 2 | -2 % (-2 % … -1 %) | – |
| cross × 2 | +0 % (-3 % … +1 %) | – |
| eight × 2 | -1 % (-2 % … +1 %) | – |
| hover × 2 | -0 % (-1 % … +1 %) | – |
| sweep × 2 | +0 % (-1 % … +2 %) | – |

## 3. Factors (median blind distance [m], W = 100 m)

| Method | pattern=circle | pattern=cross | pattern=eight | pattern=hover | pattern=sweep |
|---|---|---|---|---|---|
| S0 | 797 | 756 | 805 | 701 | 712 |
| S1 | 765 | 774 | 788 | 713 | 722 |
| S0a | nan | nan | nan | nan | nan |
| S4 | nan | nan | nan | nan | nan |
| S0t | 755 | 728 | 653 | 688 | 673 |
| S1t | 746 | 757 | 700 | 684 | 652 |
| S2 | 782 | 708 | 810 | 736 | 769 |
| S1+w | 1519 | 1759 | 1461 | 1133 | 1662 |
| S5 | nan | nan | nan | nan | nan |

| Method | N_C=2 |
|---|---|
| S0 | 773 |
| S1 | 760 |
| S0a | nan |
| S4 | nan |
| S0t | 695 |
| S1t | 709 |
| S2 | 769 |
| S1+w | 1482 |
| S5 | nan |

| Method | V_D=5.0 | V_D=8.0 |
|---|---|---|
| S0 | 595 | 1005 |
| S1 | 591 | 958 |
| S0a | nan | nan |
| S4 | nan | nan |
| S0t | 551 | 868 |
| S1t | 558 | 879 |
| S2 | 636 | 945 |
| S1+w | 1372 | 1632 |
| S5 | nan | nan |

| Method | wind_set=hartheim | wind_set=motus | wind_set=piano |
|---|---|---|---|
| S0 | 640 | 794 | 784 |
| S1 | 664 | 774 | 779 |
| S0a | nan | nan | nan |
| S4 | nan | nan | nan |
| S0t | 666 | 675 | 733 |
| S1t | 633 | 696 | 754 |
| S2 | 571 | 780 | 803 |
| S1+w | 1588 | 1287 | 1673 |
| S5 | nan | nan | nan |

Wind speed class (mean wind during the pattern):

| Method | < 3 m/s | 3–6 m/s | ≥ 6 m/s |
|---|---|---|---|
| S0 | 829 (n=861) | 481 (n=179) | – |
| S1 | 869 (n=861) | 462 (n=179) | – |
| S0a | – | – | – |
| S4 | – | – | – |
| S0t | 757 (n=861) | 483 (n=179) | – |
| S1t | 786 (n=861) | 484 (n=179) | – |
| S2 | 858 (n=861) | 455 (n=179) | – |
| S1+w | 1643 (n=861) | 876 (n=179) | – |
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
| ORACLE true wind | S1+w vs S1 | +104 % | +87 % … +130 % | 1040 (26) | benefit |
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
| ORACLE true wind | S1+w vs S1 | +105 % | +87 % … +124 % | 1040 (26) | benefit |
| ORACLE true drag coefficient and biases | S1+kb vs S1 | – | – | too few | – |
