# NVCPP | Does movement in units of image width predict discrimination?

Design only, 13 December 2026. Run python schedule.py to generate schedule.csv.
No classifier outcomes have been collected under this protocol. The hypotheses
are predictive claims within simulation. There is no assumed critical value.

## Geometry

Use d = 2 r sin(theta/2), with theta converted from degrees, and R = d/W.
W is full width at half maximum of the noiseless injected point spread
function (PSF), in pixels. For an ellipse use W = sqrt(major * minor).
This holds half-height area fixed when changing ellipticity. In the Moffat
generator use scale = major / (2 sqrt(2^(1/beta) - 1)) and axis ratio
minor/major. Verify half-height analytically before sampling pixels.
As a secondary analysis use the width along the predicted displacement,
1/sqrt((cos(phi)/major)^2 + (sin(phi)/minor)^2), where phi is the angle
between the chord and the major axis. Use R=0 at zero roll. For every
truth class use the hypothetical sky chord, never the observed displacement.
A fixed ghost's measured zero motion would otherwise reveal its label.

## Two complementary arms

Cross 3, 5 and 8 pixel radii with W of 2.6, 3.3 and 4 pixels, primary
fluxes 4000 and 8000 electrons, primary/secondary ratios 3, 8 and 12,
read noise 6 and 12 electrons and three Moffat shapes (beta, axis ratio)
(3,1), (3,0.75), (1.9,1). Randomize PSF orientation, initial azimuth
and subpixel phase. Independent fields use seed_start through seed_start+59.
Use independent random streams per field for the geometry, first frame,
and each (slot, class) repeat. Reuse the first frame and fit within a field.

1. Fixed-angle prediction arm: 0, 5, 10, 15, 30, 45 and 90 degrees.
   Include zero as a tie control only. Use positive rolls for model scoring.
2. Matched-R challenge: 0.25, 0.5, 0.75 and 1. Solve theta = 2 asin(R W / (2 r)).
   Hold back these slots from training. At W=3.3, R=0.75, radii 3, 5 and 8
   require 48.724, 28.659 and 17.797 degrees. Changing W at constant R
   changes raw movement and distinguishes normalized from raw predictors.

324 blocks, 60 fields each, 19,440 independent initial images. With 11 slots
and three labels this gives 641,520 decisions, correlated within field.
A 60-field block screens for differences. Do not infer tight equivalence
within each cell from this sample size.

## Frozen instrument model and controls

Use the prior [rotation classifier](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/blob/56c88533a7b994134f7fb4b5554fbf8b7f7bda29/experiments/roman_deblending/rotation/rotation.py).
Keep 27 by 27 cutouts, first-frame fit, beta 3 fitter, 100-electron Poisson
background and read variance, all existing amplitude/separation gates, repeat
gain >10 and winning margin >6. Keep the PSF stable between registered frames.
Inject fixed-only, sky-only and equal mixed light coincident at first exposure.
The secondary flux is the same across all three alternatives. The repeat
rotates only the sky component. No injected coordinates, widths or labels
enter the classifier. Randomize scene order and log fit failures.
At zero roll enforce identical repeats across labels and require abstention.
Also simulate 100 primary-only fields per shape, brightness and noise setting
(1,200 additional fields, separate seeds 61000000 onward) at 30 degrees.
Report any sky or mixed call as a false sky detection. These controls are
outside the two-source grid. Verify no seed overlap and identical first frames.

## Scoring and tests decided before fitting

Primary outcome is exact correct classification of pure sky and pure fixed
cases, weighted equally. Code abstentions and failed fits as incorrect.
Report per-class confusion matrices, fixed-to-sky or mixed errors, uncertain
fraction and correct mixed rate separately. Repeat conditional on passing the
first-frame gate, alongside gate pass rates. This diagnoses whether selection
or motion explains a loss. Avoid using conditional results as overall recovery.

Use three-fold whole-block cross-validation (fold from schedule.py). Fit
separate logistic probability models per pure class. All slots, labels and
repeats of a field stay together. Train on positive fixed angles from the
other two folds and evaluate both arms of the held-out fold separately.
Use standardized cubic polynomial features including interactions for each
set of predictors, L2 regularization C=1, unpenalized intercept, training-only
scaling and no tuning. Report probability calibration and Brier score (mean
squared probability error, lower is better). Use these comparisons:

- Constant prevalence, angle alone, d alone, R alone.
- Add identical context to each geometry predictor: log primary flux,
  log brightness ratio, read noise, and one-hot PSF family.
- Add log(r/W), log W and angle to R plus context. This asks whether
  normalized displacement discards useful information about crowding.
- Secondary: substitute directional R, then estimate W from an independent
  calibration star rather than injected truth. Label ideal and measured
  width analyses separately. Calibration uses one isolated 8000-electron
  star per field at its PSF and noise, fit with the same single Moffat
  model. Log failed calibrations and compare on common valid fields.

Compute paired Brier differences with equal block and class weights. Resample
whole fields within blocks 5,000 times, keeping all linked outcomes together.
Intervals condition on the fixed grid and fitted out-of-fold predictions.
The two primary contrasts are R plus context minus angle plus context and
R plus context minus d plus context on the fixed-angle arm. Require both
two-sided 97.5% bootstrap intervals wholly below zero to claim improvement.
Report inconclusive comparisons and regressions. Assess R alone separately.

For the matched-R arm, compare each radius, width, flux, ratio, noise and
shape level pair at each R, averaging equally over all remaining factors
and both pure classes. Construct simultaneous 95% bands using the 95th
percentile of the bootstrap maximum absolute centered contrast error over
all comparisons. A band wholly beyond +/-0.05 indicates material residual
dependence. Require all bands inside +/-0.05 for marginal agreement within
five percentage points. Otherwise report uncertainty. This design tolerance
is a choice, not a physical constant. Show stratified results to expose
cancelling interactions. Even a predictive R does not imply universal collapse.

## Deliverables after execution

Store per-field geometry, seeds, labels, classifier scores and outcomes,
out-of-fold predictions, control counts and software versions. Plot correct
fraction versus angle, d and R on matched axes, a matched-R residual heatmap,
and per-class error and abstention curves. Reserve new seeds for follow-ups.
No flight observations or changes to the operational watch are required.
