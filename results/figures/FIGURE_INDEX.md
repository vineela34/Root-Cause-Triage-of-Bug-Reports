# Publication Figure Index

Figures use saved experimental predictions, metrics, and audit summaries only. No model was retrained, no LLM inference was run, and no synthetic observations were added.

Each generated figure is exported as a 300-DPI PNG. The folder contained no standalone legacy publication-plot assets before this render. The EGDA workflow was rendered from its saved implementation and run record.

## Recommended main-manuscript figures

### RQ1-F01 — Grouped field ablation

**Use:** Main manuscript.
**PNG:** [rq1_01_field_ablation.png](rq1/rq1_01_field_ablation.png) (300 DPI, SHA-256 `1a4c62e0b9b501e900387c4b78074d69a016d20f44fb0bfe1c68ffa4793d9cc6`)
**Sources:** `results/rq1/runs/rq1_svm_hard_canonical_v1/predictions.csv`, `results/rq1/runs/rq1_minilm_hard_canonical_v1/predictions.csv`, `results/rq1_final.csv`
**Cohort / metric:** Hard leave-one-out removes one field from the full input, leave-one-in uses only that field. Macro-F1 is computed from the canonical saved predictions.
**Interpretation:** Field interventions are conditional input comparisons, not unique-information decompositions.
**Caption:** Grouped five-fold project-held-out macro-F1 for hard leave-one-out and leave-one-in conditions on the 369-report, 61-project cohort. Panels compare SVM and MiniLM plus logistic regression. The leave-one-in conditions are hatched.

### RQ1-F02 — Paired field-intervention effects

**Use:** Main manuscript.
**PNG:** [rq1_02_field_effects_ci.png](rq1/rq1_02_field_effects_ci.png) (300 DPI, SHA-256 `878c620a87129a4482d6288b9f75c1e28edb31b0853df15f7013e0d7f8331b69`)
**Sources:** `results/sensitivity/rq1_svm_hard_canonical_v1_exclusion_v1/paired_macro_f1.csv`, `results/sensitivity/rq1_minilm_hard_canonical_v1_exclusion_v1/paired_macro_f1.csv`
**Cohort / metric:** Macro-F1 difference for each field intervention versus full input, intervals are the saved project-cluster 95% CIs.
**Interpretation:** CIs crossing zero do not establish a nonzero paired effect.
**Caption:** Paired macro-F1 differences versus full input for hard leave-one-out and leave-one-in field conditions. Project-cluster 95% intervals use the saved 5,000-resample analyses (369 reports, 61 projects).

### RQ1-F03 — Fixed-point keyword deletion

**Use:** Main manuscript.
**PNG:** [rq1_03_keyword_deletion.png](rq1/rq1_03_keyword_deletion.png) (300 DPI, SHA-256 `3e6e3e4003174ff28168d6fd83049b50f2ce1c8e9cdb53d077cb47a5b1cd68b9`)
**Sources:** `results/rq3/tables/matched_keyword_deletion_comparisons_v1.csv`
**Cohort / metric:** Normal and fixed-point deletion macro-F1, right panel shows saved paired deletion-minus-normal differences and project-cluster intervals.
**Interpretation:** The six model/view configurations differ in representation and protocol. This is a matched within-configuration sensitivity comparison.
**Caption:** Normal versus fixed-point keyword deletion across six matched RQ3 configurations, with paired deletion-minus-normal macro-F1 differences and saved 95% project-cluster confidence intervals (n = 369, 61 projects).

### RQ2-F01 — Selective risk and coverage

**Use:** Main manuscript.
**PNG:** [rq2_01_risk_coverage.png](rq2/rq2_01_risk_coverage.png) (300 DPI, SHA-256 `ab1bd3d8b492ff926b008d9ce1ff6d53191f90d536e53515fc5d4e378dfa4f76`)
**Sources:** `results/rq2_diagnostic_subset.csv`, `results/sensitivity/contamination_exclusion_v3/rq2_paired_aurc.csv`
**Cohort / metric:** Risk is the cumulative error rate after stable descending-score ranking of the annotated OOF subset. AURC is the unweighted mean risk over all nonzero coverages.
**Interpretation:** No pointwise uncertainty bands are shown because none are saved. The available paired AURC interval is annotated.
**Caption:** Risk-coverage curves for confidence, predicted sufficiency, and their product on the 201 annotated OOF reports (47 projects). The confidence-minus-combined AURC difference and its saved project-cluster interval are shown. No thresholds were tuned.

