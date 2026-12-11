# Final grid: report

commit a99a724, grid final, vehicle uav_solo

Flights planned 2160 (shards reporting: 20), finished 2160, blind legs 21600, flights that could not be flown 0.

All comparisons use the 2160 flights in which every method flew (15 wind cases).

## 1. Median blind distance [m], corridor W = 100 m

| method | all | 2 m/s | 5 m/s | 8 m/s | 11 m/s | still inside at the time limit |
|---|---|---|---|---|---|---|
| A  straight, default filter (baseline) | 676 | 252 | 642 | 1004 | 1415 | 0 % |
|    straight, default filter + drag-scale estimate (no AI) | 679 | 255 | 655 | 1005 | 1416 | 0 % |
| B  straight, AI filter | 626 | 249 | 612 | 944 | 1216 | 0 % |
|    straight, AI filter without fine-tuning | 704 | 264 | 672 | 1040 | 1348 | 0 % |
| C  pattern, default filter | 675 | 253 | 641 | 1010 | 1416 | 0 % |
|    pattern, default filter + drag-scale estimate (no AI) | 675 | 258 | 653 | 1025 | 1396 | 0 % |
| D  pattern, AI filter | 609 | 242 | 579 | 991 | 1299 | 0 % |
|    pattern, AI filter without fine-tuning | 672 | 257 | 645 | 1025 | 1360 | 0 % |
|    ORACLE straight, true wind given | 1053 | 277 | 818 | 1619 | 1462 | 0 % |
|    ORACLE pattern, true wind given | 1198 | 557 | 1546 | 1612 | 1657 | 1 % |

## 1. Median blind distance [m], corridor W = 200 m

| method | all | 2 m/s | 5 m/s | 8 m/s | 11 m/s | still inside at the time limit |
|---|---|---|---|---|---|---|
| A  straight, default filter (baseline) | 1248 | 459 | 1100 | 1700 | 2376 | 0 % |
|    straight, default filter + drag-scale estimate (no AI) | 1245 | 459 | 1122 | 1724 | 2366 | 0 % |
| B  straight, AI filter | 1053 | 415 | 983 | 1532 | 2054 | 0 % |
|    straight, AI filter without fine-tuning | 1236 | 467 | 1114 | 1686 | 2321 | 0 % |
| C  pattern, default filter | 1221 | 455 | 1078 | 1769 | 2385 | 0 % |
|    pattern, default filter + drag-scale estimate (no AI) | 1222 | 455 | 1085 | 1729 | 2399 | 0 % |
| D  pattern, AI filter | 1079 | 397 | 937 | 1615 | 2093 | 0 % |
|    pattern, AI filter without fine-tuning | 1227 | 437 | 1095 | 1719 | 2305 | 0 % |
|    ORACLE straight, true wind given | 2036 | 527 | 1618 | 2976 | 2849 | 3 % |
|    ORACLE pattern, true wind given | 2223 | 1040 | 2855 | 3053 | 3196 | 6 % |

## 2. Paired comparisons (same flight: same wind, pattern, cycles, run-up, blind speed)

Median of the difference in blind distance, in % of the second method; W = 100 m; [95 % interval over wind cases]; share of flights won.

