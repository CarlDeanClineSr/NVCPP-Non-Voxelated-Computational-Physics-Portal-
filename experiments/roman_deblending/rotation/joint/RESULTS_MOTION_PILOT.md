# V2.5 partial motion • 12-field engineering pilot

13 December 2026 · [Frozen plan](PLAN_PARTIAL_MOTION.md) · [Runner](motion_runner.py) · [Score audit](verify_motion_scores.py) · [All rule totals](motion_summary/totals.csv)

**The runner passed the engineering checks.** Two clean runs produced identical files. An independent implementation of the confirmation math agreed on every decision. One nonlinear fit exhausted its budget, below the preselected 0.5% ceiling. It forced abstention on 56 correlated views. A separate diagnostic shows why those abstentions must be reported alongside false confirmations.

The 425,088-view development run has not started. The 11,280-field independent study was neither opened nor generated. No flight data entered the pilot.

## What was exercised

Twelve disposable seeds 150269000–150269011 were paired across all 3,936 schedule rows. A row specifies a scenario, site, regime and displacement. The pilot substitutes 12 IDs per row for the development inventory. The 12 underlying geometries balance separation, roll, contrast, wing shape, flux and read noise individually, with six sky-only and six mixed positive cases. Every ID also plays the control roles. No independent population acceptance rate can be inferred from these repeated views.

| Schedule group | Arithmetic | E views |
|---|---|---:|
| Five artifact families at 4 px | 12 fields × 4 sites × 3 regimes × 5 families × 7 fractions × 8 directions | 40,320 |
| Positive, unrelated and persistent references at 4 px | 12 × 4 × 3 × 3 × 8 | 3,456 |
| Jittered artifacts at 2 px | 12 × 4 × 3 × 3 × 8 | 3,456 |
| Total | 47,232 views × 8 rules | **377,856 decisions** |

The five artifact families are jittered, elongated, faint wide, bright narrow and partially rotating. Flat, regional and steep optics were each tested at center, mid-field, near-edge and near-corner positions in the calibration grid. Starting coordinates are absolute for optical interpolation and local for rendering. The primary moves by the E displacement once. Each family shares the original geometry and noise streams by seed. C, D and E receive the specified interventions. The partial-roll family follows 75% of each roll. The jitter vectors are shared across translation variants.

The frozen A–C fit and D scores are reused across E fractions and directions. The original V2.4 decision is the baseline. L requires positive local pixel support, S tests the exchanged fixed-component assignment and T tests a rotating artifact that fails to translate. Combinations require every included check. A positive recovery additionally requires a position error no greater than one pixel.

## Engineering checks

| Check | Observed |
|---|---|
| Clean runs with 8 and 4 workers | 43.132 and 74.894 seconds of runner time |
| Files and checksums | 471 payloads and one manifest identical, 38,385,645 bytes per execution |
| Checkpoints | 144 site/regime/field blocks, restored archive rebuilt byte for byte |
| Optical calibration | 36 six-star catalogs, 216 successful star fits, 2,448 start and end interpolations verified |
| Frozen A–C cases | 1,152, with 360 distinct A+B initializations within blocks |
| Retained nonlinear fits | 1 failure in 6,048 (0.0165%) |
| Missing views or decision disagreements | 0 |
| Perfect-mimic identity checks | 576 sky-only aliases produced identical decisions, excluded from counts |
| Local regression suite | 24 tests passed |

The score audit regenerated all input images, recomputed the bilinear weights and covariance, checked the A–C seals and D/E hashes, and independently reconstructed the weighted gains and all eight decisions. The 43,776 artifact-motion views include both shift magnitudes. All 35,968 views with proposals had numerical score checks. The others were verified as abstentions. No safeguard created a new call. D scores stayed constant within each frozen case. Flat optics gave identical simulated D/E pixel hashes across sites. The interpolation weights on noisy calibration measurements can still differ across sites.

The initial setup attempt exposed a covariance deserialization error before any views were scored. The runner now restores the matrices to numeric arrays. Both timed executions started in clean directories with the corrected code. Tests cover altered schedules, invalid shifts, flux normalization, rotation, shape, calibration bounds, interrupted checkpoints and corrupted fits. [Audit record](motion_summary/audit.txt) · [Unit tests](test_motion_runner.py)

## One failure affected 56 views

