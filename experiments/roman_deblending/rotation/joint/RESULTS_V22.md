# V2.2 results

[Methods and reproduction](V22.md) · 756 fresh synthetic fields · 3,780 isolated stars · 540 additional aligned replays

| Model | Confirmation | Hits /216 | Gained vs V2 C | Lost vs V2 C | Broad-wing hits /108 | False /540 |
|---|---|---:|---:|---:|---:|---:|
| V2 | C |130|0|0|55|0|
| V2 | C+D |129|0|1|55|0|
| V2.1 | C |133|4|1|54|0|
| V2.1 | C+D |131|4|3|53|0|
| V2.2 | C |134|6|2|55|0|
| V2.2 | C+D |132|6|4|54|0|

Median signed area-equivalent FWHM errors for broad wings fell from +13.132% with V2.1 to +0.106% with V2.2. At exponent 3 they changed from −0.075% to +0.021%. Median recovered exponents were 1.910 and 3.015 for inputs 1.9 and 3. Better calibration did not lift broad-wing C recovery above V2. The four net gains over V2 C occurred in the exponent-3 subgroup in aggregate.

## Temporary C artifact near the V2 prediction

False confirmations per 108 vanished scenes. Same scenes at every displacement. Replays are excluded from the ordinary counts.

| Offset in pixels | V2 C | V2 C+D | V2.1 C | V2.1 C+D | V2.2 C | V2.2 C+D |
|---:|---:|---:|---:|---:|---:|---:|
|0|72|2|72|0|71|0|
|0.5|68|2|68|0|68|0|
|1|71|2|70|0|70|0|
|2|51|2|46|0|43|0|
|4|3|1|1|0|1|0|

D removed all observed aligned errors for both calibrated methods at the cost of two ordinary recoveries each. This test deliberately leaves D clean. Zero observed errors cannot establish zero risk. Differences of one or two hits are insufficient to choose a production winner. Next challenge repeated contamination in C and D and calibration stars with different optics from the target. Keep the independent study closed.