| comparison | all | 2 m/s | 5 m/s | 8 m/s | 11 m/s |
|---|---|---|---|---|---|
| B vs A: AI filter, straight | -3 % [-7, -0], won 41 % | -0 % [-2, +1], won 48 % | -2 % [-7, +0], won 43 % | -4 % [-10, -0], won 39 % | -7 % [-15, -3], won 34 % |
| C vs A: pattern, default filter | +1 % [-1, +2], won 52 % | +1 % [-1, +2], won 52 % | +1 % [-0, +2], won 54 % | +1 % [+0, +2], won 54 % | -0 % [-2, +2], won 49 % |
| D vs A: pattern + AI filter | -3 % [-8, -1], won 43 % | -2 % [-7, +2], won 46 % | -2 % [-6, +0], won 44 % | -2 % [-10, +1], won 44 % | -6 % [-16, -2], won 38 % |
| D vs C: AI filter, on the pattern arm | -3 % [-8, +0], won 42 % | -2 % [-5, +2], won 46 % | -4 % [-9, -1], won 39 % | -2 % [-9, +0], won 43 % | -6 % [-15, +1], won 41 % |
| D vs B: pattern, with the AI filter | +0 % [-2, +2], won 51 % | +0 % [-4, +3], won 51 % | -1 % [-3, +3], won 48 % | +2 % [-2, +5], won 54 % | +0 % [-2, +3], won 51 % |
| drag-scale estimate alone, straight | -0 % [-0, +0], won 46 % | -0 % [-0, +0], won 47 % | -0 % [-0, +0], won 47 % | -0 % [-0, +0], won 47 % | -0 % [-0, -0], won 44 % |
| drag-scale estimate alone, pattern | -0 % [-0, -0], won 44 % | +0 % [-0, +0], won 52 % | -0 % [-0, -0], won 39 % | -0 % [-1, -0], won 40 % | -0 % [-0, +0], won 43 % |
| AI (noise + wind step) on top of the drag estimate, straight | +1 % [-1, +3], won 56 % | +2 % [+1, +3], won 61 % | +2 % [-1, +4], won 58 % | +1 % [-4, +4], won 55 % | -0 % [-6, +4], won 50 % |
| AI (noise + wind step) on top of the drag estimate, pattern | +1 % [-2, +3], won 53 % | +1 % [-0, +3], won 57 % | +2 % [-2, +3], won 56 % | +1 % [-4, +4], won 53 % | -1 % [-10, +3], won 47 % |
| fine-tuning, straight | +0 % [+0, +0], won 14 % | +0 % [+0, +0], won 15 % | +0 % [-1, +0], won 14 % | +0 % [+0, +0], won 14 % | +0 % [+0, +0], won 11 % |
| fine-tuning, pattern | +0 % [+0, +0], won 21 % | +0 % [+0, +0], won 21 % | +0 % [-3, +0], won 15 % | +0 % [+0, +0], won 24 % | +0 % [-0, +0], won 22 % |
| oracle vs A (room left by the wind) | +43 % [+12, +81], won 67 % | +32 % [-3, +62], won 63 % | +55 % [+19, +94], won 72 % | +65 % [+33, +138], won 78 % | +17 % [-18, +71], won 56 % |
| oracle vs C | +98 % [+60, +146], won 81 % | +128 % [+96, +161], won 91 % | +165 % [+108, +233], won 91 % | +93 % [+40, +159], won 78 % | +22 % [-13, +80], won 63 % |

## 3. The proposal E (pattern + AI filter, blind at 11 m/s) against EVERY cell of the groups A-D

A cell = pattern x cycles x run-up x blind speed; its score = median blind distance (W = 100 m) over the wind cases. Cells: A 144, B 144, C 144, D 144; E has 36 cells (a subset of D). All cells are in cells.csv.

| run-up | best E cell | its score [m] | best cell of A | of B | of C | of D (any speed) | share of all A-D cells that this E cell beats |
|---|---|---|---|---|---|---|---|
| 30 s | circle x4 | 1482 | circle x1, run-up 60 s, 11 m/s: 1651 | cross x1, run-up 60 s, 11 m/s: 1493 | sweep x4, run-up 120 s, 11 m/s: 1907 | circle x1, run-up 60 s, 11 m/s: 1827 | 94 % |
| 60 s | circle x1 | 1827 | circle x1, run-up 60 s, 11 m/s: 1651 | cross x1, run-up 60 s, 11 m/s: 1493 | sweep x4, run-up 120 s, 11 m/s: 1907 | circle x1, run-up 60 s, 11 m/s: 1827 | 100 % |
| 120 s | circle x2 | 1508 | circle x1, run-up 60 s, 11 m/s: 1651 | cross x1, run-up 60 s, 11 m/s: 1493 | sweep x4, run-up 120 s, 11 m/s: 1907 | circle x1, run-up 60 s, 11 m/s: 1827 | 95 % |
| any | circle x1, 60 s | 1827 | circle x1, run-up 60 s, 11 m/s: 1651 | cross x1, run-up 60 s, 11 m/s: 1493 | sweep x4, run-up 120 s, 11 m/s: 1907 | circle x1, run-up 60 s, 11 m/s: 1827 | 100 % |

