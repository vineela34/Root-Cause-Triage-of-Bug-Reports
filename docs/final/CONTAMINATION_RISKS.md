# Methodological Considerations: Archived Report Inputs

## Prespecified Case Review Sample

The three URLs below were selected by the pre-existing fix-reference screening
rule before the exclusion sensitivity analysis. The machine-readable list is
[excluded_urls.csv](../../results/sensitivity/contamination_exclusion_v1/excluded_urls.csv).
The list is not an exhaustive audit of the 369 reports.

| Public issue | Affected source fields | Matched passage and screening reason | Case-level observation and provenance |
|---|---|---|---|
| [netty/netty#440](https://github.com/netty/netty/issues/440) | `description`, `description_clean` | “I made a fix in” and “The issue seems fixed”; the raw description also contains a code example. | The archive links [commit 6421bd388521945329b2bffa15a4636a59ca2b49](https://github.com/netty/netty/commit/6421bd388521945329b2bffa15a4636a59ca2b49) as `referenced`. All five nonblank added lines of its public one-file patch occur in the raw issue body after whitespace normalization; neither longer added line occurs in the cleaned description or `comments_model`. The reconstructed RQ4 units and runtime-input limits are recorded under [RQ4 Netty patch-overlap reconstruction](#rq4-netty-patch-overlap-reconstruction-f-022). |
| [grpc/grpc-java#6850](https://github.com/grpc/grpc-java/issues/6850) | `description`, `stack_text` | “could be fixed in Netty” matched the screening rule in a line containing an exception name. | The text is a hypothetical proposal, not an asserted completed fix. It is absent from `description_clean`; extracted stack text is not fed to the hybrid, although its frozen stack-presence flag is. |
| [google/ExoPlayer#789](https://github.com/google/ExoPlayer/issues/789) | `description`, `description_clean` | “This can be fixed by rearranging the calculation” matched the screening rule; the raw description also gives a code example. | The proposal remains in cleaned input while the code example was removed. Whether it was the final resolution or present at filing is unverified. |

These observations come from archive screening and targeted inspection. They
do not establish target-label leakage, final-fix correctness, or post-filing
edits; the archived fields are not verified filing-time snapshots. Independent
case adjudication is distinct from this computational review. The accepted
hybrid used cleaned text rather than raw code. Separately linked fixing
commits and resolution artifacts are excluded from ordinary classification
inputs.

## Independent review of the prespecified cases (F-027)

Two reviewers agreed on all four structured judgments for each case (12/12
field-level matches across three reports); their free-text explanations were
not identical. The following synthesis separates description-derived
proposals from comment-derived discussion and was checked against the saved
model inputs and linked public patches. The reviewers' correspondence ratings
are preserved as judgments; the patch descriptions below report direct source
inspection, not a new reviewer consensus.

| Case | Description-derived information | Comment-derived information and evaluated views | Linked-patch comparison | Filing-time evidence |
|---|---|---|---|---|
| [netty/netty#440](https://github.com/netty/netty/issues/440) | The description says a fix was made. Cleaning retains the claim but removes the code example; the report view contains the claim. | The modeled comments contain maintainer confirmation, so the full view includes both sources. | Both reviewers rated correspondence **Full**. The patch sets `ST_CLOSED` only when `super.setClosed()` succeeds, functionally aligning with the report claim; that implementation is not present in the evaluated text. | Not verifiable from the archived fields. |
| [grpc/grpc-java#6850](https://github.com/grpc/grpc-java/issues/6850) | The raw description proposes unbinding after `InterruptedException`; the cleaned report input omits this proposal. | The comments discuss closing the channel after an interrupted wait; this comment-derived discussion is present in the full view only. | Both reviewers rated correspondence **Partial**. The linked patch uses `future.awaitUninterruptibly()` and checks bind success; it does not implement either proposed unbind or explicit close action. | Not verifiable from the archived fields. |
| [google/ExoPlayer#789](https://github.com/google/ExoPlayer/issues/789) | The description proposes rearranging timestamp arithmetic. Cleaning retains the high-level proposal but omits the code example; both views include the description. | No separate comment-derived remedy was identified by the reviewers. | Both reviewers rated correspondence **Partial**. The patch uses `Util.scaleLargeTimestamp(cumulativeTime, 1000, timescale)`, a related overflow-safe implementation rather than the proposed literal arithmetic. | Not verifiable from the archived fields. |

For gRPC-Java #6850, the report's proposed unbinding and the comments'
channel-close discussion are distinct from the patch's wait-to-completion
solution. The three-case review is targeted evidence, not a prevalence
estimate, and issue or commit dates do not establish the archived text at
filing. The case summary and privacy-reviewed aggregate outputs are in the
[archived-report assessment summary](../../results/review_samples/repair_v1/human_evaluation_analysis_v1/archived_report_assessment_summary.csv)
and [versioned human-review analysis](../../results/review_samples/repair_v1/human_evaluation_analysis_v1/).

## RQ4 Netty patch-overlap reconstruction (F-022)

In the frozen RQ4 v2 cohort, Netty issue 440 is in fold 3. Both substantial
added lines from its linked public patch occur after whitespace normalization
in reconstructed `code_text` and `description_p1`; all three candidate-unit
hashes match the saved unit audit. The control-match audit identifies
`code_text` as B2. The registered runner restores it for B2/B5 and all eligible
units for REF. The two lines are also found in B4 and B1 seeds 1, 2, 4, 5, 6,
8, and 9, but not B0 or B3 fallback. Reconstructed folds match all 295
assignments.

Saved predictions lack per-condition input text and most selection IDs, so
B4/B1 use source-based reconstruction and current RNG rather than independent
runtime text logs. Candidate availability under the registered rules does not
establish exact runtime inputs, token retention, effects on predictions or
metrics, post-filing edits, or final-fix correctness. See the detailed
[F-022 provenance record](FINDINGS_REGISTER.md#f-022--rq4-netty-patch-overlap-reconstructed-inputs-provenance-qualified)
and [final evaluation](FINAL_RQ4_DECISION.md).

The primary cohorts and saved predictions remain unchanged. The following
analysis excludes the three URLs only at evaluation time, without retraining
or tuning; it does not alter training-fold exposure.

## Exclusion sensitivity

Run `contamination_exclusion_v3` uses the frozen list and saved predictions.
Class counts are ordered concurrency / memory / semantic:

| Evaluation cohort | Original reports / projects / class counts | Excluded reports / projects / class counts |
|---|---|---|
| RQ3 and RQ2 full OOF | 369 / 61 / 122, 121, 126 | 366 / 61 / 121, 120, 125 |
| RQ2 annotated | 201 / 47 / 67, 67, 67 | 198 / 47 / 66, 66, 66 |
| RQ4 | 295 / 58 / 98, 98, 99 | 292 / 58 / 97, 97, 98 |

| Primary comparison or metric | Original | Excluded | Change in estimate |
|---|---:|---:|---:|
| Fixed hybrid normal macro-F1 | 0.757513 | 0.760935 | +0.003422 |
| Fixed hybrid deletion macro-F1 | 0.644323 | 0.647104 | +0.002780 |
| Fixed hybrid deletion minus normal macro-F1 | -0.113189 | -0.113831 | -0.000642 |
| Qwen full minus report, normal macro-F1 | +0.010613 | +0.011078 | +0.000465 |
| RQ2 annotated root-cause macro-F1 | 0.755738 | 0.762435 | +0.006697 |
| RQ2 confidence minus combined AURC | -0.008115 | -0.007322 | +0.000793 |
| RQ2 insufficient minus sufficient error rate | +0.153445 | +0.162338 | +0.008893 |
| RQ4 B0 macro-F1 | 0.598062 | 0.597397 | -0.000664 |
| RQ4 B3 macro-F1 | 0.607874 | 0.607497 | -0.000377 |
| RQ4 B3 minus B0 macro-F1 | +0.009812 | +0.010099 | +0.000288 |

Paired project-cluster 95% intervals, original then excluded, are: fixed hybrid
[-0.154098, -0.062141] and [-0.152648, -0.065863]; Qwen normal comments
[-0.020990, +0.052200] and [-0.020724, +0.052911]; RQ2 AURC difference
[-0.025497, +0.010602] and [-0.025290, +0.012138]; RQ2 error-rate difference
[-0.021510, +0.382430] and [-0.016689, +0.394376]; RQ4 B3 minus B0
[-0.036973, +0.049015] and [-0.037004, +0.049735]. RQ4's B1 ten-seed
macro-F1 mean changed from 0.609321 (range 0.591361–0.630819) to 0.610233
(range 0.593925–0.633847); full restoration changed from 0.627530 to 0.627544.
These estimates describe the effect of evaluation-set exclusion and do not
assess the historical provenance of training inputs.

For the newly received matched SetFit predictions, the 369-report
deletion-minus-normal macro-F1 difference is -0.078255 (95% project CI
[-0.121584, -0.037150]); on the 366-report excluded cohort it is -0.084413
([-0.127438, -0.046451]). Normal/deletion macro-F1 changes from
0.794423/0.716168 to 0.798246/0.713833. The separate
[SetFit sensitivity run](../../results/sensitivity/setfit_delete_full_001_exclusion_v3/manifest.json)
uses the same frozen exclusion list and saved predictions, with no retraining.
It cannot remove possible training-time exposure.

[Classification metrics](../../results/sensitivity/contamination_exclusion_v3/classification_metrics.csv),
[metric changes](../../results/sensitivity/contamination_exclusion_v3/metric_changes.csv),
[paired RQ3/RQ4 intervals](../../results/sensitivity/contamination_exclusion_v3/paired_macro_f1.csv),
[RQ2 metrics](../../results/sensitivity/contamination_exclusion_v3/rq2_metrics.csv),
[RQ2 paired intervals](../../results/sensitivity/contamination_exclusion_v3/rq2_paired_aurc.csv),
[human cross-check](../../results/sensitivity/contamination_exclusion_v3/rq2_human_crosscheck.csv)
and [manifest](../../results/sensitivity/contamination_exclusion_v3/manifest.json)
contain the complete saved-output comparisons and input hashes. Qwen's invalid
predictions remain incorrect. Historical placeholder-masked comparisons remain
historical, not deletion results. RQ1/classical rows without reliably URL-keyed
condition predictions cannot safely be recomputed by matching labels alone.

Versions 1 and 2 are retained as earlier analyses: v1 used a different
bootstrap draw method, and v2 omitted the RQ2 sufficiency-group contrast.
Version 3 includes both contrasts and uses the registered comparison method.
A comprehensive retrospective information-boundary review is outside the
scope of this saved-prediction sensitivity.

## Qwen3 few-shot and deletion imports

The [few-shot run](../../results/rq3/runs/qwen3_8b_fewshot_colab_v1/) excludes
the three prespecified URLs from demonstration candidates while retaining all
369 reports in primary evaluation. Each fold uses one demonstration per class
from training projects only. The matched zero-shot and three-shot conditions
use identical target input hashes. The 366-report evaluation-only sensitivity
is saved separately at
[`qwen3_8b_fewshot_colab_v1_exclusion_v1`](../../results/sensitivity/qwen3_8b_fewshot_colab_v1_exclusion_v1/);
it does not alter primary predictions or training folds.

The [fixed-point deletion run](../../results/rq3/runs/qwen3_8b_zeroshot_delete_v2_fixedpoint/)
has no residual selection-keyword matches or placeholders in deletion inputs.
Its full and report contrasts are reported in [RQ3_RESULTS.md](RQ3_RESULTS.md)
on both the primary and evaluation-only cohorts. The separate
[Qwen deletion exclusion run](../../results/sensitivity/qwen3_8b_zeroshot_delete_v2_fixedpoint_exclusion_v1/)
removes the three cases at evaluation only. Deletion can also remove
legitimate diagnostic evidence; interpret the comparisons as sensitivity to
input construction.

The separate wrong-description generation feasibility assessment is recorded
in [F-025](FINDINGS_REGISTER.md#f-025--wrong-description-generation-feasibility-verified-pilot-outcomes)
and its [aggregate closure record](../../results/review_samples/repair_v1/wrong_description_pilots/closure_summary.json);
it is not part of this contamination analysis.
