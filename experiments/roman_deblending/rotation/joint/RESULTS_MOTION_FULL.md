# When does a moving artifact pass the companion check?

V2.5 full partial-motion development experiment · 13 December 2026 · synthetic images only

**Keep V2.4 as the comparison baseline and continue development.** In the prespecified center and regional-optics test, the V2.5 track check removed 105 of 106 false confirmations when jittered artifacts followed a quarter of the detector shift. At three quarters it removed only 7 of 647. Recovery was below the required minimum even before the track check. No rule passed all reference requirements in that primary setting. The 11,280-field independent study remains closed.

[Protocol](PLAN_PARTIAL_MOTION.md) · [Replay rules fixed before launch](FAILURE_REPLAY_V25.md) · [Evidence and reproduction](full_summary/REPRODUCE.md) · [All analysis tables](full_summary/tables.zip) · [Field-level uncertainty](full_summary/PRIMARY.md)

![Comparison of jittered false calls, five artifact families, directional limits and matched nominal gaps](full_summary/motion_full.png)

## The primary test

The same 108 control IDs contributed eight directions per fraction. The 108 positive IDs were separate. All 864 views stay in each denominator. A positive recovery needs a confirmed call within 1 px of the source in A. Each artifact confirmation is false by construction. Repeated views of an ID share information. These rates apply to the synthetic challenge and cannot be interpreted as false-alarm frequencies on telescope images.

| Fraction of 4 px followed | V2.4 false calls | V2.5 track false calls | Distinct control IDs called by track | Directions within 5 per 108, track |
|---:|---:|---:|---:|---:|
| 0% | 18 | 0 | 0 | 8/8 |
| 25% | 106 | 1 | 1 | 8/8 |
| 37.5% | 252 | 29 | 21 | 6/8 |
| 50% | 445 | 226 | 82 | 0/8 |
| 62.5% | 575 | 507 | 88 | 0/8 |
| 75% | 647 | 640 | 89 | 0/8 |
| 100% | 686 | 684 | 89 | Diagnostic |

**The false-call limit first failed between the tested 25% and 37.5% points.** At 37.5% the total of 29 is within the combined limit of 40, but west had 9 and southwest had 7. Neither direction can be averaged away. The 29 calls came from 21 distinct fields. Of 864 scheduled views, 120 had no proposal, 32 failed D and 712 reached E. Of those reaching E, 683 were rejected and 29 confirmed. This is a bracket on artifact rejection alone. None of the fractions passed the joint criteria at the primary site.

The 100% translation case retains 0.3 px jitter and starting-site optics. A separate identity check relabeled 5,184 sky-only views with exactly the same pixels. Each produced identical decisions and contributed no extra views.

## Why the recovery requirement failed

| Rule | Recovered /864 | Unrelated false | Persistent false | Jitter at 0% | Directions passing reference limits |
|---|---:|---:|---:|---:|---:|
| V2.4 | 662 | 8 | 0 | 18 | 1 |
| Local support (L) | 658 | 2 | 0 | 1 | 1 |
| Swapped components (S) | 659 | 8 | 0 | 12 | 1 |
| Detector track (T) | 659 | 4 | 0 | 0 | 1 |
| LS | 655 | 2 | 0 | 1 | 0 |
| LT | 655 | 1 | 0 | 0 | 0 |
| ST | 656 | 4 | 0 | 0 | 0 |
| LST | 652 | 1 | 0 | 0 | 0 |

The minimum was 674/864 combined and 85/108 in each direction. The other directional ceilings were five jittered false calls at 0%, one unrelated false call and zero persistent calls. Of the positive views, 88 were uncertain and 32 explicitly favored no companion, accounting for all 120 missing proposals. Another 48 failed D and 34 failed the two E gains, leaving 662 V2.4 recoveries. The additional track check vetoed three views from three IDs, leaving 659/864 (76.27%). All eight rules are vetoes or the baseline, so none can recover a missed baseline candidate.

In 10,000 bootstrap draws resampling whole IDs, the estimated recovery change for T versus baseline was −0.35 percentage points (pointwise 95% interval −0.81 to 0.00). The change in jittered false calls at 37.5% was −25.81 points (−31.25 to −20.72). These intervals reflect the sampled synthetic fields. They do not replace the frozen count thresholds.

## What generalizes within this grid?

For T, all 12 combinations of site and optical gradient met the jittered false-call budget in every direction at 25%, three at 37.5% and none at 50%. Only the mid-field site with steep gradients passed all four reference endpoints in every direction for T (692 recoveries, 4 unrelated calls, zero persistent or 0% jitter calls). L and LT also passed the reference endpoints there. This secondary setting cannot substitute for the primary one. See [site checks](full_summary/site_checks.csv) and [all reference directions](full_summary/reference_directions.csv).

| Artifact family under T | False at 25% | At 37.5% | At 50% | Highest consecutive center/regional fraction within the directional false-call budget |
|---|---:|---:|---:|---:|
| Jittered | 1 | 29 | 226 | 25% |
| Elongated | 1 | 29 | 201 | 25% |
| Faint and wide | 1 | 7 | 34 | 37.5% |
| Bright and narrow | 1 | 23 | 316 | 37.5% |
| Partial roll | 46 | 71 | 113 | 0% |