The best cells are picked on the same flights they are scored on, which favours whichever group has more cells; the fair comparisons are the paired ones in section 2 and the table below.

Each E cell against the baseline cell A with the same pattern timing, cycles and run-up, for every blind speed of A (paired by wind case; median difference in metres and wind cases won):

| E cell | score | vs A at 2 m/s | vs A at 5 m/s | vs A at 8 m/s | vs A at 11 m/s |
|---|---|---|---|---|---|
| circle x1, run-up 60 s | 1827 | +1517 m, 15/15 | +772 m, 15/15 | +529 m, 12/15 | -63 m, 5/15 |
| cross x4, run-up 60 s | 1606 | +1142 m, 15/15 | +729 m, 13/15 | +220 m, 13/15 | -49 m, 5/15 |
| circle x4, run-up 60 s | 1525 | +1053 m, 15/15 | +719 m, 15/15 | +351 m, 12/15 | -205 m, 5/15 |
| circle x2, run-up 120 s | 1508 | +1222 m, 15/15 | +743 m, 15/15 | +183 m, 12/15 | -9 m, 6/15 |
| sweep x1, run-up 120 s | 1491 | +1275 m, 15/15 | +844 m, 13/15 | +409 m, 11/15 | -22 m, 7/15 |
| sweep x4, run-up 120 s | 1483 | +1272 m, 15/15 | +1030 m, 15/15 | +523 m, 13/15 | -162 m, 5/15 |
| circle x4, run-up 30 s | 1482 | +1061 m, 15/15 | +633 m, 13/15 | +190 m, 11/15 | -43 m, 5/15 |
| circle x1, run-up 30 s | 1436 | +1047 m, 15/15 | +478 m, 12/15 | +169 m, 9/15 | -81 m, 6/15 |
| sweep x4, run-up 30 s | 1434 | +1262 m, 14/15 | +524 m, 14/15 | +301 m, 8/15 | -151 m, 4/15 |
| sweep x1, run-up 60 s | 1368 | +1032 m, 15/15 | +712 m, 13/15 | +246 m, 9/15 | -217 m, 5/15 |
| cross x2, run-up 120 s | 1360 | +1011 m, 15/15 | +725 m, 15/15 | +179 m, 11/15 | -65 m, 7/15 |
| circle x1, run-up 120 s | 1354 | +1092 m, 15/15 | +659 m, 12/15 | +503 m, 12/15 | +3 m, 8/15 |
| eight x1, run-up 120 s | 1349 | +1196 m, 15/15 | +760 m, 15/15 | +244 m, 12/15 | -9 m, 6/15 |
| sweep x2, run-up 120 s | 1349 | +917 m, 15/15 | +583 m, 13/15 | +257 m, 10/15 | -32 m, 6/15 |
| eight x1, run-up 30 s | 1340 | +1090 m, 15/15 | +651 m, 12/15 | +277 m, 11/15 | -57 m, 6/15 |
| eight x2, run-up 60 s | 1340 | +1069 m, 15/15 | +576 m, 15/15 | +273 m, 12/15 | -166 m, 5/15 |
| circle x2, run-up 30 s | 1337 | +1056 m, 15/15 | +627 m, 13/15 | +185 m, 11/15 | -70 m, 6/15 |
| sweep x2, run-up 60 s | 1319 | +979 m, 15/15 | +312 m, 15/15 | -66 m, 7/15 | -133 m, 4/15 |
| cross x2, run-up 30 s | 1306 | +1003 m, 15/15 | +697 m, 13/15 | +256 m, 10/15 | -45 m, 5/15 |
| cross x1, run-up 60 s | 1301 | +1001 m, 15/15 | +242 m, 13/15 | +117 m, 11/15 | +22 m, 8/15 |
| cross x1, run-up 120 s | 1283 | +757 m, 15/15 | +559 m, 13/15 | +162 m, 10/15 | -49 m, 4/15 |
| eight x4, run-up 30 s | 1271 | +920 m, 15/15 | +525 m, 12/15 | -22 m, 7/15 | -82 m, 4/15 |
| eight x4, run-up 120 s | 1266 | +971 m, 15/15 | +627 m, 11/15 | -40 m, 7/15 | -205 m, 6/15 |
| cross x4, run-up 120 s | 1200 | +877 m, 15/15 | +516 m, 13/15 | +173 m, 10/15 | -393 m, 2/15 |
| eight x2, run-up 30 s | 1189 | +940 m, 15/15 | +686 m, 14/15 | +291 m, 10/15 | +26 m, 8/15 |
| sweep x1, run-up 30 s | 1174 | +978 m, 15/15 | +435 m, 14/15 | +59 m, 8/15 | -210 m, 6/15 |
| eight x4, run-up 60 s | 1159 | +935 m, 15/15 | +599 m, 15/15 | +245 m, 11/15 | -158 m, 4/15 |
| eight x2, run-up 120 s | 1156 | +806 m, 15/15 | +320 m, 13/15 | -11 m, 7/15 | -10 m, 6/15 |
| sweep x4, run-up 60 s | 1146 | +747 m, 15/15 | +435 m, 15/15 | +215 m, 10/15 | -122 m, 6/15 |
| cross x2, run-up 60 s | 1107 | +786 m, 15/15 | +335 m, 13/15 | +118 m, 8/15 | -119 m, 5/15 |
| sweep x2, run-up 30 s | 1105 | +899 m, 15/15 | +579 m, 13/15 | +242 m, 9/15 | -135 m, 7/15 |
| cross x1, run-up 30 s | 1081 | +868 m, 15/15 | +499 m, 13/15 | +55 m, 8/15 | -208 m, 7/15 |
| circle x4, run-up 120 s | 1035 | +795 m, 15/15 | +320 m, 13/15 | -111 m, 6/15 | -10 m, 6/15 |
| circle x2, run-up 60 s | 1019 | +925 m, 15/15 | +438 m, 12/15 | +183 m, 9/15 | -128 m, 5/15 |
| cross x4, run-up 30 s | 955 | +772 m, 15/15 | +446 m, 13/15 | +67 m, 9/15 | -75 m, 7/15 |
| eight x1, run-up 60 s | 906 | +716 m, 15/15 | +440 m, 12/15 | +255 m, 8/15 | -126 m, 7/15 |