### RQ2-F02 — Diagnostic sufficiency discrimination

**Use:** Main manuscript.
**PNG:** [rq2_02_sufficiency_roc_pr.png](rq2/rq2_02_sufficiency_roc_pr.png) (300 DPI, SHA-256 `6d5337fe9ba2304e0be9d27e3fc47e958765e6e7a405db5cdb6ce06f4f3f597e`)
**Sources:** `results/rq2_diagnostic_subset.csv`, `results/rq2_diagnostic_summary.csv`
**Cohort / metric:** ROC and precision-recall curves use saved held-out probabilities, positive class is human-assessed insufficient.
**Interpretation:** Curves describe the annotated 201-report OOF cohort. No confidence bands are available in the saved outputs.
**Caption:** ROC and precision-recall curves for identifying human-assessed insufficient reports from out-of-fold predicted-sufficiency scores (201 reports, 47 projects). The precision-recall baseline is the insufficient-class prevalence.

### RQ2-F03 — Sufficiency confusion matrix

**Use:** Main manuscript.
**PNG:** [rq2_03_sufficiency_confusion.png](rq2/rq2_03_sufficiency_confusion.png) (300 DPI, SHA-256 `a070aa082084387596f0aaa9ae7d136d11978a67bc4f2485a7dd8303357ef804`)
**Sources:** `results/rq2_diagnostic_subset.csv`
**Cohort / metric:** Counts at the pre-existing p(sufficient) >= 0.5 operating point, rows are human labels and columns are predicted labels.
**Interpretation:** The threshold is the saved evaluation threshold, not selected from the held-out results.
**Caption:** Confusion matrix for the cross-validated diagnostic-sufficiency classifier at p(sufficient) >= 0.5 on 201 annotated reports (47 projects).

### RQ2-F04 — Root-cause errors by human sufficiency

**Use:** Main manuscript.
**PNG:** [rq2_04_error_by_human_sufficiency.png](rq2/rq2_04_error_by_human_sufficiency.png) (300 DPI, SHA-256 `62cd5fc59795552871c66c51739808ea9950f17fbe3416e2f8525d3f324bd019`)
**Sources:** `results/rq2_correctness_by_human_sufficiency.csv`, `results/rq2_diagnostic_summary.csv`
**Cohort / metric:** Bars show the observed root-cause error rate in each human-sufficiency group. The interval applies to the insufficient-minus-sufficient difference.
**Interpretation:** The observed association is not causal. No separate group-specific intervals are supplied.
**Caption:** Root-cause error rates by human-assessed sufficiency (44 insufficient, 157 sufficient), with the saved paired project-cluster 95% interval for the rate difference.

### RQ3-F01 — Normal-condition macro-F1 comparison

**Use:** Main manuscript.
**PNG:** [rq3_01_model_macro_f1.png](rq3/rq3_01_model_macro_f1.png) (300 DPI, SHA-256 `8b6abed62e872863f57f0bc832a083be918872c9cf17f4467eaf137b428cf56c`)
**Sources:** `results/rq3/tables/normal_model_performance_v1.csv`, `results/rq3/runs/rq3_svm_report_delete_v1/predictions.csv`, `results/rq3/runs/rq3_minilm_report_delete_v1/predictions.csv`, `results/rq3/runs/rq3_hybrid_fixed_structural_v2_normal/predictions.csv`, `results/rq3/runs/setfit_delete_full_001/rq3_setfit_normal.csv`, `results/rq3/runs/qwen3_8b_zeroshot_colab_v1/full_normal.csv`, `results/rq3/runs/qwen3_8b_fewshot_colab_v1/report_zero_matched.csv`, `results/rq3/runs/qwen3_8b_fewshot_colab_v1/report_fewshot.csv`
**Cohort / metric:** Macro-F1 is recomputed from each saved prediction file and checked against the consolidated performance table, view and protocol are stated per row.
**Interpretation:** Descriptive comparison only, input views and evaluation protocols differ.
**Caption:** Normal-condition macro-F1 for supervised and prompted model configurations on 369 reports. Input view and evaluation protocol are identified for each row, differing views and protocols preclude a controlled leaderboard interpretation.

### RQ3-F03 — Matched Qwen3 zero-shot and three-shot

