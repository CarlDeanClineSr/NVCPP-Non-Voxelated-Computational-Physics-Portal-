# Where did the confirmation score come from?

[Field 122](field122.png) · [96 original views](pixel_summary.csv) · [Residual and score arrays](pixels.npz) · [Reproduction script](../maps_close.py)

These synthetic fields were selected because at least one 4 px bilinear replay falsely confirmed a near-aligned artifact. The analysis covers all eight directions of each of the 12 selected fields at their **original separations**. The conclusions are conditional on that selection.

![Exposure E west and east residuals, pixel gains and conditional curves for Field 122](field122.png)

## Field 122

The west shift passed the exposure E test despite a large negative residual near the predicted sky source. The pixels within 1.5 px of that prediction contributed −61.47 to the comparison against the single-star model. The remaining pixels contributed +79.57. The total of +18.10 cleared +10. East failed at −58.79. The fixed-artifact comparison cleared +10 in both directions.

All four falsely accepted directions in this field had negative central contributions. Across the 12 fields, 16 of the 19 falsely accepted views had the same sign pattern. The 1.5 px radius is an exploratory diagnostic chosen after examining the images. These results do not establish an aperture rule for genuine sources.

In the west view, keeping the candidate model's primary and deleting only the rotating source gave a gain of −54.70 for adding the source back. The original single-star model had been fit separately to A–C, so its primary parameters differed. Across the selected false confirmations, 12 of 19 still scored above +10 against the deletion baseline.

Moving just the candidate secondary to the simulated ghost position raised the single-star comparison score in all 19 falsely accepted views. The median distance between the prediction and ghost was 3.72 px. The best sampled point along their line was a median 0.17 px from the ghost. This uses injection truth and cannot serve as a blind confirmation test.

## Interpreting the arrays

Run `python maps_close.py` from the joint directory with NumPy, SciPy and Matplotlib installed. It uses the original [fine sweep evidence](../fine_evidence/) and verifies the frozen A–C hash, regenerated E image hash and both archived E gains. Each row of the CSV corresponds to the same first-axis index in the NPZ. Read the archive with `numpy.load`. Arrays use float32 for compact storage after double-precision comparisons.

- Coordinates have origin at the stamp center. The array index is [y + 13, x + 13] and y increases upward on the plot. The plus sign marks the fitted primary. The diamond is the true simulated artifact. The circle is the sky prediction from the frozen fit.
- Each 27 × 27 residual map is data minus model. The suffixes pred, single, fixed and drop identify the candidate, the two original comparison models and the candidate with only its rotating source removed. q holds the three triangular Moffat shape parameters and β at E.
- For candidate P, null N, image Y and read noise n, gain per pixel is `((Y-N)^2 - (Y-P)^2) / (100 + n^2 + max(N-1000, 0))`. Each comparison has its own null variance. Positive favors P. Sum over the whole stamp for the original E scores. The drop gain uses the same definition with its own variance. These are conditional weighted scores.
- The slice arrays move only the candidate secondary from −0.5 to +1.5 times the vector from the prediction toward the ghost, in steps of 0.02. Positions in slice_px are signed distances in pixels. Index 25 is the original prediction and 75 is the injected ghost. Brightness, optical profile, primary and backgrounds stay frozen. best_slice_px maximizes the single-star comparison along this sampled line.
- surface_single scans the same score over x and y offsets from −6 through +6 px in 0.5 px steps around the prediction. Index [12,12] is the original sky location. These diagnostics never change the archived decisions.
