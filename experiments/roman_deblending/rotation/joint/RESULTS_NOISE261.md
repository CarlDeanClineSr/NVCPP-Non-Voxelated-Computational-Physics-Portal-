# V2.6.1 • Why the same safeguard rejected an artifact and a real injection

**December 13, 2026 · Synthetic development only · Stop after this replay.**

The same test explains every change from V2.6 on these two scenes. In exposure E, the proposed companion had to beat the fixed-artifact prediction that moved the bright primary with the telescope. That prediction explained enough light to block two false calls in Field 16. In Field 18 there really was fixed light beside a companion. The usual companion prediction left that light out, so the competing explanation could still win.

Forcing a mixed model recovered 32 more genuine views but added 20 false calls in the matched artifact control. Keep both identity assignments and the thresholds. Hold the large development run. The 11,280-field independent study was never accessed. These counts do not measure telescope performance.

[Original pilot](RESULTS_V261.md) · [Fit by draw](noise_final/draws.csv) · [Direction and motion](noise_final/by_direction.csv) · [First stopping test](noise_final/stops.csv) · [Exposure E alone](noise_final/E_only.csv)

## What changed when the science noise changed?

Twenty fresh A–E draws for each scene, plus a paired change to the source content for each draw. We used arm C with the detector-track rule T throughout. Each draw contributes eight directions. Field 16 repeats those directions at seven motion fractions. These are related views of two scenes. The denominators count views, and the proposal column counts draws.

| Source content | Proposals /20 | V2.6 track | V2.6.1 track | Always use fitted mixed template after proposal, diagnostic |
|---|---:|---:|---:|---:|
| 16, bright narrow moving artifact | 19 | 461/1,120 false | 459/1,120 false | 459/1,120 false |
| 16, same path with nominal flux and width | 14 | 220/1,120 false | 215/1,120 false | 235/1,120 false |
| 18, companion and fixed artifact | 10 | 35/160 | 24/160 | 56/160 |
| 18, same companion without fixed light | 8 | 43/160 | 33/160 | 34/160 |

The historical pilot contributes no draws to this table. A no-proposal stays in the denominator and receives no credit for rejecting an artifact. The paired controls preserve the geometry, six calibration stars, noise seeds and detector position exactly. Changing the underlying signal also changes photon shot noise. The last column reuses an A–C model on the same proposals and never promotes a candidate using D or E.

## Field 16 • Where the artifact lands matters

There is no companion. The injected feature mimics a companion in A and B. In C through E it has 1.5 times the nominal flux and 0.8 times the width, with a 0.3 px position perturbation. It follows a fraction of the 4 px translation in E. The matched control keeps the position perturbation and restores normal flux and width.

| Translation imitated | 0% | 25% | 37.5% | 50% | 62.5% | 75% | 100% |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bright narrow false calls /160 | 0 | 1 | 7 | 50 | 112 | 138 | 151 |
| Nominal profile false calls /160 | 0 | 1 | 3 | 20 | 45 | 64 | 82 |

The two fresh calls blocked by stabilization came from draw 11, north at 62.5% and 75%, the same geometry as the original pilot. Across all refits those two northward conditions still fooled V2.6.1 in 5/20 and 10/20 draws.

With the original A–D fit held fixed, a northward shift placed the artifact 1.16 and 0.90 px from the fixed-model secondary, slightly closer than its 1.40 and 0.93 px distances to the fitted sky prediction. Eastward it was 4.69 and 5.06 px from the fixed prediction. The expected gain against the fixed model was −12.25 and −3.26 north, versus 109.03 and 126.93 east. Each comparison requires a gain above 10. The separate track comparison was favorable even northward.

Across 200 new E draws per condition the artifact passed **1/400 north versus 400/400 east**. Resampling A–D as well changed how often north passed, so final-image noise alone cannot explain the result. Across all directions, restoring only E flux cut the 62.5% count from 1,148 to 993 of 1,600. Restoring only width gave 1,075, and restoring both gave 911. Brightness and concentration both contributed in this test.

## Field 18 • A missing component in the prediction

The companion and equally bright fixed artifact coincide in A. The historical A–C fit slightly favored the companion-only model over the mixed model (weighted BIC 2,118.26 versus 2,120.35, lower wins). Its primary was just 0.104 px from the measured core. It passed the centroid check. All five original lost views failed the anchored fixed comparison in E.

| First stop in the 20 fresh draws | Views /160 |
|---|---:|
| A–C uncertain, no proposal | 80 |
| D versus single star | 16 |
| D versus fixed artifact | 16 |
| E versus single star | 2 |
| E versus fixed artifact with primary correctly anchored | 22 |
| Passed all tests and within 1 px | 24 |

