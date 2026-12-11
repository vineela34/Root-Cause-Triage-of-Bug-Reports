# RQ2 Results

See the cumulative [findings register](FINDINGS_REGISTER.md) for evidence
status and the history of cross-RQ findings.

## Research motivation and design

RQ2 tests whether report-level diagnostic sufficiency provides information
for selective root-cause prediction beyond a classifier's own confidence.
The evaluation separates two questions: whether a model predicts the human
sufficiency label, and whether a sufficiency score ranks root-cause errors
well enough to support abstention. Human labels supervise the sufficiency
classifier only in each fold's training projects, held-out annotations are
the evaluation reference.

## Scope and inputs

RQ2 evaluates report-text sufficiency and selective root-cause prediction using
title plus cleaned description only. The archived text is not verified to be a
filing-time snapshot, so the result is described as title-and-description-only.
Comments, separately linked fixes, and fixing commits are excluded, some
cleaned descriptions nonetheless contain solution-related prose.

The frozen gold file contains 369 reports from 61 projects. Human sufficiency
annotations cover 201 reports from 47 projects: 157 sufficient and 44
insufficient. The annotation sample was stratified by root-cause category and
is not naturally representative. Human labels remain the reference, GPT-6 and
Claude Haiku 5.5 annotations are supplementary model comparisons, not training
ground truth.

## Human category cross-check by report keyword presence

The existing 201 annotations were joined to the original report-view
selection-keyword diagnostic. With no keyword match, 54 of 99 judgments
agreed with gold (54/63 among categorizable judgments). With a match, 83 of
102 agreed (83/94 among categorizable judgments). Unresolved judgments count
as non-agreements in the first denominator. These are associations in a
stratified sample, not independent fix-based label validation: annotators saw
the reports. Cluster-bootstrap intervals and class breakdowns are saved in
the [cross-check outputs](../../results/rq2/runs/repair_human_crosscheck_v1/).

The separate `repair_triage` helper can return a deterministic clarification
when an external policy abstains, it does not select or calibrate a threshold,
and has not been evaluated as an interactive benefit.

On the 50-report sufficiency overlap, Human A and Human B agreed on 48/50
binary judgments (96%), Cohen's κ was 0.864499. This is inter-annotator
agreement on sufficiency labels, not performance of the automated sufficiency
classifier. The saved
[agreement summary](../../results/rq2_annotation_comparison/agreement_summary.csv)
also keeps the supplementary LLM comparisons separate from the human labels.

The root-cause and sufficiency models use project-grouped five-fold
`StratifiedGroupKFold`, seed 42, frozen `all-MiniLM-L6-v2` embeddings, and
logistic regression with balanced class weights. Root-cause training uses all
labeled reports in training projects, sufficiency training uses annotated
reports in training projects. The saved OOF outputs are the evaluation basis.
Grouping by project prevents reports from the same codebase appearing in both
training and held-out folds, reducing optimistic estimates from project-
specific vocabulary and reporting conventions. It targets generalization to
unseen projects, not an independent external test population.

## Verified results

Root-cause macro-F1 was 0.761 on all 369 OOF reports and 0.756 on the same
201-report annotated subset. The sufficiency classifier had F1 0.861 for the
sufficient class at p>=0.5 and ROC-AUC 0.794. For the insufficient class,
precision was 0.500, recall 0.477, F1 0.488, and average precision 0.558
against prevalence 0.219. The always-sufficient F1 baseline was 0.877.
Human-human agreement was high in the 50-report overlap, while the
cross-validated classifier's insufficient-class recall remained below 0.5,
the two statistics describe different stages of the measurement pipeline.

Human-judged sufficiency was associated with observed root-cause errors:

| Human class | Reports | Errors | Accuracy | Error rate |
| --- | ---: | ---: | ---: | ---: |
| Insufficient | 44 | 16 | 0.636 | 0.364 |
| Sufficient | 157 | 33 | 0.790 | 0.210 |

The observed error-rate difference, insufficient minus sufficient, was 0.153.
A paired project-cluster bootstrap with 2,000 attempts produced a 95% interval
of [-0.022, 0.382], with 2,000 usable replicates, 0 invalid replicates, and
47 distinct projects. This is an association, not a causal effect or proof
that sufficiency improves abstention.

