# Joint fitting V2.4 • 1,200 fresh development fields

[Design, criteria and replay instructions](FULL_V24.md)

Counts are means across eight directions on the same fields. Each displacement row has 216 positive scenes. Each control column uses 108 controls. Stress uses 120 extra positives. Width is the mean of directional median absolute percentage errors over 1,200 fields.

## Recommendation

**Keep the independent study closed.** The fifth exposure helps reject unrelated ghosts even with no displacement. Moving the detector suppresses near-aligned, detector-bound ghosts, but no 4, 8 or 12 pixel setting meets the 80% recovery floor on average. The strongest near-aligned rejection occurs outside the accepted recovery region. No extra threshold on the absolute near-aligned count was part of the original criteria. The recommendation reflects the risk left by the candidates that formally pass.

### What the extra exposure buys

Under regional optics, V2.3 recovered 178/216 and accepted 8/108 unrelated and 88/108 near-aligned ghosts. Requiring E too at zero shift with the same local fit retained 173/216, rejected all eight unrelated ghosts and still accepted 85 near-aligned ghosts. Single-primary and persistent fixed scenes generated no local proposals. Their zero count does not demonstrate that E rejected those two classes.

### What detector motion buys

For bilinear regional calibration the 2-pixel shift averaged 80.21% recovery and 59.25 near-aligned ghosts. At 4 pixels those became 78.94% and 2.125. Direction matters. At 2 pixels, recovered counts ranged from 171 to 176 and near-aligned false calls from 54 to 68. At 4 pixels the ranges were 166–173 and 1–4. At 8 pixels every direction rejected every near-aligned ghost, but unrelated calls ranged from zero to two. The same separation did little against exact mimics because their displacement follows the sky by construction.

### What optical calibration buys

At 12 pixels, regional bilinear calibration held width error to 0.574% versus 1.284% for nearest two. Both recovered 171/216 on average. A calibration advantage alone cannot certify source detection.

### Next experiment

Use new development scenes around 2.5, 3 and 3.5 pixels with an absolute tolerance for near-aligned contamination chosen before fitting. Repeat across directions. Keep the present results as the baseline, including difficult low-flux cases. The 120 stress cases deliberately combine small gaps, small rolls and broad wings and should not be pooled into the primary endpoint.

### Engineering evidence

All 537,600 paired log rows were present. Two of 43,200 unique retained fits reached the evaluation limit (0.00463%). Field 392 had a mixed-template failure for the regional local fit, shared with bilinear. Field 432 had a fixed-template failure for the regional global fit. Both were primary-only controls and both fits led to abstention. The numerical rate is per fit, not per starting position. The direction table includes all decisions. Threshold checks use unrounded values.

A fresh six-worker rerun reproduced all four files per field, including all 1,200 fit and score records, byte for byte. All eight local tests passed. The reserved 11,280-field study was not used.

## Matched optics

| Reference | Hits | % | Stress | single | persistent | independent | aligned | mimic | D_only | E_only | mismatch |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v2 | 130.000 | 60.185 | 3.000 | 0.000 | 0.000 | 1.000 | 68.000 | 68.000 | 5.000 | 0.000 | 65.000 |
| v22 | 132.000 | 61.111 | 2.000 | 0.000 | 0.000 | 1.000 | 69.000 | 67.000 | 4.000 | 0.000 | 65.000 |
| v23 | 178.000 | 82.407 | 41.000 | 0.000 | 0.000 | 7.000 | 88.000 | 88.000 | 68.000 | 9.000 | 86.000 |

