# Why did 12 synthetic controls look like companions?

13 December 2026 · V2.4 development diagnostics · [Parent experiment](RESULTS_V24_FINE.md) · [Field 122 maps](close_maps/README.md) · [Paired checks](close_checks/paired.md)

**V2.4 can give a companion credit for fitting the rest of the image better.** In 16 of the 19 original false confirmations, the pixels within 1.5 pixels of the predicted companion favored a single star. In the surrounding pixels the candidate model gained enough to pass. The same pattern occurred in 270 of 287 false calls under new noise at the original separations. This is evidence of a weakness in what the confirmation score measures.

**Keep V2.4 unchanged and the 11,280-field study closed.** A candidate test for an artifact that rotates but fails to translate eliminated the 19 original near-aligned calls. It cost three genuine recoveries and left westward recovery below the prior floor. The test closely resembles the simulated artifact family and needs new development fields.

## Scope and the two distances

The starting sample is every near-aligned control with at least one false call at a **4 px detector shift** in the bilinear fine run. Ten fields had **3 px initial source separation** and two had 5 px. The prior count of 16 at 3 px and three at 5 px refers to views. All 12 fields contain simulated artifacts. No physical companion is present.

The detector shift stayed at 4 px throughout this investigation. The sweep varied the apparent source separation by changing the offset in all five images while keeping each field's orientation, flux, optical profile, read noise and artifact jitter schedule. The model sees a sky-like source in A and B. The artifact is 0.3 px off the unshifted rotating track in C through E. It fails to follow the detector translation in E.

Each field was selected for a known error. Eight views share the fitted A–C images and D. Repeating the noise keeps the same geometries. The following rates describe these selected controls only. They cannot estimate contamination for an independent population or any telescope.

## All 12 original fields

Flux is the nominal primary signal in electrons. Divide by the ratio to obtain the ghost signal. β is the injected central Moffat wing parameter. Width error is the median absolute fractional error in the estimated E full width at half maximum (FWHM) across directions. The last column uses 32 fresh noise and calibration draws, each with eight views at the original separation.

| ID | Gap px | Roll B | Flux | Ratio | Noise e⁻ | β | Width error | Original false directions | Repeat calls / 256 |
|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|
| 108 | 3 | 10° | 4,000 | 3:1 | 6 | 1.9 | 0.42% | S | 14 |
| 111 | 3 | 10° | 8,000 | 3:1 | 6 | 3.0 | 0.11% | SW | 6 |
| 113 | 3 | 10° | 8,000 | 8:1 | 6 | 1.9 | 0.22% | NW, SW | 24 |
| 114 | 3 | 10° | 4,000 | 8:1 | 6 | 3.0 | 0.06% | S | 5 |
| 116 | 3 | 10° | 4,000 | 12:1 | 6 | 1.9 | 0.48% | S | 1 |
| 121 | 3 | 20° | 8,000 | 3:1 | 6 | 1.9 | 0.79% | W, SW | 70 |
| 122 | 3 | 20° | 4,000 | 3:1 | 6 | 3.0 | 1.01% | W, SW, S, SE | 53 |
| 137 | 3 | 40° | 8,000 | 8:1 | 6 | 1.9 | 1.50% | SE | 60 |
| 138 | 3 | 40° | 4,000 | 8:1 | 6 | 3.0 | 0.20% | SE | 20 |
| 139 | 3 | 40° | 8,000 | 8:1 | 12 | 3.0 | 1.09% | W, SW | 19 |
| 168 | 5 | 40° | 4,000 | 3:1 | 12 | 1.9 | 0.61% | W, S | 15 |
| 178 | 5 | 40° | 4,000 | 12:1 | 6 | 3.0 | 0.12% | SE | 0 |

The contrast range was 3:1 through 12:1. Both wing profiles and both noise levels were represented. Fields 121, 137 and 122 accounted for 183 of 287 repeated errors at original separations. Field 178 had no repeats in 256 views. Field 122 was the worst original case. Field 121 was the most repeatable at its original gap.

## Separation response

![False confirmations by gap and field, original versus resampled noise](close_results/response.png)

| Separation | Original seeds / 96 | Fresh noise / 3,072 | Fresh rate | Reached E after D | With extra track check / 3,072 |
|---:|---:|---:|---:|---:|---:|
| 2.0 px | 18 | 305 | 9.93% | 1,808 | 7 |
| 2.5 px | 2 | 301 | 9.80% | 2,320 | 3 |
| 3.0 px | 20 | 302 | 9.83% | 2,672 | 1 |
| 3.5 px | 11 | 223 | 7.26% | 2,768 | 1 |
| 4.0 px | 5 | 132 | 4.30% | 2,824 | 0 |