- **Proposal competition.** In all ten uncertain draws the best companion model beat a single star by at least 64.89 in weighted BIC. Its advantage over the fixed model ranged from −5.70 to +5.81, short of the required +6. One draw also carried a primary-ambiguity flag. All 20 passed the independent centroid check.
- **Confirmation competition.** Nine of ten proposals used a companion-only template. Six draws had at least one recovery. All 11 views lost relative to V2.6 occurred on draws 7 and 12, with six and five respectively. Each failed the anchored E comparison. The later track veto accounted for zero additional losses here.
- **Check on the model.** Reusing the already fitted mixed template for every existing proposal increased 3/8 to 8/8 in the historical field and 24/160 to 56/160 on the new draws. All 24 existing recoveries survived. The 32 additions localized within 0.49 px. Only six of the 11 lost V2.6 views came back. The nominal-profile Field 16 control gained 20 false calls under this same rule, so forcing the mixed model would introduce a new cost.

### Isolating the last exposure

We froze the historical proposal and D result, then repeated E alone. Each row uses 200 paired noise draws in each of eight directions. Signal removals are deliberate changes to E alone for diagnosis.

| Field 18 at 4 px | Track confirmations /1,600 |
|---|---:|
| Original E content | 623 |
| Remove fixed artifact only | 1,321 |
| Remove companion only | 4 |
| Hold local optics constant for the translated source and prediction | 618 |

The fixed comparison failed in 967 of 977 original no-calls, counting overlapping failures. Even eastward, with an 8.07 px gap between injected components, only 72/200 passed. Across the five directions inside the calibration grid at all shifts (N, NW, W, SW, S), 2, 4 and 8 px yielded 656, 414 and 271 of 1,000. More displacement did not cure this particular mismatch. Holding local optics constant had little effect here. These conditional tests cannot exclude calibration effects during A–C fitting or generalize to other fields.

## Stopping point

Freeze V2.6.1 as tested. A useful next development test would choose or weight the companion-only and mixed predictions using A–C alone, before opening D/E. Compare on fresh companion-plus-artifact scenes and both moving-artifact controls. Preserve both fixed assignments. Record how many separate draws change, including false calls. No engine change or scale-up is justified from these two scenes alone.

## Reproduction and checks

[Science noise generator](noise261.py) · [Paired scores](score_noise261.py) · [E-only experiment](shadow_noise261.py) · [Summary checks](summarize_noise261.py) · [Runner CI](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/actions/runs/49166325111)

- Both fields have a 3 px initial separation, 4,000 electron primary, 6 electron read noise, steep optical gradient and rolls of 0°, 20°, −30°, 90°, −90°. Field 16 is at detector center with nominal contrast 8 to 1. Field 18 is at the edge with contrast 12 to 1. The calibration measurements, geometry and artifact jitter stay fixed.
- Seed ranges are 150283600–619 and 150283800–819, indexed by exposure 1–5. Each direction and fraction reuses the same draw stream. E-only uses the separate key [150283000, field, draw, 5]. Seven motion fractions apply to the artifact field only. In the CSVs, bright_narrow and positive are the original scenes, jitter and alias their matched controls. The alias control renders a sky path with no fixed source. Draw −1 denotes a historical fit.
- 80 primary fits across the two scenes and two controls, each with 13 starts and nine optical nodes. Zero numerical failures among 5,069 retained model fits. All 29 uncertain trials were repeated at 480 evaluations after the initial 120 limit. No changes across 568 retry views. No discrepancies after label exchange. The 2,560 fresh views and 64 historical views are separate. All eight rule bits matched the archived pilot on every historical view.
- 32,800 E-only trials across 164 conditions. The exposure E calculation was checked against the engine on each condition's noiseless image and two random draws. The column mean_fixed_gain is evaluated on the noiseless expectation. The first-stop table tests single before fixed at each exposure.
- 35 local tests passed. Archive extraction verified 128 payload checksums. Regenerating scores, E-only trials and summary tables from the saved fits reproduced all seven CSVs byte for byte. The full nonlinear search was rerun for the replay subset only.

Use the joint folder at commit `253195414a6845f08614a704863bb22bd85c5d5d`, Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0 and pandas 2.2.3. Unpack the separate development archive `NVCPP-V261-Noise.zip` under `replay`. Its SHA-256 is `dd648be3236be55143e87bf088354ced89b8fc08269680eca4c831fdb524825f`. Use new output directories. To skip nonlinear fitting, use replay/noise_bank in place of new_bank for scoring.

```sh
(cd replay && sha256sum -c CHECKSUMS_NOISE.txt)
python noise261.py replay/fresh261a new_bank 8
python score_noise261.py replay/fresh261a new_bank new_scores
python shadow_noise261.py replay/fresh261a new_shadow
python summarize_noise261.py new_scores new_shadow replay/result261a new_tables
diff -qr replay/noise_final new_tables
python -m unittest test_noise261 test_v261 test_v26 test_replay_full_motion test_motion_runner test_joint_v25 test_close_v24 test_fine_v24 test_full_v24 test_joint_v24
```