## 4. Effect of the grid factors (median blind distance, W = 100 m)

| pattern | circle | cross | eight | sweep |
|---|---|---|---|---|
| A  straight, default filter (baseline) | 678 | 655 | 697 | 664 |
| B  straight, AI filter | 613 | 666 | 626 | 627 |
| C  pattern, default filter | 676 | 671 | 689 | 672 |
| D  pattern, AI filter | 607 | 596 | 634 | 611 |

| cycles | 1 | 2 | 4 |
|---|---|---|---|
| A  straight, default filter (baseline) | 672 | 663 | 696 |
| B  straight, AI filter | 616 | 613 | 672 |
| C  pattern, default filter | 661 | 659 | 683 |
| D  pattern, AI filter | 606 | 613 | 609 |

| run-up [s] | 30.0 | 60.0 | 120.0 |
|---|---|---|---|
| A  straight, default filter (baseline) | 676 | 700 | 661 |
| B  straight, AI filter | 648 | 629 | 612 |
| C  pattern, default filter | 666 | 688 | 673 |
| D  pattern, AI filter | 611 | 605 | 606 |

## 5. Per wind case (median blind distance, W = 100 m)

| wind case | set | day | mean wind [m/s] | S0 | S0d | S0a | S0n | S1 | S1d | S1a | S1n | S0+w | S1+w |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 700000 | hartheim | 2025-05-30 | 0.3 | 1306 | 1307 | 1073 | 1104 | 1332 | 1341 | 1096 | 1116 | 1711 | 2739 |
| 700001 | hartheim | 2025-05-12 | 0.7 | 433 | 430 | 449 | 424 | 451 | 446 | 458 | 466 | 1221 | 1096 |
| 700002 | hartheim | 2025-05-31 | 1.3 | 1212 | 1212 | 1172 | 1484 | 1551 | 1537 | 1296 | 1602 | 1413 | 3115 |
| 700003 | hartheim | 2025-05-23 | 1.3 | 519 | 521 | 496 | 539 | 479 | 487 | 514 | 507 | 2555 | 1588 |
| 700004 | hartheim | 2025-09-02 | 3.8 | 317 | 322 | 304 | 329 | 319 | 320 | 322 | 330 | 634 | 748 |
| 701000 | motus | 2018-12-05 | 0.6 | 1164 | 1160 | 1093 | 1239 | 1206 | 1208 | 1165 | 1215 | 1641 | 4857 |
| 701001 | motus | 2018-12-10 | 0.8 | 924 | 925 | 908 | 914 | 973 | 950 | 906 | 959 | 935 | 1682 |
| 701002 | motus | 2018-12-17 | 1.2 | 1610 | 1610 | 1140 | 1302 | 1540 | 1500 | 1046 | 1212 | 1072 | 1142 |
| 701003 | motus | 2018-12-16 | 1.9 | 584 | 585 | 492 | 601 | 602 | 603 | 537 | 635 | 981 | 878 |
| 701004 | motus | 2018-11-02 | 5.3 | 305 | 317 | 347 | 343 | 312 | 311 | 325 | 343 | 686 | 903 |
| 702000 | piano | 2017-09-28 | 0.5 | 1166 | 1163 | 1095 | 1081 | 1131 | 1117 | 991 | 1062 | 1925 | 3326 |
| 702001 | piano | 2017-11-30 | 0.1 | 917 | 917 | 924 | 962 | 906 | 917 | 895 | 933 | 946 | 1119 |
| 702002 | piano | 2017-11-08 | 1.5 | 889 | 890 | 852 | 939 | 851 | 876 | 737 | 964 | 1129 | 908 |
| 702003 | piano | 2017-09-21 | 1.2 | 470 | 470 | 489 | 487 | 458 | 458 | 446 | 460 | 915 | 1568 |
| 702004 | piano | 2017-09-07 | 4.5 | 320 | 319 | 347 | 379 | 311 | 325 | 336 | 361 | 578 | 545 |

