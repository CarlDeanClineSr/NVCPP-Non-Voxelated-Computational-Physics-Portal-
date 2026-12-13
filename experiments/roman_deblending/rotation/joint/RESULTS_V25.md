# V2.5 experimental confirmation safeguards

13 December 2026 · Synthetic development only · [Frozen rules](PLAN_V25.md) · [Original diagnostic](RESULTS_V24_CLOSE.md)

**Keep V2.4 as the reference.** The combined V2.5 candidate recovered 670/864 (77.55%), four short of the 674 required. Only south met every directional criterion. The track comparison alone is worth further development. It held recovery at 679/864 (78.59%) and eliminated 11 near-aligned and 13 wrong-profile calls. South still had three unrelated calls and three other directions fell below the recovery floor. None of the eight configurations met every directional limit.

## The comparison

Every row uses the same frozen A–C fit and unchanged V2.4 checks on D and E. Each extra check can only reject an existing call. L requires positive local gain over the fitted single star inside a 1.5 px radius. S also requires gain over the second possible assignment of the fixed-model components. T also requires gain over a rotating secondary that stays behind when the detector shifts. S and T both require strictly more than 10 weighted score units. Only the location check used for scoring recovered sources uses the injected location.

| Checks | Hits | Lost hits | Near-aligned | Unrelated | Wrong profile | Stress hits / 288 | Passing directions | Mean pass |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| base | 679 | 0 | 11 | 4 | 13 | 86 | 4/8 | True |
| L | 675 | 4 | 3 | 3 | 0 | 84 | 3/8 | True |
| S | 674 | 5 | 10 | 2 | 10 | 85 | 1/8 | True |
| T | 679 | 0 | 0 | 4 | 0 | 86 | 4/8 | True |
| LS | 670 | 9 | 3 | 1 | 0 | 83 | 1/8 | False |
| LT | 675 | 4 | 0 | 3 | 0 | 84 | 3/8 | True |
| ST | 674 | 5 | 0 | 2 | 0 | 85 | 1/8 | True |
| LST | 670 | 9 | 0 | 1 | 0 | 83 | 1/8 | False |

The 108 positives comprise 54 sky and 54 mixed scenes. Each control condition reuses the same 108 independent control scenes. Each column except stress has 864 correlated views across eight directions. Persistent calls were zero throughout. Stress and wrong-profile results are diagnostic. Gates require ≥85 hits, ≤5 near-aligned, ≤1 unrelated and zero persistent per direction. Mean gates use unrounded totals and a 78% recovery floor. The 11,280-field study remained closed.

Local support cost four recoveries on fields 40, 42, 65 and 88. Swapping fixed assignments cost five on fields 6 and 22, including four on 22. These losses did not overlap. Track alone rejected two positive calls on field 57 already outside the one-pixel recovery radius (1.72 px). Combined, 11 positive calls were removed, including nine counted recoveries. Eight of the baseline positive calls failed localization.

The last unrelated error under all checks was field 179 south. V2.4 itself missed the all-direction target on this sample. Its earlier eight-direction pass did not replicate. The track-only result is exploratory since the combined rule was designated primary.

## How far can an artifact follow the detector?

| Fraction of the 4 px shift | V2.4 | Track alone | All three | Distinct fields accepted by all three / 108 |
|---|---:|---:|---:|---:|
| 0% | 11 | 0 | 0 | 0 |
| 25% | 123 | 1 | 1 | 1 |
| 50% | 451 | 220 | 163 | 79 |
| 75% | 642 | 631 | 622 | 90 |
| 100% | 674 | 673 | 670 | 90 |

Each row contains 864 views. The near-aligned ghost rotates with 0.3 px jitter in C–E. Only its E translation changes in these variants. Its optics remain those at the center. The 100% case still has jitter and optical differences. At 75% translation, the remaining nominal offset is just one pixel. The extra comparisons offer little protection there. Try additional detector positions and new partially moving artifacts on fresh development fields before considering validation.

## Audit and replay

[Program](joint_v25.py) · [Unit tests](test_joint_v25.py) · [Verifier](verify_v25.py) · [View scores](evidence25/views.csv.xz) · [Directions](evidence25/directions.csv) · [Summary](evidence25/summary.csv) · [Checksums](evidence25/SHA256SUMS)

Two independent executions using eight and five workers produced byte-identical output across 252 sealed field files and the decision CSV. All 1,512 calibration stars completed. There were zero failures in 3,744 retained nonlinear fits and no missing rows among 8,064 views. The verifier regenerated pixels, checked their hashes and compared scores with alternative calculations. No flight data or independent validation records were used.

In the joint directory use Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and pandas 2.2.3. Use fresh output paths and enable assertions. Numerical libraries can affect exact bytes.

```sh
python -m unittest test_joint_v25 test_close_v24 test_fine_v24 test_full_v24 test_joint_v24
python joint_v25.py first25 --workers 8
python joint_v25.py again25 --workers 5
python verify_v25.py first25 again25 replay25
(cd first25 && sha256sum -c ../evidence25/SHA256SUMS)
```

In views.csv the rule columns are calls. Require error ≤1 in addition for sky, mixed and stress hits. Empty scores or NaN indicate no proposal. The field files are gzip JSON containing the calibration images and measurements, frozen models and image hashes. The full archive contains one verified execution. The seed block, source and SHA-256 manifest allow regeneration.
