# RQ3 Results (frozen gold, grouped OOF)

## Evaluation Scope

The cumulative [findings register](FINDINGS_REGISTER.md) records this
page's findings, provenance, and methodological context.

RQ3 uses the frozen 369-report gold dataset and grouped-by-project canonical
folds. This page separates active comparable rows from historical placeholder
runs. Invalid generations (if any) are counted as wrong for accuracy and as a
fourth prediction label for MCC where noted.
Each outer fold keeps projects wholly in training or test, limiting leakage
from project-specific vocabulary and conventions and targeting
project-disjoint generalization.

## Input-condition distinctions

Report-only denotes title plus `description_clean`. Full-view includes
additional archived information under the particular run's field and format
policy; for Qwen3 it adds screened `comments_model`, while the hybrid also
uses fixed code/stack indicators rather than raw code/stack text. Title-only
uses the title alone and is retained as supplementary RQ1 evidence. Historical
placeholder masking replaces matched terms with visible `<KW>` markers.
Fixed-point deletion instead repeatedly removes matches with spaces until none
remain. Placeholder-masked and fixed-point deletion results are different
interventions; full-view and report-only are not uniform strings across model
families.

## Model representations and comparison controls

The supervised baselines represent different model families rather than
repeated measurements of a single architecture. The report-view SVM uses
TF-IDF with LinearSVC; MiniLM uses frozen `all-MiniLM-L6-v2` embeddings with
class-balanced logistic regression; the hybrid combines word/character text
features with structural and text-derived features; SetFit fine-tunes
`paraphrase-mpnet-base-v2` (seed 42, one epoch, `num_iterations=20`,
`batch_size=4`, and `samples_per_label=2`). Supervised runs keep projects
disjoint between outer training and test folds. The SetFit normal and deletion
conditions are separately trained with matched settings and folds.

Together, these configurations span sparse lexical features, frozen semantic
embeddings, text plus structural features, task-adapted sentence embeddings,
and prompted generative inference. This breadth addresses the
cross-family comparison question, but does not isolate architecture as a
factor because the input views and learning protocols also differ.

### Hybrid result lineage

The archived historical hybrid was reported at macro-F1 0.770 normal and
0.700 with placeholder masking. Its structural feature fields resolved to
zeros in the archived implementation. A separate structural-correction
comparison uses the frozen data, five outer and four inner grouped folds, and
seed 42. The archived normal and placeholder tables are preserved
[here](../../results/rq3/tables/rq3_oof_hybrid_normal.csv) and
[here](../../results/rq3/tables/rq3_oof_hybrid_masked.csv). The
[structural-feature comparison](../../results/rq3/tables/rq3_structural_feature_comparison.csv)
and its [normal](../../results/rq3/hybrid_ablation_run/hybrid_ablation_run_normal/hybrid_structural_normal_manifest.json)
and [placeholder](../../results/rq3/hybrid_ablation_run/hybrid_ablation_run_masked/hybrid_structural_masked_manifest.json)
manifests compare zeroed and populated structural columns:

| Condition | Structural columns zeroed | Structural columns populated |
|---|---:|---:|
| Normal | 0.769849 | 0.767437 |
| Historical placeholder-masked | 0.700329 | 0.703271 |

The correction-run manifest states that this does not establish exact
equivalence to the archived 0.770 run. Neither the archived nor corrected
placeholder result is a fixed-point deletion result. The fresh matched
`rq3_hybrid_fixed_structural_v2` normal/deletion pair is separate: it uses the
canonical folds and holds `has_code`/`has_stack` fixed, with macro-F1
0.757513/0.644323. Its matched sensitivity is reported below.

Qwen3-8B uses the pinned model revision in 4-bit NF4 with deterministic,
non-thinking generation, a 5,000-character input cap, a 2,048-token total
input limit, and at most 16 new tokens. Zero-shot inference uses no training
examples; the matched three-shot condition adds one example per class drawn
from training projects only while preserving the target report text. These
are inference conditions, not supervised fold training. Invalid outputs
remain incorrect rather than being dropped or repaired.

