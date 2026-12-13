# NVCPP | Independent synthetic deblending validation

The hybrid found 1,098 more injected stars than the centroid control across 
300 fresh fields. Two isolated stars also produced false companions. Keep
the centroid control and investigate peak reliability before interpreting companions.

[Open the standalone experiment in Colab](https://colab.research.google.com/github/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/blob/roman/deblending-holdout-v1/experiments/roman_deblending/Validation.ipynb)

Run all cells. The final panel shows the two single-star failures. Alternatively
run `python validate.py` with NumPy 2.3.5 and SciPy 1.17.0 in a fresh directory.
The script writes holdout.csv in the working directory and replaces it on rerun.
The notebook also needs Matplotlib. No archive connection required.

## Design
[Protocol frozen before evaluation](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/commit/3cf29f4025289654a0a06c51b7b85e46e8af397e).
Independent seeds, same V1 methods and simulation author. No external replication.
Fresh fields use the original Gaussian model with 10 masked cosmic rays.
Shifted fields use elliptical Moffat profiles, variable widths, photon noise
and Gaussian read noise. Several properties change together. The single and
blank tests use this second model. All inputs are synthetic. No flight data.
Each group has 300 fields. Each crowded field has 24 sources.
All three methods share a five-sigma threshold and a two-pixel island minimum.
Only the scoring stage receives true positions. Assignment maximizes one-to-one
matches within 1.5 pixels then minimizes distance. A separate sparse matching
algorithm checked the count for every trial. Extra means unmatched, including
position errors. RMS measures matched sources only. No flux estimates are tested.

## Results
| Field | Method | Matched / injected | Extra | RMS pixels |
|---|---|---:|---:|---:|
| Fresh | Centroid | 5850 / 7200 | 418 | 0.2412 |
| Fresh | Peaks | 6948 / 7200 | 1 | 0.4199 |
| Fresh | Hybrid | 6948 / 7200 | 1 | 0.2276 |
| Shifted | Centroid | 5468 / 7200 | 470 | 0.2772 |
| Shifted | Peaks | 6713 / 7200 | 69 | 0.4834 |
| Shifted | Hybrid | 6712 / 7200 | 70 | 0.2906 |

Primary hybrid recall advantage was 15.25 percentage points (95% interval
14.21 to 16.33). Shifted advantage was 17.28 points (16.08 to 18.46).
Intervals use 10,000 paired whole-field bootstrap samples. They describe
simulation variability only. Hybrid loses some positional precision relative
to the centroid on the shifted matched samples. Matched populations differ.

All methods recovered 293 of 300 isolated stars. Peaks and hybrid each added
one spurious companion on seeds 730127 and 730227. Both peaks were inside
one connected region in each case. No blank frame produced detections.
These examples can now guide development. Reserve fresh seeds for future tests.

Reference holdout.csv SHA-256
`1d115d592d9e90f590260a54e283f37970363f347d1f3aac29b7f89a599f840c`.
Floating-point serialization can vary by environment.
