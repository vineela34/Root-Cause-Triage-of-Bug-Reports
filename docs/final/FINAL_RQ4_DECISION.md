# RQ4 — Integrated Empirical Evaluation

The [findings register](FINDINGS_REGISTER.md) and [RQ4 overview](RQ4_README.md)
link this evaluation to the preserved run artifacts and input audit.

RQ4-B, the deterministic Evidence-Guided Diagnostic Agent (EGDA), complements
but does not alter the retrospective RQ4-A run. Its results are integrated
below and detailed in [F-029](FINDINGS_REGISTER.md#f-029--evidence-guided-diagnostic-agent-egda-verified-new-run)
and [F-030](FINDINGS_REGISTER.md#f-030--egda-saved-output-verification-and-matched-coverage-verified).

## RQ4-B — Evidence-Guided Diagnostic Agent (EGDA)

The evaluated deterministic EGDA combines a project-held-out TF-IDF/LinearSVC
classifier, a training-project sufficiency model, source-linked evidence,
counterfactual verification and selective decisions. Its complete
architecture, tables and provenance are in the [RQ4-B results](RQ4B_RESULTS.md).
On 369 reports, selected evidence retained the original prediction for 360
reports when supplied alone, median selected evidence was 21.36% of report
text. In the 152-report matched random-removal cohort, selected-minus-random
reduction in the fixed predicted-versus-competing-class margin was +0.2768
(95% CI [0.236511, 0.319804]).

On 201 annotated reports, 133 diagnoses contained 36 errors, margin-only
selection at the same coverage contained 35. The EGDA-minus-margin risk
difference was +0.0075 (paired project-cluster 95% CI
[-0.032807, 0.039631]), which does not establish improved selective
performance. Human-span F1 was 0.234243 for selected spans and 0.244085 for
random spans, among 154 human-sufficient reports, selected, random and
first-unit F1 was 0.216125, 0.251439 and 0.111247. Source grounding,
classifier-relative contribution, human evidence overlap and correct
software diagnosis are distinct outcomes. Random-control results apply only
to the matched cohort, 217 reports were unmatched. No Qwen-controlled
performance is reported.

## RQ4-A — Information Restoration Evaluation

RQ4-A evaluates whether supplying omitted diagnostic information changes
root-cause predictions through retrospective information restoration
on 295 reports across 58 projects, rather than a prospective evidence
acquisition interface. Five stratified, project-grouped folds keep all reports
from each codebase together, reducing train/test overlap in project-specific
vocabulary and reporting conventions.

The v2 candidate set excludes comments. Description paragraphs and extracted
code/stack excerpts are candidate units, the latter derive from the same
archived description and can overlap with it. One LinearSVC is fitted per
outer fold on training reports with candidate units withheld. The same fitted
fold model is reused for every test-side condition, so restoration changes
test-time input without condition-specific refitting. Test labels are used
for evaluation, not for selecting the restored unit.

| Condition | Selection or control |
|---|---|
| B0 | Withhold candidate units, no-reveal reference |
| B1 | Restore one randomly selected unit, ten fixed seeds |
| B2 | Restore the shortest eligible unit |
| B3 | Restore a distinct, same-type unit closest in character length to B2, use B0 if no match exists |
| B4 | Select a unit using a field-type preference derived from outer-training unit counts |
| REF | Restore all eligible units, retrospective reference |

The ten B1 seeds characterize sensitivity to random unit choice, B2 provides a
simple shortest-unit reference, and B3 holds unit type approximately constant
while selecting a distinct unit of similar character length. B4 tests whether
an outer-training type preference behaves differently without using held-out
labels. These controls compare single-unit strategies under a shared fitted
model.
Candidate eligibility, type, count, and character length are still derived
from each complete archived report, the simulated requester therefore sees
retrospective metadata that may not be available in practice. B3 is not
uniformly length-matched: it matches 252 reports and falls back to B0 for 43.
B1's ten-seed range describes variation across those seeds, not a confidence
interval. B5 is excluded from policy interpretation because v2 constructs it
from the same shortest-unit choice as B2. It does not reproduce the historical
v1 selector.

The intervals below use paired project-cluster resampling: project IDs are
sampled as clusters and both conditions are scored on the same resampled
projects. This preserves within-project dependence and pairing when estimating
the contrast. The interval is conditional on the saved fold predictions. It
does not quantify model retraining, selection, or archive-construction
uncertainty.

## Key Findings

| Strategy | Macro-F1 | Evaluation role |
|---|---|---|
| B0 — withhold candidate information | 0.598062 | Primary reference, accuracy 0.596610 |
| B3 — same-type, nearest-available-length description unit | 0.607874 | 252 matched reports, B0 used for 43, accuracy 0.610169 |
| B1 — random single-unit reveal | 0.609321 mean | Ten seeds, range 0.591361–0.630819 |
| B2 — shortest-unit control | 0.589120 | Supplementary strategy |
| B4 — training-fold type preference | 0.588960 | Supplementary strategy |
| REF — full-information restoration | 0.627530 | Retrospective reference, accuracy 0.627119 |

B3 minus B0 was +0.009812 macro-F1 (paired project-cluster 95% CI
[-0.036973, +0.049015]), the paired accuracy-difference 95% CI was
[-0.032111, +0.053628]. The interval spans zero, providing an estimate
compatible with effects around zero under this protocol. Paired correctness
changes were 25 beneficial, 21 harmful, and 249 unchanged, consistent with a
small difference in the aggregate point estimate.

## Experimental Scope

The report-only generator checked 4,720 saved predictions across 16
conditions: 295 URLs per condition, 58 projects, five project-separated
folds, valid three-class labels, and one consistent fold model per report.
Recomputed macro-F1 and accuracy matched the saved values within absolute
tolerance `1e-6`.

All 252 successful B3 matches are description units, the remaining 43 reports
retain their B0 predictions. The absolute matched character-length difference
had median 30.5, Q1 10.0, Q3 80.75, and maximum 1,912. The 252-report
common-cohort comparison is descriptive and is not compared directly with
full-cohort scores.

The [three-case evaluation-only sensitivity](CONTAMINATION_RISKS.md#exclusion-sensitivity)
uses 292 reports across 58 projects. B3 minus B0 macro-F1 was +0.010099
(paired project-cluster 95% CI [-0.037004, +0.049735]). The estimate is
consistent with the primary-cohort result, the evaluation-only exclusion does
not change training-fold exposure.

## Methodological Considerations

The primary v2 conditions exclude `comments_model` because its filing-time
availability cannot be established, and archived descriptions are not
verified filing-time snapshots. Code and stack excerpts derive from those
descriptions and may overlap. They are not independent evidence sources.
Candidate metadata comes from each complete archived report, making the
evaluation retrospective rather than a prospective clarification workflow.
RQ4-A does not assess source-linked evidence faithfulness or
developer-facing usefulness. B5 duplicates B2 on all 295 saved predictions,
and the historical v1 selector scores held-out candidate text. Neither
informs the reported policy comparison. Full restoration is a retrospective
reference, not a deployment ceiling.

### Netty patch-overlap reconstruction (F-022)

The RQ4 v2 audits place Netty issue 440 in fold 3 and match the reconstructed
`code_text` and `description_p1` candidate-unit hashes to the unit audit.
Saved predictions lack per-condition input text and most selection IDs,
B4/B1 therefore use source reconstruction and current RNG rather than
independent runtime text logs. This evidence does not establish exact runtime
inputs, token retention, effects on predictions or metrics, post-filing edits,
or final-fix correctness. The
[F-022 record](FINDINGS_REGISTER.md#f-022--rq4-netty-patch-overlap-reconstructed-inputs-provenance-qualified)
and [audit files](../../results/rq4/v2/) retain the condition-level details.

## Manuscript-ready RQ4 synthesis

> RQ4 comprised two complementary evaluations. RQ4-A tested retrospective information restoration on 295 reports across 58 projects using five project-grouped folds. The B3 same-type, nearest-available-length description control matched 252 reports and used B0 for 43, macro-F1 was 0.6079 for B3 and 0.5981 for B0, a difference of +0.0098 (paired project-cluster 95% CI [-0.036973, +0.049015]). Ten random single-unit reveals averaged 0.6093 macro-F1 (range 0.5914–0.6308), and full restoration scored 0.6275 as a retrospective reference. The three-case evaluation-only sensitivity was +0.0101 (95% CI [-0.037004, +0.049735]). RQ4-B evaluated the deterministic Evidence-Guided Diagnostic Agent (EGDA) on 369 reports: selected evidence retained the original prediction in 360/369 inputs. Original-report accuracy was 241/369 (65.31%), compared with 236/369 (63.96%) for evidence-only inputs, median selected evidence was 21.36% of report text. On 152 matched reports, selected-minus-random reduction in the fixed predicted-versus-competing-class margin was +0.2768 (95% CI [0.236511, 0.319804]). Human-span F1 was 0.2342 for selected and 0.2441 for random spans. At 133/201 coverage, EGDA risk was 0.2707 versus 0.2632 for margin-only selection, the risk difference was +0.0075 (95% CI [-0.032807, +0.039631]), not an established improvement. Recorded CPU inference totaled 8.8705 seconds, excluding fitting. These components measure distinct phenomena, restoration, model-relative contribution, source grounding, human-span alignment and correct software diagnosis are not interchangeable, and neither component establishes developer utility.

## Reproducibility Notes

Regenerate the derived report with
[`rq4_finalize_report.py`](../../scripts/rq4_finalize_report.py) from the
repository root:

```powershell
.venv\Scripts\python.exe scripts\rq4_finalize_report.py
```

The report generator checks registered SHA-256 values, reads saved v2
predictions, and writes derived files under `results/rq4/final/`. It does not
fit models or rerun selectors. The [validation report](../../results/rq4/final/validation.json)
records 4,720 predictions across 16 conditions and all 28 registered input
hashes, the [provenance record](../../results/rq4/final/provenance.json)
documents the evaluated cohort and report-generation inputs. The primary,
supplementary, paired-outcome, and bootstrap tables are listed in the
[RQ4 overview](RQ4_README.md).
