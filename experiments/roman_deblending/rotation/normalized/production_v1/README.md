# NVCPP | Normalized rotational displacement, production V1
13 December 2026. Synthetic observations only. No telescope data or observing requirements.

The prespecified prediction comparisons passed. The matched-displacement
equivalence requirement failed. At R = 0.50, the 3:1 and 12:1 groups were
78.28% and 12.38% correct respectively. Only 53.82% of the 19,440 initial
fields passed the first-fit gate. Abstentions count as incorrect.

[Design](../README.md) | [Execution plan](../EXECUTION.md) | [Scores](results/models.csv) | [Primary intervals](results/primary.csv) | [56 contrasts](results/contrasts.csv)

## Reproduction
Use the runner and engine at f850588287e1141ccf95dc74b378d5043b0d47c2.
Work in this directory with production/ and controls/ containing the runner
outputs. Original runs used 7 workers on Linux. The 37 private raw ZIP parts
extract into these two directories. Each part includes an identical run.json
for its mode. Retain one copy. Verify parts against results/archives.sha256.
The last part holds all controls. Do not commit the private data directories.

Use the package versions in results/versions.json. Set OPENBLAS_NUM_THREADS=1
and OMP_NUM_THREADS=1. Run the following in a clean working copy. Create
fresh output directories or use existing verified ones with the same runtime.
If using a new platform for analysis of existing data, verify archive hashes
and row counts with extract.py. Runner --verify enforces the original runtime.

```sh
python ../runner.py production --mode production --workers 7
python ../runner.py production --mode production --verify
python ../runner.py controls --mode controls --workers 7
python ../runner.py controls --mode controls --verify
python extract.py
python models.py
python models.py report
python bootstrap.py
python diagnostics.py
python audit.py
python plots.py
python residuals.py
python report.py
```

Figures require matplotlib and the PDF requires reportlab. The results ZIP
includes the extracted tables. With those tables start at models.py. Keep
all source tables and run in a new copy to preserve originals.

## Interpretation
Models predict exact classifier success separately for fixed and sky, not
whether a signal is astrophysical. Each class has equal weight. Training uses
positive fixed rolls only. The recorded fold excludes a combination of
separation, area-equivalent width and shape. The three classes and every
view of each field stay together. Brier scores are means of squared errors.
Rows with fold -1 pool out-of-fold predictions. Read the model name null as
a literal string (pandas keep_default_na=False). It is the prevalence baseline.
A/B/C use angle, pixel movement, or normalized movement. D/E/F add log primary
flux, log flux ratio, read noise and one-hot shape indicators. G adds log
separation/width, log width and angle to F. Secondary variants replace R in F.
We used degree-three polynomial expansion then training-only standardization,
L2 logistic regression C=1 and an unpenalized intercept. For block-constant
features we collapsed identical training inputs into weighted binomial rows.
All folds converged. Calibration used 10 equal probability bins. ROC curves
and residual plots describe correct-decision prediction, not source detection.

Primary comparison intervals use conditional within-block whole-field
resampling (5,000 draws, seed 63000000). Both 97.5% intervals exclude zero
in favor of F. G gave the best point score. Matched comparisons use 95%
simultaneous bands from the maximum centered error. Of 56 contrasts, 48 were
outside +/-5 points, 6 inside and 2 unresolved. Secondary matched and
measured-width analyses are descriptive. The calibration fitter fixes beta=3;
for beta=1.9 median measured width was high by 9.14%. The 1,200 single-star
controls all abstained. Of 194,400 fixed positive-roll cases 898 were labeled
mixed and 23 sky. The 641,520 main rows share 19,440 fields. Their frequencies
reflect this test grid, not real-world prevalence. The next test should
separate first-frame eligibility from orientation discrimination on fresh data.
