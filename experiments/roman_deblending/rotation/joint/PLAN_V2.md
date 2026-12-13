# Joint fitting V2 • paired development plan

13 December 2026. V1 source 166f7639613ad57a2dd75a508b0dda86cbd050cd. Synthetic engineering comparison only. Do not use a scientific validation manifest. No adaptive changes to thresholds in this comparison.

## What changes

Use V1's identical four A+B fits for both rules. Lower Bayesian information criterion (BIC) wins. V1 needs a lead above 6 over every rival plus a gain above 10 over single for a companion. V2 takes the better of sky and mixed and asks whether it beats single by more than 10 and fixed by more than 6. Test artifact support separately using the better of fixed and mixed against single (>10) and sky (>6). A feature is disfavored if its best model trails the opposing family by more than 6. Otherwise leave unresolved when positive gates fail. A mixed template may predict a companion even when the artifact question is unresolved. Carry over V1 numerical and geometric safeguards. Artifact support is an A+B diagnostic only.

Before generating C, seal the complete V1 evidence and both V2 decisions. C is at −30° relative to A. Keep V1's requirement of weighted squared residual improvement above 10 against its best A+B no-sky prediction. V2 requires the same gain against **each** of single and fixed using each baseline's variance. Both comparisons share C, so their errors can be correlated. Reuse the same sealed position without a search on C. Log a diagnostic score for each veto. Also tabulate the paired rule with only one change at a time to separate their effects.

## Disposable design

Use 216 crossed configurations from 3, 5, 8 pixel separations × 10°, 20°, 40° rolls × 3, 8, 12 primary-to-neighbour ratios × 6, 12 read noise × 4,000, 8,000 primary counts × Moffat β of 1.9 or 3. Sample elliptical shape, subpixel centre and position angle independently per field. Each cell has one field of each kind.

- Sky companion and mixed companion plus fixed artifact coincident in A.
- Primary alone, fixed ghost, blank, transient in A only, B only or C only and an adversarial sky-like signal in A and B that disappears before C. Any confirmed companion in these seven controls is false for the persistence question. Report vanished separately.

Primary tally is 432 injections and 1,512 controls. Use seeds 83000000–83001943 and separate streams per exposure. Score a confirmed sky component within one pixel of the true A position as recovered. Count abstentions and mislocalizations as misses. Report paired gains, losses, pre-C candidates and control errors by group. Keep false calls in controls separate from localization mistakes. No pooled scientific pass claim.

Stress only. Choose one of the four flux/noise combinations per geometry, contrast and wing parameter by a deterministic cyclic rule. Replay those same 486 fields with fixed FWHM ellipse at 100%, 109% and 91% of the injection. The fitted exponent stays 3. Width truth is a controlled perturbation, never a measured calibration. These repeats add no independent fields. Compare to free fits on exactly this subset.

No production decision from these data alone. Investigate every lost V1 recovery and every control call. If V2 gains sensitivity, require a new comparison with adequate independent controls before adoption.
