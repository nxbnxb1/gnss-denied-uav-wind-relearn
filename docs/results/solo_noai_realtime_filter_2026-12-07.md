# Grid report

Commit `3a9df7e`, grid `noai`, airframe `uav_solo`, run-up 30.0 s, accelerometer bias 0.1 m/s^2. Flights finished: 520 of 520 planned in 20 shards; 4680 result rows; 0 flights raised an error.

Wind: hartheim 120 flights, motus 200 flights, piano 200 flights.

## 1. Checks

- Placebo / determinism: S0 (no pattern) gave identical results in 0 of 0 groups of flights that share the wind case, the time before the boundary and the speed.
- Same wind in blind flight: in 520 of 520 flights every method (straight arm and pattern arm) starts its blind leg at the same time of the wind series.
- Oracle: a realistic method beat the full oracle S5 by more than 2 % in 0 of 0 cases (0.0 %; should be small).
- Blind legs that reached the technical time limit before leaving the widest corridor (W = 200 m): S0 0.4 %, S1 0.0 %, S0a 0.0 %, S4 0.0 %, S2 0.2 %, S1+w 4.4 %, S5 0.0 %.

## 2. Blind distance, W = 100 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at the boundary [m/s] | k error | accel-bias error [m/s²] | tilt error [deg] | heading error [deg] |
|---|---|---|---|---|---|---|---|---|---|
| S0 | 1005 | 613 | 1576 | 520 | 0.71 | 7 % | 0.09 | 0.57 | 0.75 |
| S1 | 958 | 604 | 1585 | 520 | 0.43 | 7 % | 0.05 | 0.37 | 0.45 |
| S0r | 1031 | 651 | 1629 | 520 | 0.71 | 7 % | 0.09 | 0.56 | 0.93 |
| S1r | 1030 | 664 | 1621 | 520 | 0.46 | 7 % | 0.04 | 0.28 | 0.38 |
| S0t | 868 | 604 | 1385 | 520 | 0.67 | 7 % | 0.08 | 0.52 | 0.67 |
| S1t | 879 | 606 | 1338 | 520 | 0.43 | 7 % | 0.02 | 0.18 | 0.29 |
| S2 | 945 | 578 | 1474 | 520 | 0.54 | 5 % | 0.05 | 0.37 | 0.45 |
| S0+w | 1771 | 1245 | 2590 | 520 | 0.71 | 7 % | 0.09 | 0.57 | 0.75 |
| S1+w | 1632 | 1132 | 2584 | 520 | 0.43 | 7 % | 0.05 | 0.37 | 0.45 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -2 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -0 % | -2 % … +1 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -5 % | -10 % … +1 % | 520 (26) | unclear |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -6 % | -10 % … -1 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| pattern + real-time filter vs BASELINE (old filter, straight on) | S1r vs S0 | +1 % | -1 % … +3 % | 520 (26) | negligible |
| real-time filter vs old filter, both straight on | S0r vs S0 | +2 % | +1 % … +2 % | 520 (26) | benefit |
| pattern vs straight on, both with the real-time filter | S1r vs S0r | -1 % | -1 % … +1 % | 520 (26) | negligible |
| real-time filter vs old filter, both after the pattern | S1r vs S1 | +2 % | +1 % … +3 % | 520 (26) | benefit |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +81 % | +65 % … +103 % | 520 (26) | benefit |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | -7 % | -11 % … -0 % | 520 (26) | harmful |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -2 % | -4 % … +1 % | 520 (26) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -2 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -0 % | -2 % … +1 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -5 % | -10 % … +1 % | 520 (26) | unclear |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -6 % | -10 % … -1 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| pattern + real-time filter vs BASELINE (old filter, straight on) | S1r vs S0 | +1 % | -1 % … +3 % | 520 (26) | negligible |
| real-time filter vs old filter, both straight on | S0r vs S0 | +2 % | +1 % … +2 % | 520 (26) | benefit |
| pattern vs straight on, both with the real-time filter | S1r vs S0r | -1 % | -1 % … +1 % | 520 (26) | negligible |
| real-time filter vs old filter, both after the pattern | S1r vs S1 | +2 % | +1 % … +3 % | 520 (26) | benefit |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +81 % | +65 % … +103 % | 520 (26) | benefit |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | -7 % | -11 % … -0 % | 520 (26) | harmful |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -2 % | -4 % … +1 % | 520 (26) | negligible |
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
| pattern + real-time filter vs BASELINE (old filter, straight on) | S1r vs S0 | – | – | too few | – |
| real-time filter vs old filter, both straight on | S0r vs S0 | – | – | too few | – |
| pattern vs straight on, both with the real-time filter | S1r vs S0r | – | – | too few | – |
| real-time filter vs old filter, both after the pattern | S1r vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | – | – | too few | – |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | – | – | too few | – |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | – | – | too few | – |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind, only days never used in a trial grid:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -0 % | -2 % … +1 % | 380 (19) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -1 % | -3 % … +0 % | 380 (19) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -3 % | -10 % … +2 % | 380 (19) | unclear |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -7 % | -10 % … -3 % | 380 (19) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| pattern + real-time filter vs BASELINE (old filter, straight on) | S1r vs S0 | +2 % | -0 % … +3 % | 380 (19) | negligible |
| real-time filter vs old filter, both straight on | S0r vs S0 | +1 % | +0 % … +2 % | 380 (19) | benefit |
| pattern vs straight on, both with the real-time filter | S1r vs S0r | +0 % | -1 % … +2 % | 380 (19) | negligible |
| real-time filter vs old filter, both after the pattern | S1r vs S1 | +2 % | +0 % … +3 % | 380 (19) | benefit |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +71 % | +52 % … +97 % | 380 (19) | benefit |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | -9 % | -17 % … -3 % | 380 (19) | harmful |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -1 % | -2 % … +2 % | 380 (19) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

