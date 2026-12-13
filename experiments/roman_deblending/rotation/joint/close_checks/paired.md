# Exploratory E-only comparisons at 4 px with bilinear calibration

Hits for positive scenes and calls for controls. Each added check requires weighted residual improvement above 10 on top of both existing E checks and D. The eight views of each field are correlated. Parentheses give distinct fields with at least one event. All changes are losses by construction.

- Drop removes just the sky component of the winning template.
- Track replaces that component with its unshifted detector prediction at the E roll, using the fitted central optics. No injected positions enter either score.
- Swap tests the other labeling of the fixed model, exchanging the primary and secondary before applying the displacement. Only one component translates.

| Group | Views | Baseline | Drop | Track | Both | Swap |
|---|---:|---:|---:|---:|---:|---:|
| Positive | 864 | 699 (90) | 692 (90) | 696 (90) | 691 (90) | 694 (90) |
| sky | 432 | 342 (44) | 342 (44) | 341 (44) | 341 (44) | 342 (44) |
| mixed | 432 | 357 (46) | 350 (46) | 355 (46) | 350 (46) | 352 (46) |
| stress | 288 | 66 (9) | 66 (9) | 66 (9) | 66 (9) | 64 (9) |
| aligned | 864 | 19 (12) | 12 (10) | 0 (0) | 0 (0) | 16 (11) |
| independent | 864 | 3 (2) | 3 (2) | 3 (2) | 3 (2) | 3 (2) |
| persistent | 864 | 0 (0) | 0 (0) | 0 (0) | 0 (0) | 0 (0) |
| mismatch | 864 | 22 (15) | 15 (11) | 0 (0) | 0 (0) | 18 (13) |

## Recovery cost of the track check

The track alternative closely resembles one simulated artifact family. This is a post-hoc test on the original fields. A fresh challenge is needed.

| Direction | Baseline hits | Track hits | Lost field IDs |
|---|---:|---:|---|
| E | 87 | 87 |  |
| NE | 86 | 86 |  |
| N | 89 | 88 | 82 |
| NW | 87 | 87 |  |
| W | 86 | 84 | 82, 90 |
| SW | 88 | 88 |  |
| S | 87 | 87 |  |
| SE | 89 | 89 |  |

Each direction needs 85 of 108 hits to reach 78%. The west direction falls below that mark with the extra track comparison.

## Original near-aligned false calls

A brighter fixed secondary is a sign of a potential label inversion. The labeled amplitudes alone cannot establish which component is the primary. Scores below use each alternative’s own V2.4 variance weights.

| Field | Direction | Fixed brighter | Single | Fixed | Drop | Track | Swap |
|---|---|---|---:|---:|---:|---:|---:|
| 108 | S | 0 | 46.37 | 20.42 | 34.43 | -173.70 | 1970.27 |
| 111 | SW | 1 | 41.75 | 7130.61 | -241.86 | -1012.05 | -202.24 |
| 113 | NW | 0 | 35.16 | 21.26 | 19.62 | -68.20 | 4618.45 |
| 113 | SW | 0 | 12.34 | 32.12 | 12.38 | -63.49 | 5386.64 |
| 114 | S | 0 | 20.02 | 15.08 | 5.99 | -39.86 | 3308.84 |
| 116 | S | 1 | 14.54 | 2598.88 | 16.03 | 4.24 | 10.72 |
| 121 | W | 0 | 109.93 | 13.44 | -48.09 | -655.44 | 4179.52 |
| 121 | SW | 0 | 91.01 | 74.29 | 24.02 | -591.21 | 4177.08 |
| 122 | W | 1 | 18.10 | 1704.32 | -54.70 | -234.82 | -43.06 |
| 122 | SW | 1 | 43.03 | 1671.04 | -29.74 | -262.15 | -5.15 |
| 122 | S | 1 | 56.19 | 1757.18 | -1.27 | -234.00 | 15.91 |
| 122 | SE | 1 | 52.92 | 2010.86 | 10.24 | -215.41 | 52.93 |
| 137 | SE | 0 | 10.18 | 14.13 | 19.82 | -48.46 | 3852.08 |
| 138 | SE | 0 | 11.58 | 16.99 | 20.57 | -14.37 | 2316.47 |
| 139 | W | 0 | 24.33 | 10.57 | 23.94 | -50.34 | 5281.47 |
| 139 | SW | 0 | 31.24 | 32.02 | 24.85 | -61.58 | 5438.79 |
| 168 | W | 0 | 10.43 | 17.44 | -2.45 | -84.24 | 782.18 |
| 168 | S | 0 | 15.22 | 41.20 | 22.56 | -83.64 | 1122.18 |
| 178 | SE | 0 | 16.63 | 20.58 | 17.96 | -18.57 | 4361.16 |
