# V2.5 field-level uncertainty

Center site, regional optics. The primary challenge uses jittered artifacts and a 4 px shift. Rates are percentages. Differences are percentage points. Brackets give pointwise 95% percentile intervals.

| Event | V2.4 rate | Track rate | Track minus V2.4 |
|---|---:|---:|---:|
| Recovery | 76.62 [68.87, 83.68] | 76.27 [68.52, 83.45] | -0.35 [-0.81, 0.00] |
| Unrelated false calls | 0.93 [0.00, 2.20] | 0.46 [0.00, 1.27] | -0.46 [-1.39, 0.00] |
| Persistent false calls | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] |
| Jittered false calls at 0% | 2.08 [0.81, 3.59] | 0.00 [0.00, 0.00] | -2.08 [-3.59, -0.81] |
| Jittered false calls at 25% | 12.27 [8.80, 16.09] | 0.12 [0.00, 0.35] | -12.15 [-15.97, -8.68] |
| Jittered false calls at 37.5% | 29.17 [23.96, 34.61] | 3.36 [1.97, 4.98] | -25.81 [-31.25, -20.72] |
| Jittered false calls at 50% | 51.50 [45.02, 57.87] | 26.16 [22.57, 29.86] | -25.35 [-29.86, -20.95] |
| Jittered false calls at 62.5% | 66.55 [59.26, 73.50] | 58.68 [51.96, 65.16] | -7.87 [-10.07, -5.79] |
| Jittered false calls at 75% | 74.88 [67.59, 81.83] | 74.07 [66.90, 81.02] | -0.81 [-1.39, -0.23] |
| Jittered false calls at 100% | 79.40 [72.22, 86.23] | 79.17 [71.99, 86.00] | -0.23 [-0.58, 0.00] |

## Moving from 2 px to 4 px

Each row compares 864 paired jittered-control views. A positive change means more false calls at 4 px. The final column subtracts the baseline change from the track change, pairing both shifts and both rules within each field.

| Held equal | Followed at 2 / 4 px | Track calls at 2 / 4 px | V2.4 change | Track change | Difference of changes |
|---|---|---|---:|---:|---:|
| 2 px gap | 0% / 50% | 3 / 226 | -2.55 [-5.67, 0.69] | 25.81 [22.22, 29.51] | 28.36 [23.73, 32.99] |
| 1.5 px gap | 25% / 62.5% | 22 / 507 | -1.16 [-3.47, 1.16] | 56.13 [49.31, 62.73] | 57.29 [50.23, 64.12] |
| 1 px gap | 50% / 75% | 251 / 640 | -1.04 [-2.89, 0.93] | 45.02 [40.16, 49.66] | 46.06 [41.09, 50.93] |
| Fraction | 0% / 0% | 3 / 0 | -51.97 [-58.68, -45.14] | -0.35 [-0.81, 0.00] | 51.62 [44.68, 58.33] |
| Fraction | 25% / 25% | 22 / 1 | -55.44 [-62.15, -48.61] | -2.43 [-3.59, -1.39] | 53.01 [46.06, 59.84] |
| Fraction | 50% / 50% | 251 / 226 | -24.42 [-28.94, -20.02] | -2.89 [-6.02, 0.35] | 21.53 [16.90, 26.27] |

## Interpretation and files

- `motion_stats/rates.csv` in [the tables archive](tables.zip) reports all sites, regimes, challenges and rules. Positive events require localization within one pixel. Control events are false confirmations. An abstention stays in the denominator and contributes no event. A low event rate for controls alone does not prove successful rejection. Rows labeled all are descriptive equal-weight averages across the named dimension.
- `motion_stats/pairs.csv` reports jittered controls with equal nominal gap or equal followed fraction. Delta is 4 minus 2 px. Extra is delta minus the baseline delta. At equal gap, the fraction changes. At equal fraction, the gap changes. E optics, detector coordinates and noise can also vary with shift. These paired contrasts test invariance in this simulation and cannot uniquely isolate a physical cause.
- The bootstrap uses 10,000 multinomial resamples of 108 entire field IDs with replacement from seed 150265000, positives first and controls second. A draw keeps every direction, site, regime, fraction, family and method for the same field together. Contrasts use the same draw on both sides. The intervals describe sensitivity to the empirical mix of synthetic geometries. They are unadjusted for multiple comparisons. With no observed events, an interval of [0, 0] reflects the empirical support only. It cannot bound unseen risk.
- Only the original 120-evaluation run is summarized here. The 2 px diagnostic arm has no genuine companions. No acceptance criterion uses the intervals or pooled rates.
