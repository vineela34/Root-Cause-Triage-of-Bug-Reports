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

## Supplementary exploratory component ablation

This post-hoc analysis reuses the saved 201-report OOF predictions and
annotations. It does not refit models, rerun inference, or adjust the fixed
thresholds. Natural operating points apply only the configured gates:
original margin at least 0.2, predicted sufficient, and source-verified
positive fixed-pair margin contribution. The human-sufficiency oracle replaces
the predicted-sufficiency gate with the held-out human label and is not
deployable. Macro-F1 is computed over the three fixed classes and would be
undefined if no reports were accepted. No configuration had zero accepted
reports.

**Table 5.** Natural gate operating points on the 201 annotated reports
(44 human-insufficient, 157 human-sufficient).

| Configuration | Accepted / rejected | Correct / errors | Coverage | Risk | Accepted macro-F1 | Insufficient rejected | Sufficient rejected |
|---|---:|---:|---:|---:|---:|---:|---:|
| Always predict | 201 / 0 | 129 / 72 | 1.0000 | 0.3582 | 0.6437 | 0/44 (0.00%) | 0/157 (0.00%) |
| Margin only | 145 / 56 | 106 / 39 | 0.7214 | 0.2690 | 0.7323 | 21/44 (47.73%) | 35/157 (22.29%) |
| Sufficiency only | 187 / 14 | 120 / 67 | 0.9303 | 0.3583 | 0.6419 | 8/44 (18.18%) | 6/157 (3.82%) |
| Evidence contribution only | 195 / 6 | 125 / 70 | 0.9701 | 0.3590 | 0.6431 | 1/44 (2.27%) | 5/157 (3.18%) |
| Margin + sufficiency | 136 / 65 | 100 / 36 | 0.6766 | 0.2647 | 0.7351 | 26/44 (59.09%) | 39/157 (24.84%) |
| Margin + evidence contribution | 142 / 59 | 103 / 39 | 0.7065 | 0.2746 | 0.7266 | 21/44 (47.73%) | 38/157 (24.20%) |
| Sufficiency + evidence contribution | 181 / 20 | 116 / 65 | 0.9005 | 0.3591 | 0.6410 | 9/44 (20.45%) | 11/157 (7.01%) |
| Complete EGDA | 133 / 68 | 97 / 36 | 0.6617 | 0.2707 | 0.7291 | 26/44 (59.09%) | 42/157 (26.75%) |
| Human-sufficiency oracle | 119 / 82 | 95 / 24 | 0.5920 | 0.2017 | 0.7983 | 44/44 (100.00%) | 38/157 (24.20%) |

Each condition changes natural acceptance. Omitting the margin gate from the
complete policy adds 48 diagnoses, omitting predicted sufficiency adds 9, and
omitting evidence contribution adds 3. None is redundant at the natural
thresholded operating point.

Matched-coverage ranking was specified before interpreting these results.
For each configuration, gate-passing reports rank first, then original margin
descending, then URL ascending. Always-predict has no failed gates and is
ranked by margin and URL. Each row selects exactly 133/201 reports. This is a
ranking comparison, not the natural gate policy and not threshold tuning.

**Table 6.** Paired project-cluster risk differences versus complete EGDA.
The first interval compares natural operating points. The second compares
the predefined 133-report selections. Positive values indicate higher risk
for the named configuration.

| Configuration | Natural risk difference (95% CI) | Matched-133 risk difference (95% CI) |
|---|---:|---:|
| Always predict | +0.0875 [0.0418, 0.1422] | -0.0075 [-0.0396, 0.0328] |
| Margin only | -0.0017 [-0.0203, 0.0221] | -0.0075 [-0.0396, 0.0328] |
| Sufficiency only | +0.0876 [0.0454, 0.1380] | -0.0150 [-0.0305, 0.0000] |
| Evidence contribution only | +0.0883 [0.0410, 0.1450] | -0.0075 [-0.0394, 0.0325] |
| Margin + sufficiency | -0.0060 [-0.0139, 0.0000] | -0.0150 [-0.0305, 0.0000] |
| Margin + evidence contribution | +0.0040 [-0.0139, 0.0280] | -0.0075 [-0.0394, 0.0325] |
| Sufficiency + evidence contribution | +0.0884 [0.0451, 0.1414] | 0.0000 [0.0000, 0.0000] |
| Human-sufficiency oracle | -0.0690 [-0.1176, -0.0318] | -0.0301 [-0.0601, -0.0016] |

