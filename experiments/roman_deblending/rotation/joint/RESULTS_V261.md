# V2.6.1 • Does exchanging fixed-component labels change the decision?

**Stabilization removed the dependence on label order.** In the primary fresh comparison, swapping just the fixed labels changed 18 of 480 V2.6 track decisions and zero V2.6.1 decisions. V2.6.1 gave the same calls as the existing assignment-plus-track rule. This pilot gives no evidence of a sensitivity gain. Keep the assignment safeguard enabled and hold the larger experiment.

[Frozen protocol](PLAN_V261.md) · [Historical diagnosis](PAIR_V26.md) · [Field results](findings261/fields.csv) · [All rule comparisons](findings261/counts.csv) · [Track changes](findings261/changed_track.csv)

## Paired fresh results

Primary comparison uses arm C, the combined V2.6 search and uncertainty model. The same 15 positive and nine control fields contribute to both sides. Recovery requires a confirmed companion within 1 px of the injection. Six motion controls each yield 56 views. The remaining three controls and each positive yield eight. These are correlated views from deliberately challenging synthetic scenes. They carry no estimate of sky prevalence. Earlier pilot IDs are excluded here.

| Arm C rule | Positive recoveries /120 | False confirmations /360 | Decisions changed by exchanging fixed labels /480 |
|---|---:|---:|---:|
| V2.6 track (T) | 83 | 68 | 18 |
| V2.6 assignment and track (ST) | 78 | 66 | 0 |
| V2.6.1 track | 78 | 66 | 0 |
| V2.6.1 with local support and track | 77 | 63 | 0 |

The 18 changes measure sensitivity to deliberately swapping labels. The seven changes relative to the original stored track decisions measure what stabilization actually removed. The two counts answer different questions.

- **Fresh 16, bright narrow artifact.** Two northward false calls at 62.5% and 75% imitation disappeared. The confirmation gains against the physically anchored fixed model were −7.59 and 0.009, below the required 10. Track false calls fell from 26 to 24 of 56.
- **Fresh 18, mixed companion and artifact.** Five genuine views lost confirmation (NE, N, SW, S and SE). The anchored gain ranged from −14.58 to 9.45. The bright peak was 0.104 px from the centroid. Track recovery fell from eight to three views. The candidate still existed.
- **Remaining false calls.** There were 24 bright narrow, 17 elongated, 13 jittered and 12 partial-roll calls. Stabilizing labels does not eliminate moving-source imitation.

Before applying track, 104 arm C views had no proposal (88 explicit no, 16 uncertain), 31 had conflicting base decisions, 178 failed a gain test with no base conflict and 167 passed the stabilized base. Neither abstentions nor missing proposals receive credit as successful rejections. The track veto retained 144 calls. All four proposal arms gave the same stabilized track counts. Without the new gate, V2.5 and B gave 79 recoveries and 66 false calls, while A and C gave 83 and 68.

## Historical regression, scored separately

| Historical arm C field | V2.6 track | V2.6.1 track | Result |
|---|---:|---:|---|
| 00, companion | 8/8 | 7/8 | NE no longer passes on an exchanged identity |
| 15, elongated control | 26/56 | 23/56 | NW 50%, NW 62.5% and W 62.5% no longer pass |

All four earlier label-driven changes disappeared. Twenty-three false calls remain in Field 15. The test resolves a specific implementation ambiguity. An artifact can still mimic a companion.

## Implementation and limitations

The [engine](identity_v261.py) consumes sealed V2.6 A–C fits. It preserves the 13 starting positions, nine weighted optical nodes, competing hypotheses and stored primary scores. It orders only the fixed fit by peak amplitude, then by coordinates for ties. It rechecks proposal quality before reading held-out pixels. No sky or mixed components are reordered.

The centroid comes from the mean A–C image, median background subtraction, a 1 px Gaussian-smoothed core search within 4 px of the stamp center and a positive first moment within 2.5 px of the core. Only the brighter peak may lie within 1 px of this centroid. Both near, neither near, fainter only, equal peaks or an unavailable centroid lead to abstention on a proposed view. This estimate is independent of fitted labels but shares the same photons. All observed peaks passed this gate. A separate centroid-only ordering yielded the same track decisions here, so the pilot cannot establish an incremental benefit or a universal tolerance.

For each proposal, require gains above 10 against the single source and both fixed assignments at D and E. When assignments disagree, record an ambiguous no-call and retain the strongest competing no-companion explanation by minimum gain. The fallback never promotes a runner-up sky candidate using D/E. Discarding an unfavorable fixed alternative could reproduce the original failure. Existing local, assignment and track checks remain available. The assignment requirement is now mandatory, making the S bit redundant in the stabilized rules. Both original and exchanged orders were actually scored.

## Audit and reproducibility

Two fresh generations with 8 and 4 workers matched across 112 files, and both subsequent identity evaluations matched across 36 files. The 24 fresh seeds were 150281000–150281023. No independent validation data or full development grid was used.

- 1,920 fresh primary arm-view rows, 416 secondary rows and 256 historical rows. Eight rules each give 20,736 paired rule checks including retries and regressions. No missing records or stabilized label changes.
- Zero failed retained fits in 1,487 unique retained evaluations, eight failed A–C trial models discarded. No changed stabilized calls on numerical replay.
- The shadow audit compared A–D predictions under both orders for 3,861 fixed trials, including retries and historical examples, and saved 75,816 paired E residual RMS measurements. These extra diagnostics have no effect on model selection.
- The [independent table audit](findings261/result261_audit.json) reconstructed reference decisions from gains, paired every scheduled row and checked the final intersection against the saved centroid flag. It does not independently measure the centroid. Unit tests include synthetic conflicting and unavailable centroid cases.

Use the [V2.6 environment](RESULTS_V26_PILOT.md) with assertions enabled in the joint folder. Supply the original V2.6 pilot as pilot26a. For this comparison only its pinned manifest, scores and the two historical input, fit and pixel records are needed.

```sh
python schedule_v261.py checked.csv
cmp pilot_v261.csv checked.csv
python fresh_v261.py fresh261a 8
python fresh_v261.py fresh261b 4
diff -qr fresh261a fresh261b
python audit_fresh261.py fresh261a
python run_v261.py fresh261a pilot26a result261a
python run_v261.py fresh261b pilot26a result261b
diff -qr result261a result261b
python audit_identity261.py fresh261a pilot26a result261a
python trial_audit261.py fresh261a pilot26a result261a trial261.csv.gz
python summarize_v261.py result261a new_tables
python -m unittest test_v261 test_v26 test_replay_full_motion test_motion_runner test_joint_v25 test_close_v24 test_fine_v24 test_full_v24 test_joint_v24
```

The separate archive NVCPP-V261-Evidence.zip has SHA-256 `d2905367386975062aa90c875639158a07e35baadd75fcac337f1caaea1db53f`. Restoration reproduced both execution directories and the decision-table audit. The original V2.6 engine remains unchanged.

**Next test.** Compare fresh 16 and 18 under independent noise realizations, recording the margin against the anchored fixed model and the track alternative separately. Include near-equal peaks and centroid offsets that challenge the 1 px rule. Keep both identity assignments and the existing thresholds frozen for that diagnostic.
