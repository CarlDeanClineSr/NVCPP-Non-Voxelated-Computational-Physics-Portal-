# Normalized displacement | Engineering pilot, 2026-12-13

[Open the launcher in Colab](https://colab.research.google.com/github/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/blob/roman/deblending-holdout-v1/experiments/roman_deblending/rotation/normalized/Run.ipynb)

Runner revision f850588287e1141ccf95dc74b378d5043b0d47c2. Synthetic only.
Pilot seeds 62000000 through 62000323 are excluded from production.
This is an engineering rehearsal. No production model comparisons were run.

## Measurements

| Check | Result |
|---|---|
| Blocks, fields, decisions | 324, 324, 10,692 |
| Zero-roll abstentions | 972 of 972 |
| Fit failures, calibration failures, calibration boundary flags | 0, 0, 0 |
| Four workers, local Linux disk | 5.50 s wall, 360.5 MiB peak summed RSS |
| Serial, same host | 16.34 s wall, 83.9 MiB peak summed RSS |
| Parallel block time including writes, median and 95th percentile | 51.5 and 78.1 ms |
| ZIP shard bytes | 57,438,498 |
| SHA-256 matches across serial, parallel and interrupted runs | 324 of 324 |
| Regression tests | 8 passed |

RSS was sampled every 50 ms and includes shared pages in multiple processes.
Worker wall time includes interpreter startup. Timings exclude independent audit.
The four-worker run passed a complete reread. A third run received SIGTERM
after seven markers. Restart wrote only the remaining 317 blocks.
Disposable seeds starting at 65000000 exercised a 60-field, 1,980-decision
shard (10,537,037 bytes) and a 100-field single-source shard (1,612,708
bytes). No production or control seed set was collected. Drive throughput,
Colab restarts and multi-host concurrency were not tested.

Calibration convergence does not imply unbiased widths. Median signed relative
width error (measured/injected minus one) was -0.57% over 216 matched beta=3
fields and +9.36% over 108 broad-wing beta=1.9 fields. The fitter fixes beta
at 3. Preserve this mismatch in the planned stress test. Report the measured
and ideal width analyses separately. Do not use pilot outcomes for tuning.

## Operating procedure

Use one writer per output directory. Keep the parent rotation.py alongside
the normalized directory. On Linux use Python 3.12, NumPy 2.3.5 and SciPy
1.17.0 for the pilot reference. Run inside normalized:

```sh
python preflight.py
python -m unittest -v test_runner
python runner.py /path/to/fresh/pilot --workers 4
python runner.py /path/to/fresh/pilot --verify
```

For the future production run use --mode production in a separate directory.
For the 1,200 independent controls use --mode controls in a third directory.
Use --limit 1 for one new block, then omit --limit to finish. Repeat the
same invocation after interruption. Use --verify with the same mode for a
read-only audit of a complete output directory. No mode runs automatically.

Run identity includes platform, versions, thread setting, grid and script
hashes. A changed environment requires restoring that environment or using
a new directory. Never edit run.json to bypass a mismatch. A markerless
ZIP is regenerated. A corrupt committed shard stops the run. Preserve the
damaged ZIP and marker outside the directory before regenerating that block.
For Drive, a local staged file is copied to the mounted directory, renamed
and checked through the mount. This cannot prove remote synchronization.
Verify again after remounting. Keep the full output until transfer is verified.

## Reading results

Each block ZIP has fields.csv (one row per seed), decisions.csv (join on
seed within mode) and frames.npy. Load with allow_pickle=False. The frame
axes are field, image, y, x. Each field stores the first image, calibration
image, then repeats ordered by slot and fixed/mixed/sky. Zero-roll repeats
are identical. Controls have one repeat and a primary_only truth label.
Control radius and width follow the baseline schedule row at 3 pixels and
3.3 pixels; no secondary flux is injected. Fit status, eligibility, calibration
diagnostics and parameters are in fields.csv. Failed optimizer returns
produce abstentions. Infrastructure exceptions stop the affected block.
The classifier sees observations, angles and noise only. R and its variants
are evaluation metadata. Calibration estimates use an independent star.
The pilot archive includes raw arrays, logs, checksums and the reference
code. Do not mix pilot rows into the production or controls datasets.
