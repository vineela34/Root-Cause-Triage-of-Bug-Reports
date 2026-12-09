# Final Project Evaluation

## Evaluation Finalized

This summary reports the evaluated results and their scope. The four approved
research questions remain as written in
[FROZEN_RQS.md](docs/final/FROZEN_RQS.md). The cumulative
[findings register](docs/final/FINDINGS_REGISTER.md) and
[data notes](docs/final/DATA_NOTES.md) provide the supporting provenance.

## Key Findings

- **RQ1 — Field importance:** Hard title removal reduced macro-F1 by 0.071245
  for the SVM (95% paired project-cluster CI [-0.103519, -0.031954]) and
  0.064863 for MiniLM plus logistic regression ([-0.116198, -0.023939]).
  These are conditional field-ablation effects, not unique-information
  decompositions. Qwen3 title-only macro-F1 was 0.725712 and is retained as
  supplementary evidence. Across six matched fixed-point keyword-deletion
  configurations, macro-F1 fell by 0.078255–0.156834; each paired interval
  excluded zero. The [RQ3 report](docs/final/RQ3_RESULTS.md) distinguishes
  supervised train-and-test deletion from Qwen inference-only perturbation.
  Historical keyword-only (0.773) and placeholder-only (0.569) baselines lack
  recovered standalone metric outputs and remain reported diagnostics, not
  verified headline comparisons.
- **RQ2 — Sufficiency and selective abstention:** In the 201-report
  human-annotated sample, insufficient reports had a +0.153 observed
  root-cause error-rate difference from sufficient reports (95% project CI
  [-0.022, +0.382]). Confidence ranking had AURC 0.0897 versus 0.0978 for
  confidence × sufficiency; the confidence-minus-combined difference was
  -0.0081 (95% CI [-0.0255, +0.0106]). The intervals do not establish that
  the observed group-error difference is nonzero or that combined ranking
  improves on confidence. Human annotators agreed on 48/50 sufficiency labels
  (96%; κ=0.864499); the held-out sufficiency classifier had ROC-AUC 0.794,
  with insufficient-class recall 0.477 and average precision 0.558 at
  prevalence 0.219. Details and risk–coverage results are in
  [RQ2_RESULTS.md](docs/final/RQ2_RESULTS.md).
- **RQ3 — Model comparison:** The consolidated
  [performance and deletion tables](docs/final/RQ3_RESULTS.md) distinguish
  report/full views and supervised/LLM protocols. Qwen3 deletion-minus-normal
  macro-F1 was -0.156834 for full view and -0.137514 for report view, with
  repository-standard paired project-cluster intervals excluding zero.
  Three-shot minus matched zero-shot was -0.009647
  (95% CI [-0.065967, +0.055266]). The normal/deletion SetFit comparison was
  0.794423/0.716168 (difference -0.078255; 95% CI
  [-0.121584, -0.037150]). Three-shot input tokens were 2.021 times the
  matched zero-shot count and summed per-report latency was 51.78% higher on
  Tesla T4; the saved cost table distinguishes per-report inference aggregates
  from end-to-end wall time. Archived hybrid results, the separate structural
  correction with placeholder masking, and the fresh matched fixed-point
  normal/deletion pair are reported as distinct configurations.
- **RQ4 — Final evaluation:** The study evaluated retrospective restoration
  on 295 reports across 58 projects using five project-grouped folds. One
  LinearSVC per fold was fitted on withheld-text training reports and reused
  across test conditions. B3 matched 252 reports and fell back to B0 for 43.
  B3 minus B0 macro-F1 was +0.009812 (95% CI [-0.036973, +0.049015]); ten
  random-seed reveals had mean 0.609321 (range 0.591361–0.630819), and full
  restoration was 0.627530 as a retrospective reference. The interval spans
  zero, so the protocol does not establish an average benefit. The three-case
  evaluation-only sensitivity yielded +0.010099 (95% CI
  [-0.037004, +0.049735]). See the
  [final RQ4 evaluation](docs/final/FINAL_RQ4_DECISION.md).

