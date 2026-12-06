# Second trial grid (architecture v2), 2026-12-06

Run 47646018891, commit `3a24e73`. Changes against the first trial: GNSS is lost at a boundary in space (run-in with
GNSS before the crossing), 5000 m straight lead-in flown once per wind case, pattern length in completed cycles,
AI module on raw sensor data (no observer in the system), alternative baseline tuning S0t/S1t.

## Reading (written by the assistant; the report below is unedited)

1. **Turning back to fly a pattern did not extend the blind distance.** S1 vs S0: −1 % (−2 … −1). With the
   alternative filter tuning the straight-on vehicle was clearly better: S1t vs S0t −26 % (−30 … −23).
2. **The best realistic method in this run is straight on with the alternative tuning** (S0t, median 1103 m at
   W = 100 m, against 827 m for S0). The alternative values came from one spot check; they are not optimised.
3. **The pattern does what it was designed for, but that is not what limits the blind distance.** Wind error at
   the boundary: 1.42 m/s straight on, 0.37 m/s after the pattern; bias error 0.80 against 0.11 m/s². Yet knowing
   the true drag coefficient and biases gives −3 % (unclear), while knowing the true wind during blind flight gives
   +76 %.
4. **The AI module did not help**: S4 vs S1 −2 % (−4 … −1); −5 % on measured wind. Its wind report is far worse
   than the filter's own estimate (1.84 m/s RMS on validation against a filter median error of 0.37 m/s), its
   drag-coefficient error (9 %) equals knowing nothing, and it does not improve during blind flight. Its stated
   uncertainty is honest (ratio 1.01), which is why fusing it does little harm; overwriting the filter with it costs
   −11 %. Nine wind bands vs one head and the integrated-accelerometer channels make no difference.
5. The learning curve is still falling (validation loss −0.42, −1.03, −3.76 at 2250, 4500, 9000 flights).

**Why straight on is as good or better (follow-up check, 6 Dryden cases, sweep 3 cycles, 8 m/s, alternative
tuning; time inside the 100 m corridor, median):** straight 176 s; pattern 80 s; pattern with only the
prediction-bias estimate taken from the straight-on filter 168 s; straight with the prediction-bias estimate of
the pattern filter 81 s. Swapping the wind and measurement-bias estimates or the whole covariance changes nothing
(80 s), and giving the straight-on filter the true wind and bias at the boundary changes nothing (173 s).

So the difference is entirely the prediction bias (accelerometer bias plus attitude error times specific force).
In this simulator the attitude error is a constant rotation, so the bias it produces depends on the manoeuvre. The
filter models it as a constant: after 5000 m of straight flight it is calibrated for straight flight; during the
pattern it re-calibrates to the pattern's average (off by 0.01–0.05 m/s² for straight flight), and 30 s of run-in
is too short to recover. 0.01 m/s² alone gives 50 m after 100 s.

**This is a limit of the reduced filter, not evidence about the idea.** A real filter carries attitude-error
states, and manoeuvres with GNSS make them observable, which should help rather than hurt. The pattern-vs-straight
question cannot be answered with the present filter.

Limits: measured wind is 7 days in total (Hartheim 3, MoTUS 3, PIANO 1); the navigation filter is the reduced one
written for this study; sensor errors are the assumed ones; the placebo check has no groups in this design.

---

# Grid report

Commit `3a24e73`, grid `small`. Flights finished: 1212 of 1212 planned in 20 shards; 10100 result rows; 0 flights raised an error.

Wind: dryden 540 flights, hartheim 288 flights, motus 288 flights, piano 96 flights.

## 1. Checks

- Placebo / determinism: S0 (no pattern) gave identical results in 0 of 0 groups of flights that share the wind case, the time before the boundary and the speed.
- Oracle: a realistic method beat the full oracle S5 by more than 2 % in 43 of 8484 cases (0.5 %; should be small).
- Censoring (still inside the corridor at the time limit), W = 100 m: S0 8 %, S1 6 %, S2 9 %, S4 5 %, S5 88 %.

