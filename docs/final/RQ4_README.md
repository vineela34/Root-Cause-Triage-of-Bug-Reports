# RQ4 — Final Evaluation

## Evaluation Finalized

The retrospective information-restoration study evaluates 295 reports across
58 projects using five project-grouped folds. It compares withheld inputs,
matched description-unit restoration, random single-unit reveals, and a
full-information reference. The [final decision](FINAL_RQ4_DECISION.md)
provides the complete analysis and methodological context.

Each fold uses one LinearSVC trained on project-disjoint reports with
candidate units withheld; that same fitted model scores every test-side
condition. The no-comments candidate units are description paragraphs and
code/stack excerpts extracted from those descriptions. B3 selects a distinct
same-type description unit closest in character length to the B2 shortest-unit
control, with B0 fallback when no match is available. The ten B1 seeds
measure variation across random single-unit choices. Because candidate
availability and metadata come from complete archived reports, this is a
retrospective controlled evaluation, not a prospective acquisition workflow.

## Key Findings

| Strategy | Macro-F1 | Role |
|---|---:|---|
| B0 — withhold candidate information | 0.598062 | Primary reference |
| B3 — same-type, nearest-available-length unit | 0.607874 | 252 matched reports; B0 used for 43 |
| B1 — random single-unit reveal | 0.609321 mean | Ten seeds; range 0.591361–0.630819 |
| B2 — shortest-unit control | 0.589120 | Supplementary comparison |
| B4 — training-fold type preference | 0.588960 | Supplementary comparison |
| REF — full-information restoration | 0.627530 | Retrospective reference |

B3 minus B0 was +0.009812 macro-F1 (paired project-cluster 95% CI
[-0.036973, +0.049015]). In the three-case evaluation-only sensitivity, the
difference was +0.010099 (95% CI [-0.037004, +0.049735]). The full results
report paired accuracy intervals, per-class results, and seed-level outcomes.
The positive point estimate and interval spanning zero do not establish an
average performance benefit under this restoration protocol. Project-cluster
resampling preserves report dependence within projects and pairs the two
conditions; its interval is conditional on the saved fold predictions.

## Experimental Scope

The final evaluation operationalizes retrospective information restoration.
It does not evaluate source-linked evidence faithfulness or developer-facing
usefulness; no claims about those outcomes are made. The full-information row
is a contextual reference, not a prospective performance ceiling.

## Methodological Considerations

Archived descriptions are not verified filing-time snapshots. Unit metadata
is derived from complete archived reports, and code/stack excerpts can overlap
the description. B3 matched character lengths vary across reports. The
[Netty patch-overlap reconstruction](FINAL_RQ4_DECISION.md#netty-patch-overlap-reconstruction-f-022)
is source-reconstructed rather than an independent runtime text log. The
evaluation-only sensitivity retains the original training folds.

## Reproducibility Notes

From the repository root, [`scripts/rq4_finalize_report.py`](../../scripts/rq4_finalize_report.py)
verifies registered input hashes and derives report tables from saved
predictions without fitting models. The 28-entry immutable input inventory is
[`docs/rq4/RQ4_ARTIFACT_REGISTER.md`](../rq4/RQ4_ARTIFACT_REGISTER.md).

| Artifact | Contents |
|---|---|
| [table_primary.csv](../../results/rq4/final/table_primary.csv) | B0, B3 with documented fallbacks, B1 ten-seed summary, and REF |
| [table_matchable_subset.csv](../../results/rq4/final/table_matchable_subset.csv) | Descriptive 252-report common-cohort comparisons |
| [table_supplementary.csv](../../results/rq4/final/table_supplementary.csv) | B1 seeds, B2, and B4 |
| [table_classwise.csv](../../results/rq4/final/table_classwise.csv) | Per-class precision, recall, and F1 |
| [paired_outcomes.csv](../../results/rq4/final/paired_outcomes.csv) and [bootstrap_ci.csv](../../results/rq4/final/bootstrap_ci.csv) | Paired outcomes and project-cluster intervals |
| [cohort_and_controls.csv](../../results/rq4/final/cohort_and_controls.csv) | Cohort, match-length, and source-overlap details |
| [table_invalid_debug.csv](../../results/rq4/final/table_invalid_debug.csv) | B5 archive comparison and identity checks |
| [validation.json](../../results/rq4/final/validation.json) and [provenance.json](../../results/rq4/final/provenance.json) | Cohort, hash, and report-generation checks |

The [source audit](RQ4_V2_SOURCE_AUDIT.md) and
[legacy inventory](RQ4_LEGACY_INVENTORY.md) preserve implementation and
historical variant details.