## 6. State of the filter at the boundary and what the AI set (medians)

| method | wind error [m/s] | velocity error [m/s] | drag-scale error [%] | accel-bias error [m/s^2] | tilt error [deg] | heading error [deg] | factor attitude: boundary / blind | velocity | wind |
|---|---|---|---|---|---|---|---|---|---|
| A  straight, default filter (baseline) | 0.90 | 0.10 | 7.4 | 0.116 | 0.72 | 0.97 | 1 / 1 | 1 / 1 | 1 / 1 |
|    straight, default filter + drag-scale estimate (no AI) | 0.92 | 0.10 | 8.8 | 0.116 | 0.75 | 0.95 | 1 / 1 | 1 / 1 | 1 / 1 |
| B  straight, AI filter | 1.00 | 0.14 | 9.6 | 0.114 | 0.75 | 1.15 | 0.16 / 0.78 | 0.22 / 0.82 | 0.72 / 1.03 |
|    straight, AI filter without fine-tuning | 1.00 | 0.14 | 9.6 | 0.114 | 0.75 | 1.15 | 0.16 / 0.81 | 0.22 / 0.84 | 0.72 / 1.01 |
| C  pattern, default filter | 0.45 | 0.10 | 7.4 | 0.064 | 0.42 | 0.37 | 1 / 1 | 1 / 1 | 1 / 1 |
|    pattern, default filter + drag-scale estimate (no AI) | 0.34 | 0.10 | 2.6 | 0.024 | 0.23 | 0.30 | 1 / 1 | 1 / 1 | 1 / 1 |
| D  pattern, AI filter | 0.39 | 0.14 | 2.7 | 0.029 | 0.27 | 0.30 | 0.16 / 0.79 | 0.22 / 0.82 | 0.72 / 1.03 |
|    pattern, AI filter without fine-tuning | 0.39 | 0.14 | 2.7 | 0.029 | 0.27 | 0.30 | 0.16 / 0.81 | 0.22 / 0.83 | 0.72 / 1.01 |
|    ORACLE straight, true wind given | 0.90 | 0.10 | 7.4 | 0.116 | 0.72 | 0.97 | 1 / 1 | 1 / 1 | 1 / 1 |
|    ORACLE pattern, true wind given | 0.45 | 0.10 | 7.4 | 0.064 | 0.42 | 0.37 | 1 / 1 | 1 / 1 | 1 / 1 |

