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

Where applicable, five project-disjoint folds reduce exposure to project-specific
vocabulary across training and test. Macro-F1 weights the three classes equally.
Paired project-cluster bootstrap intervals preserve condition pairing and
within-project dependence; they are conditional on saved predictions and do not
include retraining or annotation uncertainty. Input views and transformations
are specified in the [RQ3 results](docs/final/RQ3_RESULTS.md).

## Empirical Findings

### RQ1 — Field contribution and lexical sensitivity

Title removal produced the largest observed conditional drop: macro-F1 fell
0.071245 for SVM (paired project-cluster 95% CI [-0.103519, -0.031954])
and 0.064863 for MiniLM ([-0.116198, -0.023939]). These field contrasts do
not decompose unique information. Qwen3 title-only macro-F1 was 0.725712.
Full field results and controls are in
[F-019](docs/final/FINDINGS_REGISTER.md#f-019--canonical-hard-field-ablations-verified-new-runs-exploratory-cis).

The keyword-selected cohort yielded macro-F1 0.773189 from two keyword
indicators. Historical masking leaves visible `<KW>` markers: a new
presence/count classifier scored 0.558348 versus 0.239706 for the
training-fold majority reference. Fixed-point deletion removes matches without
replacement markers; across six matched model–input configurations macro-F1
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
and 0.0978 for their product (lower is better); confidence minus product
was -0.0081 (95% CI [-0.0255, +0.0106]). The interval does not establish a
benefit from the product. See [RQ2 results](docs/final/RQ2_RESULTS.md) for
class-specific metrics, fixed-coverage risks, and the annotation audit.

### RQ3 — Model comparison and performance–cost trade-offs

The matched deletion study spans supervised TF-IDF, embeddings, a structural
hybrid, SetFit, and zero-shot Qwen3-8B. Supervised models were retrained under
each input condition; Qwen used fixed weights with perturbed inference text.
Historical and corrected hybrid conditions remain distinct in the
[RQ3 report](docs/final/RQ3_RESULTS.md).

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

These are empirical contributions using established model and statistical methods.

## Reproducibility and Scope

The [data notes](docs/final/DATA_NOTES.md), [findings register](docs/final/FINDINGS_REGISTER.md),
[RQ2](docs/final/RQ2_RESULTS.md), [RQ3](docs/final/RQ3_RESULTS.md), and
[RQ4](docs/final/RQ4_README.md) pages link methods to versioned predictions,
manifests, human-review summaries, and registered hashes. The
[artifact index](results/ARTIFACT_INDEX.csv) lists selected preserved runs;
the [post-freeze lexical manifest](results/rq3/runs/lexical_diagnostics_postfreeze_v1/manifest.json)
documents the later diagnostic. Smoke runs and earlier sensitivity versions
remain at their original paths as historical evidence, not headline results.
Using the existing environment, run the regression suite from the repository root:

```powershell
.venv\Scripts\python.exe -m pytest -q tests
```

Re-executing model pipelines is distinct from checking saved artifacts and may
require separately obtained data, model dependencies, or hardware. The
post-freeze lexical run requires the separately obtained frozen lexicon at the
hash recorded in its manifest. The tokenizer-only notebook is unexecuted.

The results concern this keyword-selected, retrospective dataset and the
registered evaluation protocols. Cross-model scores from different input
views are not strictly controlled comparisons. The three-case exclusion
changes evaluation membership only and cannot remove training-fold exposure.
The wrong-description outputs were a generation-feasibility assessment, not
a classification-robustness experiment. Run-specific provenance and
limitations are documented with the associated results.
