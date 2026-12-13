# NVCPP — Non-Voxelated Computational Physics Portal

Created and led by **Carl Dean Cline Sr.**

NVCPP preserves measurements and tests what can be inferred from them. One part follows the solar wind near Earth. Another asks how reliably we can separate faint neighbours in telescope images. Both start with the same question **What evidence did we actually get?**

## Try one experiment in five minutes

Imagine two stars close enough to look like one. A detector can miss the fainter star. A more aggressive search can also invent stars. We can count both errors by making an image where we know the answer.

From the root of a copy of `main`, use a clean Python 3.12 environment and a fresh output folder. Package installation needs internet access. The benchmark runs locally without telescope credentials or Drive.

```sh
python -m pip install -r requirements.txt
python -m observatory.roman.resolution_experiment benchmark --output first_demo
```

Open `first_demo/resolution_benchmark.json`. Find seed **20260830** and compare the two lists of detections against the 24 planted sources.

| Method | Planted sources recovered | Total detections | Unmatched detections |
|---|---:|---:|---:|
| Baseline | 16 | 16 | 0 |
| Gaussian residual search | 24 | 32 | 8 |

Would you trade eight misses for eight extra candidates to check? An unmatched detection might be a duplicate or a residual. **Getting all 24 back does not settle the question.** Compare the other seeds and read the [Gaia and Roman experiment](docs/GAIA_ROMAN_SOURCE_RESOLUTION.md). These are synthetic images.

## Where to go next

| Your question | Start here | What to look for |
|---|---|---|
| Where did the telescope point? | [Follow M13 from observing plan to pixels](docs/OBSERVING_GUIDE.md) | Which stars fell on different detectors? |
| Did we actually retrieve a Roman image? | [Readiness runs](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/actions/workflows/roman_prelaunch_readiness.yml) · [Product collector](docs/ROMAN_PRODUCT_COLLECTOR.md) | Inspect the manifest, byte count, hash and format checks. |
| Can repeated images eliminate false companions? | [Rotation](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/tree/166f7639613ad57a2dd75a508b0dda86cbd050cd/experiments/roman_deblending/rotation) · [Joint fitting](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/tree/166f7639613ad57a2dd75a508b0dda86cbd050cd/experiments/roman_deblending/rotation/joint) | Separate experiment branch, pinned code. Compare recoveries, losses and controls. |
| What is the solar wind doing? | [Hourly observatory](docs/HOURLY_OBSERVATORY.md) · [Magnetic quantities](docs/MAGNETIC_OBSERVABLES_AND_EVENT_REFERENCE.md) | Check timestamps, units, gaps and the reference used. |
| How can I audit a result? | [Teaching engine](docs/TEACHING_ENGINE.md) · [Tests](tests) · [Provenance](provenance) | Trace a reported number to its input and transformation. |

## Read an Actions run

1. Open [Actions](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/actions), choose a workflow and record the branch, commit, run ID and UTC time. The Roman watch retains its original prelaunch filename. Its schedule is every six hours.
2. Read the job summary and source errors. A green check means the job completed. A **PARTIAL** report can still have timed-out collection queries. Their counts remain unknown even if a placeholder says zero.
3. Download the artifact if available. GitHub may require sign-in and artifacts can expire. Record unavailable evidence explicitly. For example, [watch #443](https://github.com/CarlDeanClineSr/NVCPP-Non-Voxelated-Computational-Physics-Portal-/actions/runs/49111092244) completed with two collection timeouts. It supplied no flight image for analysis.
4. A mission listing identifies a service entry. An observation row describes a pointing. A product record identifies a possible file. Only a downloaded, verified file supplies bytes. Validate the ASDF structure, science array, quality flags and calibration before using pixels. A synthetic pass says nothing about archive access.

## Map of this branch

| Folder | Purpose |
|---|---|
| [sources](sources), [config](config) | Find the upstream data sources and acquisition settings. |
| [observatory](observatory), [pipelines](pipelines) | Follow collection, processing and reporting. Start with the [benchmark source](observatory/roman/resolution_experiment.py). |
| [core](core), [historical](historical) | Inspect calculations and historical comparisons. |
| [experiments](experiments) | Review study-specific protocols. The linked joint fitter above lives on its own branch. |
| [tools](tools), [tests](tests) | Inspect utilities and executable checks. Run `python -m pytest -q tests/test_source_resolution_experiment.py` for the first example. |
| [.github/workflows](.github/workflows), [docs](docs), [provenance](provenance) | Check triggers, operating instructions and evidence records. |

For operators, see [Drive setup](docs/DRIVE_VAULT_SETUP.md), [Roman watch design](docs/ROMAN_PRELAUNCH_READINESS.md) and the [complete November 11, 2026 operator guide](docs/OPERATOR_GUIDE_2026-11-11.md). The last document preserves the previous README as a dated snapshot. Check current workflow files for active settings.

## Interpretation rules

For magnetic magnitude B and reference B₀, `chi_B24M = abs((B − B₀) / B₀)` when the reference is valid. Preserve the signed change too. A frozen event reference answers a different question from a rolling baseline. Proposed thresholds remain hypotheses. Never apply this plasma statistic to telescope pixels.

Keep raw inputs, masks, rejected records, software revisions and reasons for abstaining. Keep development separate from withheld tests. A candidate deserves a repeat measurement and an alternative explanation before any discovery claim.
