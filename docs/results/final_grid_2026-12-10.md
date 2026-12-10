# Final grid: report

commit 612c6e9, grid final, vehicle uav_solo

Flights planned 2160 (shards reporting: 20), finished 2160, blind legs 17280, flights that could not be flown 0.

All comparisons use the 2160 flights in which every method flew (15 wind cases).

## 1. Median blind distance [m], corridor W = 100 m

| method | all | 2 m/s | 5 m/s | 8 m/s | 11 m/s | still inside at the time limit |
|---|---|---|---|---|---|---|
| A  straight, default filter (baseline) | 676 | 252 | 642 | 1004 | 1415 | 0 % |
| B  straight, AI filter | 712 | 253 | 655 | 1028 | 1364 | 0 % |
|    straight, AI filter without fine-tuning | 710 | 254 | 658 | 1031 | 1366 | 0 % |
| C  pattern, default filter | 675 | 253 | 641 | 1010 | 1416 | 0 % |
| D  pattern, AI filter | 691 | 248 | 635 | 1032 | 1370 | 0 % |
|    pattern, AI filter without fine-tuning | 686 | 248 | 633 | 1028 | 1367 | 0 % |
|    ORACLE straight, true wind given | 1053 | 277 | 818 | 1619 | 1462 | 0 % |
|    ORACLE pattern, true wind given | 1198 | 557 | 1546 | 1612 | 1657 | 1 % |

## 1. Median blind distance [m], corridor W = 200 m

| method | all | 2 m/s | 5 m/s | 8 m/s | 11 m/s | still inside at the time limit |
|---|---|---|---|---|---|---|
| A  straight, default filter (baseline) | 1248 | 459 | 1100 | 1700 | 2376 | 0 % |
| B  straight, AI filter | 1284 | 457 | 1149 | 1767 | 2425 | 0 % |
|    straight, AI filter without fine-tuning | 1277 | 455 | 1154 | 1762 | 2443 | 0 % |
| C  pattern, default filter | 1221 | 455 | 1078 | 1769 | 2385 | 0 % |
| D  pattern, AI filter | 1255 | 448 | 1121 | 1808 | 2396 | 0 % |
|    pattern, AI filter without fine-tuning | 1258 | 448 | 1119 | 1797 | 2401 | 0 % |
|    ORACLE straight, true wind given | 2036 | 527 | 1618 | 2976 | 2849 | 3 % |
|    ORACLE pattern, true wind given | 2223 | 1040 | 2855 | 3053 | 3196 | 6 % |

## 2. Paired comparisons (same flight: same wind, pattern, cycles, run-up, blind speed)

Median of the difference in blind distance, in % of the second method; W = 100 m; [95 % interval over wind cases]; share of flights won.

| comparison | all | 2 m/s | 5 m/s | 8 m/s | 11 m/s |
|---|---|---|---|---|---|
| B vs A: AI filter, straight | +1 % [+0, +3], won 57 % | +1 % [-0, +2], won 56 % | +2 % [+1, +3], won 61 % | +2 % [-1, +3], won 56 % | +1 % [-1, +3], won 55 % |
| C vs A: pattern, default filter | +1 % [-1, +2], won 52 % | +1 % [-1, +2], won 52 % | +1 % [-0, +2], won 54 % | +1 % [+0, +2], won 54 % | -0 % [-2, +2], won 49 % |
| D vs A: pattern + AI filter | +3 % [+1, +4], won 59 % | +2 % [-0, +4], won 55 % | +3 % [+1, +5], won 63 % | +3 % [+2, +5], won 61 % | +2 % [+1, +4], won 58 % |
| D vs C: AI filter, on the pattern arm | +2 % [+0, +3], won 57 % | +0 % [-1, +2], won 52 % | +2 % [+0, +4], won 61 % | +2 % [+0, +4], won 59 % | +2 % [-0, +4], won 56 % |
| D vs B: pattern, with the AI filter | +1 % [-1, +3], won 53 % | +1 % [-1, +3], won 53 % | +1 % [-1, +3], won 54 % | +1 % [-0, +3], won 54 % | -0 % [-1, +3], won 49 % |
| fine-tuning, straight | +0 % [+0, +0], won 54 % | +0 % [-0, +0], won 50 % | +0 % [+0, +0], won 56 % | +0 % [+0, +0], won 52 % | +0 % [+0, +0], won 56 % |
| fine-tuning, pattern | +0 % [+0, +0], won 51 % | +0 % [+0, +0], won 54 % | +0 % [+0, +0], won 52 % | +0 % [+0, +0], won 51 % | +0 % [+0, +0], won 48 % |
| oracle vs A (room left by the wind) | +43 % [+14, +84], won 67 % | +32 % [-4, +60], won 63 % | +55 % [+18, +101], won 72 % | +65 % [+32, +136], won 78 % | +17 % [-18, +71], won 56 % |
| oracle vs C | +98 % [+60, +147], won 81 % | +128 % [+99, +161], won 91 % | +165 % [+107, +224], won 91 % | +93 % [+33, +156], won 78 % | +22 % [-11, +86], won 63 % |