Partial roll already failed at 25% in every site and regime. The partial-roll injection rotates by 75% of each roll in C–E, changing the A–C evidence as well as E. Flux and width change together in the faint-wide and bright-narrow families. These tests cannot attribute the differences to one optical parameter alone.

## Equal remaining distances produce different outcomes

The 2 px diagnostic arm reused the 108 control IDs and jitter vectors. It has no positive cohort. At equal nominal distance from the translated sky prediction, the track check gave the following counts per 864 views.

| Gap before jitter | Fraction at 2 px / 4 px | Calls at 2 px / 4 px | Paired difference, 4 minus 2 px (percentage points, 95% interval) |
|---|---|---|---|
| 2 px | 0% / 50% | 3 / 226 | +25.81 [22.22, 29.51] |
| 1.5 px | 25% / 62.5% | 22 / 507 | +56.13 [49.31, 62.73] |
| 1 px | 50% / 75% | 251 / 640 | +45.02 [40.16, 49.66] |

T compares the translated sky prediction against a rotating source with zero translation. Holding the distance to the sky prediction fixed changes the distance to that competing track. The remaining gap alone therefore does not predict the observed counts. At equal 25% imitation the two shifts also differed, with 22 versus 1 calls. The optics at E, detector position and pixel noise can change with shift. No single causal variable is isolated here.

## What the failure replay changed

The [pre-run procedure](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/commit/3a0da903d4dbedb10746d92f099b2f3fd99caf87) preserves the original outcomes and permits a single secondary fit at up to 480 evaluations. Every scheduled view stays in the denominator. A failed fit, uncertain decision or explicit no receives no credit for rejecting an artifact in D or E. For example, none of the 864 primary persistent controls reached D. There were 664 explicit no decisions and 200 uncertain views. Zero false calls in this group therefore tells us nothing about the downstream track veto.

| Trigger | Views replayed |
|---|---:|
| Converged but uncertain | 34,768 |
| Explicit no companion | 35,520 |
| Failed retained model | 144 |
| Converged on evaluation 120 | 56 |
| Total | **70,488** |

There were 3 failed retained model fits in 57,024 (0.0053%, below the 0.5% ceiling), all fixed-artifact hypotheses for Field 202 at the corner under steep optics. All failed A+B trial starts (312) were discarded in favor of converged solutions. Valid A+B initializations were reused. Retrying 2,919 shared A–C cases required 11,676 model fits. All converged. No invalid scores occurred on proposed views. The remaining 354,600 rows were carried through unchanged.

| Field and family | Original evaluations | Retry evaluations | Outcome |
|---|---:|---:|---|
| 178, flat corner, partial roll | 120, converged | 120 | Same fit and calls across 56 views |
| 202, faint wide | 120, failed | 330 | 56 uncertain views |
| 202, unrelated | 120, failed | 289 | 8 uncertain views |
| 202, jittered | 120, failed | 256 | 80 views gained a proposal |

The jittered retry added **31 baseline false calls, 19 under T and 18 under LST**. These represent different rules on the same synthetic control. Of the 19 under T, 17 were at 4 px and two at 2 px. Positive recovery was unchanged. The western 37.5% test at the steep corner moved from 5 to 6 calls for T and ST, shifting their directional false-only boundary from 37.5% to 25%. Those were the only two changed entries among 9,600 threshold summaries. All 96 reference rows, joint gates and primary center results were unchanged. The original 120-evaluation counts remain primary.

[Budget cases](full_summary/budget.csv) · [Primary and replay states](full_summary/states.csv) · [Changed thresholds](full_summary/diff_thresholds.csv) · [Replay counts](full_summary/replay_counts.json) · [Replay verification](full_summary/replay_audit.json)

## Evidence and next decision

The 3,936 scheduled blocks used development seeds 150260000–150260215. The 4 px arm contributed 393,984 views, including its references. The 2 px arm added 31,104. All 425,088 views were evaluated under eight rules, for 3,400,704 primary decisions. The independent score audit checked 2,592 field checkpoints, 3,888 calibration-star fits, 33,696 interpolations, the retained model scores, image hashes and every decision. It found no missing records. The 8-worker and 7-worker executions took 663.217 and 739.993 seconds while sharing compute. Their 8,427 payloads and one manifest matched byte for byte. All 27 local tests passed.

The [tables archive](full_summary/tables.zip) includes the primary and secondary view summaries, directional counts, affected IDs, reversals, subgroup counts, matched comparisons, bootstrap intervals, both manifests and the replay change log. The [archive checksums](full_summary/ARCHIVE_SHA256SUMS) cover the three separately preserved evidence ZIPs. Both restored directories matched the originals byte for byte. The [reproduction guide](full_summary/REPRODUCE.md) includes the restore commands.

[Primary audit](full_summary/audit.json) · [Center comparison](full_summary/center.csv) · [All reference counts](full_summary/references.csv) · [Run configuration](full_summary/run.json)

**Next development question.** Can the 15 positive IDs without an A–C proposal be recovered on fresh disposable fields while keeping both confirmation exposures independent? Examine the 11 uncertain IDs separately from the four explicit no decisions. Keep the Field 202 replay as a regression test and include the partial-roll controls. Retain V2.4 as the reference and T as an experimental veto. Leave validation closed until a fresh development comparison meets the recovery and false-confirmation criteria together.