The dip at 2.5 px in the first replay disappeared under resampling. The smallest gaps make it harder to propose a source in A–C. Among views reaching E, 305/1,808 (16.9%) passed at 2 px and 132/2,824 (4.7%) passed at 4 px. This helps explain why total false calls look similar at 2–3 px. Individual fields can behave differently. Field 122 declined from 87 to 13 per 256 as the gap widened. Field 137 increased from 13 to 45, peaking at 67 at 2.5 px.

Across the five gaps, the fresh-noise test had 1,263 false calls in 15,360 views. At the original gaps, southwest accounted for 64 of 384 views, east and northeast 16 each. The directions describe this detector and this selection of fields. The asymmetry needs randomized scene orientations before any observing recommendation.

[Per-field counts](close_results/by_field.csv) · [Per-direction counts](close_results/by_direction.csv) · [Gap totals](close_results/by_gap.csv)

## Field 122 in exposure E

The primary had 4,000 electrons and the artifact about 1,333. The original separation was 3 px, compared with a median E FWHM of 3.49 px. The A–C sky fit beat the mixed model by 6.46 BIC units. D beat the single and fixed alternatives by 184.42 and 234.26 weighted score units. The problem arose when E had to distinguish the candidate from a source that failed to translate.

![Field 122 west and east with residuals and score slices](close_maps/field122.png)

For the west shift, pixels within 1.5 px of the candidate contributed **−61.47** against the single model. The rest of the stamp contributed **+79.57**. The sum was **+18.10**, above the +10 cutoff. Removing just the putative sky component while keeping the same primary reversed the result to **−54.70** for adding the companion. The separately fitted single star's center was displaced by 0.36 px from the injected primary. This matters because the whole-image score rewards changes to the bright primary as well as to the faint source.

The fixed comparison also has a labeling ambiguity. At zero detector shift, interchanging two fixed components leaves their image unchanged. Field 122's fit assigned a peak of 56.25 to the component that moves and 230.82 to the component that remains fixed. E moved the fainter component. Testing both assignments rejected west and southwest. South and southeast still passed. Fields 111 and 116 also had the fainter component labeled as primary.

| E direction | vs single | vs fixed | vs swapped fixed | vs unshifted rotating track | False calls in 512 new E draws |
|---|---:|---:|---:|---:|---:|
| W | +18.10 | +1,704.32 | −43.06 | −234.82 | 262 |
| SW | +43.03 | +1,671.04 | −5.15 | −262.15 | 349 |
| S | +56.19 | +1,757.18 | +15.91 | −234.00 | 441 |
| SE | +52.92 | +2,010.86 | +52.93 | −215.41 | 399 |

Positive scores favor the sky candidate. The thresholds are applied separately. Each comparison uses its own variance weights. The first two columns are the original checks. The remaining comparisons are exploratory. The repeat column holds A–D and calibration fixed. All four false directions also passed on the conditional mean E image. Across **all eight** directions in this field, the artifact generated 1,533/4,096 false calls. Removing it from E while retaining the same primary and noise contribution gave 0/4,096.

## Separating optical, geometric and scoring effects

- **Where the light is.** Moving the frozen secondary to the known ghost position improved the score against the single model in every one of the 19 false calls. The median distance from the sky prediction to the ghost was 3.72 px. A sampled line search peaked a median 0.17 px from the ghost. These maps use simulation truth for diagnosis. The [residuals, one-dimensional slices and two-dimensional score surfaces](close_maps/README.md) hold nuisance parameters fixed. They are conditional weighted scores, with no posterior interpretation.
- **Local support.** The exploratory 1.5 px aperture favored the single star for 16/19 original false views, compared with 8/699 genuine recovered views in the parent run. The same sign occurred for 270/287 repeated false views at original gaps and 1,190/1,263 across the five-gap repeat grid. The aperture was chosen during diagnosis. A hard veto would also remove genuine sources.
- **Overlapping wings.** In the 96 original views, the median normalized dot product of the injected primary and ghost images was 0.085 for false calls and 0.221 for rejections. The median local gradient of the primary at the predicted sky position was 41.3 and 41.9 electrons per pixel respectively. Simple overlap or a steep gradient alone does not explain these failures. The initial blend, changes in the fitted primary and the displaced location of the ghost all matter.
- **Calibration.** Six stars occupied x = −16, 0, 16 and y = ±13. The center fit used the two central stars and E used bilinear weights inside that grid. Across the 96 original views, median absolute errors were 0.476% for width, 0.0092 for ellipticity, 5.08° for orientation and 0.0364 for β. Replacing E optics alone by the injected profile left 16/19 false calls. Refitting with true optics throughout left 14/19. A flat-optics simulation with correct profiles yielded 11 calls in 96, including eight of the original 19. Changing the simulated flux pattern also changes realized Poisson noise. On mean E images using true profiles, the regional and flat cases produced six and five calls respectively.
- **Calibration repeatability.** With the original images and A–C fits fixed, changing only E calibration using 32 fresh six-star draws preserved 507 of 608 previously false decisions and added five among 2,464 previously rejected views. All four of 122's false directions persisted on every calibration redraw.
- **Noise.** On the 96 original views, the conditional mean E image produced five false calls. With fresh E noise only, there were 4,693/49,152 with the ghost and 123/49,152 without. These paired tests use independent Poisson components for the primary and ghost and shared background and read noise. All 512 draws per view keep the original A–D evidence frozen. The separate 32-draw experiment regenerates all five exposures and the six star images and refits from scratch.

