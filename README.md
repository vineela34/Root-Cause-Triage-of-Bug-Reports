# Root-Cause Triage of Bug Reports

This repository contains an empirical study of automated root-cause
classification for software bug reports. It examines which report fields
support classification, how diagnostic sufficiency relates to selective
prediction, how supervised and language-model approaches compare, and what
controlled retrospective restoration of withheld report information changes.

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
verified as a filing-time snapshot; fixing commits establish labels but are
not predictive inputs. The project-specific construction and information
boundaries are documented in [DATA_NOTES.md](docs/final/DATA_NOTES.md).

RQ3 distinguishes report-only (title plus cleaned description), run-specific
full-view inputs, supplementary title-only Qwen3 inference, historical
placeholder masking with visible `<KW>` markers, and fresh fixed-point keyword
deletion. Placeholder masking retains marker information and is not equivalent
to deletion. Full-view representations vary by model and are not assumed to be
identical text inputs.

Where applicable, evaluation uses five project-disjoint folds. Keeping every
report from a project within one fold reduces leakage of project-specific
vocabulary and issue-reporting conventions and estimates transfer to projects
not used for training. Macro-F1 weights the three root-cause classes equally;
accuracy, weighted-F1, MCC, class-level scores, and invalid-output counts
provide complementary views. For paired contrasts, project-cluster bootstrap
resampling keeps reports from a sampled project together and scores both
conditions on the same resampled projects. These intervals describe
uncertainty conditional on the saved out-of-fold predictions; they do not
include retraining, annotation, or model-selection uncertainty.

## Empirical Findings

### RQ1 — Field contribution and lexical sensitivity

The RQ1 hard-field protocol reports macro-F1 for the full input and after
removing one field:

| Model | Full | No title | No description | No comments |
|---|---:|---:|---:|---:|
| SVM | 0.689154 | 0.617909 | 0.668957 | 0.654642 |
| MiniLM + logistic regression | 0.769432 | 0.704568 | 0.739566 | 0.758440 |