## 3. The proposal E (pattern + AI filter, blind at 11 m/s) against EVERY cell of the groups A-D

A cell = pattern x cycles x run-up x blind speed; its score = median blind distance (W = 100 m) over the wind cases. Cells: A 144, B 144, C 144, D 144; E has 36 cells (a subset of D). All cells are in cells.csv.

| run-up | best E cell | its score [m] | best cell of A | of B | of C | of D (any speed) | share of all A-D cells that this E cell beats |
|---|---|---|---|---|---|---|---|
| 30 s | sweep x1 | 1686 | circle x1, run-up 60 s, 11 m/s: 1651 | sweep x2, run-up 30 s, 11 m/s: 1725 | sweep x4, run-up 120 s, 11 m/s: 1907 | sweep x1, run-up 30 s, 11 m/s: 1686 | 99 % |
| 60 s | circle x4 | 1656 | circle x1, run-up 60 s, 11 m/s: 1651 | sweep x2, run-up 30 s, 11 m/s: 1725 | sweep x4, run-up 120 s, 11 m/s: 1907 | sweep x1, run-up 30 s, 11 m/s: 1686 | 98 % |
| 120 s | sweep x4 | 1499 | circle x1, run-up 60 s, 11 m/s: 1651 | sweep x2, run-up 30 s, 11 m/s: 1725 | sweep x4, run-up 120 s, 11 m/s: 1907 | sweep x1, run-up 30 s, 11 m/s: 1686 | 92 % |
| any | sweep x1, 30 s | 1686 | circle x1, run-up 60 s, 11 m/s: 1651 | sweep x2, run-up 30 s, 11 m/s: 1725 | sweep x4, run-up 120 s, 11 m/s: 1907 | sweep x1, run-up 30 s, 11 m/s: 1686 | 99 % |

The best cells are picked on the same flights they are scored on, which favours whichever group has more cells; the fair comparisons are the paired ones in section 2 and the table below.

Each E cell against the baseline cell A with the same pattern timing, cycles and run-up, for every blind speed of A (paired by wind case; median difference in metres and wind cases won):