## What could change in the next engine?

We compared three additional explanations on the original archive. Each requires a weighted gain above 10 in E on top of the existing decision, with no fitted parameter updated using E. The detector-track alternative keeps the translated primary, rotates the secondary by the fitted sky transform, and omits only the detector translation of that secondary. It uses fitted center optics for the ghost. It does not need the injected coordinates.

| Extra E comparison | Genuine hits / 864 | Near-aligned / 864 | Wrong profile / 864 | Unrelated / 864 |
|---|---:|---:|---:|---:|
| Original V2.4 | 699 | 19 | 22 | 3 |
| Same primary without sky component | 692 | 12 | 15 | 3 |
| Other fixed labeling | 694 | 16 | 18 | 3 |
| Rotating track without translation | 696 | 0 | 0 | 3 |

The last comparison reduced near-aligned calls from 1,263 to 12 on the five-gap fresh-noise grid. It targets the generator's geometry directly. Reusing the same fields limits generalization. On the parent positives it lost field 82 north and west and field 90 west. **West fell from 86 to 84/108 (77.78%), below the required 85.** The track check does not qualify under the prior all-direction criterion. It also left unrelated moving artifacts unchanged.

Next, test this alternative with new disposable positives and negatives, randomized orientations and partial ghost translations. Include faint wide pairs resembling 82 and 90. Freeze the original per-direction criteria before scoring. Keep the independent validation dataset sealed.

## Evidence and audit

[Per-view geometry, scores and optical errors](close_first/views.csv) · [All noise repeats](close_reps/checked.csv) · [Paired comparisons](close_checks/paired.md) · [Independent implementation](close_swap/audit.csv) · [Frozen fits and calibration records](close_results/sealed.zip) · [SHA-256 manifest](close_results/SHA256SUMS)

All 96 original views reproduced their original image hashes, D/E scores and decisions. The 480 sweep views include the 80 original views of ten 3 px fields. Two more original 5 px fields supply 16 extra views for 496 unique rows. Two clean runs with eight and four workers reproduced all 75 primary output files byte for byte. All 992 retained fits across measured and injected profiles completed. The paired scripts agreed on swapped and track scores over the full 4,608-view parent subset where a candidate existed.

One of 15,872 retained model fits in the 32-draw experiments reached its 120-evaluation limit. It was the A–C fixed model for field 139, gap 3 px, draw 29, seed 137273929. The pipeline abstained. All eight affected views remain in the denominator. The 32-draw set includes the same 16 extra original views per draw. Filter sweep = 1 for the five-gap grid or original_gap = 1 for the original separations. The primary table uses original = 1. Counts are per view, never independent field counts.

### Reproduction

Use the [parent environment](RESULTS_V24_FINE.md) and Python with assertions enabled. Run the following from the joint directory in a clean checkout. Copy only the analysis programs and parent evidence to a temporary directory so existing outputs remain untouched. The sibling rotation.py provides the shared analytic profile.

```sh
work=$(mktemp -d)
mkdir "$work/joint"
cp ../rotation.py "$work/"
cp close_v24.py maps_close.py compare_close.py swap_close.py audit_close.py repeat_close.py test_close_v24.py plot_close.py fine_v24.py verify_fine.py summarize_fine.py test_fine_v24.py test_full_v24.py test_joint_v24.py compare_v2.py joint_fit.py joint_v2.py joint_v21.py joint_v22.py joint_v23.py joint_v24.py displacement_v24.py calibration_v24.py full_v24.py score_full24.py "$work/joint/"
cp -r fine_evidence "$work/joint/"
cd "$work/joint"
python -m unittest test_close_v24 test_fine_v24 test_full_v24 test_joint_v24
python close_v24.py close_first --workers 8
python close_v24.py close_second --workers 4
diff -qr close_first close_second
python repeat_close.py close_reps --workers 8
python compare_close.py
python swap_close.py
python maps_close.py
python audit_close.py
python plot_close.py
```

The original metadata, separation overrides, seed rules and optical controls are in [close_v24.py](close_v24.py) and [repeat_close.py](repeat_close.py). The archive contains gzip-compressed JSON with 62 paired fit records, 12 calibration records and 384 repeated-draw records. The compact output manifest is relative to the joint directory. Test the archived files there with `sha256sum -c close_results/SHA256SUMS`. No flight data or independent validation data entered the analysis.