Macro-F1 gives each root-cause class equal weight; weighted-F1, MCC, accuracy,
classwise scores, and invalid counts expose complementary behavior. Because
the table spans report, full, and title-only views and distinct training and
inference protocols, its rows are descriptive, not a directly comparable
cross-model leaderboard. In particular, full and report views also differ in
formatting and truncation, so their contrast does not isolate a causal
comments effect.

## Consolidated normal-model performance table

| Model | View | Training/test mode | n | Macro-F1 | Weighted-F1 | MCC | Accuracy | Invalid | Run ID |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| SVM | report | supervised grouped 5-fold OOF | 369 | 0.665995 | 0.665547 | 0.498199 | 0.663957 | 0 | `rq3_svm_report_delete_v1` |
| MiniLM + logistic regression | report | supervised grouped 5-fold OOF | 369 | 0.756124 | 0.756016 | 0.634622 | 0.756098 | 0 | `rq3_minilm_report_delete_v1` |
| Hybrid structural (fresh v2) | full | supervised grouped 5-fold OOF | 369 | 0.757513 | 0.757795 | 0.639550 | 0.758808 | 0 | `rq3_hybrid_fixed_structural_v2_normal` |
| SetFit fresh matched control | full | supervised grouped 5-fold OOF | 369 | 0.794423 | 0.794343 | 0.691427 | 0.794038 | 0 | `setfit_delete_full_001` |
| Qwen3 8B zero-shot | full | zero-shot; canonical fold IDs for alignment | 369 | 0.756588 | 0.757098 | 0.653113* | 0.761518 | 0 | `qwen3_8b_zeroshot_colab_v1` |
| Qwen3 8B zero-shot | report | zero-shot; canonical fold IDs for alignment | 369 | 0.745975 | 0.746265 | 0.635477* | 0.747967 | 1 | `qwen3_8b_zeroshot_colab_v1` |
| Qwen3 8B matched zero-shot | report | matched few-shot control | 369 | 0.745975 | 0.746265 | 0.635477 | 0.747967 | 1 | `qwen3_8b_fewshot_colab_v1` |
| Qwen3 8B three-shot | report | three training-project demonstrations | 369 | 0.736327 | 0.736523 | 0.604446 | 0.734417 | 0 | `qwen3_8b_fewshot_colab_v1` |
| Qwen3 8B title-only | title-only | supplementary RQ1; no training | 369 | 0.725712 | 0.725748 | 0.602060 | 0.726287 | 0 | `qwen3_8b_zeroshot_delete_v2_fixedpoint` |

\* MCC uses invalid as a fourth prediction label for Qwen rows.

The machine-readable
[consolidated performance table](../../results/rq3/tables/normal_model_performance_v1.csv)
includes full-precision values and saved prediction paths. These rows span
different input views and protocols and are not a single directly comparable
leaderboard. Earlier historical hybrid and SetFit results remain in their
versioned records and are not substituted for the matched controls above.

## Consolidated matched keyword-deletion comparisons

The source dataset was assembled in part through selection-keyword search, so
these terms can correlate with the labels independently of broader diagnostic
content. Earlier masking replaced matches with a visible `<KW>` marker; that
marker can preserve presence and count information. The fixed-point
intervention instead repeatedly applies the unchanged lexicon until no
matches remain, replacing matches with spaces. A one-pass transform left
residual matches in seven report views; the repaired inputs have none. This
removes the marker channel but may also remove legitimate diagnostic evidence.

### Post-freeze lexical diagnostics

On the frozen 369 reports and canonical project-disjoint folds, the recovered
keyword-only binary indicators for concurrency and memory terms in title plus
raw description yielded macro-F1 0.773189. A new logistic regression using
only `<KW>` presence and count in historically masked title, cleaned
description, and `comments_model` yielded 0.558348; the training-fold majority
reference scored 0.239706. Placeholder presence was 92/122 (75.4%)
concurrency, 106/121 (87.6%) memory, and 16/126 (12.7%) semantic. The
previously reported 0.569 placeholder-only score and 78.7% concurrency
prevalence lack recoverable standalone evidence; the cause of the differences
is unknown.