| E cell | score | vs A at 2 m/s | vs A at 5 m/s | vs A at 8 m/s | vs A at 11 m/s |
|---|---|---|---|---|---|
| sweep x1, run-up 30 s | 1686 | +1428 m, 15/15 | +982 m, 15/15 | +513 m, 15/15 | +25 m, 10/15 |
| circle x4, run-up 60 s | 1656 | +1370 m, 15/15 | +849 m, 15/15 | +593 m, 13/15 | +55 m, 11/15 |
| cross x1, run-up 60 s | 1630 | +1261 m, 15/15 | +1001 m, 15/15 | +454 m, 15/15 | +46 m, 9/15 |
| eight x2, run-up 60 s | 1623 | +1363 m, 15/15 | +813 m, 15/15 | +592 m, 13/15 | +55 m, 9/15 |
| eight x2, run-up 30 s | 1589 | +1312 m, 15/15 | +807 m, 14/15 | +405 m, 11/15 | +25 m, 10/15 |
| circle x4, run-up 30 s | 1582 | +1247 m, 15/15 | +811 m, 14/15 | +379 m, 10/15 | +20 m, 10/15 |
| cross x2, run-up 30 s | 1553 | +1081 m, 15/15 | +908 m, 14/15 | +436 m, 13/15 | +28 m, 9/15 |
| circle x1, run-up 60 s | 1511 | +1141 m, 15/15 | +965 m, 15/15 | +623 m, 12/15 | +23 m, 9/15 |
| sweep x4, run-up 120 s | 1499 | +1226 m, 15/15 | +1065 m, 14/15 | +492 m, 14/15 | +5 m, 8/15 |
| sweep x2, run-up 120 s | 1487 | +1055 m, 15/15 | +655 m, 13/15 | +392 m, 13/15 | +3 m, 8/15 |
| circle x2, run-up 30 s | 1478 | +1332 m, 15/15 | +1012 m, 15/15 | +560 m, 12/15 | +84 m, 11/15 |
| cross x1, run-up 30 s | 1477 | +921 m, 15/15 | +705 m, 15/15 | +431 m, 11/15 | +14 m, 9/15 |
| cross x4, run-up 120 s | 1466 | +1238 m, 15/15 | +949 m, 15/15 | +854 m, 12/15 | -33 m, 6/15 |
| eight x1, run-up 30 s | 1465 | +1310 m, 15/15 | +991 m, 15/15 | +538 m, 12/15 | +76 m, 10/15 |
| cross x2, run-up 120 s | 1454 | +1133 m, 15/15 | +792 m, 14/15 | +358 m, 11/15 | -23 m, 7/15 |
| sweep x2, run-up 60 s | 1439 | +1138 m, 15/15 | +683 m, 15/15 | +355 m, 12/15 | +25 m, 10/15 |
| sweep x1, run-up 60 s | 1424 | +1237 m, 15/15 | +1027 m, 13/15 | +796 m, 12/15 | +2 m, 9/15 |
| sweep x4, run-up 30 s | 1419 | +1293 m, 14/15 | +774 m, 15/15 | +425 m, 13/15 | -17 m, 6/15 |
| sweep x1, run-up 120 s | 1407 | +957 m, 15/15 | +638 m, 12/15 | +413 m, 11/15 | +13 m, 8/15 |
| circle x1, run-up 120 s | 1372 | +963 m, 15/15 | +510 m, 12/15 | +336 m, 12/15 | +11 m, 8/15 |
| sweep x2, run-up 30 s | 1369 | +1095 m, 15/15 | +783 m, 15/15 | +233 m, 12/15 | -153 m, 6/15 |
| eight x1, run-up 120 s | 1308 | +1155 m, 15/15 | +892 m, 15/15 | +319 m, 12/15 | +43 m, 11/15 |
| circle x2, run-up 120 s | 1301 | +1148 m, 15/15 | +892 m, 15/15 | +307 m, 12/15 | +43 m, 11/15 |
| cross x1, run-up 120 s | 1292 | +948 m, 15/15 | +543 m, 13/15 | +334 m, 13/15 | -8 m, 7/15 |
| cross x4, run-up 60 s | 1283 | +1188 m, 15/15 | +775 m, 14/15 | +471 m, 13/15 | +7 m, 8/15 |
| cross x4, run-up 30 s | 1278 | +1183 m, 15/15 | +770 m, 13/15 | +392 m, 12/15 | +45 m, 10/15 |
| eight x4, run-up 120 s | 1261 | +959 m, 14/15 | +545 m, 12/15 | -4 m, 7/15 | +44 m, 10/15 |
| eight x4, run-up 60 s | 1257 | +998 m, 15/15 | +716 m, 15/15 | +378 m, 14/15 | -18 m, 6/15 |
| circle x1, run-up 30 s | 1154 | +1089 m, 15/15 | +537 m, 14/15 | +237 m, 9/15 | +23 m, 8/15 |
| circle x4, run-up 120 s | 1149 | +900 m, 15/15 | +518 m, 15/15 | +129 m, 10/15 | +23 m, 9/15 |
| cross x2, run-up 60 s | 1110 | +765 m, 15/15 | +565 m, 14/15 | +230 m, 14/15 | +8 m, 9/15 |
| eight x4, run-up 30 s | 1110 | +898 m, 15/15 | +566 m, 13/15 | +138 m, 8/15 | -71 m, 4/15 |
| eight x1, run-up 60 s | 1108 | +918 m, 15/15 | +502 m, 14/15 | -57 m, 7/15 | +19 m, 9/15 |
| eight x2, run-up 120 s | 1108 | +897 m, 15/15 | +519 m, 15/15 | +125 m, 9/15 | +23 m, 9/15 |
| circle x2, run-up 60 s | 1101 | +913 m, 15/15 | +483 m, 14/15 | -65 m, 7/15 | +18 m, 9/15 |
| sweep x4, run-up 60 s | 1098 | +926 m, 15/15 | +562 m, 15/15 | +333 m, 13/15 | +150 m, 10/15 |

