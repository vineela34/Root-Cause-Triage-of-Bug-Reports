# Root-Cause Triage of Bug Reports

This repository contains an empirical study of automated root-cause
classification for software bug reports. It examines field contributions,
diagnostic sufficiency and selective prediction, model comparisons,
retrospective information restoration, and evidence-guided diagnosis.

## Research Questions

The approved research questions are:

**RQ1 – Field Importance**

How important are individual bug-report fields, such as titles and
descriptions, for root-cause classification?

**RQ2 – Sufficiency and Selective Abstention**

Can a model identify when a bug report contains insufficient information for a
reliable diagnosis and abstain from making uncertain predictions?

**RQ3 – Model Comparison**

How do traditional machine learning approaches, few-shot learning methods, and
large language models compare in root-cause classification?

**RQ4 – Evidence-Grounded Earned Diagnosis**

Can models identify decisive diagnostic evidence, faithfully support their
predictions with evidence from bug reports, and improve their diagnosis when
important missing information is restored?

## Dataset and Experimental Design

The study uses the Amadeus GitHub Bug Dataset
([Hirsch and Hofer](https://doi.org/10.5281/zenodo.3973048)). Deduplicating
the 371 supplied labelled rows by issue URL yields 369 reports from 61 Java
projects: 122 concurrency, 121 memory, and 126 semantic. The frozen gold
labels and canonical RQ3 folds are retained as reference inputs. Input
conditions and predictions are versioned separately.

The primary report text combines title and cleaned description. Other
conditions add or isolate fields, including archived comments, extracted
code/stack features, or selected description units. Archived text is not
verified as a filing-time snapshot. Fixing commits establish labels but are
not predictive inputs. The project-specific construction and information
boundaries are documented in [DATA_NOTES.md](docs/final/DATA_NOTES.md).

Where applicable, five project-disjoint folds reduce exposure to project-specific
vocabulary across training and test. Macro-F1 weights the three classes equally.
Paired project-cluster bootstrap intervals preserve condition pairing and
within-project dependence. They are conditional on saved predictions and do not
include retraining or annotation uncertainty. Input views and transformations
are specified in the [RQ3 results](docs/final/RQ3_RESULTS.md).

## Empirical Findings

### RQ1 — Field contribution and lexical sensitivity

Title removal produced the largest observed conditional drop: macro-F1 fell
0.0712 for SVM (paired project-cluster 95% CI [-0.103519, -0.031954])
and 0.0649 for MiniLM ([-0.116198, -0.023939]). These field contrasts do
not decompose unique information. Qwen3 title-only macro-F1 was 0.7257.
Full field results and controls are in
[F-019](docs/final/FINDINGS_REGISTER.md#f-019--canonical-hard-field-ablations-verified-new-runs-exploratory-cis).

The keyword-selected cohort yielded macro-F1 0.7732 from two keyword
indicators. Historical masking leaves visible `<KW>` markers: a new
presence/count classifier scored 0.5583 versus 0.2397 for the
training-fold majority reference. Fixed-point deletion removes matches without
replacement markers. Across six matched model–input configurations, macro-F1
fell 7.83–15.68 percentage points and all paired intervals excluded zero.
This is lexical sensitivity, not automatically train–test leakage: keywords
may carry legitimate diagnostic information as well as selection signals.
Methods and limitations are documented in
[F-028](docs/final/FINDINGS_REGISTER.md#f-028--post-freeze-lexical-diagnostics-verified-new-run).

### RQ2 — Diagnostic sufficiency and selective prediction

Human sufficiency annotations cover 201 reports from 47 projects. On the
50-report overlap, human agreement was 96% (κ=0.864499). The held-out
sufficiency classifier achieved ROC-AUC 0.794 and insufficient-class recall
0.477. AURC was 0.0897 for confidence, 0.1831 for predicted sufficiency,
and 0.0978 for their product (lower is better). Confidence minus product
was -0.0081 (95% CI [-0.0255, +0.0106]). The interval does not establish a
benefit from the product. See [RQ2 results](docs/final/RQ2_RESULTS.md) for
class-specific metrics, fixed-coverage risks, and the annotation audit.

### RQ3 — Model comparison and performance–cost trade-offs

The matched deletion study spans supervised TF-IDF, embeddings, a structural
hybrid, SetFit, and zero-shot Qwen3-8B. Supervised models were retrained under
each input condition. Qwen used fixed weights with perturbed inference text.
Historical and corrected hybrid conditions remain distinct in the
[RQ3 report](docs/final/RQ3_RESULTS.md).

The strongest normal-condition score in the descriptive comparison was
SetFit at 0.7944 macro-F1 (full view). Input views and protocols differ.
Matched Qwen3 three-shot prompting scored 0.7363 macro-F1 versus 0.7460
for zero-shot, a difference of -0.0096 (95% paired project-cluster CI
[-0.065967, +0.055266]). The interval does not establish a classification
benefit. Three-shot inference recorded 2.021 times as many input tokens and
51.78% more summed per-report latency on a Tesla T4. This is a measured
performance–cost trade-off, not end-to-end wall time or monetary cost. The
[RQ3 report](docs/final/RQ3_RESULTS.md) distinguishes input views and model
protocols rather than treating them as one leaderboard.

Two reviewers also coded 50 sampled Qwen3 report-only errors across 25
projects: agreement was 33/50 (66%, Cohen's κ=0.548). Insufficient evidence or
category ambiguity appeared in both reviewers' assessments for 21 reports.
This characterizes the sampled errors, not the model's internal reasoning.
the [error analysis](docs/final/RQ3_RESULTS.md#independent-human-error-coding)
and [three-case archived review](docs/final/CONTAMINATION_RISKS.md#independent-review-of-the-prespecified-cases-f-027)
provide the methods and case-level provenance.

### RQ4 — Information restoration and evidence-guided diagnosis

RQ4 combines two complementary components. **RQ4-A: Information
Restoration** evaluates controlled retrospective additions to archived bug
reports. **RQ4-B: Evidence-Guided Diagnostic Agent (EGDA)** integrates
root-cause classification, diagnostic-sufficiency assessment, source-linked
attribution, counterfactual verification, and selective diagnosis.

RQ4-A covered 295 reports across 58 projects. The same-type, nearest-length
B3 unit matched 252 reports, with B0 used for 43. B3−B0 macro-F1 was +0.0098
(95% paired project-cluster CI [-0.036973, +0.049015]). Ten random reveals
averaged 0.6093 macro-F1. Full restoration scored 0.6275 as a
retrospective reference. The B3 interval spans zero.

RQ4-B evaluated deterministic Evidence-Guided Diagnostic Agent (EGDA) on 369
reports. All selected spans were source-grounded. Selected-evidence-only input
preserved the original prediction for 360/369. Original-report accuracy was
241/369 (65.31%) versus 236/369 (63.96%) with evidence only.
Median selected evidence was 21.36% of report text. For the 152 reports with a
same-field, length-matched random control, selected-minus-random reduction in
the fixed predicted-versus-competing-class margin was +0.2768 (95% CI
[0.236511, 0.319804]). Human-span overlap F1 was 0.2342 for selected spans
and 0.2441 for random spans (difference -0.0098, 95% project CI
[-0.060881, +0.042598]). At 133/201 coverage, EGDA risk was 0.2707 versus
0.2632 for margin-only selection. The risk difference was +0.0075 (95% CI
[-0.032807, +0.039631]), not evidence of improvement. Recorded CPU inference
totaled 8.8705 seconds across 369 reports, excluding model fitting. See
[RQ4 results](docs/final/RQ4_README.md) and the detailed
[RQ4-B results](docs/final/RQ4B_RESULTS.md).

## Empirical Contributions

Across the four questions, the study contributes:

- Project-grouped field-ablation evidence about conditional title, description,
  and comment contributions.
- A documented account of how visible placeholder masking can preserve
  selection-keyword artifacts, followed by fixed-point deletion sensitivity
  analyses across supervised and LLM configurations.
- Human-annotated diagnostic-sufficiency data and an evaluation of
  confidence-based, sufficiency-based, and combined selective-classification
  rankings using risk–coverage analysis and AURC.
- Two-reviewer coding of sampled Qwen3 classification errors, with explicit
  category agreement and evidence-based archived-case review.
- Matched zero-shot and three-shot Qwen3 evaluation with saved-input
  verification and measured token and inference-time overhead.
- Controlled retrospective information-restoration comparisons, including
  random-seed variation, project-cluster uncertainty, and evaluation-cohort
  exclusion sensitivity.
- An evaluated deterministic Evidence-Guided Diagnostic Agent (EGDA) with
  source-offset verification, counterfactual contribution tests, human-span
  alignment, and selective diagnosis. See [F-029](docs/final/FINDINGS_REGISTER.md#f-029--evidence-guided-diagnostic-agent-egda-verified-new-run)
  and [F-030](docs/final/FINDINGS_REGISTER.md#f-030--egda-saved-output-verification-and-matched-coverage-verified).
- Versioned experimental runs, frozen folds, manifests, prediction
  validation, and registered artifact-hash checks to support reproduction.

These are empirical contributions using established model and statistical methods.

## Supplementary exploratory analyses

The supplied [RQ2 human-sufficiency oracle run](results/rq2/runs/rq2_sufficiency_oracle_v1/README.md)
adds five AURC rankings and four paired project-cluster comparisons on the
existing 201-report OOF cohort. Neither human-oracle ranking improved AURC
over confidence, and the intervals include zero. Human sufficiency is not
available to a deployed prediction policy.

The [EGDA component-ablation run](results/rq4_supplementary/egda_component_ablation_v1/RUN_README.md)
uses saved predictions and annotations only. At natural thresholds, the full
policy diagnoses 133/201 reports at risk 0.2707. Margin-only accepts 145/201
at risk 0.2690. At matched 133-report coverage, the saved risk difference
between EGDA and margin ranking remains +0.0075 (95% project-cluster CI
[-0.0328, +0.0396]). The human-sufficiency oracle accepts 119/201 at risk
0.2017, but uses unavailable human labels and is not deployable.

The RQ4-B gates each change the natural acceptance set. Removing the margin,
sufficiency, or evidence-contribution gate adds 48, 9, or 3 reports to the
full policy, respectively. The four-case review draft stays in ignored
`local_only/` because it includes report excerpts and row-level human
evidence references.

The [oracle-versus-margin comparison](results/rq4_supplementary/egda_oracle_margin_comparison_v1/README.md)
compares the natural 119-report human oracle with margin-only top-119
(risk difference -0.0420, 95% project-cluster CI [-0.1248, +0.0279]).
At ranked top-133 coverage, the oracle-first selection includes 14 reports
that fail its gates and has a risk difference of -0.0226 versus margin-only
top-133 (95% CI [-0.0585, +0.0049]). Both intervals include zero. These are
exploratory saved-output comparisons, not deployable oracle performance.
Details are recorded as F-034 in the [findings register](docs/final/FINDINGS_REGISTER.md).

## Reproducibility and Scope

The [data notes](docs/final/DATA_NOTES.md), [findings register](docs/final/FINDINGS_REGISTER.md),
[RQ2](docs/final/RQ2_RESULTS.md), [RQ3](docs/final/RQ3_RESULTS.md), and
[RQ4](docs/final/RQ4_README.md) pages link methods to versioned predictions,
manifests, human-review summaries, and registered hashes. The
[artifact index](results/ARTIFACT_INDEX.csv) lists selected preserved runs.
the [post-freeze lexical manifest](results/rq3/runs/lexical_diagnostics_postfreeze_v1/manifest.json)
documents the later diagnostic. Earlier run versions remain preserved at
their original paths for provenance. They are not current headline findings.
Using the existing environment, run the regression suite from the repository root:

```powershell
.venv\Scripts\python.exe -m pytest -q tests
```

Re-executing model pipelines is distinct from checking saved artifacts and may
require separately obtained data, model dependencies, or hardware. The
post-freeze lexical run requires the separately obtained frozen lexicon at the
hash recorded in its manifest. The optional Qwen-controlled configuration is
separate from the evaluated deterministic EGDA results. No LLM controller
performance is reported.

The results concern this keyword-selected, retrospective dataset and the
registered evaluation protocols. Cross-model scores from different input
views are not strictly controlled comparisons. The three-case exclusion
changes evaluation membership only and cannot remove training-fold exposure.
The wrong-description outputs were a generation-feasibility assessment, not
a classification-robustness experiment. Run-specific provenance and
limitations are documented with the associated results.

## Project Members

- Vineela Pulagam
- Nidhi Jani
- Swarna Susmitha Modugu
