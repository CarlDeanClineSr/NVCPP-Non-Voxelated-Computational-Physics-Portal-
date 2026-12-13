# Reproducing the full V2.5 development experiment

Use the `experiments/roman_deblending/rotation/joint` directory at this revision. All commands below use only the 216 synthetic development IDs and disposable pilot tests. Use fresh output directories, Python assertions enabled and the versions recorded here. The runner defaults to the pilot unless explicitly passed `--full-development`. The independent validation study is outside this workflow.

## Environment

Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, pandas 2.2.3 and Matplotlib 3.10.8. Other numerical builds may change checksums. The schedule hash is frozen in the [procedure](../FAILURE_REPLAY_V25.md). The primary manifest binds the archived input settings and numerical source hashes. A solver retry changes the evaluation budget only. A reproducibility repeat is a separate complete 120-evaluation execution.

## Independent primary runs

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
python -m unittest test_replay_full_motion test_motion_runner test_joint_v25 test_close_v24 test_fine_v24 test_full_v24 test_joint_v24
python plan_motion.py check_schedule.csv
cmp motion_schedule.csv check_schedule.csv
python motion_runner.py fullmotion --workers 8 --full-development
python motion_runner.py fullagain --workers 7 --full-development
diff -qr fullmotion fullagain
python verify_full_motion.py fullmotion --workers 3 > audit.json
```

The score verifier uses the original image generator and decision definitions. It independently computes the weighted residuals and confirmation scores from sealed parameters and pixels. This checks implementation consistency under simulated conditions. It supplies no independent observational evidence. The optional `--follow` flag permits the audit to follow completed checkpoints and wait for the final manifest.

## Secondary pass and analysis

```sh
python replay_full_motion.py fullmotion secondary_motion --workers 6
python verify_replay_motion.py fullmotion secondary_motion > replay_audit.json
python analyze_motion.py fullmotion motion_analysis
python analyze_motion.py secondary_motion motion_secondary
python motion_stats.py fullmotion motion_stats
python plot_full_motion.py fullmotion full_plot
python summarize_full_motion.py motion_analysis motion_secondary motion_stats fullmotion secondary_motion cross_checks
```

For each eligible view, join the two tables on `id,block`. A primary row's `sha` identifies its original fit. The secondary row repeats it as `primary_sha` and uses `sha` to identify the fit used for that result. An empty `replay_reason` means an unchanged primary record. The replay manifest links back to the primary manifest via `counts.json`. For a no-proposal row, the blank D/E gains and NaN safeguard scores are intentional. Use `sky_status`, `sky_reason`, `fit_failed` and `states.csv` to separate the outcomes. The remaining secondary files include the changed decisions and the retried A–C fits. Unaffected cases retain their original fits.

## Archiving and restoring

```sh
python archive_full_motion.py primary fullmotion
python archive_full_motion.py secondary secondary_motion
python -m zipfile -e NVCPP-V25-Full-Fits.zip restored
python -m zipfile -e NVCPP-V25-Full-Scores.zip restored
python archive_full_motion.py rebuild restored
diff -qr fullmotion restored
python -m zipfile -e NVCPP-V25-Full-Replay.zip restored_secondary
python archive_full_motion.py check restored_secondary
diff -qr secondary_motion restored_secondary
```

The first two archives share a destination. Only the redundant joined CSV is omitted. The rebuild command concatenates the recorded rows in the original order and verifies every SHA-256 value. The replay archive is complete by itself for the secondary table. Reading unchanged fit parameters also requires the primary archives. Calibration files and frozen fit records are gzipped JSON. Science pixels regenerate deterministically from the recorded seeds and are bound to image hashes. Separate analysis tables are in the results package. None of the full, pilot, alias, audit or retry calculations open the independent study.