## 4. Effect of the grid factors (median blind distance, W = 100 m)

| pattern | circle | cross | eight | sweep |
|---|---|---|---|---|
| A  straight, default filter (baseline) | 678 | 655 | 697 | 664 |
| B  straight, AI filter | 694 | 743 | 722 | 691 |
| C  pattern, default filter | 676 | 671 | 689 | 672 |
| D  pattern, AI filter | 696 | 696 | 705 | 674 |

| cycles | 1 | 2 | 4 |
|---|---|---|---|
| A  straight, default filter (baseline) | 672 | 663 | 696 |
| B  straight, AI filter | 689 | 689 | 741 |
| C  pattern, default filter | 661 | 659 | 683 |
| D  pattern, AI filter | 700 | 680 | 695 |

| run-up [s] | 30.0 | 60.0 | 120.0 |
|---|---|---|---|
| A  straight, default filter (baseline) | 676 | 700 | 661 |
| B  straight, AI filter | 734 | 699 | 690 |
| C  pattern, default filter | 666 | 688 | 673 |
| D  pattern, AI filter | 702 | 693 | 671 |

## 5. Per wind case (median blind distance, W = 100 m)

| wind case | set | day | mean wind [m/s] | S0 | S0a | S0n | S1 | S1a | S1n | S0+w | S1+w |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 700000 | hartheim | 2025-05-30 | 0.3 | 1306 | 1305 | 1295 | 1332 | 1393 | 1327 | 1711 | 2739 |
| 700001 | hartheim | 2025-05-12 | 0.7 | 433 | 421 | 420 | 451 | 496 | 490 | 1221 | 1096 |
| 700002 | hartheim | 2025-05-31 | 1.3 | 1212 | 1230 | 1233 | 1551 | 1436 | 1442 | 1413 | 3115 |
| 700003 | hartheim | 2025-05-23 | 1.3 | 519 | 483 | 484 | 479 | 505 | 497 | 2555 | 1588 |
| 700004 | hartheim | 2025-09-02 | 3.8 | 317 | 326 | 327 | 319 | 323 | 323 | 634 | 748 |
| 701000 | motus | 2018-12-05 | 0.6 | 1164 | 1212 | 1213 | 1206 | 1198 | 1202 | 1641 | 4857 |
| 701001 | motus | 2018-12-10 | 0.8 | 924 | 890 | 889 | 973 | 977 | 976 | 935 | 1682 |
| 701002 | motus | 2018-12-17 | 1.2 | 1610 | 1509 | 1509 | 1540 | 1607 | 1622 | 1072 | 1142 |
| 701003 | motus | 2018-12-16 | 1.9 | 584 | 611 | 610 | 602 | 652 | 636 | 981 | 878 |
| 701004 | motus | 2018-11-02 | 5.3 | 305 | 344 | 347 | 312 | 340 | 339 | 686 | 903 |
| 702000 | piano | 2017-09-28 | 0.5 | 1166 | 1112 | 1110 | 1131 | 1073 | 1077 | 1925 | 3326 |
| 702001 | piano | 2017-11-30 | 0.1 | 917 | 960 | 960 | 906 | 854 | 854 | 946 | 1119 |
| 702002 | piano | 2017-11-08 | 1.5 | 889 | 963 | 963 | 851 | 970 | 965 | 1129 | 908 |
| 702003 | piano | 2017-09-21 | 1.2 | 470 | 501 | 495 | 458 | 466 | 467 | 915 | 1568 |
| 702004 | piano | 2017-09-07 | 4.5 | 320 | 374 | 364 | 311 | 353 | 351 | 578 | 545 |