## 2. Blind distance, W = 200 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at the boundary [m/s] | k error | accel-bias error [m/s²] | tilt error [deg] | heading error [deg] |
|---|---|---|---|---|---|---|---|---|---|
| S0 | 1833 | 1142 | 2972 | 520 | 0.71 | 7 % | 0.09 | 0.57 | 0.75 |
| S1 | 1891 | 1106 | 2840 | 520 | 0.43 | 7 % | 0.05 | 0.37 | 0.45 |
| S0r | 1860 | 1190 | 2965 | 520 | 0.71 | 7 % | 0.09 | 0.56 | 0.93 |
| S1r | 1901 | 1147 | 2761 | 520 | 0.46 | 7 % | 0.04 | 0.28 | 0.38 |
| S0t | 1578 | 1058 | 2551 | 520 | 0.67 | 7 % | 0.08 | 0.52 | 0.67 |
| S1t | 1610 | 1024 | 2434 | 520 | 0.43 | 7 % | 0.02 | 0.18 | 0.29 |
| S2 | 1826 | 1128 | 2859 | 520 | 0.54 | 5 % | 0.05 | 0.37 | 0.45 |
| S0+w | 3206 | 2360 | 4617 | 520 | 0.71 | 7 % | 0.09 | 0.57 | 0.75 |
| S1+w | 3189 | 2194 | 4929 | 520 | 0.43 | 7 % | 0.05 | 0.37 | 0.45 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -2 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -1 % | -4 % … +1 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -7 % | -11 % … -1 % | 520 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -7 % | -11 % … -3 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| pattern + real-time filter vs BASELINE (old filter, straight on) | S1r vs S0 | -0 % | -2 % … +1 % | 520 (26) | negligible |
| real-time filter vs old filter, both straight on | S0r vs S0 | +1 % | +0 % … +1 % | 520 (26) | benefit |
| pattern vs straight on, both with the real-time filter | S1r vs S0r | -1 % | -2 % … +0 % | 520 (26) | negligible |
| real-time filter vs old filter, both after the pattern | S1r vs S1 | +0 % | -0 % … +1 % | 520 (26) | negligible |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +85 % | +72 % … +103 % | 520 (26) | benefit |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | +0 % | -6 % … +4 % | 520 (26) | unclear |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -1 % | -3 % … +1 % | 520 (26) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -2 % … +0 % | 520 (26) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -1 % | -4 % … +1 % | 520 (26) | negligible |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -7 % | -11 % … -1 % | 520 (26) | harmful |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -7 % | -11 % … -3 % | 520 (26) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| pattern + real-time filter vs BASELINE (old filter, straight on) | S1r vs S0 | -0 % | -2 % … +1 % | 520 (26) | negligible |
| real-time filter vs old filter, both straight on | S0r vs S0 | +1 % | +0 % … +1 % | 520 (26) | benefit |
| pattern vs straight on, both with the real-time filter | S1r vs S0r | -1 % | -2 % … +0 % | 520 (26) | negligible |
| real-time filter vs old filter, both after the pattern | S1r vs S1 | +0 % | -0 % … +1 % | 520 (26) | negligible |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +85 % | +72 % … +103 % | 520 (26) | benefit |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | +0 % | -6 % … +4 % | 520 (26) | unclear |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | -1 % | -3 % … +1 % | 520 (26) | negligible |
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
| pattern + real-time filter vs BASELINE (old filter, straight on) | S1r vs S0 | – | – | too few | – |
| real-time filter vs old filter, both straight on | S0r vs S0 | – | – | too few | – |
| pattern vs straight on, both with the real-time filter | S1r vs S0r | – | – | too few | – |
| real-time filter vs old filter, both after the pattern | S1r vs S1 | – | – | too few | – |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | – | – | too few | – |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | – | – | too few | – |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | – | – | too few | – |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