**Use:** Main manuscript.
**PNG:** [rq3_03_qwen_zero_vs_three_shot_cost.png](rq3/rq3_03_qwen_zero_vs_three_shot_cost.png) (300 DPI, SHA-256 `f1ca807c930ea5ecbaf72e70347cb7dcebe37100f952ec9cbd3560b634d2a272`)
**Sources:** `results/rq3/tables/computational_cost_v1.csv`, `results/rq3/tables/normal_model_performance_v1.csv`
**Cohort / metric:** Classification metrics and recorded input/generated tokens and inference seconds are summed over 369 reports, hardware is from the cost table.
**Interpretation:** This is the matched report-view comparison, latency is recorded inference time, not end-to-end wall time or monetary cost.
**Caption:** Matched report-view Qwen3 zero-shot and three-shot performance, token counts, and recorded inference latency on 369 reports, measurements were recorded on a Tesla T4.

### RQ4A-F01 — Information-restoration conditions

**Use:** Main manuscript.
**PNG:** [rq4a_01_restoration_conditions.png](rq4a/rq4a_01_restoration_conditions.png) (300 DPI, SHA-256 `4c86017e5214c4f18ab363b8ed9c6100ed23bb525bc1b5aa8361f03f8879277a`)
**Sources:** `results/rq4/final/table_primary.csv`, `results/rq4/final/table_supplementary.csv`
**Cohort / metric:** Macro-F1 for B0, B1 mean, B2, B3, B4, and REF. The B1 interval is its observed ten-seed range, not a confidence interval.
**Interpretation:** REF is retrospective context, not a prospective policy or guaranteed ceiling.
**Caption:** Macro-F1 for B0, B1, B2, B3, B4, and full-information REF on 295 reports across 58 projects. The B1 whisker denotes the observed range across ten predeclared random seeds.

### RQ4A-F03 — Paired restoration effect

**Use:** Main manuscript.
**PNG:** [rq4a_03_paired_effect.png](rq4a/rq4a_03_paired_effect.png) (300 DPI, SHA-256 `4dda1a1d30988e98f1595d51d8d7cd001b17af596b9e2df62e87cce139db9c34`)
**Sources:** `results/rq4/final/table_primary.csv`, `results/rq4/final/bootstrap_ci.csv`
**Cohort / metric:** B3 minus B0 macro-F1 and accuracy differences with saved paired project-cluster 95% intervals.
**Interpretation:** The intervals span zero. These data do not establish an average benefit.
**Caption:** Paired B3 same-type restoration minus B0 no-reveal differences in macro-F1 and accuracy, with saved 5,000-resample project-cluster 95% intervals.

### RQ4B-F01 — EGDA architecture and workflow

**Use:** Main manuscript.
**PNG:** [rq4b_01_egda_workflow.png](rq4b/rq4b_01_egda_workflow.png) (300 DPI, SHA-256 `5f62e46564959b3aa0d598a6cac4db685929ad779c7d630181a5a724338d876a`)
**Sources:** `src/egda.py`, `results/rq4b/egda_v1/manifest.json`
**Cohort / metric:** Workflow diagram of the evaluated deterministic TF-IDF/LinearSVC classifier, training-project sufficiency model, source-linked attribution, fixed-pair counterfactual, and fixed decision gate.
**Interpretation:** This figure depicts the deterministic evaluated system, not the optional LLM-controlled notebook.
**Caption:** Evaluated deterministic EGDA workflow: classify the report, rank and source-check one evidence unit, re-score the original class pair after removal, and diagnose only when the fixed margin, sufficiency, and positive margin-drop conditions pass.

### RQ4B-F02 — Evidence compression and prediction retention

**Use:** Main manuscript.
**PNG:** [rq4b_02_evidence_compression_retention.png](rq4b/rq4b_02_evidence_compression_retention.png) (300 DPI, SHA-256 `bc9d5b3653031839ccd4f8f8ac11ddd546ce17ca577076904d645eace1b6051f`)
**Sources:** `results/rq4b/egda_audit_v1/audit_summary.json`
**Cohort / metric:** Saved selected-evidence proportion quartiles and observed prediction-retention rates in the registered proportion strata.
**Interpretation:** Retention means unchanged predicted label, not correctness. No stratum confidence intervals are available.
**Caption:** Selected evidence occupies a median 21.36% of report text (IQR shown), prediction retention is shown across saved evidence-proportion strata. Overall, 360/369 selected-evidence inputs retain the original prediction.

### RQ4B-F03 — Counterfactual evidence contribution