## 2. Blind distance, W = 100 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at hand-over [m/s] | k error | bias error [m/s²] |
|---|---|---|---|---|---|---|---|
| S0 | 827 | 538 | 1223 | 1212 | 1.42 | 7 % | 0.80 |
| S1 | 789 | 520 | 1192 | 1212 | 0.37 | 7 % | 0.11 |
| S0t | 1103 | 805 | 1522 | 1212 | 0.77 | 7 % | 0.24 |
| S1t | 809 | 549 | 1158 | 1212 | 0.41 | 7 % | 0.09 |
| S2 | 793 | 509 | 1207 | 1212 | 0.88 | 11 % | 0.18 |
| S4 | 737 | 492 | 1119 | 1212 | 0.37 | 8 % | 0.10 |
| S5 | 1915 | 1203 | 2606 | 1212 | 0.37 | 0 % | 0.00 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -2 % … -1 % | 1212 (52) | harmful |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -26 % | -30 % … -23 % | 1212 (52) | harmful |
| alternative tuning vs default tuning, straight on | S0t vs S0 | +33 % | +25 % … +46 % | 1212 (52) | benefit |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -1 % | -5 % … +9 % | 1212 (52) | unclear |
| baseline filter + AI vs baseline filter | S4 vs S1 | -2 % | -4 % … -1 % | 1212 (52) | harmful |
| AI vs classical batch observer | S4 vs S2 | -5 % | -8 % … -3 % | 1212 (52) | harmful |
| classical batch observer vs baseline filter | S2 vs S1 | +1 % | -0 % … +3 % | 1212 (52) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | +141 % | +118 % … +161 % | 1212 (52) | benefit |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -2 % … -1 % | 672 (7) | harmful |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -24 % | -29 % … -17 % | 672 (7) | harmful |
| alternative tuning vs default tuning, straight on | S0t vs S0 | +21 % | +10 % … +37 % | 672 (7) | benefit |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -3 % | -13 % … +7 % | 672 (7) | unclear |
| baseline filter + AI vs baseline filter | S4 vs S1 | -5 % | -8 % … -3 % | 672 (7) | harmful |
| AI vs classical batch observer | S4 vs S2 | -8 % | -10 % … -5 % | 672 (7) | harmful |
| classical batch observer vs baseline filter | S2 vs S1 | +1 % | +0 % … +3 % | 672 (7) | benefit |
| oracle vs AI (head-room left) | S5 vs S4 | +139 % | +110 % … +168 % | 672 (7) | benefit |

Paired comparisons, dryden wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -2 % … -0 % | 540 (45) | harmful |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -29 % | -32 % … -25 % | 540 (45) | harmful |
| alternative tuning vs default tuning, straight on | S0t vs S0 | +51 % | +39 % … +66 % | 540 (45) | benefit |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | +6 % | -2 % … +16 % | 540 (45) | unclear |
| baseline filter + AI vs baseline filter | S4 vs S1 | +0 % | -2 % … +2 % | 540 (45) | negligible |
| AI vs classical batch observer | S4 vs S2 | -2 % | -5 % … +1 % | 540 (45) | negligible |
| classical batch observer vs baseline filter | S2 vs S1 | +1 % | -2 % … +6 % | 540 (45) | unclear |
| oracle vs AI (head-room left) | S5 vs S4 | +144 % | +115 % … +171 % | 540 (45) | benefit |

## 2. Blind distance, W = 200 m

| Method | Median [m] | 25 % | 75 % | Flights | Median wind error at hand-over [m/s] | k error | bias error [m/s²] |
|---|---|---|---|---|---|---|---|
| S0 | 1227 | 874 | 1892 | 1212 | 1.42 | 7 % | 0.80 |
| S1 | 1205 | 858 | 1849 | 1212 | 0.37 | 7 % | 0.11 |
| S0t | 1521 | 1143 | 1926 | 1212 | 0.77 | 7 % | 0.24 |
| S1t | 1161 | 796 | 1614 | 1212 | 0.41 | 7 % | 0.09 |
| S2 | 1207 | 861 | 1867 | 1212 | 0.88 | 11 % | 0.18 |
| S4 | 1139 | 794 | 1650 | 1212 | 0.37 | 8 % | 0.10 |
| S5 | 1920 | 1204 | 2626 | 1212 | 0.37 | 0 % | 0.00 |

Paired comparisons, all wind:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -1 % … -1 % | 1212 (52) | harmful |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -20 % | -26 % … -17 % | 1212 (52) | harmful |
| alternative tuning vs default tuning, straight on | S0t vs S0 | +6 % | +2 % … +16 % | 1212 (52) | benefit |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -5 % | -9 % … -2 % | 1212 (52) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | -2 % | -4 % … -1 % | 1212 (52) | harmful |
| AI vs classical batch observer | S4 vs S2 | -3 % | -5 % … -2 % | 1212 (52) | harmful |
| classical batch observer vs baseline filter | S2 vs S1 | +1 % | -1 % … +2 % | 1212 (52) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | +59 % | +44 % … +71 % | 1212 (52) | benefit |

