# V2.5 partial-motion artifact tests

13 December 2026 • Planned development experiment • No new images or decisions generated

[Parent results](RESULTS_V25.md) · [Block schedule](motion_schedule.csv) · [Geometry preflight](plan_motion.py)

## Question and prior evidence

When a false source rotates with the scene, how much of a detector shift can it follow before the track comparison loses its ability to reject it? On the previous 4 px challenge the track check alone (T) accepted 1, 220 and 631 of 864 correlated control views at 25%, 50% and 75% translation. It retained 679 positive recoveries. Only four directions met every limit. These observations motivate the grid. They do not establish a continuous threshold.

**Primary comparison** — unchanged V2.4 versus V2.5 T at 4 px, center site, regional optics, jittered ghosts. Report all eight rules and every condition even if the primary test fails. The combined rule LST and individual L and S checks remain comparators. This is an evaluation of frozen rules. Do not tune thresholds or select the best direction on these fields.

| Translation followed | Ghost shift | Nominal distance from sky prediction before jitter |
|---:|---:|---:|
| 0% reference | 0 px | 4 px |
| 25% | 1 px | 3 px |
| 37.5% | 1.5 px | 2.5 px |
| 50% | 2 px | 2 px |
| 62.5% | 2.5 px | 1.5 px |
| 75% | 3 px | 1 px |
| 100% reference | 4 px | 0 px |

A second arm repeats jittered controls at 2 px with 0%, 25% and 50% translation. Compare these to 4 px at 50%, 62.5% and 75% respectively. These pairs leave identical nominal gaps of 2, 1.5 and 1 px. This tests whether gap predicts errors across shifts. The 2 px arm is diagnostic and has no separate positive cohort.

## Fields, calibration and motion

Use the 108 V2.5 geometry cells with new development seeds 150260000–150260107 for positives (54 sky and 54 mixed using the prior bit-count parity rule) and 150260108–150260215 for controls. Keep geometry, randomized position angle and subpixel center tied to ID across replays. Use the prior seed and stream conventions for science noise, calibration and jitter. Views sharing a seed are paired. The independent 11,280-field study stays sealed. No validation schedule or flight products are inputs.

- Place A–D at detector coordinates (0,0), (6,4), (11,0) and (11,8) in separate runs. These sample the center, mid-field, near-edge and near-corner of the **calibration grid**. The last two leave room for the shift and ±0.4 px centering. They do not represent physical detector boundaries. Test all eight compass directions at each site.
- Use the existing six calibration sites and V2.5 Moffat field formula with spatial multiplier 0, 1 or 1.45 for flat, regional and steep optics. Keep the six-star catalog paired across sites for a given field and regime. Keep median-star A+B initialization. Use bilinear calibration at the nominal starting site for A–C and D and at site plus shift for E. At center this must reproduce the existing local estimate. Never extrapolate or substitute injected optics in the fit.
- Keep a local image coordinate frame centered on the nominal start site, with the absolute site used for the optical model. Translate only by the actual shift vector Δ in E. Do not count the starting site twice. Use the parent cutout, noise and roll conventions (0°, cell angle, −30°, +90°, −90°). Seal A–C fits before D or E. Score D once per frozen case. Use the same E pixels for every rule.
- Let c denote the local primary before translation and r the initial secondary offset. Sky follows c + R(θ)r + Δ. Motion artifacts follow c + R(α θ)r + fΔ + jitter in C–E, with Δ zero until E. Here the rotation factor α is one except in the partial-roll family. A and B follow the apparent sky position. Use the same 0.3 px jitter vectors across fractions and shifts. Record both injected and fitted position discrepancies. The simple gap formula applies before jitter with full rotation.

| Family | C–E intervention relative to the starting-site optical profile and nominal secondary flux |
|---|---|
| Jittered translation | Full rotation and nominal flux and shape |
| Elongated | Multiply major FWHM by 1.4 and divide minor FWHM by 1.4, preserving orientation |
| Faint wide | Half flux, both widths ×1.2 |
| Bright narrow | 1.5× flux, both widths ×0.8 |
| Partial roll | Rotate by 75% of each C–E roll, nominal flux and shape |

Normalize each profile to unit integrated flux before scaling. The two coupled flux and width challenges cannot separate those effects. Retain the original unrelated and persistent controls separately. A 100% translating ghost still has jitter and starting-site optics. For an exact identity check, relabel the same sky-only image bytes as a perfect mimic and require identical decisions. Never count such aliases as new views.

## Decisions fixed before execution

Use the [V2.5 implementation](joint_v25.py) and [thresholds](PLAN_V25.md) unchanged. For each method, site and regime require all eight directions to pass separately and the unrounded averages to pass. Keep abstentions and failures in the denominator.

| Endpoint | Per direction | Eight directions combined |
|---|---:|---:|
| Recovered within 1 px at A | ≥85/108 | ≥674/864 |
| Near-aligned, 0% jittered reference | ≤5/108 | ≤40/864 |
| Unrelated | ≤1/108 | ≤8/864 |
| Persistent | 0 | 0 |

For each family and fraction separately apply the same five-per-108 budget to that challenge. Report both false-only and joint results. Full joint acceptance additionally requires all reference endpoints above. If reference recovery already fails, report no jointly eligible setting even when artifact rejection succeeds. Keep 100% diagnostic. Report the highest consecutive tested fraction passing from zero, the first failing fraction and any reversals. A crossing is a bracket between tested points. Do not infer an exact fraction, an instrument requirement or a fundamental information limit.

Report paired gains and losses, unique affected IDs, D survivors, E rejection conditional on reaching E, and false calls per 108. Include directional heat maps, error curves and 10,000 paired whole-ID bootstrap draws with seed 150265000, resampling positives and controls separately. Preserve repeated views within each ID. Show pointwise 95% intervals and subgroup counts by separation, contrast, noise, measured FWHM and normalized gap. Compare the matched-gap pairs directly. Do not pool families to obtain a pass.

## Execution and audit

1. Build a separate runner. The current simulator only allows three interior fractions and centers its calibration. Changing only the fraction list would miss the spatial test. Check rotation signs, profile normalization, interpolation, track scoring, identity aliases and frozen-fit integrity. Use disposable pilot seeds 150269000–150269011 outside the scheduled blocks. Measure runtime and storage before scaling up.
2. Run the primary center/regional slice first for engineering verification. Then complete all sites and regimes under the same rules. Cache identical A–D cases. Checkpoint by site, regime and field ID. Stop for missing records, invalid calibration, failed hashes or changed fit bytes. Log every numerical failure and require the retained failure rate below 0.5%.
3. Preserve sealed fits, calibration measurements, image hashes, scores and decisions. Replay in a clean directory with different worker count and compare hashes. Publish development results and direction tables separately. No automatic promotion to validation.

The primary grid has 4 sites × 3 regimes × 8 directions × (5 families × 7 fractions + 3 reference groups) × 108 = **393,984 views**. The second arm adds 31,104 for **425,088 views**, or 3,400,704 rule decisions on 216 independent base fields. Pilot, aliases and reproducibility repeats are excluded.

Run `python plan_motion.py new_schedule.csv` and compare to the committed CSV. The generator refuses to overwrite an existing file. Preflight checks 3,936 unique blocks, seed assignments, direction, distance, residual gap, calibration bounds and total counts. This checks schedule geometry only. The CSV SHA-256 is `06ee6d29082b4b01c9eef47275939b7549e00b77f54a373aa57c64a7ebb1c31f`.