These are RQ1-specific input constructions and are not directly interchangeable
with the fresh matched SVM and MiniLM baselines in RQ3. Full field-level
contrasts and project-cluster intervals are in
[F-019](docs/final/FINDINGS_REGISTER.md#f-019--canonical-hard-field-ablations-verified-new-runs-exploratory-cis).

Title removal produced the largest observed drop for both models. The paired
project-cluster intervals were [-0.103519, -0.031954] for SVM and
[-0.116198, -0.023939] for MiniLM. Description and comment omissions also
reduced the point estimates, but these effects are conditional field
contrasts, not a decomposition of unique information; archived comments are
not verified as available at filing time. The historical SVM leave-one-in
scores were 0.618876 for title, 0.533202 for description, and 0.441079 for
comments; that saved table has no confidence intervals. Qwen3 title-only
macro-F1 was 0.725712 and is retained as supplementary RQ1 evidence.

The gold set was selected in part through keyword search, so selection
keywords can be both genuine diagnostic evidence and selection-induced
predictive artifacts. Earlier placeholder masking retained a visible marker
and is not evidence of keyword-independent robustness. The fixed-point
deletion analysis repeatedly applies the frozen lexicon until no matches
remain, avoiding the residual matches left by a single pass. Across six
matched model–input configurations, deletion reduced macro-F1 by 7.83–15.68
percentage points; every registered paired project-cluster interval was below
zero. This establishes lexical sensitivity under the tested constructions,
not that the terms are exclusively spurious or that deletion isolates a
causal mechanism. Historical keyword-only and placeholder-only baseline
values remain reported diagnostics because their standalone metric outputs
were not recovered; they are not treated as verified headline comparisons.

### RQ2 — Diagnostic sufficiency and selective prediction

Human sufficiency annotations cover 201 reports from 47 projects (157
sufficient, 44 insufficient) in a stratified sample. Insufficient reports
had a 0.153 higher observed root-cause error rate than sufficient reports,
but the 95% project-cluster interval [-0.022, 0.382] includes zero. This is
descriptive evidence of an association, not proof that insufficiency causes
errors. Human A and Human B agreed on 48/50 sufficiency judgments (96%;
Cohen's κ=0.864499). The held-out sufficiency classifier had ROC-AUC 0.794;
for the insufficient class, recall was 0.477 and average precision was 0.558
at prevalence 0.219. Human agreement and automated detection measure
different stages and are not interchangeable.

On the same annotated out-of-fold predictions, confidence ranked correctness
better than predicted sufficiency or their product: AURC was 0.0897 for
confidence, 0.1831 for sufficiency, and 0.0978 for the combined ranking
(lower is better). Confidence-minus-combined AURC was -0.0081 (95% CI
[-0.0255, +0.0106]), so the study does not establish an improvement from the
product heuristic. AURC summarizes error risk across coverage levels; the
correctness-ranking ROC-AUC was 0.791 for confidence and 0.614 for predicted
sufficiency. The full [RQ2 results](docs/final/RQ2_RESULTS.md) report
fixed-coverage risks, class-specific sufficiency performance, and the
annotation and truncation audits.

### RQ3 — Model comparison and performance–cost trade-offs

The matched fixed-point deletion results span supervised TF-IDF and
embedding-based models, a hybrid structural model, SetFit, and zero-shot
Qwen3-8B. Within each condition pair, deletion reduced macro-F1 by 0.078255
to 0.156834, with all six registered paired project-cluster intervals below
zero. Supervised configurations retrained under each input condition; Qwen
used the same frozen model with perturbed inference text. The interpretation
therefore distinguishes training-and-test interventions from
inference-only perturbations.
Historical hybrid outputs, the separate structural correction with
placeholder masking, and the fresh matched structural normal/deletion runs
remain distinct in the [RQ3 report](docs/final/RQ3_RESULTS.md).

Matched Qwen3 three-shot prompting scored 0.736327 macro-F1 versus 0.745975
for zero-shot, a difference of -0.009647 (95% paired project-cluster CI
[-0.065967, +0.055266]). The interval does not establish a classification
benefit. Three-shot inference recorded 2.021 times as many input tokens and
51.78% more summed per-report latency on a Tesla T4. This is a measured
performance–cost trade-off, not end-to-end wall time or monetary cost. The
[RQ3 report](docs/final/RQ3_RESULTS.md) distinguishes input views and model
protocols rather than treating them as one leaderboard.

Two reviewers also coded 50 sampled Qwen3 report-only errors across 25
projects: agreement was 33/50 (66%; Cohen's κ=0.548). Insufficient evidence or
category ambiguity appeared in both reviewers' assessments for 21 reports.
This characterizes the sampled errors, not the model's internal reasoning;
the [error analysis](docs/final/RQ3_RESULTS.md#independent-human-error-coding)
and [three-case archived review](docs/final/CONTAMINATION_RISKS.md#independent-review-of-the-prespecified-cases-f-027)
provide the methods and case-level provenance.

### RQ4 — Retrospective information restoration

The final RQ4 evaluation covers 295 reports across 58 projects. A
same-type, nearest-available-length description unit (B3) was matched for
252 reports; 43 used the no-reveal B0 fallback. B3 minus B0 macro-F1 was
+0.009812 (paired project-cluster 95% CI [-0.036973, +0.049015]). The
interval spans zero, so this protocol does not establish a general
classification benefit from a single restored unit. Ten random-unit reveals
had mean macro-F1 0.609321 (range 0.591361–0.630819); full restoration scored
0.627530 as a retrospective reference. Evaluation-only exclusion of three
prespecified cases produced a similar B3−B0 estimate, +0.010099 (95% CI
[-0.037004, +0.049735]).

One LinearSVC model was fitted per project-disjoint fold on training reports
with candidate units withheld, then reused across the test-side conditions.
This matched design holds the fitted classifier fixed while varying the
available test text. Unit eligibility, type, and character length are
nevertheless derived from the complete archived report; the study evaluates
retrospective restoration, not a prospective clarification interface. RQ4
does not evaluate source-linked evidence faithfulness or developer-facing
usefulness. See the [final RQ4 evaluation](docs/final/FINAL_RQ4_DECISION.md).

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
- Versioned experimental runs, frozen folds, manifests, prediction
  validation, and registered artifact-hash checks to support reproduction.

These are empirical contributions using established model and statistical
methods; the repository does not claim algorithmic novelty for those methods.

## Reproducibility and Scope

The repository preserves frozen datasets, fold assignments, versioned run
directories, manifests, prediction outputs, and registered hashes. Saved
artifact validation is distinguished from fresh model execution. The
[findings register](docs/final/FINDINGS_REGISTER.md) records empirical
claims and provenance; [FINAL_PROJECT_STATUS.md](FINAL_PROJECT_STATUS.md)
provides a project summary; and the RQ-specific results pages link to
condition-level metrics and artifacts.

The results concern this keyword-selected, retrospective dataset and the
registered evaluation protocols. Cross-model scores from different input
views are not strictly controlled comparisons. The three-case exclusion
changes evaluation membership only and cannot remove training-fold exposure.
The wrong-description outputs were a generation-feasibility assessment, not
a classification-robustness experiment. Run-specific provenance and
limitations are documented with the associated results.