Paired comparisons, measured wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -1 % … -1 % | 672 (7) | harmful |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -18 % | -23 % … -13 % | 672 (7) | harmful |
| alternative tuning vs default tuning, straight on | S0t vs S0 | +2 % | +0 % … +10 % | 672 (7) | benefit |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -6 % | -14 % … -2 % | 672 (7) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | -5 % | -8 % … -3 % | 672 (7) | harmful |
| AI vs classical batch observer | S4 vs S2 | -4 % | -6 % … -3 % | 672 (7) | harmful |
| classical batch observer vs baseline filter | S2 vs S1 | +0 % | -1 % … +2 % | 672 (7) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | +62 % | +42 % … +76 % | 672 (7) | benefit |

Paired comparisons, dryden wind only:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| pattern flight vs straight on (baseline filter) | S1 vs S0 | -1 % | -2 % … -0 % | 540 (45) | harmful |
| pattern flight vs straight on (baseline filter, alternative tuning) | S1t vs S0t | -24 % | -29 % … -17 % | 540 (45) | harmful |
| alternative tuning vs default tuning, straight on | S0t vs S0 | +14 % | +4 % … +33 % | 540 (45) | benefit |
| alternative tuning vs default tuning, after pattern | S1t vs S1 | -3 % | -8 % … -1 % | 540 (45) | harmful |
| baseline filter + AI vs baseline filter | S4 vs S1 | -1 % | -2 % … +1 % | 540 (45) | negligible |
| AI vs classical batch observer | S4 vs S2 | -2 % | -5 % … -1 % | 540 (45) | harmful |
| classical batch observer vs baseline filter | S2 vs S1 | +1 % | -0 % … +3 % | 540 (45) | negligible |
| oracle vs AI (head-room left) | S5 vs S4 | +54 % | +34 % … +73 % | 540 (45) | benefit |

## 3. Factors (median blind distance [m], W = 100 m)

| Method | pattern=circle | pattern=sweep |
|---|---|---|
| S0 | 813 | 830 |
| S1 | 800 | 783 |
| S0t | 1103 | 1103 |
| S1t | 916 | 698 |
| S2 | 770 | 815 |
| S4 | 744 | 723 |
| S5 | 1915 | 1916 |

| Method | N_C=1 | N_C=3 |
|---|---|---|
| S0 | 808 | 838 |
| S1 | 789 | 794 |
| S0t | 1062 | 1165 |
| S1t | 865 | 783 |
| S2 | 788 | 797 |
| S4 | 751 | 720 |
| S5 | 1917 | 1914 |

| Method | V_D=11.0 | V_D=5.0 | V_D=8.0 |
|---|---|---|---|
| S0 | 1147 | 540 | 901 |
| S1 | 1083 | 535 | 846 |
| S0t | 1460 | 775 | 1268 |
| S1t | 1008 | 577 | 940 |
| S2 | 1076 | 536 | 817 |
| S4 | 979 | 492 | 778 |
| S5 | 2635 | 1199 | 1919 |

| Method | wind_set=dryden | wind_set=hartheim | wind_set=motus | wind_set=piano |
|---|---|---|---|---|
| S0 | 730 | 851 | 940 | 1024 |
| S1 | 722 | 803 | 875 | 887 |
| S0t | 1120 | 1085 | 1135 | 1074 |
| S1t | 773 | 928 | 767 | 779 |
| S2 | 740 | 759 | 932 | 907 |
| S4 | 718 | 682 | 815 | 731 |
| S5 | 1918 | 1916 | 1908 | 1913 |

Wind speed class (mean wind during the pattern):

| Method | < 3 m/s | 3–6 m/s | ≥ 6 m/s |
|---|---|---|---|
| S0 | 1123 (n=653) | 655 (n=362) | 472 (n=197) |
| S1 | 1036 (n=653) | 641 (n=362) | 472 (n=197) |
| S0t | 1222 (n=653) | 1026 (n=362) | 799 (n=197) |
| S1t | 965 (n=653) | 706 (n=362) | 536 (n=197) |
| S2 | 1101 (n=653) | 598 (n=362) | 490 (n=197) |
| S4 | 907 (n=653) | 608 (n=362) | 477 (n=197) |
| S5 | 1918 (n=653) | 1917 (n=362) | 1686 (n=197) |