Paired comparisons, measured wind, only days never used in a trial grid:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| PROPOSED (turn back, pattern, AI) vs straight on | S4 vs S0 | – | – | too few | – |
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -2 % … +0 % | 380 (19) | negligible |
| AI without pattern vs straight on | S0a vs S0 | – | – | too few | – |
| pattern + AI vs AI without pattern | S4 vs S0a | – | – | too few | – |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -2 % | -5 % … +0 % | 380 (19) | unclear |
| alternative tuning vs default tuning, straight on | S0t vs S0 | -5 % | -12 % … +1 % | 380 (19) | unclear |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -9 % | -12 % … -3 % | 380 (19) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | – | – | too few | – |
| pattern + real-time filter vs BASELINE (old filter, straight on) | S1r vs S0 | +0 % | -1 % … +2 % | 380 (19) | negligible |
| real-time filter vs old filter, both straight on | S0r vs S0 | +0 % | -0 % … +1 % | 380 (19) | negligible |
| pattern vs straight on, both with the real-time filter | S1r vs S0r | -1 % | -2 % … +1 % | 380 (19) | negligible |
| real-time filter vs old filter, both after the pattern | S1r vs S1 | +0 % | -0 % … +1 % | 380 (19) | negligible |
| ORACLE true wind in blind flight vs baseline | S1+w vs S1 | +85 % | +72 % … +102 % | 380 (19) | benefit |
| pattern vs straight on when BOTH know the true wind (what the pattern adds besides the wind) | S1+w vs S0+w | -3 % | -9 % … +2 % | 380 (19) | unclear |
| AI vs classical batch observer | S4 vs S2 | – | – | too few | – |
| classical batch observer vs baseline filter | S2 vs S1 | +0 % | -2 % … +2 % | 380 (19) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | – | – | too few | – |

## 2a. Diagnostics: position error grown since the boundary (median of the absolute value [m]; along / across the track)

| Method | velocity error at the boundary [m/s] | 10 s | 30 s | 60 s | flights |
|---|---|---|---|---|---|
| S0 | 0.10 | 1.4 / 1.2 | 5.7 / 4.6 | 11.3 / 11.4 | 520 |
| S1 | 0.11 | 1.4 / 1.3 | 5.8 / 4.6 | 11.4 / 11.0 | 520 |
| S0r | 0.12 | 1.5 / 1.1 | 5.3 / 4.5 | 11.0 / 11.1 | 520 |
| S1r | 0.12 | 1.3 / 1.2 | 5.0 / 4.2 | 10.5 / 10.6 | 520 |
| S0+w | 0.10 | 1.4 / 1.0 | 4.0 / 2.8 | 8.5 / 5.8 | 520 |
| S1+w | 0.11 | 1.3 / 0.8 | 4.8 / 2.3 | 10.6 / 4.6 | 520 |