Placeholder minus majority macro-F1 was +0.318642 (paired project-cluster
95% CI [0.212260, 0.394712]); keyword-only minus majority was +0.533483
([0.459347, 0.586759]). The
[run manifest, predictions and detailed metrics](../../results/rq3/runs/lexical_diagnostics_postfreeze_v1/)
record the models and cohort. The keyword-only and placeholder-only inputs
differ, so their contrast does not isolate a masking effect. The placeholder
signal is a preprocessing-induced predictive artifact, not necessarily
train–test leakage. Selection terms may reflect both legitimate diagnostic
evidence and dataset construction. Neither this diagnostic nor fixed-point
deletion establishes complete keyword independence or a model's internal
reasoning.

| Model | Input view | Normal macro-F1 | Deletion macro-F1 | Deletion − normal | Registered paired project 95% CI |
|---|---|---:|---:|---:|---|
| SVM | report | 0.665995 | 0.555173 | -0.110821 | [-0.145044, -0.066530] |
| MiniLM + logistic regression | report | 0.756124 | 0.632332 | -0.123792 | [-0.163068, -0.089622] |
| Hybrid structural (fresh v2; fixed covariates) | full | 0.757513 | 0.644323 | -0.113189 | [-0.154098, -0.062141] |
| SetFit | full | 0.794423 | 0.716168 | -0.078255 | [-0.121584, -0.037150] |
| Qwen3 8B zero-shot | full | 0.756588 | 0.599754 | -0.156834 | [-0.203847, -0.119919] |
| Qwen3 8B zero-shot | report | 0.745975 | 0.608460 | -0.137514 | [-0.192267, -0.099545] |

Intervals use the repository's paired project-cluster bootstrap: sorted project
IDs, 5,000 integer project-index draws with replacement, and seed 42. The
Qwen independent audit used multinomial project resampling and reported
slightly different endpoints; the registered-method intervals above are the
publication values. SVM and MiniLM intervals remain exploratory. Full
precision, sample counts, project counts, and method metadata are in the
[machine-readable comparison table](../../results/rq3/tables/matched_keyword_deletion_comparisons_v1.csv).

Across these six matched configurations, the macro-F1 reductions range from
0.078255 to 0.156834 (7.83–15.68 percentage points); all six paired
project-cluster intervals are below zero. Project-level resampling keeps
reports from the same project together, while pairing the two predictions
within each resampled project. This pattern supports consistent lexical
sensitivity under the tested input constructions. It does not show that the
removed terms are exclusively spurious: deletion can remove diagnostic
evidence as well as selection-related signals. The SVM and MiniLM intervals
are exploratory; the other intervals use the registered comparison method.
SVM, MiniLM, hybrid, and SetFit normal/deletion conditions are separately
trained on their respective transformed inputs. Qwen3 deletion instead
perturbs inference text for a fixed language model. The same direction across
these interventions is informative, but their effect sizes are not estimates
of one common treatment under identical training conditions.

## Matched Qwen3 three-shot comparison

The imported [few-shot run](../../results/rq3/runs/qwen3_8b_fewshot_colab_v1/)
contains three training-project demonstrations per fold and a matched zero-shot
control using the same target text. Both conditions cover the same 369 reports
and 61 projects. This is a paired protocol comparison, not an unmatched
leaderboard row.

| Condition | Macro-F1 | Weighted-F1 | MCC | Accuracy | Invalid | F1 concurrency / memory / semantic |
|---|---:|---:|---:|---:|---:|---|
| Matched zero-shot | 0.745975 | 0.746265 | 0.635477 | 0.747967 | 1 | 0.721461 / 0.744186 / 0.772277 |
| Three-shot | 0.736327 | 0.736523 | 0.604446 | 0.734417 | 0 | 0.686792 / 0.761506 / 0.760684 |

Three-shot minus matched zero-shot macro-F1 is -0.009647
(paired project-cluster 95% CI [-0.065967, +0.055266]; 5,000 resamples,
seed 42). The interval uses the registered implementation:
sorted project IDs, NumPy `default_rng(42)`, integer project-index draws with
replacement, and paired condition scoring. There are 81 changed predictions:
240 both correct, 31 few-shot only correct, 36 zero-shot only correct, and
62 both wrong. The recorded input-token count is 2.021 times the matched
control and summed per-report inference latency is 51.78% higher. This is
conditional uncertainty over saved predictions, not retraining or
demonstration-selection uncertainty; the results do not show a reliable
benefit from the demonstrations.

