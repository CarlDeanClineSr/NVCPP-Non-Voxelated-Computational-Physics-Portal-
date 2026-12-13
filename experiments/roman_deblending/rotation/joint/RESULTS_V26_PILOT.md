# V2.6 pilot • Same candidates, different confirmations

[Pre-run protocol](PLAN_V26.md) · [24 fields](pilot_v26.csv) · [Per-field calls](fields_v26.csv) · [Audit](audit26.txt)

**Engineering checks passed. Keep V2.5 as the track comparator and V2.4 as baseline.** The blind search changed some fitted parameters but added no candidate fields. The optical uncertainty calculation changed no final decisions in this small sample. The 216-field development grid was generated and checked only. Independent validation remains unopened.

## What changed

All four arms proposed the same ten of fifteen injected companion fields and three of nine controls. All classified five fields as no and six as uncertain. The fifteen positives comprise six ordinary sky, six ordinary mixed and three additional stress positives. The nine controls comprise six ordinary controls and three stress controls. Geometry cells recur by design with new noise, calibration stars and positions. No previous science images were reused.

| Proposal arm | Track recoveries /120 | Track false calls /360 | Combined LST recoveries /120 | LST false calls /360 |
|---|---:|---:|---:|---:|
| V2.5 | 75 | 47 | 75 | 45 |
| A, blind search | 76 | 50 | 75 | 45 |
| B, calibration uncertainty | 75 | 47 | 75 | 45 |
| C, both | 76 | 50 | 75 | 45 |

The extra track recovery was the northeast view of already proposed field 00. The three additional false calls were all field 15, an elongated artifact moving 50% of the displacement northwest and 62.5% northwest or west. The component-assignment check removed all four changes when combined with track. All positive calls localized within one pixel. Repeated views share fits and noise. Six motion controls contribute 56 views each and three other controls contribute eight each. The totals describe this deliberately uneven engineering challenge. They cannot establish population rates or satisfy 108-field directional gates.

## Checks

- 24 IDs, 144 calibration stars, four positions, three optical regimes, five moving families, eight directions, seven fractions. Each site and regime pairing has two fields. This pilot samples the grid and does not fully cross every factor.
- 480 E views × four proposal arms × eight unchanged safeguards = 15,360 primary decisions. Raw A–E stamps, star images, covariance nodes, every A–C trial, central residuals, D/E scores, decisions and checksums were saved. The nine-profile arms combine model evidence before freezing central-profile parameters. No independent shifts of interpolation weights were fitted.
- No failed retained fits among 1,517 distinct retained evaluations, counting shared bank entries once. Nine of the 11,232 primary A–C trial model evaluations failed and were discarded from the retained set. No A+B initialization failures. No invalid required scores.
- 352 explicit no and 576 uncertain arm-view rows triggered 928 secondary evaluations across eight rules each. The shared search bank was regenerated at the extended budget only for affected fields, with valid A+B starts reused. No changed calls. These rows earned no confirmation rejection credit.
- Clean 8-worker and 4-worker runs matched across 120 files. The audit reconstructed selected starts and optical scores and reran the existing D/E scorer. This verifies recorded decisions using the same confirmation code. The local suite passed 29 tests.

The evidence ZIP NVCPP-V26-Pilot.zip has SHA-256 `e687a0554f6d6681968ddaff2673b5f763cc8512b9e79bdd03dcd9439950fc07`. Its internal manifest SHA-256 is `157bb80fd0dceffcf19bd198c052f12bc6bed2d9b8b9326f5228b55258290c08`. Input, pixels, fit and residual files are gzipped JSON. A blank D/E gain or NaN safeguard score on a row without a proposal is structural.

## Reproduction

Use the [V2.5 environment](full_summary/REPRODUCE.md) in the joint directory with fresh paths.

```sh
python schedule_v26.py check26.csv
python verify_v26.py check26.csv
python schedule_v26.py grid26.csv --full-grid
python verify_v26.py grid26.csv --full-grid
python -m unittest test_v26 test_replay_full_motion test_motion_runner test_joint_v25 test_close_v24 test_fine_v24 test_full_v24 test_joint_v24
python pilot_v26.py pilot26a 8
python pilot_v26.py pilot26b 4
diff -qr pilot26a pilot26b
python audit_v26.py pilot26a
```

The full grid has 3,936 blocks with 108 fields each, reusing 216 IDs across 425,088 views. No full-run execution is enabled in the pilot runner. Before scaling, investigate the fitted component assignments in fields 00 and 15 and freeze paired comparison margins on new development fields. Do not promote an engine from this pilot.