| Method | px | Hits | % | +22 | −22 | +23 | −23 | Stress | Width % | Missed performance criteria |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| global | 0 | 173.000 | 80.093 | 46.000 | 5.000 | 0.000 | 5.000 | 36.000 | 0.260 | clear |
| global | 0.500 | 173.500 | 80.324 | 45.000 | 3.500 | 0.000 | 4.500 | 37.625 | 0.260 | clear |
| global | 1 | 173.250 | 80.208 | 44.125 | 2.875 | 0.000 | 4.750 | 36.625 | 0.260 | clear |
| global | 2 | 172.750 | 79.977 | 44.375 | 3.625 | 0.000 | 5.250 | 37.000 | 0.260 | recovery |
| global | 4 | 170.000 | 78.704 | 42.000 | 4.000 | 0.000 | 8.000 | 34.125 | 0.260 | recovery, loss |
| global | 8 | 172.125 | 79.688 | 44.125 | 4.000 | 0.000 | 5.875 | 39.125 | 0.260 | recovery |
| global | 12 | 171.375 | 79.340 | 43.625 | 4.250 | 0.000 | 6.625 | 38.000 | 0.260 | recovery, loss |
| local | 0 | 173.000 | 80.093 | 46.000 | 5.000 | 0.000 | 5.000 | 36.000 | 0.459 | clear |
| local | 0.500 | 173.500 | 80.324 | 45.000 | 3.500 | 0.000 | 4.500 | 37.125 | 0.459 | clear |
| local | 1 | 173.375 | 80.266 | 44.125 | 2.750 | 0.000 | 4.625 | 36.000 | 0.459 | clear |
| local | 2 | 173.000 | 80.093 | 44.500 | 3.500 | 0.000 | 5.000 | 36.125 | 0.459 | clear |
| local | 4 | 170.000 | 78.704 | 42.000 | 4.000 | 0.000 | 8.000 | 33.000 | 0.459 | recovery, loss |
| local | 8 | 172.125 | 79.688 | 44.125 | 4.000 | 0.000 | 5.875 | 37.625 | 0.449 | recovery |
| local | 12 | 171.625 | 79.456 | 43.625 | 4.000 | 0.000 | 6.375 | 36.750 | 0.450 | recovery |
| idw | 0 | 173.000 | 80.093 | 46.000 | 5.000 | 0.000 | 5.000 | 36.000 | 0.267 | clear |
| idw | 0.500 | 173.625 | 80.382 | 45.125 | 3.500 | 0.000 | 4.375 | 37.625 | 0.270 | clear |
| idw | 1 | 173.250 | 80.208 | 44.125 | 2.875 | 0.000 | 4.750 | 36.625 | 0.271 | clear |
| idw | 2 | 172.875 | 80.035 | 44.500 | 3.625 | 0.000 | 5.125 | 37.125 | 0.272 | clear |
| idw | 4 | 170.000 | 78.704 | 42.000 | 4.000 | 0.000 | 8.000 | 34.125 | 0.274 | recovery, loss |
| idw | 8 | 172.125 | 79.688 | 44.125 | 4.000 | 0.000 | 5.875 | 39.000 | 0.292 | recovery |
| idw | 12 | 171.500 | 79.398 | 43.625 | 4.125 | 0.000 | 6.500 | 38.250 | 0.350 | recovery, loss |
| bilinear | 0 | 173.000 | 80.093 | 46.000 | 5.000 | 0.000 | 5.000 | 36.000 | 0.459 | clear |
| bilinear | 0.500 | 173.500 | 80.324 | 45.000 | 3.500 | 0.000 | 4.500 | 37.125 | 0.448 | clear |
| bilinear | 1 | 173.375 | 80.266 | 44.125 | 2.750 | 0.000 | 4.625 | 36.000 | 0.438 | clear |
| bilinear | 2 | 173.000 | 80.093 | 44.500 | 3.500 | 0.000 | 5.000 | 36.125 | 0.423 | clear |
| bilinear | 4 | 170.000 | 78.704 | 42.000 | 4.000 | 0.000 | 8.000 | 33.125 | 0.398 | recovery, loss |
| bilinear | 8 | 172.125 | 79.688 | 44.125 | 4.000 | 0.000 | 5.875 | 37.500 | 0.394 | recovery |
| bilinear | 12 | 171.375 | 79.340 | 43.500 | 4.125 | 0.000 | 6.625 | 37.000 | 0.430 | recovery, loss |

