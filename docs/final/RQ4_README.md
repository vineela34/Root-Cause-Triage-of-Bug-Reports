# RQ4 — Final Evaluation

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
| REF — full-information restoration | 0.627530 | Retrospective reference |

B3 minus B0 was +0.009812 macro-F1 (paired project-cluster 95% CI
[-0.036973, +0.049015]). In the three-case evaluation-only sensitivity, the
difference was +0.010099 (95% CI [-0.037004, +0.049735]). The full results
report paired accuracy intervals, per-class results, and seed-level outcomes.
The positive point estimate and interval spanning zero do not establish an
average performance benefit under this restoration protocol. Project-cluster
resampling preserves report dependence within projects and pairs the two
conditions; its interval is conditional on the saved fold predictions.

## Methodological Considerations

The study does not evaluate source-linked evidence faithfulness or developer
usefulness; REF is not a prospective ceiling. Archived descriptions are not
verified filing-time snapshots. Code/stack excerpts can overlap descriptions.
The
[Netty patch-overlap reconstruction](FINAL_RQ4_DECISION.md#netty-patch-overlap-reconstruction-f-022)
is source-reconstructed rather than an independent runtime text log.
Evaluation-only sensitivity retains the original training folds.

## Reproducibility Notes

From the repository root, [`scripts/rq4_finalize_report.py`](../../scripts/rq4_finalize_report.py)
verifies registered input hashes and derives report tables from saved
predictions without fitting models. The 28-entry immutable input inventory is
[`docs/rq4/RQ4_ARTIFACT_REGISTER.md`](../rq4/RQ4_ARTIFACT_REGISTER.md).

| Artifact | Contents |
|---|---|
| [table_primary.csv](../../results/rq4/final/table_primary.csv) | B0, B3 with documented fallbacks, B1 ten-seed summary, and REF |
| [Supplementary](../../results/rq4/final/table_supplementary.csv), [subset](../../results/rq4/final/table_matchable_subset.csv), [classwise](../../results/rq4/final/table_classwise.csv) | Additional results |
| [paired outcomes](../../results/rq4/final/paired_outcomes.csv), [intervals](../../results/rq4/final/bootstrap_ci.csv) | Paired comparisons |
| [cohort and controls](../../results/rq4/final/cohort_and_controls.csv), [archive checks](../../results/rq4/final/table_invalid_debug.csv) | Cohort and identity checks |
| [validation](../../results/rq4/final/validation.json), [provenance](../../results/rq4/final/provenance.json) | Hash and generation checks |

The [source audit](RQ4_V2_SOURCE_AUDIT.md) and
[legacy inventory](RQ4_LEGACY_INVENTORY.md) preserve implementation and
historical variant details.
