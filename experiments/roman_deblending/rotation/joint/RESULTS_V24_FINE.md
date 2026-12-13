# Joint fitting V2.4 • fine detector displacement

13 December 2026 · Synthetic development data only · [Frozen protocol](PLAN_V24_FINE.md) · [Earlier 1,200-field comparison](RESULTS_V24.md)

**Test 4.00 pixels with bilinear calibration again on fresh development fields. Keep the 11,280-field independent study closed.** Both methods first met the direction-averaged limits at 3.75 px. Only bilinear calibration at 4.00 px met them separately in all eight directions. South and southwest had five near-aligned false calls each, exactly at the cap.

The experiment brackets the first observed average crossing between 3.50 and 3.75 px for this sample. A larger displacement sharply reduced confusion while mean companion recovery stayed between 80.44% and 81.48% throughout the sweep. No average recovery failure occurred in this range. These measurements have no direct angular or flight-instrument interpretation.

![Recovery and both false-confirmation rates over the nine shifts](fine_evidence/transition.png)

## How to read the counts

[The limits were recorded before generation](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/commit/e2819960b317954f6328924b2df83cad44a7a6b1). We allowed at most five near-aligned and one unrelated false confirmation per 108 controls and required at least 78% recovery. Each row averages the eight directions equally. Fractional counts are means per 108. Across 864 correlated views the limits correspond to 40 near-aligned calls, eight unrelated calls and at least 674 recoveries. Each individual direction needs 85 recoveries out of 108.

The false-only and combined criteria first passed together at 3.75 px and remained satisfied at 4.00 px. The worst column gives the largest near-aligned count in any direction. The directions column counts directions satisfying all three limits. Wrong-profile artifacts and stress fields are diagnostic only.


### V2.4-B • nearest two stars

| Shift (px) | Recovery | Near-aligned | Worst | Unrelated | Wrong profile | Directions | Mean pass |
|---:|---:|---:|---:|---:|---:|---:|:---:|
| 2.00 | 81.48% | 57.250 | 62 | 0.375 | 50.125 | 0/8 | No |
| 2.25 | 81.02% | 44.625 | 51 | 0.250 | 37.500 | 0/8 | No |
| 2.50 | 81.02% | 33.875 | 39 | 0.250 | 26.250 | 0/8 | No |
| 2.75 | 80.79% | 22.875 | 30 | 0.375 | 18.625 | 0/8 | No |
| 3.00 | 80.56% | 14.250 | 27 | 0.250 | 12.750 | 0/8 | No |
| 3.25 | 80.44% | 8.625 | 14 | 0.375 | 7.625 | 1/8 | No |
| 3.50 | 81.02% | 5.500 | 11 | 0.250 | 5.875 | 5/8 | No |
| 3.75 | 80.90% | 3.750 | 8 | 0.250 | 3.375 | 6/8 | Yes |
| 4.00 | 80.79% | 2.375 | 6 | 0.375 | 2.875 | 7/8 | Yes |

### V2.4-C • bilinear interpolation

| Shift (px) | Recovery | Near-aligned | Worst | Unrelated | Wrong profile | Directions | Mean pass |
|---:|---:|---:|---:|---:|---:|---:|:---:|
| 2.00 | 81.25% | 57.375 | 63 | 0.250 | 50.375 | 0/8 | No |
| 2.25 | 80.90% | 44.500 | 51 | 0.250 | 37.000 | 0/8 | No |
| 2.50 | 81.02% | 33.250 | 38 | 0.250 | 25.875 | 0/8 | No |
| 2.75 | 80.79% | 22.875 | 30 | 0.375 | 18.500 | 0/8 | No |
| 3.00 | 80.44% | 14.250 | 26 | 0.250 | 12.875 | 0/8 | No |
| 3.25 | 80.56% | 8.875 | 15 | 0.375 | 7.750 | 1/8 | No |
| 3.50 | 81.02% | 5.750 | 11 | 0.250 | 5.625 | 4/8 | No |
| 3.75 | 80.90% | 3.250 | 7 | 0.250 | 3.500 | 6/8 | Yes |
| 4.00 | 80.90% | 2.375 | 5 | 0.375 | 2.750 | 8/8 | Yes |

## Why the direction check changes the choice

| Shift and method | E | NE | N | NW | W | SW | S | SE |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 3.75 px nearest two | 1 | 0 | 1 | 4 | 4 | **8** | **7** | 5 |
| 3.75 px bilinear | 0 | 0 | 0 | 4 | 5 | **7** | **7** | 3 |
| 4.00 px nearest two | 0 | 0 | 0 | 2 | 2 | 5 | **6** | 4 |
| 4.00 px bilinear | 0 | 0 | 0 | 1 | 4 | 5 | 5 | 4 |

These are near-aligned false calls per 108. Bold counts exceed five. At 4.00 px the two calibrations produced the same total of 19 calls, distributed differently. The one-call excess toward the south with nearest-two calibration determined the difference in pass status. This small difference needs replication.

With bilinear calibration at 4.00 px, 699 of 864 positive views passed, including 342/432 sky-only and 357/432 overlapping cases. Individual directions recovered 86–89 of 108. Unrelated artifacts produced three calls on two fields, with at most one per direction. Persistent artifacts produced zero calls throughout the grid. None reached the proposal stage, so E cannot take credit for their rejection. The wrong-profile control still produced seven calls toward the southwest. Only 66/288 stress views passed (22.9%).

