# NVCPP | Rotation discrimination in synthetic image pairs

[Run in Colab](https://colab.research.google.com/github/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/blob/roman/deblending-holdout-v1/experiments/roman_deblending/rotation/Rotation.ipynb) | [Initial grid](roll_grid.csv) | [Fresh follow-up](followup.csv)

**28 degrees was the smallest tested passing angle for the specified baseline.**
The initial test passed at 30 degrees and failed at 15. A follow-up on new
fields passed at 28 and failed at 26. No claim about 27 degrees or a telescope
operating requirement follows. At 30 degrees and 3 pixels instead of 5, only
25/60 sky and 26/60 fixed cases were classified correctly.

## Protocol
[Initial freeze](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/commit/acbcff4a9f186f9bdfdec7361e01a42fb1e7402f) and
[follow-up freeze](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/commit/237de09043361370f44088a66a82b667116fe10d).
Primary condition uses 5 pixels, 8:1, read noise 6 electrons, primary flux
8000 electrons. A random initial direction is shared by all three hypotheses.
The repeat feature stays fixed, follows the known rotation about the fitted
primary, or splits equally between the two. Mixed components coincide initially.
Their combined flux equals the single faint feature. Orientation sign is a
simulation convention. Exact registration, stable elliptical Moffat optics,
no primary drift and a known rotation favor the model. A detector-fixed ghost
is an artificial point source. This is classification conditional on an
injected feature. Blank fields and unmodeled artifact shapes are out of scope.

Only the first frame sets fit parameters. The V1 sensitivity candidate gate
must pass. The lowest weighted repeat residual must improve on the single
model by over 10 and beat the runner-up by over 6. Otherwise abstain.
All trials remain in denominators. Exact one-sided binomial lower bounds use
0.05/14 for two primary classes times seven tested angles within each stage
(the follow-up zero is a sanity check). Each class must reach 90% lower
bound. Confidence coverage is per stage. Mixed and stress results are
exploratory. Observations sharing a first image are paired, not independent.

## Follow-up at 28 degrees
| Truth | Fixed | Mixed | Sky | Uncertain |
|---|---:|---:|---:|---:|
| Fixed | 290 | 0 | 0 | 10 |
| Mixed | 0 | 275 | 4 | 21 |
| Sky | 0 | 3 | 288 | 9 |

A mixed verdict includes a sky component. Correct fixed classification is
stricter than merely avoiding a sky verdict. The lower bounds were 92.82%
for fixed and 91.92% for sky. The mixed lower bound of 86.46% did not meet
90%. At zero roll all cases were uncertain.

## Reproduction
Use numpy 2.3.5, scipy 1.17.0, pandas and matplotlib. Run python rotation.py
then python refine.py in this directory, or run all notebook cells.
These replace roll_trials.csv and roll_grid.csv locally and in refined/.
followup.csv is the committed copy of refined/roll_grid.csv. Scores use
full precision before rounding. The original run used OPENBLAS_NUM_THREADS=1.
Initial seeds are 32000000 + 1000*block + index. Fresh seeds start at 32010000.
There are 900 first frames, 19800 decisions and shared zero-roll repeats.

Run python dataset.py to regenerate NVCPP_Roll_Images.npz (initial grid only).
Load with numpy.load using allow_pickle=False. A has dimensions 600 x 27 x 27.
B has dimensions 600 x 7 x 3 x 27 x 27, ordered by angles and classes.
The zero-roll repeat is duplicated for all three classes by design. block_index
maps rows to design and index. Call scene(0,10000+i) with the follow-up
angles in rotation.py to regenerate fresh case i. No Roman or JWST data.