**Use:** Main manuscript.
**PNG:** [rq4b_03_counterfactual_margin_contribution.png](rq4b/rq4b_03_counterfactual_margin_contribution.png) (300 DPI, SHA-256 `0ee870953e65a2b451a7ee7fcaf4c630ff247773bf8b482c2dc97d1023aa049f`)
**Sources:** `results/rq4b/egda_v1/public_predictions.csv`, `results/rq4b/egda_v1/summary.json`
**Cohort / metric:** Selected-minus-random reduction in the original predicted-versus-competing-class score difference for 152 matched reports, same class pair is retained after perturbation.
**Interpretation:** A positive result is model-relative contribution under this removal intervention, not proof of software causality.
**Caption:** Selected versus same-field length-matched random unit removal on 152 reports (44 projects). The paired selected-minus-random reduction in fixed-pair margin is +0.276753 (95% project-cluster CI [0.236511, 0.319804]).

### RQ4B-F04 — Human evidence alignment

**Use:** Main manuscript.
**PNG:** [rq4b_04_human_evidence_alignment.png](rq4b/rq4b_04_human_evidence_alignment.png) (300 DPI, SHA-256 `e62d22e8de940cb19ae9dddde1769bb747407404e19b86d5788f9c9201331973`)
**Sources:** `results/rq4b/egda_v1/summary.json`
**Cohort / metric:** Mean character-overlap F1 for selected, equal-budget random, and first-unit spans, paired project-cluster intervals are shown for selected-minus-control differences.
**Interpretation:** Human spans are contextual evidence references and do not independently verify software causality.
**Caption:** Character-overlap F1 between selected EGDA spans and 198 uniquely locatable human evidence references, compared with equal-budget random and first-unit spans. Paired project-cluster intervals are shown for the two selected-minus-control contrasts.

### RQ4B-F05 — EGDA selective risk and coverage

**Use:** Main manuscript.
**PNG:** [rq4b_05_selective_risk_coverage.png](rq4b/rq4b_05_selective_risk_coverage.png) (300 DPI, SHA-256 `634e2caa6438286ee7122214d10c64e0980955ef0b6df2a99e7896a527e1b205`)
**Sources:** `results/rq4b/egda_v1/public_predictions.csv`, `results/rq4b/egda_audit_v1/audit_summary.json`, `results/rq4b/egda_v1/summary.json`, `results/rq2_diagnostic_subset.csv`
**Cohort / metric:** Risk curves use the saved 201-report annotated cohort. Margin-only ranks by original margin and URL tie-break, while EGDA places accepted diagnoses first. The saved paired CI concerns risk at the original 133/201 accepted sets.
**Interpretation:** No pointwise confidence bands are available. The paired interval does not establish improved or equivalent performance.
**Caption:** Selective risk-coverage curves for deterministic EGDA and descending-margin selection on the 201 annotated reports (47 projects). Markers show the registered 133/201 coverage comparison and its paired project-cluster interval.


## Recommended supplementary figures

### RQ1-F04 — Lexical and placeholder baselines

**Use:** Supplementary.
**PNG:** [rq1_04_lexical_baselines.png](rq1/rq1_04_lexical_baselines.png) (300 DPI, SHA-256 `0641ceb0a6317f8860ff8373b8e367e3434eb69bb8aa0d1ab8dc771f2dc47d0b`)
**Sources:** `results/rq3/runs/lexical_diagnostics_postfreeze_v1/metrics.json`, `results/rq3/runs/lexical_diagnostics_postfreeze_v1/paired_project_bootstrap.csv`
**Cohort / metric:** Macro-F1 for keyword-only, placeholder-only, and training-fold-majority baselines, paired difference intervals are from the saved project bootstrap.
**Interpretation:** The keyword-selected cohort permits predictive lexical signal, keyword-only scores are not evidence of pure spuriousness.
**Caption:** Keyword-only, placeholder-only, and training-fold-majority macro-F1 on 369 reports, alongside saved paired project-cluster intervals for differences between baselines.

### RQ3-F02 — Per-class F1 comparison