**Where the errors remain.** The 19 near-aligned calls occurred on 12 distinct fields. Of 288 views per separation, there were 16 false calls at 3 px, three at 5 px and zero at 8 px. Here separation is the initial offset of the apparent companion from the primary. The detector shift was 4 px in all three groups. Four calls came from control 122 alone. Concentration by separation is exploratory. Repeat with new field orientations and noise, emphasizing close pairs and testing all eight directions again.

## Optical calibration and normalized displacement

At 4.00 px, the following medians give each base field and direction one entry. Width error is relative to the true area-equivalent FWHM. Orientation errors wrap at 180 degrees. The last two columns are median formal standard deviations propagated from the six fitted calibration stars.

| Method | Absolute width error | Absolute ellipticity error | Absolute angle error | Absolute β error | Width SD (px) | Angle SD |
|---|---:|---:|---:|---:|---:|---:|
| Nearest two | 0.848% | 0.01738 | 7.22° | 0.05635 | 0.0208 | 1.32° |
| Bilinear | 0.551% | 0.01145 | 5.84° | 0.02684 | 0.0185 | 1.22° |

Bilinear median absolute width error was 0.515% at 2 px and 0.551% at 4 px. Nearest-two error rose from 0.593% to 0.848%. Fit covariance describes measurement noise. Spatial model error can be larger, particularly for orientation. Nearly circular profiles also make angles less informative. Per-direction errors and all four propagated SDs are in [optics.csv](fine_evidence/optics.csv). In the raw logs, width is a signed fraction and width_sd is in pixels.

Define Q as the translation divided by the estimated FWHM at E. Bilinear median Q was 1.26 at 3.75 px and 1.34 at 4 px. In a [six-fold comparison holding out whole fields](fine_evidence/Q.md), Q predicted near-aligned calls somewhat better than pixels alone (Brier score 0.123746 versus 0.129795, lower is better). Recovery showed no corresponding benefit (0.159585 versus 0.159481). [Rates by Q bin](fine_evidence/q_bins.csv) describe a changing mix of fields. A universal Q threshold remains unestablished.

## Uncertainty and decision

Using 10,000 bootstrap resamples of whole fields, the bilinear mean near-aligned count had a 95% percentile interval of 1.625–5.25 at 3.75 px and 1.125–4.00 at 4 px. At 4 px, the unrelated count interval was 0–1 and recovery was 73.61–87.62%. These are pointwise estimates for the field mix. They make no simultaneous guarantee across settings or individual directions. The empirical gates were set on observed means. The recovery interval still extends below 78%.

The [previous regional run](RESULTS_V24.md) measured 78.94% recovery at 4 px with bilinear interpolation on 216 positives. This sweep used 108 new positives and a 78% development floor. Keep the earlier 80% comparison separate. The exact-motion mimic was excluded from this sweep. A signal that translates with the sky remains a separate ambiguity.

## Inventory and audit

- The 252 disposable fields comprise 54 isolated companions, 54 companions initially overlapping a fixed artifact, 108 controls and 36 difficult companions. Seeds ran from 137240000 through 137240251. No independent validation schedule, data or flight products were used.
- Each field had six calibration stars. The 108 controls each received four paired artifact variants, preserving 108 fields per condition. Repeated views share signal, fits and noise streams. The 1,260 nominal A–E images and 18,144 nominal field-shift combinations expand to 576 scene conditions, 41,472 E replays and 82,944 method decisions.
- A+B initialized the A+B+C fit. Both methods coincide at the center. The frozen fit had to beat the single and fixed alternatives separately in both D and E by more than 10 in weighted residual improvement. Recovery also required position error at A of at most one pixel. Both methods used identical E images.
- All 1,512 star fits completed. Zero of 3,744 retained model fits failed. There were zero missing rows. Two clean executions with eight and five workers reproduced 1,009 files byte for byte. The verifier regenerated images, checked hashes and reconstructed the two confirmation scores per exposure for proposed candidates. It checked abstentions and every recorded decision.
- The [raw file manifest](fine_evidence/SHA256SUMS) covers decisions.csv and four compressed JSON records per field. These are the calibration measurements and grid (.cal), initialization (.ab), frozen fit (.abc) and decision log (.log). Raw science cutouts regenerate from seeds. The uncompressed decision table SHA-256 is `8f52e1ce65325ca0dc458e15f5b82d76cdb349cede0fa48c4f7184c75f0be6a9`.

## Records and reproduction

[All decisions, XZ](fine_evidence/decisions.csv.xz) · [Frozen fits, ZIP](fine_evidence/fits.zip) · [Fitted stars and covariance, JSONL/XZ](fine_evidence/stars.jsonl.xz) · [Summary](fine_evidence/summary.csv) · [Directions](fine_evidence/directions.csv) · [Intervals](fine_evidence/intervals.csv)

The compact star table omits observed calibration pixels. The full evidence archive retains them. The fits ZIP contains the original gzip-compressed JSON files. To read the decision table directly use pandas.read_csv with the .xz path. The local method label means nearest two. The independent control label means randomly placed moving artifacts.

Run from the experiment's joint directory in a clean environment. The recorded versions were Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0, pandas 2.2.3 and Matplotlib 3.10.8. Use matching numerical libraries for byte comparisons.

```sh
python -m unittest test_fine_v24 test_full_v24 test_joint_v24
python fine_v24.py fine_first --workers 8
python fine_v24.py fine_again --workers 5
python verify_fine.py fine_first fine_again
python summarize_fine.py fine_first
python fine_q.py fine_first
python plot_fine.py fine_first
python export_fine.py fine_first fine_export
(cd fine_first && sha256sum -c ../fine_evidence/SHA256SUMS)
```