Field 005 (seed 150269005, grid cell 62), steep optics at mid-field, bright narrow artifact, had an A–C fixed model reach 120 evaluations. The original engine withheld a proposal for all seven fractions and eight directions. All rows remain in the tables. The A+B multistart search also logged 27 unsuccessful starting attempts across the run. All 1,440 retained A+B fits succeeded.

A separate [solver replay](diagnose_motion_fit.py) verified the original fit exactly, then allowed 480 evaluations on that same case. The fixed model converged at 242. D passed and the baseline accepted 35 of the 56 artifact views, T accepted 26 and LST accepted 25. These are **diagnostic counts only**. No original rows, engine thresholds or scores were replaced. See the [solver record](motion_summary/solver.json).

For the larger run, keep the frozen solver budget for the primary result. Report non-convergence, proposal loss and D/E rejection separately, and predeclare a secondary rerun of failed cases with an extended budget. An abstention contributes no false call, but provides no evidence of successful discrimination.

## Descriptive motion checks

![Paired shift comparison for the engineering pilot](motion_summary/motion_pilot.png)

The table below uses the jittered family. Each cell counts false confirmations among 1,152 repeated views of the same 12 scenes. The nominal gap is the distance between the true sky position and the artifact before the 0.3 px jitter. Paired directions share jitter, initial fit and D. E optics and noise realization can change with shift.

| Nominal gap | Fraction at 2 px | Fraction at 4 px | V2.4 at 2 / 4 px | T at 2 / 4 px |
|---:|---:|---:|---:|---:|
| 2 px | 0% | 50% | 554 / 517 | 0 / 259 |
| 1.5 px | 25% | 62.5% | 760 / 709 | 31 / 627 |
| 1 px | 50% | 75% | 821 / 793 | 306 / 775 |

At a 1.5 px gap the track check gave 596 more false calls under the larger shift. The same pattern appeared in the center/regional slice (2 versus 53 out of 96). A gap by itself does not describe the behavior of T in this pilot. T compares the predicted sky position with a second prediction at zero translation. At the same gap from the sky, the artifact can be much closer to one of those two alternatives. This comparison motivates measuring both distances in the larger run. No threshold has been established.

At 4 px and 50% translation, T accepted 259 jittered, 276 elongated, 57 faint-wide, 343 bright-narrow and 145 partially rotating views per 1,152. D already filtered different numbers in these families. For jittered views only, T accepted 64, 64, 62 and 69 per 288 at center, mid-field, edge and corner. By regime it accepted 88, 84 and 87 per 384 for flat, regional and steep optics. These are diagnostics on repeated fields. Neither the differences nor the apparent similarities establish general performance.

[Per-site and optical regime](motion_summary/site_regime.csv) · [Directions](motion_summary/directions.csv) · [Paired gaps with directional disagreements](motion_summary/matched_gap.csv) · [All scenarios](motion_summary/totals.csv)

## Reproduction and evidence

Use the joint directory in this branch and matching numerical libraries (Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, pandas 2.2.3, Matplotlib 3.10.8). Keep assertions enabled. The default mode is the disposable pilot. Use new output folders. Timings exclude the separate score audit and plotting.

```sh
python -m unittest test_motion_runner test_joint_v25 test_close_v24 test_fine_v24 test_full_v24 test_joint_v24
python motion_runner.py motion8 --workers 8
python motion_runner.py motion4 --workers 4
diff -qr motion8 motion4
(cd motion8 && sha256sum -c SHA256SUMS)
python verify_motion_scores.py motion8
python diagnose_motion_fit.py motion8
python plot_motion.py motion8 pilot_tables
```

The [fit and calibration archive](motion_summary/fits.zip) and [compressed per-block decision logs](motion_summary/view_blocks.zip) together contain all files except the redundant joined CSV. To rebuild it, extract both into the same empty directory and use the verified resume path.

```sh
python -m zipfile -e motion_summary/fits.zip restored
python -m zipfile -e motion_summary/view_blocks.zip restored
python motion_runner.py restored --workers 4 --resume
(cd restored && sha256sum -c SHA256SUMS)
```

The .fit and .cal files are gzip JSON. Calibration images are included. Science pixels regenerate from seeds and are bound by hashes. The joined CSV records schedule index, site and translation, fraction, family, nominal gap, injected and fitted distances, optical estimates, scores, all eight decisions and fit/image digests. Empty gains or NaN indicate no proposal. In positive rows use the positional error rule for recoveries. The 100% jittered family still uses a jittered position and the starting optical profile. Only the separate identity check duplicates a sky image exactly.
