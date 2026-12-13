# V2.1 paired results

[Design and commands](V21.md) · 1,080 synthetic fields · 4,320 exposures · 5,400 isolated calibration stars

| Rule | Sky /108 | Mixed /108 | Gained vs V2 | Lost vs V2 | False proposals before C | Confirmed false /864 |
|---|---:|---:|---:|---:|---:|---:|
| V2 |68|61|0|0|113|0|
| Calibration |68|61|1|1|109|0|
| Fourth exposure |68|61|0|0|113|0|
| Both |68|61|1|1|109|0|

All arms recovered 129/216 (59.7%). Calibration recovered mixed field 411 and lost mixed field 931. No confirmed call missed the one-pixel requirement. C rejected every false proposal in this sample. D added no vetoes after C. These counts do not establish equivalence or guarantee a zero false-positive rate.

Median area-equivalent width error was −0.09% for matched wings and +13.17% for broader wings. A fixed exponent of 3 can misrepresent a star with exponent 1.9 even when its calibration pixels are independent.

After the primary run, replaying all 108 transient-C cases at 91% of the injected widths produced seven A+B proposals but no C passes. Run python narrow_v21.py v21 for this separate check. These reused fields do not add independent observations.

Keep V2 as the reference. Test a flexible wing profile and deliberately varied alignment between transient and predicted companion before adopting extra exposure requirements. No independent validation or telescope images were used.
