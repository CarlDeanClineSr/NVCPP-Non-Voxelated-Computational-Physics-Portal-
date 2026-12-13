# V2.4 fine detector translation • frozen development protocol

13 December 2026. Register before generating any fields. Parent 0e1ef15ce8c8549bb4bec08adcfa08dc6c655b07. Do not open validation or retune based on this sweep.

## Decision rule

Apply these gates separately to each method and distance. Use equal weights across the eight compass directions as in the preceding full run. Compare unrounded means, then also show the worst direction and whether every direction meets every gate.

- Near-aligned false confirmations ≤5 per 108 controls (≤40 calls over 864 correlated views).
- Unrelated moving false confirmations ≤1 per 108 controls (≤8 calls over 864 views).
- Recovery ≥78% of 108 companion scenes (at least 674 hits out of 864 views, or 85 of 108 per direction). Require D and E to each beat single and fixed by more than 10, and A position error ≤1 pixel. Include misses and abstentions.
- Retained nonlinear solver failures below 0.5%, no missing records, reproducible rerun and zero reserved-study access. Report calibration failures separately. Do not censor failures.
- Persistent and wrong-profile ghosts are separate diagnostics. Exact-motion imitation is excluded. The 36 stress fields do not enter the primary gates.

Report the smallest tested passing distance and any reversals. Distinguish the first false-only crossing from joint acceptance. No interpolated or universal limit. The 78% threshold is specific to this development sweep. Keep the previous 80% production comparison separate.

## Inventory and geometry

Use 252 fresh seeds 137240000–137240251 and regional optical gradients. IDs 0–107 cover the 108 existing geometry cells, with 54 sky and 54 overlapping sky-plus-fixed scenes assigned by parity of the cell index bit count. IDs 108–215 are 108 new control scenes on the same grid. Replay each control with all four ghost types on the same geometry and calibration. IDs 216–251 are difficult companions with a 3-pixel gap, 10° roll, 12:1 ratio, broad wings and read noise 12. Six calibration stars per field. These are 252 independent scenes, 1,512 star measurements, 1,260 nominal A–E images and 18,144 nominal field-by-shift combinations. Control variants are paired counterfactuals, not additional independent scenes. Including variants gives 576 scene-condition records, 41,472 E replays, and 82,944 paired-method decision rows.

Use the full run's detector generator and image-noise stream policy with the new seeds. Near-aligned, unrelated and mismatched ghosts follow the apparent sky motion in A and B. For C–E they are respectively 0.3 pixel from the unshifted path, randomly positioned, or on the unshifted path with 20% broader width. None translate with the E sky. The persistent ghost stays fixed throughout. Reuse the A+B median-star initialization and the local ABC fit, frozen before D or E. Local and bilinear coincide at detector center. Fit once and score identical E pixels using both calibrations. At E, translate by 2.00 through 4.00 pixels every 0.25 pixel along each of eight directions.

Q is displacement divided by estimated local area-equivalent FWHM. Include truth Q for diagnostics only. Compare Q and pixels by holding out whole scenes. Repeated views share signal, fit and noise streams. Resample by field for uncertainty, and do not treat repeated views as independent. Any additional diagnostic is exploratory.