Wind process noise used in blind flight [m/s/sqrt(s)], median: S0 0.022, S1 0.022, S0r 0.032, S1r 0.044.

## 2a'. Diagnostics: reaction to a change of the wind in blind flight (first 5 s vs the 5 s before 30 s / 60 s)

Slope of a least-squares line over flights, along / across the track. 1 = follows the wind change fully, 0 = not at all. Tilt: degrees of thrust tilt per m/s of wind change.

| Method | time | median wind change [m/s] | wind estimate follows the wind | true velocity follows the wind (0 = track held) | velocity estimate follows the wind | tilt per m/s of wind change [deg] | flights |
|---|---|---|---|---|---|---|---|
| S0 | 30 s | 0.31 / 0.27 | -0.02 / -0.02 | 0.85 / 0.81 | -0.03 / 0.02 | -0.01 / 0.02 | 520 |
| S0 | 60 s | 0.37 / 0.35 | -0.05 / -0.01 | 0.82 / 0.78 | 0.08 / 0.04 | 0.09 / -0.02 | 515 |
| S1 | 30 s | 0.31 / 0.27 | -0.02 / -0.02 | 0.88 / 0.82 | -0.02 / 0.02 | 0.06 / -0.00 | 520 |
| S1 | 60 s | 0.37 / 0.35 | -0.02 / -0.02 | 0.82 / 0.78 | 0.08 / 0.03 | 0.14 / -0.01 | 514 |
| S0r | 30 s | 0.31 / 0.27 | 0.01 / -0.03 | 0.77 / 0.85 | -0.05 / 0.08 | -0.36 / -0.13 | 520 |
| S0r | 60 s | 0.37 / 0.36 | -0.06 / -0.03 | 0.81 / 0.78 | 0.08 / 0.04 | 0.01 / -0.10 | 518 |
| S1r | 30 s | 0.31 / 0.27 | 0.03 / -0.03 | 0.80 / 0.85 | -0.04 / 0.08 | -0.28 / -0.15 | 520 |
| S1r | 60 s | 0.37 / 0.36 | -0.02 / -0.03 | 0.81 / 0.79 | 0.07 / 0.03 | 0.07 / -0.06 | 518 |
| S0+w | 30 s | 0.31 / 0.27 | 1.00 / 1.00 | -0.02 / -0.03 | -0.02 / -0.01 | -1.48 / -1.18 | 520 |
| S0+w | 60 s | 0.37 / 0.36 | 1.00 / 1.00 | -0.02 / -0.01 | 0.01 / 0.00 | -1.43 / -1.17 | 520 |
| S1+w | 30 s | 0.31 / 0.27 | 1.00 / 1.00 | 0.03 / -0.00 | -0.01 / -0.02 | -1.41 / -1.23 | 520 |
| S1+w | 60 s | 0.37 / 0.36 | 1.00 / 1.00 | -0.01 / 0.02 | 0.00 / -0.01 | -1.40 / -1.16 | 520 |

## 2b. Which pattern, how many cycles, which speed (paired change of blind distance, W = 100 m; 90 % interval)

| pattern | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| circle | -2 % (-5 % … +0 %) | – | – | +1 % (-6 % … +6 %) | 104 |
| cross | -0 % (-3 % … +1 %) | – | – | -4 % (-9 % … +1 %) | 104 |
| eight | -3 % (-4 % … -0 %) | – | – | -3 % (-9 % … +2 %) | 104 |
| hover | -2 % (-4 % … +1 %) | – | – | +0 % (-2 % … +8 %) | 104 |
| sweep | +0 % (-1 % … +2 %) | – | – | +1 % (-4 % … +8 %) | 104 |

| N_C | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| 2 | -1 % (-2 % … +0 %) | – | – | -0 % (-2 % … +1 %) | 520 |

| V_D | S1 vs S0 | S4 vs S0 | S4 vs S1 | S1t vs S0t | flights |
|---|---|---|---|---|---|
| 8.0 | -1 % (-2 % … +0 %) | – | – | -0 % (-2 % … +1 %) | 520 |

