# RQ4-B — Evidence-Guided Diagnostic Agent (EGDA)

EGDA evaluates whether report-local evidence can be connected to a
root-cause classifier's decision, tested through counterfactual input
perturbations, and used in a fixed policy for diagnosis or clarification.
The results here describe the evaluated deterministic configuration, not
LLM-controlled orchestration.

## Architecture

```mermaid
flowchart TD
    I["Title + cleaned description"] --> C["TF-IDF + LinearSVC classifier"]
    I --> S["TF-IDF + balanced logistic sufficiency model"]
    C --> P["Predicted class, competing class, fixed-pair margin"]
    C --> A["Approximate normalized TF-IDF attribution"]
    I --> A
    A --> V["Verify source field, quote, and character offsets"]
    V --> X["Re-score after removal and evidence-only retention"]
    C --> X
    S --> D{"Margin ≥ 0.2, sufficient, positive removal margin drop?"}
    X --> D
    P --> D
    D -->|yes| G["Issue predicted root-cause category"]
    D -->|no| Q["Request reproduction information"]
```

**Figure 1.** Evaluated deterministic EGDA workflow. The diagram describes
the classification, sufficiency, source-linked attribution, fixed-pair
counterfactual, and diagnosis-or-clarification steps. It does not depict an
LLM controller or measured performance.

The classification vectorizer uses unigram and bigram TF-IDF
(`min_df=2`, `sublinear_tf=True`) with `LinearSVC(random_state=42)`.
A separate TF-IDF vectorizer and class-balanced logistic regression estimate
diagnostic sufficiency. Each fold fits both models using outer-training
projects only, the sufficiency model uses only training-project human
annotations. Held-out labels and annotations are evaluation references, not
inference inputs.

For the predicted class \(c\) and its original highest-scoring competitor
\(r\), the classifier margin is \(m(x)=s_c(x)-s_r(x)\). Evidence attribution
ranks sentence-like units using approximate normalized TF-IDF feature
contributions to that fixed class-pair score difference. Repeated features
are apportioned by their occurrences within each unit, cross-unit bigrams
are not attributed.
Selected quotes are checked against source fields and character offsets.
Removal and evidence-only retention are scored using the same fitted
classifier. Evidence-only input contains the selected excerpt in its source
field, the formatted-field separator, and an empty other field, no other
report text is retained. The contribution measure is
\(m(x)-m(x\setminus e)\), with \(c\) and \(r\) held fixed after perturbation,
it is not a recomputed multiclass margin or a probability.

The evaluated policy issues a diagnosis only when the original margin is at
least 0.2, the sufficiency model predicts sufficient information, and
removing the selected unit reduces that fixed-pair margin. Otherwise. It
requests reproduction information using a fixed question. Developer
responses and the effectiveness of clarification were not evaluated.

## Evaluation design

Classification and attribution use 369 reports from 61 projects with the
canonical five project-disjoint folds. The sufficiency and human-alignment
analyses use 201 annotations from 47 projects. Paired project-cluster
intervals use 5,000 resamples with seed 42 and condition on the saved
out-of-fold predictions.

The random-removal control uses a distinct candidate unit from the same
source field, within `max(20 characters, 25% of selected length)`, selected
deterministically by URL. Human alignment uses character-overlap F1 against
uniquely locatable `evidence_span` references, its random control has the
same character budget, while the first-unit control is truncated to that
budget.

## Classification and evidence retention

**Table 1.** Full-input classification performance and evidence retention
across the 369-report evaluation cohort (61 projects).

| Measure | Result |
|---|---:|
| Reports | 369 |
| Macro-F1 | 0.6546 |
| Weighted-F1 | 0.6542 |
| MCC | 0.4808 |
| Original-report accuracy | 241/369 (65.31%) |
| Source-offset verified selections | 369/369 |
| Original prediction retained with selected evidence alone | 360/369 (97.56%) |
| Evidence-only accuracy | 236/369 (63.96%) |
| Median selected-text proportion | 21.36% (Q1 11.24%, Q3 37.90%) |
| Summed CPU inference latency | 8.8705 seconds |
| Median per-report inference latency | 22.116 ms |

Latency excludes model fitting and is not an end-to-end deployment measure.
Prediction retention includes incorrect predictions. It is distinct from
evidence-only accuracy and software-diagnosis correctness.
Evidence-only accuracy is 5/369 reports lower than original-report accuracy
(63.96% versus 65.31%, a 1.36 percentage-point difference). The 360/369
retention result instead measures whether the predicted label stayed the
same, regardless of correctness.

## Counterfactual contribution and human alignment

**Table 2.** Paired project-cluster comparisons for model-relative
counterfactual contribution and human-reference overlap. Matched sample sizes
and project counts are shown, intervals use 5,000 project resamples (seed 42).

| Comparison | Reports | Projects | Difference | Paired project-cluster 95% CI |
|---|---:|---:|---:|---|
| Selected minus matched-random margin reduction | 152 | 44 | +0.2768 | [0.236511, 0.319804] |
| Selected minus random human-overlap F1 | 198 | 46 | -0.0098 | [-0.060881, 0.042598] |
| Selected minus first-unit human-overlap F1 | 198 | 46 | +0.1145 | [0.057640, 0.164212] |

Mean character-overlap F1 across the 198 uniquely locatable references was
0.2342 for selected spans, 0.2441 for equal-length random spans, and
0.1198 for first-unit spans. The selected-versus-random interval spans
zero. The first-unit result is affected by its smaller evidence budget in
114/198 cases.