Correctness-ranking ROC-AUC was 0.791 for classifier confidence and 0.614 for
predicted sufficiency. Their Spearman correlation was 0.290. Thus the
predicted sufficiency score separated human sufficiency labels better than
chance overall (ROC-AUC 0.794) but ranked root-cause correctness less
effectively than confidence (0.614 versus 0.791). Label discrimination and
error ranking are distinct objectives.

Selective classification ranks reports by a score, retains the
highest-ranked fraction at each coverage level, and measures error risk among
retained predictions. AURC integrates risk across coverage, lower AURC means
a ranking maintains lower error over the coverage range. The analysis used
the same annotated OOF reports and root-cause predictions:

| Ranking | AURC | Error at 90% | Error at 80% | Error at 70% |
| --- | ---: | ---: | ---: | ---: |
| Confidence | 0.0897 | 0.215 | 0.199 | 0.156 |
| Sufficiency | 0.1831 | 0.221 | 0.193 | 0.199 |
| Confidence x sufficiency | 0.0978 | 0.227 | 0.199 | 0.142 |

The product heuristic did not improve AURC over confidence. The observed
confidence-minus-combined AURC difference was -0.0081, with bootstrap CI
[-0.0255, 0.0106]. The product is a ranking heuristic, not a calibrated
probability or a novel algorithm. No score combination or threshold was tuned
on these pooled OOF results.