| Method | px | single | persistent | independent | aligned | mimic | D_only | E_only | mismatch |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| global | 0 | 0.000 | 0.000 | 0.000 | 86.000 | 89.000 | 8.000 | 9.000 | 80.000 |
| global | 0.500 | 0.000 | 0.000 | 0.000 | 84.250 | 87.625 | 7.375 | 9.000 | 78.250 |
| global | 1 | 0.000 | 0.000 | 0.000 | 83.125 | 87.250 | 8.000 | 8.875 | 75.250 |
| global | 2 | 0.000 | 0.000 | 0.000 | 59.250 | 87.125 | 6.500 | 7.375 | 49.125 |
| global | 4 | 0.000 | 0.000 | 0.000 | 2.375 | 86.250 | 5.000 | 0.375 | 1.250 |
| global | 8 | 0.000 | 0.000 | 0.750 | 0.125 | 85.375 | 5.250 | 0.125 | 0.000 |
| global | 12 | 0.000 | 0.000 | 0.250 | 0.000 | 86.750 | 2.500 | 0.000 | 0.000 |
| local | 0 | 0.000 | 0.000 | 0.000 | 86.000 | 88.000 | 8.000 | 9.000 | 80.000 |
| local | 0.500 | 0.000 | 0.000 | 0.000 | 84.375 | 86.500 | 7.375 | 9.000 | 78.500 |
| local | 1 | 0.000 | 0.000 | 0.000 | 83.250 | 86.250 | 8.000 | 8.875 | 75.500 |
| local | 2 | 0.000 | 0.000 | 0.000 | 59.125 | 86.375 | 6.500 | 7.375 | 49.375 |
| local | 4 | 0.000 | 0.000 | 0.000 | 2.375 | 85.250 | 5.125 | 0.375 | 1.250 |
| local | 8 | 0.000 | 0.000 | 0.750 | 0.250 | 84.625 | 5.250 | 0.125 | 0.000 |
| local | 12 | 0.000 | 0.000 | 0.250 | 0.000 | 86.000 | 2.250 | 0.000 | 0.000 |
| idw | 0 | 0.000 | 0.000 | 0.000 | 86.000 | 89.000 | 8.000 | 9.000 | 80.000 |
| idw | 0.500 | 0.000 | 0.000 | 0.000 | 84.250 | 87.625 | 7.375 | 9.000 | 78.375 |
| idw | 1 | 0.000 | 0.000 | 0.000 | 83.125 | 87.250 | 8.000 | 8.875 | 75.250 |
| idw | 2 | 0.000 | 0.000 | 0.000 | 59.250 | 87.125 | 6.500 | 7.375 | 49.125 |
| idw | 4 | 0.000 | 0.000 | 0.000 | 2.375 | 86.125 | 5.000 | 0.375 | 1.250 |
| idw | 8 | 0.000 | 0.000 | 0.750 | 0.250 | 85.375 | 5.250 | 0.125 | 0.000 |
| idw | 12 | 0.000 | 0.000 | 0.250 | 0.000 | 86.750 | 2.500 | 0.000 | 0.000 |
| bilinear | 0 | 0.000 | 0.000 | 0.000 | 86.000 | 88.000 | 8.000 | 9.000 | 80.000 |
| bilinear | 0.500 | 0.000 | 0.000 | 0.000 | 84.375 | 86.500 | 7.375 | 9.000 | 78.375 |
| bilinear | 1 | 0.000 | 0.000 | 0.000 | 83.125 | 86.250 | 8.000 | 8.875 | 75.625 |
| bilinear | 2 | 0.000 | 0.000 | 0.000 | 59.125 | 86.375 | 6.500 | 7.375 | 49.375 |
| bilinear | 4 | 0.000 | 0.000 | 0.000 | 2.375 | 85.250 | 5.125 | 0.375 | 1.250 |
| bilinear | 8 | 0.000 | 0.000 | 0.750 | 0.250 | 84.500 | 5.125 | 0.125 | 0.000 |
| bilinear | 12 | 0.000 | 0.000 | 0.250 | 0.000 | 85.875 | 2.375 | 0.000 | 0.000 |

## Regional optics

| Reference | Hits | % | Stress | single | persistent | independent | aligned | mimic | D_only | E_only | mismatch |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| v2 | 130.000 | 60.185 | 3.000 | 0.000 | 0.000 | 1.000 | 68.000 | 68.000 | 5.000 | 0.000 | 65.000 |
| v22 | 134.000 | 62.037 | 0.000 | 0.000 | 0.000 | 1.000 | 70.000 | 67.000 | 2.000 | 0.000 | 65.000 |
| v23 | 178.000 | 82.407 | 29.000 | 0.000 | 0.000 | 8.000 | 88.000 | 89.000 | 68.000 | 8.000 | 86.000 |