The matched zero-shot predictions agree with original V1 report-normal on all
369 reports, but target input hashes match for 368/369. Keep the matched
control separate from V1. One matched-zero-shot output is invalid and remains
incorrect. The [import audit](../../results/rq3/runs/qwen3_8b_fewshot_colab_v1/import_audit.json)
records all 738 row alignments, frozen hashes, example membership, metric
recomputation, and privacy handling. Original source outputs are preserved
byte-for-byte; the public manifest and notebook are privacy-reviewed
derivatives. See
[`PROVENANCE.md`](../../results/rq3/runs/qwen3_8b_fewshot_colab_v1/PROVENANCE.md).

## Qwen3 fixed-point deletion sensitivity

The versioned [Qwen3 deletion run](../../results/rq3/runs/qwen3_8b_zeroshot_delete_v2_fixedpoint/)
preserves the original V1 normal and placeholder-masked outputs. All 1,107 new
prediction rows align to frozen URLs, projects, labels, and folds. The
independent audit's saved-input and text/chat hash checks passed; no new
classification inference was run. Deletion inputs have zero residual
selection-keyword matches and zero placeholders. Of the deletion records,
151 full-view and 182 report-view effective-input hashes are unchanged from
their normal controls, and predictions agree on every such unchanged input.
The audit replays effective input-text and chat-message hashes; tokenizer IDs
were not independently replayed.

| View | Normal macro-F1 | Deletion macro-F1 | Deletion minus normal | Registered paired project 95% CI | F1 concurrency / memory / semantic, normal → deletion |
|---|---:|---:|---:|---|---|
| Full | 0.756588 | 0.599754 | -0.156834 | [-0.203847, -0.119919] | 0.768595 / 0.709360 / 0.791809 → 0.588235 / 0.540541 / 0.670487 |
| Report | 0.745975 | 0.608460 | -0.137514 | [-0.192267, -0.099545] | 0.721461 / 0.744186 / 0.772277 → 0.542553 / 0.616162 / 0.666667 |

Intervals use the repository's registered paired project bootstrap (5,000
integer project-index draws, seed 42). The independent audit used paired
multinomial project resampling and reported [-0.205221, -0.120407] for full
and [-0.193162, -0.099494] for report. The endpoint differences are under
0.0014; both implementations give the same direction and conclusion. The
reconciliation is recorded in the
[import audit](../../results/rq3/runs/qwen3_8b_zeroshot_delete_v2_fixedpoint/import_audit.json).

The three-case [evaluation-only sensitivity](../../results/sensitivity/qwen3_8b_zeroshot_delete_v2_fixedpoint_exclusion_v1/)
leaves the primary 369-report cohort and predictions unchanged. On 366
evaluation reports, full deletion minus normal is -0.157998
(95% CI [-0.204757, -0.120686]); report deletion minus normal is -0.138767
([-0.192994, -0.100725]). This does not undo possible training-fold exposure.
The [title-only normal condition](../../results/rq3/runs/qwen3_8b_zeroshot_delete_v2_fixedpoint/title_normal.csv)
is supplementary RQ1 evidence (macro-F1 0.725712); it has already been
executed and is not a request for another experiment.

## Consolidated computational cost

| Model / condition | Input view | Regime | Training seconds | Inference seconds | Input tokens | Generated tokens | Hardware |
|---|---|---|---:|---:|---:|---:|---|
| SVM | report | supervised grouped 5-fold OOF | Not recorded | Not recorded | N/A | N/A | Not recorded |
| MiniLM + logistic regression | report | supervised grouped 5-fold OOF | Not recorded | Not recorded | N/A | N/A | Not recorded |
| Hybrid structural | full | supervised grouped 5-fold OOF | Not recorded | Not recorded | N/A | N/A | Not recorded |
| SetFit fresh normal | full | supervised grouped 5-fold OOF | 10,645.1682 | 9.448 | N/A | N/A | Tesla T4 |
| Qwen3 8B zero-shot | full | LLM inference | N/A | 261.427 | 168,664 | Not recorded | Not specified in V1 manifest |
| Qwen3 8B zero-shot | report | LLM inference | N/A | 184.222 | 102,982 | Not recorded | Not specified in V1 manifest |
| Qwen3 8B deletion | full | LLM deletion sensitivity | N/A | 230.092355 | 168,600 | 820 | Tesla T4 |
| Qwen3 8B deletion | report | LLM deletion sensitivity | N/A | 185.300973 | 102,825 | 804 | Tesla T4 |
| Qwen3 8B title-only | title-only | supplementary RQ1 inference | N/A | 151.894688 | 57,315 | 831 | Tesla T4 |
| Qwen3 8B matched zero-shot | report | matched few-shot control | N/A | 195.508836 | 102,706 | 835 | Tesla T4 |
| Qwen3 8B three-shot | report | three demonstrations | N/A | 296.737446 | 207,615 | 881 | Tesla T4 |

