# V2.5 experimental safeguards • 13 December 2026

Freeze before generating any new fields. Compare unchanged V2.4 bilinear at 4 px against all seven combinations of three additional E checks. Primary candidate requires all three. No threshold search. Use the previous signed weighted gains and frozen A–C predictions. Require original D and E acceptance first.

- L requires strictly positive E gain against the single model within 1.5 pixels of the frozen sky prediction.
- S requires gain above 10 also against the exchanged fixed-model labels. Require both assignments regardless of brightness.
- T requires gain above 10 against the same rotating secondary without detector translation, using the fitted central profile for that component.

Follow the fine sweep with new seeds 150250000–150250251, six stars and eight directions. Use 108 positives (54 sky, 54 mixed), 108 paired control scenes and 36 separate stress positives. Include the four original control variants. Also replay near-aligned E artifacts translated by 25%, 50%, 75% and 100% of the shift with central optics and original jitter. These are diagnostic, including the hardest co-moving case. Hold A–D fixed for those variants.

Apply the previous observed limits in each direction and on average. Require ≥85/108 recoveries per direction (≥78% on average), ≤5/108 near-aligned, ≤1/108 unrelated, zero persistent, <0.5% retained fit failures, no missing records and identical clean replays. A recovery requires ≤1 px original positional error. Count misses and abstentions. Report losses and partial translation behavior even if the primary candidate fails. The repeated views are correlated. Only synthetic development fields are eligible. Keep independent validation closed.