| Method | px | Hits | % | +22 | −22 | +23 | −23 | Stress | Width % | Missed performance criteria |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| global | 0 | 174.000 | 80.556 | 45.000 | 5.000 | 2.000 | 6.000 | 22.000 | 1.091 | width |
| global | 0.500 | 174.125 | 80.613 | 44.000 | 3.875 | 1.625 | 5.500 | 23.000 | 1.090 | width |
| global | 1 | 174.125 | 80.613 | 43.125 | 3.000 | 1.625 | 5.500 | 22.125 | 1.090 | width |
| global | 2 | 174.125 | 80.613 | 43.625 | 3.500 | 1.875 | 5.750 | 20.875 | 1.094 | width |
| global | 4 | 171.500 | 79.398 | 42.000 | 4.500 | 1.750 | 8.250 | 21.500 | 1.199 | recovery, loss, width |
| global | 8 | 172.250 | 79.745 | 42.125 | 3.875 | 1.875 | 7.625 | 23.250 | 1.689 | recovery, width |
| global | 12 | 172.375 | 79.803 | 42.875 | 4.500 | 1.875 | 7.500 | 23.000 | 2.357 | recovery, width |
| local | 0 | 173.000 | 80.093 | 45.000 | 6.000 | 0.000 | 5.000 | 22.000 | 0.509 | clear |
| local | 0.500 | 173.125 | 80.150 | 44.000 | 4.875 | 0.000 | 4.875 | 22.625 | 0.518 | clear |
| local | 1 | 173.250 | 80.208 | 43.250 | 4.000 | 0.000 | 4.750 | 21.500 | 0.542 | clear |
| local | 2 | 173.250 | 80.208 | 43.750 | 4.500 | 0.000 | 4.750 | 21.500 | 0.610 | clear |
| local | 4 | 170.250 | 78.819 | 41.625 | 5.375 | 0.000 | 7.750 | 20.125 | 0.872 | recovery, loss |
| local | 8 | 169.750 | 78.588 | 40.750 | 5.000 | 0.000 | 8.250 | 23.000 | 1.789 | recovery, loss, width |
| local | 12 | 171.000 | 79.167 | 42.125 | 5.125 | 0.000 | 7.000 | 24.375 | 1.284 | recovery, loss, width |
| idw | 0 | 174.000 | 80.556 | 45.000 | 5.000 | 2.000 | 6.000 | 21.000 | 0.960 | clear |
| idw | 0.500 | 174.125 | 80.613 | 44.000 | 3.875 | 1.625 | 5.500 | 22.000 | 0.959 | clear |
| idw | 1 | 174.125 | 80.613 | 43.125 | 3.000 | 1.625 | 5.500 | 21.375 | 0.959 | clear |
| idw | 2 | 174.250 | 80.671 | 43.750 | 3.500 | 1.875 | 5.625 | 20.250 | 0.958 | clear |
| idw | 4 | 172.000 | 79.630 | 42.375 | 4.375 | 1.750 | 7.750 | 20.250 | 0.980 | recovery |
| idw | 8 | 172.375 | 79.803 | 42.250 | 3.875 | 1.875 | 7.500 | 22.250 | 1.126 | recovery, width |
| idw | 12 | 172.625 | 79.919 | 42.875 | 4.250 | 1.875 | 7.250 | 23.250 | 1.313 | recovery, width |
| bilinear | 0 | 173.000 | 80.093 | 45.000 | 6.000 | 0.000 | 5.000 | 22.000 | 0.509 | clear |
| bilinear | 0.500 | 173.125 | 80.150 | 44.000 | 4.875 | 0.000 | 4.875 | 22.625 | 0.510 | clear |
| bilinear | 1 | 173.375 | 80.266 | 43.375 | 4.000 | 0.000 | 4.625 | 21.875 | 0.515 | clear |
| bilinear | 2 | 173.250 | 80.208 | 43.750 | 4.500 | 0.000 | 4.750 | 21.375 | 0.520 | clear |
| bilinear | 4 | 170.500 | 78.935 | 41.750 | 5.250 | 0.000 | 7.500 | 20.875 | 0.543 | recovery, loss |
| bilinear | 8 | 171.000 | 79.167 | 41.625 | 4.625 | 0.000 | 7.000 | 23.500 | 0.576 | recovery, loss |
| bilinear | 12 | 171.000 | 79.167 | 42.125 | 5.125 | 0.000 | 7.000 | 24.500 | 0.574 | recovery, loss |

