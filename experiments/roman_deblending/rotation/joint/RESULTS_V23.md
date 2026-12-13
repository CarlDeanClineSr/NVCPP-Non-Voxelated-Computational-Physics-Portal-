# Joint fitting V2.3 paired results

## Matched calibration

| Scene | Fields | V2.2 | ABC all five | ABC two nearest |
|---|---:|---:|---:|---:|
| sky | 108 | 69 | 89 | 89 |
| mixed | 108 | 62 | 85 | 86 |
| single | 108 | 0 | 0 | 0 |
| fixed | 108 | 0 | 0 | 0 |
| vanished | 108 | 0 | 0 | 0 |
| persistent | 108 | 0 | 0 | 0 |
| independent | 108 | 1 | 12 | 12 |
| drift | 108 | 50 | 71 | 72 |
| aligned | 108 | 67 | 89 | 90 |
| mimic | 108 | 72 | 91 | 91 |

Global fit gained 43 and lost 0 recoveries against V2.2.

Local fit gained 44 and lost 0 recoveries against V2.2.

## Regional calibration

| Scene | Fields | V2.2 | ABC all five | ABC two nearest |
|---|---:|---:|---:|---:|
| sky | 108 | 66 | 82 | 90 |
| mixed | 108 | 61 | 85 | 86 |
| single | 108 | 0 | 0 | 0 |
| fixed | 108 | 0 | 1 | 0 |
| vanished | 108 | 0 | 0 | 0 |
| persistent | 108 | 0 | 0 | 0 |
| independent | 108 | 0 | 5 | 11 |
| drift | 108 | 50 | 66 | 71 |
| aligned | 108 | 65 | 87 | 89 |
| mimic | 108 | 67 | 86 | 92 |

Global fit gained 40 and lost 0 recoveries against V2.2.

Local fit gained 49 and lost 0 recoveries against V2.2.

First two rows per table count recoveries within one pixel. Other rows count false confirmations by construction. Compare like rows across methods. Repeated optical modes share science images. See [design and limitations](V23.md).

## Median absolute calibration errors

| Mode | Stars | Width % | Ellipticity | Orientation ° | β |
|---|---|---:|---:|---:|---:|
| matched | global | 0.403 | 0.003 | 0.888 | 0.025 |
| matched | local | 0.431 | 0.003 | 0.882 | 0.031 |
| regional | global | 0.806 | 0.063 | 28.710 | 0.273 |
| regional | local | 0.418 | 0.007 | 2.604 | 0.033 |

Orientation is poorly constrained for nearly circular stars.

## Interpretation

Matched recovery rose from 131/216 to 175/216 and regional recovery from 127/216 to 176/216 with the local ABC fit. However, independent artifacts rose from 1 to 12 confirmations under matched optics and from 0 to 11 under regional optics. The new rule uses C in fitting and has only D for independent confirmation. Keep V2.2 as reference. Local calibration reduced regional optical errors in this constructed gradient. A future comparison should preserve two held-out checks while testing local calibration alone. Do not attribute all gains to the calibration change.

Run python calibration_v23.py fresh23 to reproduce optical errors after the main verification.