Inference totals are recorded per-report aggregates, not end-to-end wall time
or monetary cost. The V1 files do not record generated-token totals or specify
hardware; Tesla T4 is confirmed only for the listed SetFit and newer Qwen runs.
Supervised compute totals not recorded by their artifacts remain unavailable;
they are not estimated. The full-precision values and provenance notes are in
the [machine-readable cost table](../../results/rq3/tables/computational_cost_v1.csv).

## Matched hybrid keyword-deletion sensitivity

The following fresh runs use the same canonical project folds, nested grouped
training, and feature policy. They use Qwen-style full-source formatting
without claiming the same tokenization or truncation. Frozen code/stack flags
are held fixed (194 and 135 positive reports respectively), while text-derived
features are recomputed. Raw code/stack content is not fed to the classifier.
The flags may preserve information correlated with deleted terms.

| Condition | n | Macro-F1 | Weighted-F1 | MCC | Accuracy | Run |
|---|---:|---:|---:|---:|---:|---|
| Normal | 369 | 0.757513 | 0.757795 | 0.639550 | 0.758808 | `rq3_hybrid_fixed_structural_v2_normal` |
| Deletion | 369 | 0.644323 | 0.644513 | 0.467891 | 0.644986 | `rq3_hybrid_fixed_structural_v2_delete` |

