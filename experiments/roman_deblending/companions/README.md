# NVCPP | Can one star explain the image?

[Run in Colab](https://colab.research.google.com/github/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/blob/roman/deblending-holdout-v1/experiments/roman_deblending/companions/Companions.ipynb) | [Frozen protocol](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/commit/10d2d5e267a61ab3f3866720245478dcb1db3a84) | [Scores](scores.csv)

**Synthetic validation only.** We recovered both positions in 281/360 pairs (78.1%).
No double passed in 300 fresh single-star controls. For independent draws from
this single-star generator the exact one-sided 95% upper bound is
1 - 0.05^(1/300) = 0.994%. This does not bound errors in real observations.

## Controls
| Scene | Trials | First-pass doubles | Confirmed doubles |
|---|---:|---:|---:|
| One source | 300 | 0 | 0 |
| One source with broader wings | 100 | 0 | 0 |
| Empty | 100 | 0 | 0 |
| Historical false companions | 2 | 0 | 0 |
| Two sources | 360 | 284 | 282 |

The two replays use first-exposure 21 by 21 crops verified pixel for pixel
against the original full frames. Seeds 730127 and 730227 had penalized gains
of -14.18 and -8.53 and repeat gains of -2.74 and -23.10. They were already
rejected before repeat confirmation. Repeat confirmation removed two real
pair candidates and no false companions here. A rejection is inconclusive
about the actual number of stars. A blank control tests only false doubles.

## Recovery by separation
Each ratio cell contains 30 trials. The final two columns each cover 90.
| Pixels | Equal | 3 to 1 | 8 to 1 | Total fitted | V1 hybrid |
|---|---:|---:|---:|---:|---:|
| 2 | 20 | 10 | 3 | 33 | 0 |
| 3 | 29 | 28 | 16 | 73 | 24 |
| 4 | 30 | 30 | 26 | 86 | 49 |
| 5 | 30 | 30 | 29 | 89 | 63 |

The post-run hybrid comparison in the notebook uses identical first crops,
requires exactly two outputs and applies the same position tolerance. The
hybrid gets one frame. The fitter estimates both positions on that frame and
uses a second frame only as a veto. The hybrid finds 136 exact pairs and
reports multiple peaks on one fresh single, one wing control and one replay.
The cutout changes the V1 background estimate relative to the full frame.
The paired test does not determine which method is best for a complete survey.

## Decision and scoring
Each case has an independent seed. Two aligned frames share the same signal
and have separate Poisson and Gaussian noise draws. A bounded least-squares
fit uses an elliptical Moffat profile (beta 3), free background and a common
shape for both components. Single and double models have 7 and 10 parameters.
Three double starts reduce local-minimum risk. Fixed approximate variances
come from frame A. No truth coordinates enter fitting. The broader-wing
control uses beta 1.9. Fresh primaries have 4000 to 12000 electrons.
This tests centered cutouts with fixed optics across repeats, no pointing
drift, cosmic rays or real detector artifacts. Most scenes use the fitted
profile family. Shape mismatch and faint companions need further tests.

- ok requires optimizer success for both selected fits. All 862 succeeded.
- candidate requires ok, a single amplitude above 60, both double amplitudes
  above 30, separation at least 1 pixel, and delta_bic above 10. This BIC-like
  gain is weighted residual improvement minus 3 ln(441), a heuristic penalty.
- accepted adds repeat_gain above 10, the weighted improvement on frame B
  without refitting. Neither gain is a probability.
- recovered requires accepted and worst_error at most 1 pixel after choosing
  the better of both position assignments. Errors are undefined outside pairs.
  Seed 845807 passed confirmation but missed by 1.267 pixels at the worse
  position. Separation is fitted even for rejected proposals.
- Scores use unrounded values for decisions. CSV fields show five decimals.

## Reproduce
Run all notebook cells or run `python -m unittest test_compare` and
`python compare.py` here. The latter replaces scores.csv. Reference versions
were NumPy 2.3.5 and SciPy 1.17.0 with OPENBLAS_NUM_THREADS=1. The notebook
also uses Matplotlib. Reference scores.csv SHA-256 is
`e6afdc61e62ed23b127380be4f7d7d844a9ac288a66e396038f6d469f1fab191`.
Different optimizers and library versions may vary numerically.