## 6b. Does the wind estimate follow the wind in blind flight?

Change of the 5 s mean wind from the first 5 s of blind flight to the 5 s before 30 s and 60 s: true wind against the filter's estimate. Follow ratio = least-squares slope of the estimated change on the true change (1 = follows fully, 0 = does not follow); added wind error = |estimated change - true change|; position error = growth since the boundary.

| method | true change, median [m/s] 30 s / 60 s | follow ratio 30 s / 60 s | added wind error, median [m/s] 30 s / 60 s | position error, median [m] 30 s / 60 s | across the track 60 s | along the track 60 s |
|---|---|---|---|---|---|---|
| A  straight, default filter (baseline) | 0.44 / 0.56 | -0.02 / -0.03 | 0.44 / 0.56 | 8.3 / 19.3 | 9.5 | 9.9 |
|    straight, default filter + drag-scale estimate (no AI) | 0.44 / 0.56 | -0.03 / -0.04 | 0.45 / 0.56 | 8.3 / 19.2 | 9.5 | 9.9 |
| B  straight, AI filter | 0.44 / 0.56 | -0.03 / -0.04 | 0.46 / 0.58 | 8.7 / 19.7 | 11.5 | 11.4 |
|    straight, AI filter without fine-tuning | 0.44 / 0.56 | -0.02 / -0.03 | 0.45 / 0.56 | 8.5 / 18.6 | 10.2 | 10.2 |
| C  pattern, default filter | 0.44 / 0.56 | -0.02 / -0.02 | 0.44 / 0.56 | 8.3 / 19.0 | 9.0 | 9.9 |
|    pattern, default filter + drag-scale estimate (no AI) | 0.44 / 0.56 | -0.02 / -0.02 | 0.44 / 0.56 | 8.4 / 18.9 | 9.1 | 9.9 |
| D  pattern, AI filter | 0.44 / 0.56 | -0.02 / -0.02 | 0.46 / 0.60 | 8.5 / 19.8 | 10.6 | 11.3 |
|    pattern, AI filter without fine-tuning | 0.44 / 0.56 | -0.02 / -0.02 | 0.44 / 0.56 | 8.2 / 18.7 | 9.6 | 10.5 |

Fine-tuning in flight, B  straight, AI filter: windows per flight (median) 31; change kept in 54 % of the flights; check loss before 0.325, after 0.327 m/s (median).
Fine-tuning in flight, D  pattern, AI filter: windows per flight (median) 31; change kept in 63 % of the flights; check loss before 0.326, after 0.321 m/s (median).

## 7. Training of the AI module (Dryden wind)

Training flights 2700, validation flights 96; optimiser steps 250 (8000 flight passes), 4.9 h; stopped: plateau.

| | loss [m/s] | error growth after 30 s [m] | error growth after 60 s [m] | error growth after 90 s [m] | error growth after 120 s [m] | error growth after 150 s [m] |
|---|---|---|---|---|---|---|
| filter with drag-scale estimate, no AI | 0.7069 | 12.21 | 26.87 | 41.20 | 57.07 | 74.43 |
| AI filter (best step 100) | 0.6760 | 11.31 | 25.70 | 38.94 | 54.13 | 70.74 |

Wind error in blind flight on the validation flights [m/s], after 30 s / 60 s / 150 s / mean over 150 s: without AI 0.75 / 0.82 / 0.89 / 0.83; with AI 0.74 / 0.80 / 0.86 / 0.81. The loss is the position term plus 0.3 times the mean wind error.

Mean factors set by the AI on the validation flights: at the boundary [0.16, 0.22, 0.72], after 150 s blind [0.94, 0.94, 1.03] (attitude, velocity, wind).
