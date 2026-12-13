# Why the V2.6 pilot changed four track decisions

[Original pilot](RESULTS_V26_PILOT.md) · [Model fits](pair26/fits.csv) · [Changed views and interventions](pair26/changed.csv)

**The fixed-artifact alternative exchanged component labels.** The multiple-start search returned nearly the same two light peaks in reverse order. This changed which peak followed the detector displacement in E. The apparent sensitivity improvement depends on that arbitrary ordering.

## Reconstruction

The audit checked the pinned pilot manifest and hashes of the input, score, pixel and fit records. It extracted all 936 A–C model attempts across two fields, nine optical nodes, 13 starts and four hypotheses. All 234 fixed trials converged. At the central profile four of 13 starts reversed the brighter and fainter components in each field. The winning fixed starts were 10 (6 px at 180°) for 00 and 6 (3 px at 300°) for 15. Their BIC advantages over the original fixed fits were 0.00000455 and 0.00000062. Such small differences cannot establish component identity.

The sky model won in all four arms. Its A position changed 0.000295 px in 00 and 0.000079 px in 15. Sky peak amplitudes changed from 66.164 to 66.170 and 52.444 to 52.443. All central fits share the measured PSF within each field. There is no free secondary elongation. Optical averaging changed model scores but no decisions. In 15 the simulated contaminant is elongated by construction.

| Field | Original fixed model moving / stationary peak | Multiple starts moving / stationary peak |
|---|---:|---:|
| 00, genuine sky | 184.32 / 55.90 | 55.89 / 184.33 |
| 15, elongated artifact | 681.46 / 48.29 | 48.28 / 681.47 |

Through D, swapping positions and amplitudes together leaves the fixed prediction unchanged. D gains against fixed stayed near 215.27 and 118.74. In E only the designated primary follows the 4 px displacement. Leaving the dominant star behind makes the alternative a poor prediction, inflating the sky model's advantage. In 15, northwest at 50%, fixed residual RMS grew from 12.52 to 70.35 counts while sky RMS stayed near 12.46.

![D and E residuals with original, reversed and restored assignments](pair26/residuals.png)

## Changed confirmation scores

All five rows passed the E single-star gain threshold. Gains against fixed and track must exceed 10. The assignment check also requires the exchanged fixed model gain to exceed 10. Local support must exceed zero where enabled. Values below use V2.6-A except the original fixed gain.

| Field and E view | Original fixed | New fixed | Exchanged fixed | Track | Local | Additional track call |
|---|---:|---:|---:|---:|---:|---|
| 00 NE | 5.67 | 1473.77 | 5.68 | 253.72 | 71.73 | Genuine |
| 15 NW 37.5% | 0.40 | 13681.72 | 0.39 | −3.96 | −4.78 | No |
| 15 NW 50% | 4.50 | 13755.48 | 4.48 | 64.72 | 20.30 | False |
| 15 NW 62.5% | 7.61 | 13819.85 | 7.59 | 110.60 | 46.29 | False |
| 15 W 62.5% | −14.87 | 14152.41 | −14.88 | 40.02 | −16.83 | False |

The baseline gained five calls. The track veto removed the northwest 37.5% case. Local support alone would also veto west 62.5%. Requiring both assignments removed all five extra baseline calls.

## Intervention and decision

Replaying all 64 views reproduced the archived scores for all four arms. Flipping only V2.5 fixed labels reproduced the multiple-start decisions across all eight rules. Restoring only those labels in A restored V2.5 decisions. Substituting the new fixed model alone reproduced the changes. Separately substituting the sky, single or mixed model left original decisions intact. No thresholds were changed.

Keep the search experimental. Require label-invariant fixed-model scoring, already available through S, and add a regression test that exchanging labels leaves decisions invariant. Test whether independent primary-position information can resolve ambiguity on fresh development fields before scaling. The present scores provide no basis for exempting 00. Two selected pilot fields cannot estimate general performance.

Run with the pilot evidence extracted into pilot26a. Use a fresh destination.

```sh
python diagnose_pair26.py pilot26a pair_new
python plot_pair26.py pair_new
```

The scripts export all attempts, scores and raw residual arrays. Only synthetic pilot evidence was used. No full grid or independent validation data was opened.