Deletion minus normal macro-F1 was -0.113189; an exploratory paired
project-cluster bootstrap (5,000 resamples, seed 42) gave a 95% interval of
[-0.154098, -0.062141]. Predictions differed on 109 reports: 66 were correct
only in normal and 24 only in deletion. The conditions are trained separately;
this is not an inference-only perturbation, causal estimate, or proof that
the model is free of keyword information. Normal and deletion use the same
selection-keyword presence/count feature definitions; those counts are zero in
deletion. Code and stack flags remain unchanged, while exception presence is
34 versus 29 reports. All archived fields have unverified filing-time
provenance. The historical corrected hybrid is a distinct retrospective
structural-augmentation result, not a directly interchangeable normal control.
Targeted inspection subsequently found solution-related prose in two cleaned
descriptions, so these results cannot be characterized as verified fix-free.
The [case review](FINDINGS_REGISTER.md#f-015--targeted-fix-reference-review-verified-local-text-human-review-pending)
does not establish final-fix correspondence or when the prose was added.
In the evaluation-only [three-case sensitivity](CONTAMINATION_RISKS.md#exclusion-sensitivity),
the fixed hybrid deletion-minus-normal contrast is -0.113831 on 366 reports
(95% project CI [-0.152648, -0.065863]), versus -0.113189 on the original
369. Qwen's normal full-minus-report contrast is +0.011078
([-0.020724, +0.052911]) versus +0.010613 on the original cohort. These
results do not undo possible exposure to the excluded cases in training.

The earlier `rq3_hybrid_cleaned_view_v1_smoke` outputs used a superseded
all-zero code/stack policy; they are smoke artifacts, not the final experiment.
See the [normal manifest](../../results/rq3/runs/rq3_hybrid_fixed_structural_v2_normal/manifest.json)
and [deletion manifest](../../results/rq3/runs/rq3_hybrid_fixed_structural_v2_delete/manifest.json).

## Matched SetFit keyword-deletion sensitivity

The fresh normal control and deletion condition in
[`setfit_delete_full_001`](../../results/rq3/runs/setfit_delete_full_001/manifest.json)
share the reported model revision, training settings, seed and canonical project
folds. The recovered runner matches the manifest's source hash; replayed normal
and fixed-point deletion text hashes match, with no residual keyword matches or
placeholders. All 369 URL, label, project and fold assignments, individual fold
files and prediction hashes were checked. No predictions were regenerated.

| Condition | Macro-F1 | Weighted-F1 | MCC | Accuracy | F1 concurrency / memory / semantic |
|---|---:|---:|---:|---:|---|
| Fresh normal | 0.794423 | 0.794343 | 0.691427 | 0.794038 | 0.775510 / 0.815451 / 0.792308 |
| Deletion | 0.716168 | 0.716081 | 0.575003 | 0.715447 | 0.675000 / 0.755556 / 0.717949 |

Deletion minus normal is -0.078255, with a 95% paired project-cluster
percentile bootstrap interval of [-0.121584, -0.037150] (5,000 resamples,
seed 42). Per-class F1 differences are -0.100510 / -0.059895 / -0.074359.
Both conditions correctly classify 240 reports; 53 are correct only in normal,
24 only in deletion, and 52 in neither. Predictions change for 89 reports.
Confusion matrices (rows gold, columns predicted; concurrency, memory, semantic):
normal `[[95,8,19],[14,95,12],[14,9,103]]`; deletion
`[[81,12,29],[16,85,20],[21,7,98]]`. No predictions are invalid.

The evaluation-only three-case exclusion leaves 366 reports; normal/deletion
macro-F1 is 0.798246/0.713833 and the paired difference is -0.084413
([-0.127438, -0.046451]). Excluded reports may still have influenced training.
Full results and matrices are in the [sensitivity outputs](../../results/sensitivity/setfit_delete_full_001_exclusion_v3/paired_details.json)
and [metrics](../../results/sensitivity/setfit_delete_full_001_exclusion_v3/metrics.csv).
The older canonical normal score 0.797007 is not this experiment's matched
control; its placeholder counterpart remains historical.

The shared execution manifest reports package versions and the source hash,
but the [handoff report](../../results/rq3/runs/setfit_delete_full_001/SetFit_RQ3_Reproducibility_Report.md)
states that the notebook did not embed the runner or independently record
several package versions. The matching source and shared configuration support
equivalence but do not independently prove runtime source or dependency
identity. Archived fields are not verified filing-time snapshots.

## Historical Placeholder-Mask Conditions

These earlier `<KW>` conditions are retained for protocol comparison. They
are distinct from the fixed-point deletion intervention and do not estimate
keyword-independent performance:

| Model | View | n | Macro-F1 | Weighted-F1 | MCC | Accuracy | Invalid | Protocol |
|---|---|---:|---:|---:|---:|---:|---:|---|
| Hybrid structural corrected v1 | full-masked (`<KW>`) | 369 | 0.703271 | 0.703639 | 0.558737 | 0.704607 | 0 | historical placeholder mask |
| SetFit canonical | full-masked (`<KW>`) | 369 | 0.791607 | 0.791999 | 0.687841 | 0.791328 | 0 | historical placeholder mask |
| Qwen3 8B zero-shot | full-masked (`<KW>`) | 369 | 0.600656 | 0.601505 | 0.458439* | 0.615176 | 0 | historical placeholder mask |
| Qwen3 8B zero-shot | report-masked (`<KW>`) | 369 | 0.604228 | 0.605050 | 0.461137* | 0.617886 | 1 | historical placeholder mask |

\* MCC uses invalid as a fourth prediction label.

## Reviewed paired Qwen3 comparisons and errors

The reviewed join-ready file is aligned on all 369 URLs to the original
predictions, frozen labels, projects, and canonical folds. Normal full minus
report macro-F1 is +0.010613; 22 reports were correct only in full view and
17 only in report view. The independent review reports a 95% paired
project-cluster bootstrap interval of [-0.020990, +0.052200] (10,000
resamples). The interval was not rerun here. Full view includes retrospective
comments, a section header, and different truncation; this is not a causal
estimate of comment content or a demonstrated prospective benefit.

| Normal condition | Gold class | Predicted concurrency | Predicted memory | Predicted semantic | Invalid |
|---|---|---:|---:|---:|---:|
| Full | concurrency | 93 | 6 | 23 | 0 |
| Full | memory | 21 | 72 | 28 | 0 |
| Full | semantic | 6 | 4 | 116 | 0 |
| Report | concurrency | 79 | 8 | 34 | 1 |
| Report | memory | 15 | 80 | 26 | 0 |
| Report | semantic | 3 | 6 | 117 | 0 |

Rows are gold labels. Report-only has one invalid concurrency prediction,
retained as incorrect. The largest off-diagonal count is memory predicted as
semantic in full view (28), and concurrency predicted as semantic in report
view (34). This is descriptive error coding, not a diagnosis of the model's
reasoning.
Placeholder-masked matrices and paired results are in the
[reviewed report](../../results/rq3/runs/qwen3_8b_zeroshot_colab_v1/review/QWEN3_8B_FOUR_CONDITION_RESULTS_REVIEWED.md)
and are historical, not deletion-based robustness results.

## Provenance and files

- Classical/hybrid OOF tables: `results/rq3/tables/`
- SetFit canonical outputs: `results/rq3/setfit_verified/`
- Imported Qwen3 run: `results/rq3/runs/qwen3_8b_zeroshot_colab_v1/`
  - `manifest.json` and `import_audit.json` preserved
  - `recomputed_metrics.csv` generated by import validation

Import validation guarantees schema, identity, saved input-hash, and metrics
consistency of the recovered artifacts; it is not a fresh model execution. The
[integration provenance](../../results/rq3/runs/qwen3_8b_zeroshot_colab_v1/review/INTEGRATION_PROVENANCE.md)
records the reviewed ZIP-hash discrepancy and the independent record checks.

## Historical Baseline Adaptation and Provenance

The local archived `data/raw/RUN_ml_experiment.py` is a candidate historical
baseline source (SHA-256
`adec5ad9ecc6aeb22ac5122f8ea7e9a087b4a21c3dfbeed0ea108bc49abeb8d7`);
its `InputDataCreator.py` (SHA-256
`3fa6f68210096b72f570b2b8a3a4ae12957b5183783ed118ef7fcddec0ee7624`)
constructs title plus raw issue body. The candidate uses Snowball stemming,
English stop words, a count vectorizer, TF normalization without IDF, and a
reduced SVM grid. Its exact correspondence to the paper's appendix release
has not been verified. The raw-body adaptation is not part of the evaluated
results because the Netty case's archived raw description reproduces added
lines of a linked public patch after whitespace normalization. See the
[case review](CONTAMINATION_RISKS.md). This does not establish that the
accepted cleaned-input hybrid exposed those code lines; its outputs remain
unchanged.

### Cleaned historical adaptation and matched deletion results

The separately authorized cleaned-input historical adaptation preserves the
recovered feature pipeline and reduced SVM grid, but uses frozen gold and
`title` plus `description_clean`, not the original raw body. On 100
deterministically seeded unstratified 80/20 holdouts, mean weighted-F1 is
0.720582 and mean macro-F1 is 0.718297. The 2.5–97.5 percentile range across
overlapping splits is [0.643278, 0.786835] for macro-F1; it is descriptive
split variation, not a confidence interval. On the canonical grouped folds,
macro-F1 is 0.695446 (project-bootstrap 95% CI [0.656081, 0.737583]).
Full metrics, deviations and exclusion results are recorded in
[F-017](FINDINGS_REGISTER.md#f-017--cleaned-input-historical-baseline-adaptation-verified-new-runs-not-exact-replication).
Neither condition is an exact historical reproduction.

| Model, report view | Normal macro-F1 | Deletion macro-F1 | Deletion minus normal | 95% paired project CI |
|---|---:|---:|---:|---|
| Classical SVM | 0.665995 | 0.555173 | -0.110821 | [-0.145044, -0.066530] |
| MiniLM + logistic regression | 0.756124 | 0.632332 | -0.123792 | [-0.163068, -0.089622] |

These are new matched normal/deletion runs on the canonical 369 reports, not
replays of earlier differently formatted normal inputs. The
[finding](FINDINGS_REGISTER.md#f-018--matched-report-only-svm-and-minilm-deletion-verified-new-runs-exploratory-cis)
links per-condition metrics and evaluation-only three-case exclusions. Removed
evaluation rows may still have appeared in other folds' training data.

An additional [retrospective creation-time holdout](FINDINGS_REGISTER.md#f-020--creation-time-retrospective-holdout-verified-new-run-provenance-qualified)
uses 288 training and 74 later-created test reports; seven earlier reports
with later linked-commit timestamps are withheld from training. SVM and MiniLM
macro-F1 are 0.637530 and 0.757843, respectively, with paired difference
+0.120313 (project CI [0.019066, 0.218066]). There are 21 overlapping train/test
projects. Archived text and human labels are not verified to have existed at
the cutoff; this is not a prospective replay.

The Qwen deletion, title-only, few-shot, and matched-zero-shot outputs are
integrated as separate versioned runs. The three
[frozen risk URLs](../../results/sensitivity/contamination_exclusion_v1/excluded_urls.csv)
were excluded from demonstration candidates but retained in primary evaluation.
The completed three-case review and evaluation-only sensitivity are reported
in [`CONTAMINATION_RISKS.md`](CONTAMINATION_RISKS.md). The wrong-description
feasibility assessment is summarized in
[F-025](FINDINGS_REGISTER.md#f-025--wrong-description-generation-feasibility-verified-pilot-outcomes).

## Independent human error coding

### Motivation and design

Classification metrics quantify error frequency but do not describe the
observable report-level conditions under which errors occur. Two reviewers
independently coded the same frozen sample of 50 Qwen3-8B report-only
zero-shot errors, drawn from 25 projects. They selected one primary category
from the established six-category taxonomy and recorded evidence and an
explanation. The sample, report text, labels, predictions, and invalid-output
status were checked against the frozen review sample, gold dataset, and
original V1 predictions. The single invalid prediction remains in the sample
as an error.
The analysis treats the separate Reviewer A and B sheets as independent
observations under the supplied protocol; the files alone cannot verify
whether reviewers remained masked from one another during coding.

### Reviewer observations

| Observable error category | Reviewer A | Reviewer B | Exact same-category decisions |
|---|---:|---:|---:|
| Insufficient diagnostic evidence | 12 | 17 | 11 |
| Root-cause category ambiguity | 13 | 12 | 7 |
| Misinterpretation of observable evidence | 16 | 14 | 10 |
| Prediction consistent with misleading lexical cues | 2 | 0 | 0 |
| Output-format failure | 1 | 1 | 1 |
| Other or unclear | 6 | 6 | 4 |
| **Total** | **50** | **50** | **33** |

Raw agreement was 33/50 (66%); expected chance agreement was 0.2484 and
unweighted nominal Cohen's κ was 0.547632. Seventeen reports received
different primary categories. Insufficient evidence or category ambiguity
accounted for 25/50 (50%) of Reviewer A's and 29/50 (58%) of Reviewer B's
assessments. Both reviewers assigned one of these two categories to the same
21 reports; 18 were exact category matches and three crossed between the two
categories.

The observations indicate that diagnostic evidence and category boundaries
are recurring concerns within this error sample, complementing RQ2's separate
binary sufficiency analysis. They do not establish that these are the
classifier's internal causes of error or characterize all Qwen3 predictions.
The two lexical-cue assignments came from Reviewer A only and do not support
a claim of demonstrated lexical reliance. The separate 17-case machine-assisted proposed adjudication remains pending
team review; it is not an independent reviewer or completed adjudication, and
it is excluded from these
pre-adjudication statistics. No adjudicated category distribution is reported
until the research team confirms or revises the separate 17-case proposal.

The versioned [analysis directory](../../results/review_samples/repair_v1/human_evaluation_analysis_v1/)
contains reviewer distributions, the agreement matrix, disagreement
inventory, archived-case summary, source-hash ledger, manifest, and
reproducible standard-library analysis script. Completed worksheets and
detailed reviewer notes remain private.

### Tokenizer replay boundary

A Colab [tokenizer-only replay notebook](../../notebooks/qwen3_8b_tokenizer_replay_v1.ipynb)
is prepared for the pinned Qwen3 revision and recorded Transformers version.
It has not been executed. The original V1 prediction files save effective-text
hashes, input-token counts, raw/used character counts, and truncation flags,
but not chat-message or token-ID hashes. The notebook checks those saved
fields and compares token-level hashes with the matched zero-shot control
where effective input hashes agree. No tokenizer package was installed
locally and no model weights or inference were used.