## Evaluation Design

Project-disjoint folds keep reports from the same project out of both training
and test, reducing leakage from project-specific language and reporting
conventions. Macro-F1 weights the three root-cause classes equally. Paired
project-cluster bootstrap intervals resample projects rather than individual
reports and preserve condition pairing; they quantify uncertainty conditional
on the saved predictions, not retraining or annotation uncertainty. Results
from different input views are not presented as a single cross-model
leaderboard. The RQ-specific documents provide model representations,
training/inference controls, feature construction, and full-precision tables.

## Experimental Scope

The RQ4 empirical findings concern retrospective information restoration;
the [final evaluation](docs/final/FINAL_RQ4_DECISION.md) defines the claims
and evaluation boundaries.

The wrong-description pilots were feasibility assessments. Structural
compliance was a prerequisite for semantic-quality assessment. Of ten
successful V3 requests across six projects, six outputs failed the word-count
threshold and four were structurally eligible but remained pending human
review. With only four eligible outputs, the predefined eight-of-ten
acceptance criterion could not be reached. The pilot informs generation
feasibility, not classification robustness. The original V1 notebook and
five-row runtime artifacts were not supplied; its 10.86-second median and
zero-retry count are team-reported only. V2 approval was not documented in
the available records.
The [aggregate closure record](results/review_samples/repair_v1/wrong_description_pilots/closure_summary.json)
contains hashes and aggregate outcomes.

## Methodological Considerations

Archived report text is not verified as a filing-time snapshot. The
evaluation-only contamination exclusion changes evaluation membership but not
training-fold exposure. The reconstructed Netty patch-overlap evidence and its
limits are recorded in [F-022](docs/final/FINDINGS_REGISTER.md#f-022--rq4-netty-patch-overlap-reconstructed-inputs-provenance-qualified)
and [CONTAMINATION_RISKS.md](docs/final/CONTAMINATION_RISKS.md).

## Reproducibility Notes

The Qwen3 few-shot and deletion results are preserved in separate versioned
run directories; the original V1 normal and placeholder-masked outputs remain
unchanged. All 28 RQ4 registered input hashes were verified. The
[RQ3 results](docs/final/RQ3_RESULTS.md),
[RQ4 artifact overview](docs/final/RQ4_README.md), and
[validation report](results/rq4/final/validation.json) contain the saved
metrics, input identities, and reproduction details.

Recorded cost includes Tesla T4 hardware for the newer Qwen and few-shot
inference runs and SetFit training; hardware is unspecified in the original
V1 Qwen manifest. Unrecorded compute totals are not estimated.
The tokenizer-only Colab replay notebook is prepared but not executed; no
local tokenizer dependency or model weights were used.

## Independent Human Review

Two reviewers coded 50 frozen Qwen3 report-only errors across 25 projects.
They agreed on 33/50 primary categories (66%; unweighted nominal Cohen's
κ=0.548). Insufficient evidence or root-cause ambiguity was assigned by both
reviewers to 21 reports. The separate 17-case machine-assisted proposal is
not an independent review or adjudication and remains pending team approval.
The [versioned aggregate analysis](results/review_samples/repair_v1/human_evaluation_analysis_v1/)
contains the category distributions, agreement matrix, disagreements, source
hash ledger, and reproducible analysis script; original sheets and detailed
reviewer notes remain private. Reviewer-specific distributions remain
separate; the 17-case proposed adjudication is not incorporated into a
consolidated distribution pending research-team confirmation or revision.

The prespecified three-case review found solution-related information in the
archived inputs, with the report/full views differing for gRPC-Java #6850.
Reviewers agreed on all four structured judgments in each case. The results
are presented with the existing [evaluation-cohort sensitivity](docs/final/CONTAMINATION_RISKS.md#exclusion-sensitivity);
filing-time availability is not established.

The frozen three-case inventory remains
[excluded_urls.csv](results/sensitivity/contamination_exclusion_v1/excluded_urls.csv).
