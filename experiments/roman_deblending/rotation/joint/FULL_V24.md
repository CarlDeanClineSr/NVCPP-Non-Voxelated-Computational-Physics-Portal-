# Five-exposure development comparison

[Results](RESULTS_V24.md) · [Fit](full_v24.py) · [Displace and score](score_full24.py) · [Audit](audit_full24.py)

## Interpretation

Compare each strategy and displacement against the same reference fields. Report mean counts across eight directions. The denominator remains 216 positive fields, 108 per individual control class, and 120 separate stress cases. Zero displacement is the same view repeated for direction pairing. Do not count directions, optical treatments or engines as new draws. A recovery requires a confirmed call and an A position within one pixel. A control call is false by construction. The exact imitation is a diagnostic outside the acceptance rule.

Check recovery ≥80%, loss versus local V2.3 ≤3 percentage points, unrelated ghosts no worse than V2.2, no persistent calls, fewer near-aligned calls than V2.3, median absolute fractional width error below 1%, fit failures below 0.5%, complete evidence and reproducibility. Apply the performance criteria separately per optical treatment and configuration. Do not select the most favorable orientation. The width summary averages the eight per-direction median absolute errors. Use the zero-displacement comparison to separate adding E from moving it. A configuration clearing thresholds on development data still needs a new assessment before use.

## Inputs

Use 1,200 fresh seeds from 126240000 to 126241199. For each of 108 V2.2 geometries draw a sky source, mixed sky and fixed source, and eight separate controls. Another 120 positive stress fields combine 3 pixels, 10° B rotation, 12:1 contrast, noise 12 and elliptical broad wings. The 6,000 nominal A–E images are a baseline count. A–D are reused across E placements and optical treatments. Use matched and gradient simulations at the same six calibration positions per field, totaling 14,400 star stamps. The gradient follows the pilot's continuous model. Original synthetic pixels can be reconstructed from seeds. Save fitted star estimates and observed star stamps.

| Control | What the simulator places in the images |
|---|---|
| single | One primary only |
| persistent | Ghost stationary in detector coordinates throughout |
| independent | Sky-like A and B, then unrelated detector locations in C, D, E |
| aligned | Sky-like A and B, then 0.3 px from nominal undithered motion in C, D, E |
| mimic | Exact sky trajectory, displacement and optics throughout |
| D_only | Aligned only in D after A and B, random in C and E |
| E_only | Aligned only with the undisplaced E prediction after A and B, random in C and D |
| mismatch | Nominal motion after A and B but 20% broader and detector-bound in E |

The five detector-bound moving controls ignore E's added translation. The alignment anchor is injected, never chosen using the repeat result. In all displacement replays the artifact remains at the same detector point while the sky translates. Positions with the same seed reuse random streams, but shifted expectation changes pixel draws. The exact mimic and genuine source obey the same observation law. Rejection of all exact mimics would cost genuine recoveries.

## What changes between versions

- V2 uses its original free ellipse and fixed wing exponent 3 on A+B with C confirmation.
- V2.2 takes a componentwise median of six independent star fits, holds this optical profile fixed during A+B, then requires C and D.
- V2.3 starts from the V2.2 models, refits A–C with the nearest two stars and requires D.
- V2.4 uses the same A+B initialization as V2.3 across all arms for comparability. The pilot initialized each method separately. Change the spatial calibration during the A–C fit and require both D and E. A uses local calibration at zero shift, B uses local at nonzero shifts, C uses bilinear. Also test global averaging and inverse-distance weighting. At detector center, local and bilinear have precisely the same weights and share their fit. Each E prediction uses the calibration evaluated at the requested location and the original flux. Displacement divided by estimated FWHM is Q.

The reference engines share the new generator and six-star layout. Original implementations are preserved. A+B records are written before C, and A–C before D or E. None of the fitting functions read back confirmation data. Each .ab, .fit and .log file contains gzipped JSON. The .fit file includes parameters, convergence flags, likelihood information, calibration stars and A+B reference fits. ABC uses BIC up to a common additive constant. The log contains the paired calls, position errors, D/E gains, Q, optical errors, uncertainty estimates and E pixel digests. For V2.3 use the D column of local records. Optical uncertainties are first-order calibration uncertainties only. No external validation schedule is accepted.

## Reproduction

Use Python 3.12 with NumPy 2.3.5 and SciPy 1.17.0 from experiments/roman_deblending/rotation/joint in an empty output directory. Use the same numerical libraries for exact comparisons. Only resume in an unchanged environment with unchanged source. Keep the paired files together.

```sh
python -m unittest test_joint_v24 test_full_v24
python full_v24.py full24
python score_full24.py full24
python audit_full24.py full24
python recheck_full24.py full24
python report_full24.py full24
python plot_full24.py full24
```

The audit checks all files and decisions. The full recheck recomputes all 1,200 fields with six workers and compares all four files per field. The shorter replay_full24.py script checks a 24-field sample. The optional plotting step needs matplotlib and pandas. Run sha256sum -c SHA256SUMS from inside the output folder to check archived field files. No flight data or independent validation fields are inputs.
