# V2.4 engineering pilot • 13 December 2026

**Engineering checks passed.** No production study or independent validation was run. The pilot cannot establish a sensitivity improvement or a false-alarm rate.

## Design

36 disposable seeds 115240000–115240035. Twelve ordinary companions, twelve controls (four single, four fixed, four vanished after C) and twelve high-noise, elongated-profile stress fields with companions. Half of each positive set includes a fixed ghost overlapping the companion in A. Reuse each field under matched and regional optics. Six separate 50,000-count calibration stamps per field per regime. The 432 calibration stamps and 504 science stamps include repeated treatments. A–D are shared across the three E variants within each treatment. Each variant uses the same E random seed. Different shifts change pixel counts and noise realizations. The 864 decisions are paired observations on 36 scenes.

[Engine](joint_v24.py) · [Geometry](displacement_v24.py) · [Calibration](calibration_v24.py) · [Verifier](verify_v24.py)

A, B and C use rolls 0°, 10/20/40° and −30°. Reuse V2.3's joint fit. Freeze the fit, calibration, residuals and conditional log-likelihood slices before generating D at +90° and E at −90°. Both must beat both frozen alternatives by more than 10. Scores share model errors. The slice varies x offset by −1, −0.5, 0, 0.5 and 1 pixels, holding other parameters fixed. For the single model it varies primary x.

E translates the sky on a 65 × 65 simulated detector. Evaluate a 27 × 27 stamp at the nearest integer pixel, preserving fractional position. The detector ghost retains its original coordinates and optical profile. The sky model changes peak amplitude to conserve continuous Moffat flux using the precomputed local profile. Each field uses one of eight directions. Displacement divided by estimated local area-equivalent FWHM gives Q. Geometry tests cover all seven planned distances in all directions. The pilot runs 0, 2 and 8 pixels only.

Six isolated calibration positions form a 3 × 2 grid. A smooth synthetic gradient changes widths, orientation and exponent. Nearby sky components share the pointing's profile. Interpolate triangular shape coefficients and exponent to avoid wrapping at 180°. Propagate each star's inverse normal matrix through the weighted average and a numerical Jacobian for width, ellipticity, orientation and exponent. These conditional uncertainties assume independent stars and omit spatial-model error. They are logged, not used to change decision thresholds.

## Results

Recovery requires a confirmed companion within one pixel. Each cell counts hits among 24 positive and optical-stress fields. Zero confirmed false companions in the same 12 controls across all arms.

| Calibration | Matched 0 / 2 / 8 px | Regional 0 / 2 / 8 px | Regional median absolute width error at 8 px |
|---|---|---|---:|
| Global |19 / 20 / 19|19 / 18 / 19|1.774%|
| Nearest two |19 / 19 / 19|19 / 18 / 19|1.564%|
| Inverse distance |19 / 20 / 19|19 / 18 / 19|0.954%|
| Bilinear |19 / 19 / 19|19 / 18 / 19|0.376%|

Bilinear calibration improved this gradient's width estimates at 8 pixels without a recovery advantage. All 1,152 retained ABC hypothesis fits converged. Five unit tests passed. Six-worker and three-worker reruns matched across all 145 files. The verifier regenerated science pixels, checked seals, finite residuals, slices and repeat decisions. Output summary SHA-256 is 207329df86a8f76839e9b6d8c4f947b125d310d8523e7b999cc34a6facd87952.

## Reproduce

From experiments/roman_deblending/rotation/joint on this branch with Python 3.12, NumPy 2.3.5 and SciPy 1.17.0, use two new directories.

```sh
python -m unittest test_joint_v24
python joint_v24.py pilot24 6
python joint_v24.py replay24 3
python verify_v24.py pilot24 replay24
```

Each .abc or .de file is gzip-compressed JSON. The summary.csv file holds per-arm decisions and offsets. Reproducibility across different numerical builds is not guaranteed. Next investigate moving and near-aligned artifacts under displacement. Exact sky imitation remains indistinguishable from a companion with identical measurements.
