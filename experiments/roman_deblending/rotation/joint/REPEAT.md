# Does the error persist when only C noise changes?

Exploratory follow-up on selected errors only. Fixed A+B fits, identical underlying C scene, 1,000 fresh realizations of C shot and read noise per row. Original C pixels and gains were checked first. No thresholds were changed. These are repeated measurements of a handful of scenes, not independent new fields.

Include every V2 control call, every V2 confirmation more than one pixel off target and every V1 hit lost by V2. Expected gains use the noiseless mean of C. With frozen templates and weights each gain is linear in the observed pixels plus a constant. The last column counts confirmations regardless of localization.

| Field | Mode | Truth | Expected gain vs single | Expected gain vs fixed | Passed both / 1,000 |
|---|---|---|---:|---:|---:|
| 269 | free | vanished | -5.12 | -2.95 | 171 |
| 312 | free | transient_B | -6.27 | -2.29 | 77 |
| 447 | free | transient_B | -8.02 | -4.06 | 51 |
| 502 | narrow | transient_C | 83.81 | 44.00 | 994 |
| 603 | free | sky | 12.82 | 15.34 | 539 |
| 1032 | narrow | transient_B | 23.81 | 4.29 | 376 |
| 1197 | narrow | sky | 18.21 | 13.21 | 624 |
| 1251 | narrow | sky | 54.93 | 44.97 | 949 |
| 1253 | narrow | single | 13.10 | -12.50 | 73 |

Field 502 (narrow), removing the C-only transient while keeping the predicted template frozen. Expected gains become -4.34 against single and -12.04 against fixed. Both checks pass in 26/1,000 fresh C noise draws.