| pattern × cycles | S1 vs S0 | S4 vs S0 |
|---|---|---|
| circle × 2 | -2 % (-5 % … +0 %) | – |
| cross × 2 | -0 % (-3 % … +1 %) | – |
| eight × 2 | -3 % (-4 % … -0 %) | – |
| hover × 2 | -2 % (-4 % … +1 %) | – |
| sweep × 2 | +0 % (-1 % … +2 %) | – |

## 3. Factors (median blind distance [m], W = 100 m)

| Method | pattern=circle | pattern=cross | pattern=eight | pattern=hover | pattern=sweep |
|---|---|---|---|---|---|
| S0 | 1096 | 916 | 1088 | 947 | 958 |
| S1 | 1062 | 870 | 1044 | 933 | 957 |
| S0r | 1128 | 963 | 1061 | 1030 | 1037 |
| S1r | 1085 | 998 | 1057 | 973 | 981 |
| S0a | nan | nan | nan | nan | nan |
| S4 | nan | nan | nan | nan | nan |
| S0t | 903 | 904 | 826 | 828 | 880 |
| S1t | 977 | 908 | 843 | 818 | 872 |
| S2 | 940 | 899 | 1070 | 940 | 917 |
| S0+w | 1943 | 1795 | 1704 | 1785 | 1757 |
| S1+w | 1669 | 2032 | 1654 | 1154 | 1710 |
| S5 | nan | nan | nan | nan | nan |

| Method | N_C=2 |
|---|---|
| S0 | 1005 |
| S1 | 958 |
| S0r | 1031 |
| S1r | 1030 |
| S0a | nan |
| S4 | nan |
| S0t | 868 |
| S1t | 879 |
| S2 | 945 |
| S0+w | 1771 |
| S1+w | 1632 |
| S5 | nan |

| Method | V_D=8.0 |
|---|---|
| S0 | 1005 |
| S1 | 958 |
| S0r | 1031 |
| S1r | 1030 |
| S0a | nan |
| S4 | nan |
| S0t | 868 |
| S1t | 879 |
| S2 | 945 |
| S0+w | 1771 |
| S1+w | 1632 |
| S5 | nan |

| Method | wind_set=hartheim | wind_set=motus | wind_set=piano |
|---|---|---|---|
| S0 | 927 | 998 | 1041 |
| S1 | 934 | 956 | 1010 |
| S0r | 975 | 1063 | 1044 |
| S1r | 1005 | 1032 | 1057 |
| S0a | nan | nan | nan |
| S4 | nan | nan | nan |
| S0t | 814 | 841 | 958 |
| S1t | 833 | 869 | 898 |
| S2 | 853 | 937 | 1026 |
| S0+w | 1747 | 1606 | 1979 |
| S1+w | 1687 | 1348 | 1808 |
| S5 | nan | nan | nan |

Wind speed class (mean wind during the pattern):

| Method | < 3 m/s | 3–6 m/s | ≥ 6 m/s |
|---|---|---|---|
| S0 | 1123 (n=429) | 629 (n=91) | – |
| S1 | 1111 (n=429) | 568 (n=91) | – |
| S0r | 1145 (n=429) | 678 (n=91) | – |
| S1r | 1109 (n=429) | 673 (n=91) | – |
| S0a | – | – | – |
| S4 | – | – | – |
| S0t | 971 (n=429) | 593 (n=91) | – |
| S1t | 954 (n=429) | 564 (n=91) | – |
| S2 | 1077 (n=429) | 486 (n=91) | – |
| S0+w | 1868 (n=429) | 1375 (n=91) | – |
| S1+w | 1779 (n=429) | 1142 (n=91) | – |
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
| ORACLE true wind | S1+w vs S1 | +81 % | +65 % … +103 % | 520 (26) | benefit |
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
| ORACLE true wind | S1+w vs S1 | +85 % | +72 % … +103 % | 520 (26) | benefit |
| ORACLE true drag coefficient and biases | S1+kb vs S1 | – | – | too few | – |