## 4. Component study (sweep pattern, 3 cycles; W = 100 m)

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| AI at hand-over only vs baseline | S4-hand vs S1 | -1 % | -3 % … +0 % | 202 (52) | negligible |
| AI in blind flight only vs baseline | S4-blind vs S1 | +0 % | -0 % … +2 % | 202 (52) | negligible |
| AI switched off in blind flight | S4-hand vs S4 | -0 % | -1 % … +0 % | 202 (52) | negligible |
| AI not used at hand-over | S4-blind vs S4 | +1 % | +0 % … +2 % | 202 (52) | benefit |
| AI report overwrites the filter instead of being fused | S4-rep vs S4 | -11 % | -17 % … -7 % | 202 (52) | harmful |
| single head instead of 9 wind bands | S4-1h vs S4 | -0 % | -1 % … +1 % | 202 (52) | negligible |
| AI without the integrated-accelerometer channels | S4-noins vs S4 | -0 % | -1 % … +0 % | 202 (52) | negligible |
| baseline filter with k as online states | S1k vs S1 | -0 % | -0 % … +0 % | 202 (52) | negligible |
| ORACLE true wind | S1+w vs S1 | +76 % | +58 % … +92 % | 202 (52) | benefit |
| ORACLE true drag coefficient and biases | S1+kb vs S1 | -3 % | -9 % … +0 % | 202 (52) | unclear |

Same, W = 200 m:

| Comparison | A vs B | Median change of blind distance | 90 % interval | Flights (clusters) | Verdict |
|---|---|---|---|---|---|
| AI at hand-over only vs baseline | S4-hand vs S1 | -2 % | -3 % … -0 % | 202 (52) | harmful |
| AI in blind flight only vs baseline | S4-blind vs S1 | +2 % | +1 % … +3 % | 202 (52) | benefit |
| AI switched off in blind flight | S4-hand vs S4 | -1 % | -2 % … +0 % | 202 (52) | negligible |
| AI not used at hand-over | S4-blind vs S4 | +2 % | +1 % … +3 % | 202 (52) | benefit |
| AI report overwrites the filter instead of being fused | S4-rep vs S4 | -8 % | -10 % … -5 % | 202 (52) | harmful |
| single head instead of 9 wind bands | S4-1h vs S4 | +0 % | -1 % … +0 % | 202 (52) | negligible |
| AI without the integrated-accelerometer channels | S4-noins vs S4 | -0 % | -1 % … +1 % | 202 (52) | negligible |
| baseline filter with k as online states | S1k vs S1 | -0 % | -0 % … +0 % | 202 (52) | negligible |
| ORACLE true wind | S1+w vs S1 | +30 % | +14 % … +57 % | 202 (52) | benefit |
| ORACLE true drag coefficient and biases | S1+kb vs S1 | -1 % | -5 % … +1 % | 202 (52) | unclear |

## 5. AI training (Dryden only)

Training flights 9000, validation flights 1000. Validation loss of an untrained network: 2.80.

| Network | Parameters | Validation loss | k error | bias error [m/s²] | prediction-bias error [m/s²] | error / stated sigma (1 = honest) |
|---|---|---|---|---|---|---|
| full | 40526 | -3.76 | 9 % | 0.063 | 0.051 | 1.01 |
| 1h | 10958 | -4.47 | 9 % | 0.062 | 0.037 | 1.01 |
| noins | 40526 | -1.90 | 8 % | 0.083 | 0.117 | 1.02 |

Wind error of the AI report on validation flights [m/s RMS] by time since the start of blind flight (in brackets: error of always answering zero wind):

| Network | 0 s | 10 s | 20 s | 40 s | 60 s | 90 s | 120 s | 150 s |
|---|---|---|---|---|---|---|---|---|
| full | 1.84 (6.0) | 1.91 (6.0) | 1.93 (6.0) | 1.96 (6.0) | 1.91 (6.0) | 1.95 (6.0) | 2.02 (6.0) | 2.01 (6.0) |
| 1h | 1.83 (6.0) | 1.96 (6.0) | 1.94 (6.0) | 1.97 (6.0) | 1.96 (6.0) | 1.95 (6.0) | 2.05 (6.0) | 2.05 (6.0) |
| noins | 1.75 (6.0) | 1.87 (6.0) | 1.87 (6.0) | 1.88 (6.0) | 1.87 (6.0) | 1.91 (6.0) | 1.99 (6.0) | 1.97 (6.0) |

Learning curve of the full network (validation loss by number of training flights): 2250: -0.42, 4500: -1.03, 9000: -3.76.
