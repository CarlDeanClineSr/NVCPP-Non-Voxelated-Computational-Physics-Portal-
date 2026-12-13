# NVCPP | Normalized displacement execution plan

Status: schedule verified only. No pilot images, production classifications or
model results yet. Use the [frozen design](README.md) at commit
5eb5305cc313c80d7d8a50aca2ef26adbca0ef2f. Leave the operational watch unchanged.

## 1. Verify the input

Run python schedule.py then python preflight.py in this directory with assertions
enabled. The latter checks layout and counts only. Archive schedule.csv and hash
it. Reference SHA-256 on Linux with the original CSV writer:
c088cb214dd5f7e9bf8a7c2d5c587bdea325340f0706f99f0023f6fc0bab05a1.
Record the code commit, Python, NumPy, SciPy, pandas, scikit-learn, platform,
thread settings and RNG versions. Use float64 and one BLAS thread per worker.

## 2. Implement and test the runner before evaluating the protocol

- Read blocks from schedule.py. Pass each ordered angle array explicitly to
  rendering AND classification. The old rotation.py uses a global ANGLES.
  Remove that dependence in an adapter and keep the reference module intact.
  Preserve fitting and decision gates. Reproduce reference block 0, field 0
  with the old inputs and compare predictions, eligibility and margins.
- Check d = 2 r sin(theta/2) against Cartesian chord length and check the
  analytic PSF half-height at the major, minor and chord directions. For
  measured widths use a calibration star. Never pass labels or injected
  positions to the fitter. Raw d, R and directional R describe the assumed sky
  trajectory, never the observed displacement of a known class.
- Create one geometry, first frame and calibration star per field. Use
  NumPy SeedSequence([field_seed, stream, slot, class_id]) with independent
  streams 0 geometry, 1 first exposure, 2 calibration and 3 repeat. Set unused
  indices to zero. Use class IDs 0 fixed, 1 mixed, 2 sky. Render a common
  repeat for all zero-roll labels. Use separate repeat draws at nonzero roll.
  First-frame hashes and fits must agree across all 33 decisions in each field.
- Store the injected and measured widths and orientation, phase, seed,
  profile parameters, noise, first-frame hash, fit status, estimates,
  candidate gate, three repeat scores, gain, margin, predicted and true
  class. Store failed fits and abstentions as incorrect in primary outcomes.
  Infrastructure failures must be retried with unchanged inputs. Do not
  silently replace difficult scenes. Log calibration failures separately.
- Unit tests must cover prediction ties, label swaps hidden from the classifier,
  direction sign, circular-width invariance, blank and isolated controls,
  missing rows, duplicate keys, blocked folds, serial/parallel agreement,
  interruption and resume. Freeze runner, scoring and tests before production.

## 3. Engineering pilot with no production seeds

One field for each of 324 blocks, seeds 62000000 + block, 10,692 decisions.
Do not train, tune or estimate scientific accuracy on this pilot. Verify all
zero-roll decisions abstain, finite successful-fit scores, expected row keys,
and stable results under reordered scheduling. Review nonconvergence records,
calibration masks and replay of selected pixel arrays. Inspect resources on
the intended Colab runtime. Measure wall time, peak RAM and output bytes.
At unchanged parallelism the main grid has 60 times the pilot field count.
Benchmark controls and model training separately. No paid upgrade assumed.
Correct engineering failures and rerun pilot before using production seeds.

## 4. Production and preservation

Stage a block at a time on the compute host. Write a temporary shard, validate
it, copy it to a new run-specific Drive directory, verify the SHA-256, then
mark the block complete. Resume only verified shards with matching code,
config and environment. Never overwrite a previous run. Keep executable code,
protocol and summary manifests in GitHub. Keep data and fits in Drive.
Use separate directories for pilot, main, controls, calibration and analysis.
Allow about 3.70 GiB for the main float64 image payload including calibration
if storing 35 frames per field before compression, plus tables, controls,
checkpoints and staging. Shared zero-roll repeats can be stored once.

| Inventory | Expected |
|---|---:|
| Configuration blocks | 324 |
| Independent initial fields | 19,440 |
| Rows per production shard | 1,980 |
| Positive fixed-angle decisions | 349,920 |
| Zero-roll tie checks | 58,320 |
| Matched-R decisions | 233,280 |
| Total main decisions | 641,520 |
| Additional primary-only controls | 1,200 |

Use unique keys (block, field index, slot, truth class). Primary-only controls
use seeds 61000000 through 61001199, 100 per shape/flux/noise cell, one
30-degree repeat per field. Report sky or mixed decisions as false sky calls.
Verify hashes, expected key set and all counts before unblinding summaries.

## 5. Predictive comparison and uncertainty

Use the exact models and decision rules in README.md. Fold assignment holds
out combinations of radius, width and shape, with 108 blocks per fold. It
does not test extrapolation to new telescopes or entirely new factor levels.
For each pure class and fold, use 77,760 training rows at positive fixed
angles. Score 38,880 held-out fixed rows and 25,920 held-out matched rows.
Never fit on zero-roll or matched slots. Keep transformations inside training
folds. Save out-of-fold probabilities, calibration plots and convergence logs.
Report Brier scores with a training-prevalence reference. They do not by
themselves establish calibration. ROC curves are optional diagnostics only.

Use 5,000 paired within-block field bootstrap draws with fixed seed 63000000.
Compute differences at field level before resampling, preserving linked
predictions. Stream the replicates. Apply the two 97.5% intervals and 56
simultaneous matched-R contrasts specified in the design. Keep secondary
measured-width and directional results separate. Show exact mixed recovery,
confusion, stage-one eligibility and abstentions by condition. If mixed-class
prediction is modeled, label it exploratory. Hierarchical models are outside
the primary test.

## 6. Decision and release

Report separately whether R improves prediction and whether matched-R rates
agree within five percentage points. An improvement can coexist with material
residual dependence. Report uncertainty when bands straddle a tolerance
boundary. No universal law, instrument limit or cutoff follows from prediction
alone. Release fold scores, contrasts, plots, control errors, exclusions,
run hashes and a rerun check. Any redesign after looking at outcomes needs
a new version and independent validation seeds.
