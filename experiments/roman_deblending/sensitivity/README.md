# NVCPP | Companion sensitivity in synthetic images

[Open in Colab](https://colab.research.google.com/github/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/blob/roman/deblending-holdout-v1/experiments/roman_deblending/sensitivity/Sensitivity.ipynb) | [Frozen design](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/commit/8e6f33cac844e8fc9fae09d85a06ff737755af96) | [Grid](grid.csv) | [Trials](trials.csv)

![Correctly located pairs out of 24](map.svg)

Read each column downward to make the companion fainter. At 5 pixels the fit
recovered 23/24 at 12:1 and 5/24 at 20:1. At 3 pixels those counts were
4 and 1. These are empirical rates for this detector on synthetic cutouts.
No measured instrument limits or conversions to arcseconds are implied.

## Faintest sampled companion reaching each observed recovery fraction
| Pixels | At least 50% | At least 90% |
|---|---|---|
| 0.5, 1, 1.5 | none | none |
| 2 | 1:1 | none |
| 3 | 5:1 | 3:1 |
| 4 | 8:1 | 8:1 |
| 5 | 12:1 | 12:1 |
| 6 | 12:1 | 8:1 |
| 8 | 12:1 | 12:1 |
| 10 | 12:1 | 8:1 |

Each cell has only 24 trials. At 90% the cutoff is 22 successes.
Treat 21 versus 22 as sampling variability until independently retested.
The aggregate 733/1920 depends on the chosen grid and is not a survey yield.

## Matched controls
On the same 216 configurations (3,5,8 px crossed with 3,8,20 to 1),
the baseline recovered 142, doubled read noise 128, broader wings 131,
and a half-pixel shift in the unregistered repeat 139. Geometry is paired
by seed across conditions. Each condition accepted zero doubles on 100
single-source controls, also paired. Do not pool them as 400 independent trials.

At 5 pixels and 8:1, 100 artificial transient copies were accepted on the
first exposure and all rejected on repeat. All 100 persistent copies passed.
These are deliberately exact replicas of a stellar profile, not physical
speckle simulations. The persistent and true-pair inputs are identical by
construction for matched seeds. No intensity-only rule can label their origin
from these two frames. Test a field rotation with detector-fixed structure next.

## What the experiment measures
3,168 paired evaluations. Count a pair only if both assigned positions are
within 1 pixel and the repeated signal passes the prior model-selection rule.
A zero ratio marks a single control. For ghost controls use accepted, since
recovered is reserved for true pairs. All optimizations reported convergence.
The primary has 8,000 electrons. Contrast is companion flux divided by primary
flux, so ratio 12 means contrast 1/12. Elliptical Moffat profiles have widths
2.6 to 4 pixels, axis ratios 0.75 to 1 and beta 3 (1.9 in wings). Poisson
background is 100 electrons plus 6 or 12 electrons Gaussian read noise.
Two fits on frame A share an estimated variance map. Frame B is scored without
refitting. Relative to the earlier test the crop expands to 27 by 27,
position bounds to +/-12 and variance follows the simulated read noise.
The first fit requires an amplitude over 60, both double peaks over 30,
fitted separation at least 1 pixel and penalized gain above 10. Repeat gain
must exceed 10. These engineering gates constrain the results, especially
for subpixel pairs and faint sources. This is not a calibrated 5-sigma curve.

Run all notebook cells or run OPENBLAS_NUM_THREADS=1 python map_test.py
with NumPy 2.3.5 and SciPy 1.17.0. Notebook plots also use pandas and
Matplotlib. Reruns replace grid.csv and trials.csv. Reference trial SHA-256
b1a74679f544ea1cf1e04483601171940f64c146a01da02dc6e3f17b440c7156.