The [three-case evaluation-only sensitivity](CONTAMINATION_RISKS.md#exclusion-sensitivity)
reduces the annotated cohort to 198 reports / 47 projects. Confidence-minus-
combined AURC is -0.007322 (95% project CI [-0.025290, +0.012138]), and the
insufficient-minus-sufficient error-rate difference is +0.162338
([-0.016689, +0.394376]). The original 201-report results remain primary,
removing evaluation rows does not remove potential training exposure.

## Supplementary human-sufficiency oracle analysis

The versioned [oracle run](../../results/rq2/runs/rq2_sufficiency_oracle_v1/)
is a separate exploratory post-hoc analysis of the same 201 reports and 47
projects. It uses saved OOF predictions and labels only. Human sufficiency is
an oracle unavailable at inference, not a deployable policy. URL-ascending
tie-breaking was used for every ranking.

| Ranking | AURC |
|---|---:|
| Confidence | 0.089718 |
| Predicted sufficiency | 0.183121 |
| Confidence × predicted sufficiency | 0.097833 |
| Human-sufficient first, then confidence | 0.094653 |
| Confidence × human sufficiency | 0.092450 |

| Paired contrast | Difference | Project-cluster 95% CI |
|---|---:|---:|
| Human-sufficient first, then confidence minus confidence AURC | +0.004934 | [-0.017349, +0.021581] |
| Confidence × human sufficiency minus confidence AURC | +0.002731 | [-0.023000, +0.021137] |
| Confidence × predicted sufficiency minus confidence AURC | +0.008115 | [-0.011371, +0.025870] |
| Human-sufficient gate risk minus confidence top-157 risk | +0.025478 | [-0.038097, +0.068066] |

The bootstrap used 5,000 project-cluster percentile replicates with seed 42.
The oracle gate accepts the 157 human-sufficient reports at risk 0.210191,
compared with confidence-ranked risk 0.184713 at the same coverage. Confidence
had ROC-AUC 0.679502 and model-predicted sufficiency had ROC-AUC 0.794007 for
human sufficiency. Human sufficiency had ROC-AUC 0.571160 for root-cause
correctness. The oracle rankings did not improve AURC over confidence, and
the intervals include zero.

This run retains its own bootstrap provenance. Its
confidence-times-predicted-sufficiency contrast is reported in the reverse
direction from the original confidence-minus-combined contrast above. The
point estimate changes sign as expected, while the interval differs because
the supplied analysis uses a separate bootstrap implementation and 5,000
replicates. The original RQ2 outputs and uncertainty estimates are unchanged.
The source input's LF-normalized SHA-256 matches the supplied manifest. No
frozen source file was rewritten.
EGDA-specific human-sufficiency oracle comparisons against margin-ranked
selections are documented separately in the [RQ4-B results](RQ4B_RESULTS.md).

## Evidence-span and truncation audit

The instantiated encoder reports `max_seq_length=256`, the tokenizer reports
`model_max_length=256`. The audit used the same title plus description string
construction as inference and tokenized without re-encoding model outputs.

Across the 369 gold reports, 53 were truncated. Among the 201 annotated
reports, 30 were truncated. Corrected annotated span statuses were:

| Human sufficiency | Empty | Not found | Uncertain | Inside | Partially truncated | Outside |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 0 | 0 | 42 | 0 | 2 |
| 1 | 0 | 0 | 3 | 151 | 1 | 2 |

All 157 sufficient reports had nonempty supporting spans. Three sufficient
reports had supporting spans partially or wholly beyond the encoder window.
Three additional sufficient spans were marked uncertain because exact location
was ambiguous. The audit does not infer token coverage for these cases. Empty
spans are a separate status and are never counted as inside.

Because nearly all classifiable sufficient spans were inside the encoder
window, no chunked-embedding robustness check was implemented. Truncation is
retained as a bounded threat to validity. A future sensitivity analysis would
need a separately fixed aggregation rule, the same project folds and source
text, and no gold-label leakage.

## Reproducibility artifacts

The evaluator and diagnostics are run from the repository root with:

```powershell
.venv\Scripts\python.exe src\rq2_eval.py
.venv\Scripts\python.exe src\rq2_diagnostics.py
.venv\Scripts\python.exe src\rq2_reliability.py
```

The evaluator preserves:

- `results/rq2_oof.csv`
- `results/rq2_evaluation_subset.csv`

The additive diagnostics produce:

- `results/rq2_embedding_truncation_audit_corrected.csv`
- `results/rq2_diagnostic_summary.csv`
- `results/rq2_correctness_by_human_sufficiency.csv`
- `results/rq2_diagnostic_subset.csv`
- [saved metric summary](../../results/rq2_diagnostic_summary.csv)
- [50-report inter-annotator agreement](../../results/rq2_annotation_comparison/agreement_summary.csv)

The prior audit remains preserved as
`results/rq2_embedding_truncation_audit.csv`. Human annotations and the
independent overlap files remain separate from LLM annotations.

## Limitations

These are grouped out-of-fold results, not an untouched independent test set.
The annotation sample is stratified, the sufficiency construct is subjective,
and the category cross-check does not prove that an evidence span establishes
a diagnosis. The bootstrap is conditional on fixed OOF predictions and does
not include retraining or annotation uncertainty. Project-level resampling
preserves within-project dependence and keeps paired policy outcomes together,
it does not account for uncertainty in which projects entered the original
cohort. Human-insufficient reports had a higher observed error rate, but its
interval includes zero. Predicted sufficiency ranked correctness worse than
confidence, and the combined ranking did not improve the primary AURC
comparison. These are informative results for the tested sufficiency scores,
not evidence that confidence-based abstention is itself calibrated or
deployment-ready.

## Context from independent error coding

A separate post-hoc review of 50 frozen Qwen3 report-only zero-shot errors
complements this sufficiency analysis but measures a different construct.
Reviewers categorized observable report–prediction mismatches. They did not
relabel sufficiency, adjudicate gold, or infer model reasoning. Insufficient
evidence and root-cause ambiguity were frequent categories, but their
association with classification errors is descriptive for the sampled errors.
The reviewers agreed on 33/50 primary error categories (66%, unweighted
nominal Cohen's κ=0.547632), with both assigning insufficient evidence or
category ambiguity to the same 21 reports. These categories provide a
qualitative bridge between RQ2's diagnostic-sufficiency construct and RQ3's
classification errors, but they are not the same label or sample. Reviewer
distributions remain separate, the 17-case proposed adjudication is pending
team confirmation or revision and is not included in any consolidated
distribution.
See the [RQ3 error analysis](RQ3_RESULTS.md#independent-human-error-coding)
for the reviewer distributions, agreement, and limits.
