# V2.5 full partial-motion study • failure replay procedure

Frozen before the full development run on 13 December 2026. [Parent protocol](PLAN_PARTIAL_MOTION.md) and [pilot exception](RESULTS_MOTION_PILOT.md). Base commit 26b3101be392014931703b1df73f8558f4743690. Use only the 216 scheduled disposable fields (seeds 150260000–150260215). No independent study inputs.

## Primary record

Use the unmodified 120-evaluation solver, schedule SHA-256 06ee6d29082b4b01c9eef47275939b7549e00b77f54a373aa57c64a7ebb1c31f and all eight original rules. Preserve the full primary record. Run a second clean copy with a different worker count and compare all files. Missing rows, invalid calibration, changed source or hash mismatches are integrity errors. Stop and resolve them without changing the scientific rules. Count unique retained nonlinear model failures, avoiding multiplication by downstream views. Separately count discarded failed initializations.

## Eligible cases and states

- Retry a case if any retained A+B or A–C model failed, exhausted 120 evaluations, or produced invalid required scores. This includes any invalid fit upstream of a veto. Discarded trial starts are diagnostics when a valid start won.
- Retry every abstention and every no-proposal case, including structural blanks or NaNs in D or E. Distinguish a converged explicit sky status of no from an uncertain status and from optimizer failure. No proposal means no confirmation test was performed. None of these views earns a successful D/E rejection.
- For proposed views check both D and both E gains and all three safeguard scores. Empty or nonfinite required scores trigger replay. Valid low gains, safeguard vetoes with valid scores and localization misses do not by themselves trigger replay.
- All scheduled rows stay in denominators. Separate numerical failure, uncertain abstention, explicit no, D rejection, E rejection, safeguard veto and call. Only confirmed control calls count as false confirmations. A recovered positive additionally requires A-position error ≤1 pixel. Preserve any original call, flag invalid inputs and show both versions if a retained upstream failure occurred.

## Single secondary numerical retry

Use one higher limit of 480 evaluations, covering the pilot case that required 242. No changes to starts, stopping tolerances, noise, star calibration, PSF, scheduling, random streams, model selection or thresholds. Reuse a valid, unexhausted A+B initialization. Refit A+B at 480 when that stage failed or exhausted its limit. Refit the four A–C hypotheses for each eligible case at 480 and freeze before scoring D and E. Share this computation across the eligible views of the same case. Only retry eligible views. Require identical science-image and calibration hashes. Save original and retry model records, evaluation counts, both score sets, decisions and reasons with checksums. Preserve persistent abstentions and failures.

## Reporting

Apply converged retries to a separate secondary table, retaining explicit no, abstention and failure labels when unresolved. Never overwrite the original table or choose a result by whether it agrees with the injected truth. Compare both sets of counts and gate outcomes. The original 120-evaluation analysis remains primary. The matched-gap comparison and stratified performance criteria follow the frozen parent plan. The experiment does not authorize opening the independent study.