Among the 154 uniquely locatable human-sufficient references, mean
selected/random/first-unit F1 was 0.2161/0.2514/0.1112. The other
44 eligible references are from human-insufficient reports with
`inferred_category=none`, their spans are contextual evidence, not necessarily
support for a root-cause category. All 201 annotations had nonempty evidence
references, 198 were uniquely locatable, three ambiguous, and none
unlocatable.

The matched random-removal result applies to 152 reports only. Of 217
unmatched reports, 115 had no distinct alternative in the selected field and
102 had alternatives outside the length tolerance. It should not be
generalized to the unmatched reports.

## Selective diagnosis

**Table 3.** Selective classification on the 201 annotated reports
(47 projects), always-predict accuracy is the all-report reference.

| Policy | Accepted | Correct | Errors | Coverage | Risk | Accepted macro-F1 | Accepted MCC |
|---|---:|---:|---:|---:|---:|---:|---:|
| Always predict | 201 | 129 | 72 | 100.00% | 0.3582 | 0.6437 | 0.4652 |
| Margin-only | 133 | 98 | 35 | 66.17% | 0.2632 | 0.7388 | 0.6094 |
| EGDA | 133 | 97 | 36 | 66.17% | 0.2707 | 0.7291 | 0.5957 |

EGDA-minus-margin risk difference was +0.007519 (paired project-cluster
95% CI [-0.032807, 0.039631]). The comparison does not establish improved
or equivalent selective performance. Margin-only ranking uses descending
original classification margin with ascending URL for ties.

AURC was 0.2010 for margin-only ranking and 0.2061 for EGDA's ordering
(accepted diagnoses first, then descending margin within decision groups).
Both use mean risk over all 201 nonzero coverage points, lower values are
preferred. The difference is descriptive. The matched-coverage bootstrap
resamples projects and evaluates each fixed accepted set within each
resample, so coverage can differ between policies in bootstrap replicates.

The separate sufficiency classifier was correct on 159/201 reports (79.10%),
compared with 157/201 (78.11%) for the always-sufficient reference. Its
Cohen's \(\kappa\) was 0.1903 and insufficient-class recall was 8/44
(18.18%). **Table 4.** EGDA sufficiency-model confusion matrix on the 201
annotated reports, rows are human labels and columns are predicted labels.
Both are ordered insufficient/sufficient.

| Human label | Predicted insufficient | Predicted sufficient |
|---|---:|---:|
| Insufficient | 8 | 36 |
| Sufficient | 6 | 151 |

This is the EGDA sufficiency model, not the separate embedding-based RQ2
model. The low recall for insufficient reports limits the effectiveness of
this decision gate.

## Publication figure and table inventory

| Item | Location | Manuscript preparation note |
|---|---|---|
| Figure 1 — deterministic EGDA workflow | Architecture diagram above | Conceptual Mermaid diagram, no quantitative axes or inferred performance. |
| Table 1 — classification, evidence retention, and latency | Classification and evidence-retention section | Separates prediction retention from full-input and evidence-only accuracy. |
| Table 2 — counterfactual contribution and human alignment | Counterfactual and human-alignment section | Includes matched \(n\), project counts, fixed-pair definition, and paired project-cluster intervals. |
| Table 3 — selective diagnosis and margin-only comparison | Selective-diagnosis section | Uses 201 annotations and fixed 133/201 coverage for the two selective policies. |
| Table 4 — sufficiency classifier confusion matrix | Selective-diagnosis section | Rows are human labels, columns are model predictions. |

No separate publication PNG/SVG/PDF plot files are present in the repository
for these results. The embedded diagram is the available figure, no
unrecorded execution traces or synthetic visual measurements are used.

## Interpretation and boundaries

The selected-versus-random margin result supports model-relative contribution
under the defined removal intervention in the matched cohort. It does not
establish that a selected span explains the software defect. Source
traceability, classifier contribution, human-span overlap, and root-cause
correctness are distinct measurements. The dataset is keyword-selected, and
archived text is not verified as the exact filing-time snapshot. The
evaluation does not measure developer utility or a prospective acquisition
workflow.

## Saved artifacts and provenance

| Artifact | Record |
|---|---|
| Aggregate run record | [summary](../../results/rq4b/egda_v1/summary.json) and [manifest](../../results/rq4b/egda_v1/manifest.json) |
| Public per-report predictions | [public_predictions.csv](../../results/rq4b/egda_v1/public_predictions.csv) and [release manifest](../../results/rq4b/egda_v1/public_release_manifest.json) |
| Saved-output and policy audit | [egda_audit_v1](../../results/rq4b/egda_audit_v1/) |
| Model-refit comparison | [egda_refit_v1](../../results/rq4b/egda_refit_v1/) |
| Findings | [F-029](FINDINGS_REGISTER.md#f-029--evidence-guided-diagnostic-agent-egda-verified-new-run), [F-030](FINDINGS_REGISTER.md#f-030--egda-saved-output-verification-and-matched-coverage-verified) |
| Artifact index | [ARTIFACT_INDEX.csv](../../results/ARTIFACT_INDEX.csv) |

The run manifests register hashes for the frozen gold data, canonical folds,
annotation source, implementation and saved outputs. The original
per-report prediction table contains private annotation membership and labels,
the public export removes those columns without changing model predictions.
The per-report human-alignment table and annotation/model files remain
excluded from version control. Reproducing the annotation-based analyses or
model fitting requires the annotation source matching the recorded hash.
The artifact index records the current storage paths, original run IDs and
execution-time paths remain in their frozen manifests.
The documented results are from saved outputs, no LLM inference is included.
