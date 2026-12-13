# Can a joint fit recover a faint neighbour without inventing one?

[Fields 16 and 18 under repeated noise](RESULTS_NOISE261.md) explains why testing both fixed-source assignments blocked false calls and genuine injections.

[V2.6.1 identity stabilization](RESULTS_V261.md) tests both fixed-component assignments on two regression fields and 24 fresh synthetic fields.

[V2.6 engineering pilot](RESULTS_V26_PILOT.md) compares blind search and optical uncertainty on 24 fresh synthetic fields. See the [frozen plan](PLAN_V26.md).

[Why 15 companions never reached confirmation](RESULTS_PROPOSALS.md) examines proposal scores, calibration and a blind search that recovered a missed candidate in Field 042.

[Full V2.5 partial-motion results](RESULTS_MOTION_FULL.md) compare 425,088 synthetic views across four positions and three optical regimes. The track check reduced false confirmations, but primary recovery fell short. [Failure replay](FAILURE_REPLAY_V25.md) and [reproduction steps](full_summary/REPRODUCE.md) are included.

[V2.5 partial-motion engineering pilot](RESULTS_MOTION_PILOT.md) covers 12 disposable fields and all eight confirmation rules. See the [frozen schedule and plan](PLAN_PARTIAL_MOTION.md).

[V2.5 safeguard tests](RESULTS_V25.md) compare local support, component assignment and moving artifacts on fresh development fields.

[Why 12 synthetic controls passed the companion check](RESULTS_V24_CLOSE.md) examines Field 122, noise replays and three alternative explanations for the displaced image.

[V2.4 fine detector displacement](RESULTS_V24_FINE.md) compares nine shifts on 252 fresh synthetic fields. See the [pre-run limits](PLAN_V24_FINE.md) and [previous full experiment](RESULTS_V24.md).

**[Joint fitting V2](V2.md)** compares this V1 with separate component decisions and two repeat checks. [See the paired results](REPORT.md) and [rule comparison](RULES.md). The original V1 notes follow below.

Development only · 13 December 2026 · synthetic pixels. The independent study remains unopened. This runner takes no validation schedule.

## Reproduce from the experiment branch root

Use a clean Python 3.12 environment. Choose separate output folders for independent replays.

```sh
python -m pip install -r requirements.txt
python -m pytest -q experiments/roman_deblending/rotation/joint/test_joint.py
python experiments/roman_deblending/rotation/joint/development.py demo-joint --workers 4
```

Read [the recorded rows](development_results.csv) beside your summary.csv. Each of 24 blocks contains one field per group. Seeds 72000000 through 72000143 are disposable. Reuse a directory to resume unchanged code. Completed blocks and sealed fits are checked by SHA-256. Investigate any mismatch and replay in a fresh directory. Do not run concurrent jobs in one folder. Numerical libraries can change hashes.

## What the fitter sees

A and B are aligned 27 × 27 stamps. A light source fixed to the detector stays in place. A sky offset rotates about the primary. In the mixed test both offsets coincide in A. Separate amplitudes allow the two components to differ in B. The sequential comparator fits A and scores predictions in B. The joint method optimizes both images together under four hypotheses (primary only, fixed, sky, mixed).

[The fitter](joint_fit.py) shares background, primary, component amplitudes and elliptical Moffat optics between exposures. Pass a fixed three-parameter shape transform to fit_ab for calibration tests or leave it free. No external calibration-star estimator runs here. Weighted Gaussian log likelihood approximates shot and read noise using observed counts. Keep AIC and BIC for each fit. Normalized exp(−ΔBIC/2) weights approximate relative support under equal priors. They are uncalibrated, especially when a component approaches zero.

Require BIC separation above 6 and improvement above 10 over primary alone for a multi-source choice. Abstain on numerical failure, a winning boundary fit, zero rotation or weak evidence. Save both predictions before rendering C with independent noise at −30°. For each sky claim require weighted squared error improvement above 10 against the same frozen best joint no-sky alternative. No refitting or searching C. This shared comparator makes the sequential result a hybrid after C. The seal checks integrity within one process. Systematic errors can persist across frames.

## Development results

Count a confirmed sky component within one pixel of injected position in A. Include abstentions in denominators.

| Truth | Sequential | Joint |
|---|---:|---:|
| Sky | 11/24 | 15/24 |
| Sky plus fixed artifact | 13/24 | 16/24 |
| False companions across primary alone, fixed, transient and blank | 0/96 | 0/96 |

Both recovered 20. Joint alone recovered 11, sequential alone four and neither recovered 13. Of the 16 mixed recoveries, 14 also identified the artifact. Neither method proposed a companion in controls before C. C vetoed one sequential proposal on a positive field. **The control sample cannot establish the veto rate of C.** Five blanks received a joint primary-only label. There is no empty-field model.

Six unit tests passed locally. Serial and four-worker summaries matched byte for byte here. Wall times including startup were about 45 and 12 seconds with sampled summed resident memory around 142 and 334 MiB respectively. Shared pages can be counted twice.

The grid couples several factors. Broader wings, centroid errors and local minima can mimic companions. Inspect failures by reason, test a deliberately misleading pair followed by a clean C, add a primary-presence check and compare independently measured optics before freezing rules. Keep engineering trials separate from any formal evaluation. These numbers establish neither a false-alarm guarantee nor telescope sensitivity.