| Method | px | single | persistent | independent | aligned | mimic | D_only | E_only | mismatch |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| global | 0 | 0.000 | 0.000 | 0.000 | 85.000 | 89.000 | 9.000 | 8.000 | 80.000 |
| global | 0.500 | 0.000 | 0.000 | 0.000 | 83.750 | 89.250 | 8.250 | 8.000 | 77.750 |
| global | 1 | 0.000 | 0.000 | 0.000 | 83.000 | 88.500 | 8.250 | 7.875 | 76.500 |
| global | 2 | 0.000 | 0.000 | 0.000 | 59.125 | 89.125 | 7.125 | 6.625 | 49.000 |
| global | 4 | 0.000 | 0.000 | 0.000 | 2.125 | 87.500 | 5.000 | 1.000 | 1.250 |
| global | 8 | 0.000 | 0.000 | 0.750 | 0.000 | 87.625 | 3.875 | 0.000 | 0.000 |
| global | 12 | 0.000 | 0.000 | 0.125 | 0.000 | 87.375 | 1.750 | 0.000 | 0.000 |
| local | 0 | 0.000 | 0.000 | 0.000 | 85.000 | 89.000 | 9.000 | 8.000 | 80.000 |
| local | 0.500 | 0.000 | 0.000 | 0.000 | 84.125 | 88.000 | 8.250 | 8.000 | 77.625 |
| local | 1 | 0.000 | 0.000 | 0.000 | 83.375 | 87.375 | 8.375 | 7.875 | 76.500 |
| local | 2 | 0.000 | 0.000 | 0.000 | 59.375 | 87.750 | 7.375 | 6.750 | 48.750 |
| local | 4 | 0.000 | 0.000 | 0.000 | 2.000 | 86.000 | 4.875 | 1.000 | 1.250 |
| local | 8 | 0.000 | 0.000 | 0.875 | 0.000 | 86.500 | 3.750 | 0.000 | 0.000 |
| local | 12 | 0.000 | 0.000 | 0.125 | 0.000 | 86.500 | 1.625 | 0.000 | 0.000 |
| idw | 0 | 0.000 | 0.000 | 0.000 | 85.000 | 89.000 | 9.000 | 8.000 | 80.000 |
| idw | 0.500 | 0.000 | 0.000 | 0.000 | 83.625 | 89.125 | 8.250 | 8.000 | 77.750 |
| idw | 1 | 0.000 | 0.000 | 0.000 | 83.000 | 88.500 | 8.250 | 7.875 | 76.625 |
| idw | 2 | 0.000 | 0.000 | 0.000 | 58.875 | 89.125 | 7.250 | 6.625 | 48.875 |
| idw | 4 | 0.000 | 0.000 | 0.000 | 2.250 | 87.500 | 4.875 | 1.000 | 1.125 |
| idw | 8 | 0.000 | 0.000 | 0.625 | 0.000 | 87.750 | 4.000 | 0.000 | 0.000 |
| idw | 12 | 0.000 | 0.000 | 0.125 | 0.000 | 87.500 | 1.625 | 0.000 | 0.000 |
| bilinear | 0 | 0.000 | 0.000 | 0.000 | 85.000 | 89.000 | 9.000 | 8.000 | 80.000 |
| bilinear | 0.500 | 0.000 | 0.000 | 0.000 | 84.000 | 88.000 | 8.250 | 8.000 | 77.625 |
| bilinear | 1 | 0.000 | 0.000 | 0.000 | 83.500 | 87.375 | 8.500 | 7.875 | 76.500 |
| bilinear | 2 | 0.000 | 0.000 | 0.000 | 59.250 | 87.875 | 7.250 | 6.750 | 49.125 |
| bilinear | 4 | 0.000 | 0.000 | 0.000 | 2.125 | 86.125 | 4.875 | 1.000 | 1.250 |
| bilinear | 8 | 0.000 | 0.000 | 0.625 | 0.000 | 86.500 | 4.000 | 0.000 | 0.000 |
| bilinear | 12 | 0.000 | 0.000 | 0.125 | 0.000 | 86.500 | 1.500 | 0.000 | 0.000 |

## Decision checks

27 of 56 method and optics combinations cleared all six performance criteria. Gains and losses are paired against V2.2 and V2.3. Exact mimic is excluded from acceptance. Check engineering integrity separately.
