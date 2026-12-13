# Why 15 injected companions never reached confirmation

[Full development experiment](RESULTS_MOTION_FULL.md) · [Field measurements](proposals/missed.csv) · [All 108 positives](proposals/all.csv) · [Blind search](proposals/starts.csv)

**Field 042 demonstrates a missed fitting solution.** Twelve extra starting offsets found a candidate 0.138 px from the injection with the same pixels, optical calibration and proposal thresholds. Field 080 changed with exact knowledge of the injected profile. The other 13 stayed below the proposal gate in each separate intervention. This does not establish that their pixels lack recoverable information.

Only the center site with regional optics was examined. All 108 positive A–C image stacks regenerated with matching hashes. The eight E directions share one proposal per ID. No D or E pixels entered these diagnostics. The engines, thresholds and independent validation study were left unchanged.

## Where the misses concentrate

| Factor | Misses / positive IDs |
|---|---|
| Primary flux | 4,000 electrons 14/54 · 8,000 electrons 1/54 |
| Primary to companion ratio | 3 to 1 0/36 · 8 to 1 5/36 · 12 to 1 10/36 |
| Separation | 3 px 9/36 · 5 px 4/36 · 8 px 2/36 |
| Read noise | 6 electrons 5/54 · 12 electrons 10/54 |
| B rotation | 10° 7/36 · 20° 6/36 · 40° 2/36 |
| Scene | Companion only 7/54 · Companion plus artifact 8/54 |

The median ideal signal-to-noise ratio was 6.43 for misses and 15.62 for the 93 proposals. Median profile overlap was 0.349 versus 0.122. A nearest successful comparison for each miss matched scene type, separation, ratio and noise in all 15 pairs. Only seven matched primary brightness and eight matched rotation. Comparisons allow reuse and have median ideal signal-to-noise 10.84 and overlap 0.315. The smaller overlap difference after matching cautions against attributing failure to blending alone. These factors are correlated on this grid.

Median absolute width errors were 0.47% versus 0.45%, and typical weighted calibration residual RMS was 0.986 versus 0.978. The same two stars each carried half the central interpolation weight, with no extrapolation. There is little group-level evidence of a calibration breakdown. The fixed site does not independently test gradients.

## The four competing explanations

The models are primary only, primary with fixed artifact, primary with moving companion, and both components together. Gains below are the single or fixed model BIC minus the lower BIC of sky and mixed. They must exceed 10 and 6 respectively, with additional fit quality checks. All 432 retained A–C model fits converged. All eight missed mixed injections favored the fixed explanation. For the seven sky-only misses, four favored sky but lacked margin and three favored the single star.

| ID | Status | Winner | Single gain | Fixed gain | Diagnostic reading |
|---|---|---|---:|---:|---|
| 004 | uncertain | fixed | 80.35 | −0.39 | Moving and fixed scores close |
| 008 | uncertain | fixed | 47.41 | −5.94 | Fixed favored, near negative cutoff |
| 010 | uncertain | sky | 14.60 | 3.86 | Fixed alternative too close |
| 011 | uncertain | fixed | 174.28 | −3.85 | Primary identity guard also triggered |
| 016 | uncertain | fixed | 82.85 | −1.87 | Fixed alternative favored |
| 018 | uncertain | sky | 5.90 | 9.21 | Insufficient gain over single |
| 020 | uncertain | single | −5.82 | 1.83 | Both gates fail |
| 022 | uncertain | fixed | 123.32 | −1.30 | Fixed alternative favored |
| 028 | uncertain | fixed | 77.57 | −0.38 | Near tie |
| 042 | no | fixed | 199.56 | −7.18 | Blind search changes fixed gain to +7.09 |
| 044 | no | fixed | 23.00 | −7.62 | Fixed favored under all tests |
| 058 | uncertain | sky | 1.29 | 16.48 | Single star competitive |
| 068 | no | single | −20.63 | −2.72 | Strong single preference |
| 080 | uncertain | sky | 9.89 | 18.61 | Exact optics clears the single gate |
| 092 | no | single | −7.58 | −2.16 | Single favored |

## What the pixels can tell us

The archive includes raw A–C stamps, model residuals in estimated noise units, injected companion templates and six calibration residuals per ID. The 15 comparison sheets use identical display scales. White is zero residual. The residual projection measures the alignment of the better no-companion residual with the known injected signal, weighted by pixel noise and divided by the weighted template norm. Fields 080, 058 and 018 score 5.56, 4.37 and 4.07 respectively. Because the position is supplied and the background has been fitted, these are diagnostic scores with no calibrated significance. The strongest residual need not mark the best search fix. Field 042 scores only 2.45.

Ideal signal-to-noise is the square root of summed squared companion signal divided pixelwise by expected variance across A–C, assuming other light is known. Peak signal-to-noise uses the strongest single pixel. Overlap is the mean cosine similarity of the injected primary and companion profiles. Calibration RMS uses refitted stellar positions, background and amplitude at the archived shape. The calibration summary averages the two central contributors. The CSV includes all six RMS values, shape errors, BICs, evaluations and boundaries. The matching distance uses mismatch penalties of 5 each for separation and ratio, 3 for flux, 2 each for noise and roll, 1 for wing shape, plus absolute width difference in pixels, within scene type.

## V2.6 development recommendation

Keep the 93 original proposals as a comparison. Exact optics alone gained 080. Starting at the injected geometry alone gained 042. These use privileged information. A separate blind search added radii 3 and 6 px at six equally spaced angles, retaining each model's best converged BIC including the original. It gained only 042, kept the original 93 and discarded 20 unsuccessful trial fits. This is an exploratory positive-only result. It has no measured false-companion rate.

One extra field can add at most eight recoveries to the 659 track recoveries, reaching 667 of 864 even if every confirmation passes. The goal is 674. Test the blind search and a calibration uncertainty model separately and together on fresh synthetic positives and negative controls. Keep D and E independent, preserve the original thresholds and replay protocol, and report false proposals and final false confirmations separately. Retain 042, 080 and 202 as regression examples outside the fresh estimates. Keep validation closed.

## Reproduce

Use the [full experiment environment and restored primary directory](full_summary/REPRODUCE.md). Run from the joint folder.

```sh
python proposal_diagnostics.py fullmotion proposals_new
python proposal_starts.py fullmotion proposals_new/starts.csv
python proposal_maps.py proposals_new
```

The separate measurement archive NVCPP-V25-Proposals.zip has SHA-256 `fecf38a8e687db75c1abefff3af549b4d7919cb92350b4f42c86e64999dd7a4d`. Original calibration images and fits remain in the primary evidence.