**Use:** Supplementary.
**PNG:** [rq3_02_per_class_f1.png](rq3/rq3_02_per_class_f1.png) (300 DPI, SHA-256 `a255cbfe5e9f139483172827af46f1b43fdc2d2bce0900e207656d38f461fcc5`)
**Sources:** `results/rq3/tables/normal_model_performance_v1.csv`, `results/rq3/runs/rq3_svm_report_delete_v1/predictions.csv`, `results/rq3/runs/rq3_minilm_report_delete_v1/predictions.csv`, `results/rq3/runs/rq3_hybrid_fixed_structural_v2_normal/predictions.csv`, `results/rq3/runs/setfit_delete_full_001/rq3_setfit_normal.csv`, `results/rq3/runs/qwen3_8b_zeroshot_colab_v1/full_normal.csv`, `results/rq3/runs/qwen3_8b_fewshot_colab_v1/report_zero_matched.csv`, `results/rq3/runs/qwen3_8b_fewshot_colab_v1/report_fewshot.csv`
**Cohort / metric:** Per-class F1 is computed from saved predictions using the three frozen root-cause labels, invalid generations remain errors for the named classes.
**Interpretation:** No uncertainty intervals are available for this descriptive cross-model display.
**Caption:** Classwise F1 for the normal-condition RQ3 configurations, computed from their saved 369-report predictions. Report/full input views and training/inference regimes differ.

### RQ3-F04 — Human error-category distributions

**Use:** Supplementary.
**PNG:** [rq3_04_error_category_reviewers.png](rq3/rq3_04_error_category_reviewers.png) (300 DPI, SHA-256 `ee441f34f8c1b700275c6a94fd7aa6a2faf2f44f7d9f0b982f0dfe14e8e6501b`)
**Sources:** `results/review_samples/repair_v1/human_evaluation_analysis_v1/reviewer_category_distributions.csv`
**Cohort / metric:** Reviewer proportions are computed over the same 50 sampled errors per reviewer, categories are kept separate.
**Interpretation:** Post-hoc descriptions of the sampled Qwen3 errors, not model reasoning.
**Caption:** Reviewer A and Reviewer B distributions over six observable error categories in the same 50-report Qwen3 error sample. Counts are shown as percentages, reviewer judgments are not pooled.

### RQ3-F05 — Human reviewer agreement

**Use:** Supplementary.
**PNG:** [rq3_05_reviewer_agreement.png](rq3/rq3_05_reviewer_agreement.png) (300 DPI, SHA-256 `d6278e35cf5d6441e9fca72a465ecd91201c6d6ab32c55b6569e02ce0c5d5fce`)
**Sources:** `results/review_samples/repair_v1/human_evaluation_analysis_v1/interreviewer_agreement_matrix.csv`
**Cohort / metric:** Saved six-by-six primary-category cross-tabulation, rows are Reviewer A and columns Reviewer B.
**Interpretation:** Agreement describes the sampled error coding only and is not root-cause model accuracy.
**Caption:** Confusion matrix of primary error-category assignments for the 50 reviewed Qwen3 errors (Reviewer A rows, Reviewer B columns).

### RQ4A-F02 — B1 random-seed variability

**Use:** Supplementary.
**PNG:** [rq4a_02_b1_seed_variability.png](rq4a/rq4a_02_b1_seed_variability.png) (300 DPI, SHA-256 `964350b3102476d77033d4711651af2dc6763714d58f49cae498e6cc06e7d01c`)
**Sources:** `results/rq4/final/table_primary.csv`, `results/rq4/final/table_supplementary.csv`
**Cohort / metric:** Ten saved seed-level macro-F1 results, dashed line is their arithmetic mean.
**Interpretation:** Seeds are shown individually. No best-seed selection or confidence interval is implied.
**Caption:** Macro-F1 for each of the ten predeclared B1 random-reveal seeds (295 reports and 58 projects per seed), with the mean across seeds.

### RQ4B-F06 — EGDA sufficiency confusion matrix

**Use:** Supplementary.
**PNG:** [rq4b_06_sufficiency_confusion.png](rq4b/rq4b_06_sufficiency_confusion.png) (300 DPI, SHA-256 `9e7adb7b24cd9c948694ecee80d384f0925f24fe2d4a39ef43965dfbbedce615`)
**Sources:** `results/rq4b/egda_audit_v1/audit_summary.json`
**Cohort / metric:** Saved aggregate confusion matrix, rows are human labels and columns are predictions.
**Interpretation:** This is the EGDA training-project sufficiency model, not the separate RQ2 embedding-based classifier.
**Caption:** Confusion matrix for the deterministic EGDA sufficiency model on 201 annotated reports (47 projects). Rows are human-assessed labels, columns are predicted labels.


## Figures not generated

None. All requested figure families were generated from available saved sources.

## Reproducibility

Run `python scripts/generate_publication_figures.py` from the repository root. The script refuses to overwrite an existing index, manifest, or same-named figure. Source and output SHA-256 values are recorded in [figure_manifest.json](figure_manifest.json).