## 6. State of the filter at the boundary and what the AI set (medians)

| method | wind error [m/s] | velocity error [m/s] | accel-bias error [m/s^2] | tilt error [deg] | heading error [deg] | factor attitude: boundary / blind | velocity | wind |
|---|---|---|---|---|---|---|---|---|
| A  straight, default filter (baseline) | 0.90 | 0.10 | 0.116 | 0.72 | 0.97 | 1 / 1 | 1 / 1 | 1 / 1 |
| B  straight, AI filter | 0.96 | 0.13 | 0.117 | 0.75 | 1.13 | 0.16 / 0.16 | 0.31 / 0.43 | 0.58 / 0.98 |
|    straight, AI filter without fine-tuning | 0.96 | 0.13 | 0.117 | 0.75 | 1.13 | 0.16 / 0.18 | 0.31 / 0.33 | 0.58 / 0.65 |
| C  pattern, default filter | 0.45 | 0.10 | 0.064 | 0.42 | 0.37 | 1 / 1 | 1 / 1 | 1 / 1 |
| D  pattern, AI filter | 0.53 | 0.14 | 0.050 | 0.38 | 0.35 | 0.16 / 0.16 | 0.31 / 0.33 | 0.58 / 0.98 |
|    pattern, AI filter without fine-tuning | 0.53 | 0.14 | 0.050 | 0.38 | 0.35 | 0.16 / 0.18 | 0.31 / 0.33 | 0.58 / 0.65 |
|    ORACLE straight, true wind given | 0.90 | 0.10 | 0.116 | 0.72 | 0.97 | 1 / 1 | 1 / 1 | 1 / 1 |
|    ORACLE pattern, true wind given | 0.45 | 0.10 | 0.064 | 0.42 | 0.37 | 1 / 1 | 1 / 1 | 1 / 1 |

Fine-tuning in flight, B  straight, AI filter: windows per flight (median) 31; change kept in 91 % of the flights; check loss before 0.321, after 0.319 m/s (median).
Fine-tuning in flight, D  pattern, AI filter: windows per flight (median) 31; change kept in 92 % of the flights; check loss before 0.374, after 0.371 m/s (median).

## 7. Training of the AI module (Dryden wind)

Training flights 2700, validation flights 96; optimiser steps 120 (3840 flight passes), 3.5 h; stopped: plateau.

| | loss [m/s] | error growth after 30 s [m] | error growth after 60 s [m] | error growth after 90 s [m] | error growth after 120 s [m] | error growth after 150 s [m] |
|---|---|---|---|---|---|---|
| default filter | 0.4573 | 12.29 | 26.88 | 41.21 | 56.96 | 74.44 |
| AI filter (best step 40) | 0.4361 | 11.61 | 26.14 | 39.26 | 53.97 | 70.78 |

Mean factors set by the AI on the validation flights: at the boundary [0.16, 0.31, 0.59], after 150 s blind [0.17, 0.32, 0.65] (attitude, velocity, wind).
