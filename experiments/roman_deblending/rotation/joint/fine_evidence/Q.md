# Does normalizing detector motion improve prediction?

Q is the detector translation in pixels divided by the estimated area-equivalent full width at half maximum at E. The injected Q column uses simulation truth as a diagnostic.

Lower Brier scores indicate smaller mean squared probability errors. The difference is the estimated-Q score minus the pixel score. Negative values favor Q.

| Outcome | Calibration | Fields | Constant | Pixels | Estimated Q | Injected Q | Difference |
|---|---|---:|---:|---:|---:|---:|---:|
| Recovery | local | 108 | 0.159339 | 0.159342 | 0.159460 | 0.159453 | +0.000118 |
| Recovery | bilinear | 108 | 0.159475 | 0.159481 | 0.159585 | 0.159578 | +0.000104 |
| Near-aligned false call | local | 108 | 0.159625 | 0.130112 | 0.124181 | 0.124126 | -0.005931 |
| Near-aligned false call | bilinear | 108 | 0.159230 | 0.129795 | 0.123746 | 0.123726 | -0.006050 |

## Reading the comparison

Six deterministic folds hold out entire field IDs, including all 72 replays per field. The two calibration methods use the same partition for a given outcome. A constant model predicts the training event rate. Each single-predictor logistic model uses training-set standardization and a ridge penalty of 0.0001 on both coefficients in the mean-loss objective. Scores average over replays within a field and then over fields.

The accompanying q_bins.csv groups estimated Q into intervals of 0.1. The mean field rate gives each represented field equal weight within its bin. The mix of fields varies between bins and individual fields can appear in multiple bins.

This exploratory comparison asks whether one scalar predicts outcomes on unseen development fields. The models do not condition on roll, brightness or direction. Small score differences can be unstable and the rankings cannot establish a universal threshold. Acceptance is evaluated on the preselected pixel grid.