Intervals use paired percentile project-cluster bootstrap resampling with
5,000 draws and seed 42. The oracle has different natural coverage from EGDA.
At matched coverage, its ranking includes 14 reports that fail the oracle
gate to reach 133, so that comparison is not an operating policy. The
sufficiency-plus-evidence and complete EGDA matched selections are identical
at 133, although the margin gate changes the natural accepted set.

The human-sufficiency oracle accepts 119 reports at its natural operating
point, rejects all 44 human-insufficient reports, and has risk 0.2017. Its
lower risk is an exploratory oracle comparison, not evidence that a
deployable system can use human labels.

## Supplementary oracle comparison with margin rankings

These saved-output comparisons use the existing 201 annotated reports across
47 projects. The natural human-sufficiency oracle applies the fixed margin,
human-sufficiency, and source-verified positive fixed-pair contribution
gates. Margin-only top-\(n\) selections rank by original margin descending
and URL ascending.
They match coverage but do not represent the oracle's natural gate policy.

**Table 7.** Natural oracle versus margin-only top-119 selection.

| Selection | Accepted | Correct | Incorrect | Coverage | Selective risk |
|---|---:|---:|---:|---:|---:|
| Natural human-sufficiency oracle | 119 | 95 | 24 | 0.5920 | 0.2017 |
| Margin-only top-119 | 119 | 90 | 29 | 0.5920 | 0.2437 |

The oracle-minus-margin risk difference was -0.042017 (paired project-cluster
95% CI [-0.124798, +0.027851]). The interval includes zero.

**Table 8.** Oracle-first ranking versus margin-only top-133 selection.

| Selection | Accepted | Correct | Incorrect | Coverage | Selective risk |
|---|---:|---:|---:|---:|---:|
| Oracle gates first, then margin, top-133 | 133 | 101 | 32 | 0.6617 | 0.2406 |
| Margin-only top-133 | 133 | 98 | 35 | 0.6617 | 0.2632 |

The oracle-ranked-minus-margin risk difference was -0.022556 (paired
project-cluster 95% CI [-0.058538, +0.004935]). The top-133 oracle ranking
includes 14 reports that fail the natural oracle gates. Both comparisons use
5,000 paired project-cluster percentile resamples with seed 42. Both intervals
include zero. These are exploratory retrospective comparisons and do not
establish that human sufficiency improves a deployable policy.

The comparison tables, bootstrap outputs, source hashes, validation report,
and reproduction guide are in the versioned
[oracle-margin run](../../results/rq4_supplementary/egda_oracle_margin_comparison_v1/).
The optional verification ZIP is excluded from Git by the existing `*.zip` rule.

## Supplementary qualitative case review

Four distinct reports were selected by deterministic criteria recorded in the
run manifest. The detailed review includes public URLs, source offsets,
selected excerpts, human references, fixed-pair margins, evidence-only
predictions, sufficiency labels, and decision-gate outcomes. It is stored
under ignored `local_only/egda_component_ablation_v1/` because it includes
row-level human annotation content. The case-selection rules and aggregate
results are in the versioned public run. The review draft is not approved for
publication.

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
| Aggregate run record | [EGDA summary copy](../../results/rq4_supplementary/egda_component_ablation_v1/inputs/core_egda_summary.json), [manifest](../../results/rq4_supplementary/egda_component_ablation_v1/manifest.json), and [validation report](../../results/rq4_supplementary/egda_component_ablation_v1/validation_report.json) |
| Public per-report predictions | [annotation-stripped export](../../results/rq4_supplementary/egda_component_ablation_v1/inputs/public_predictions.csv) and [release manifest](../../results/rq4_supplementary/egda_component_ablation_v1/public_release_manifest.json) |
| Saved-output and policy audit | [aggregate audit summary](../../results/rq4_supplementary/egda_component_ablation_v1/inputs/core_egda_audit_summary.json) |
| Model-refit comparison | Local-only source record, excluded from the public verification bundle |
| Oracle-versus-margin results | [policy metrics](../../results/rq4_supplementary/egda_oracle_margin_comparison_v1/oracle_margin_policy_metrics.csv), [paired bootstrap](../../results/rq4_supplementary/egda_oracle_margin_comparison_v1/paired_project_bootstrap.csv), [run guide](../../results/rq4_supplementary/egda_oracle_margin_comparison_v1/README.md), and [manifest](../../results/rq4_supplementary/egda_oracle_margin_comparison_v1/manifest.json). The optional verification ZIP is excluded from Git. |
| Findings | [Findings register, F-029–F-034](FINDINGS_REGISTER.md) |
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
