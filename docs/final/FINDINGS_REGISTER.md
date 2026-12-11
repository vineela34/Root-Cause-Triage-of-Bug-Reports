# CSI 5187 — Living Research Findings Register

**Project:** Root-Cause Triage of Bug Reports: Field Contribution and Selective Abstention

**Version:** 2.12 | **Last updated:** 2026-12-11

**Repository path:** `docs/final/FINDINGS_REGISTER.md`

**Purpose:** Cumulative record of empirical findings, methods, limitations, and provenance. It complements run manifests, frozen artifacts, and per-question results.

## 0. Evidence status and update rules

- **Verified:** independently checked against supplied source data or prediction artifacts in this session. This verifies recorded data/results, not a fresh model run.
- **Reported:** numerical result or implementation status supplied by the team or earlier review, underlying local artifacts have not been independently checked in this session.
- **Historical:** retained for reproducibility, but not interchangeable with the current repaired protocol.
- **Pending:** not executed, not validated, or not confirmed complete. Do not cite as a result.
- **Decision:** agreed research or implementation policy, not an empirical finding.

Assign a stable finding ID to each new substantive result. Record cohort, run ID/path, comparison, metric, uncertainty, status, interpretation and limitation. Preserve prior versions and append a dated change-log entry if a claim is corrected. Update the status and source of existing findings when new evidence arrives, do not duplicate or silently overwrite historical findings. Before submission, regenerate every reported metric from registered outputs, reconcile discrepancies, and cite the corresponding paper or dataset rather than this internal log.

## 1. Approved scope and data freeze

| RQ | Approved research focus (README wording) |
|---|---|
| RQ1 — Field Importance | How important are individual bug-report fields, such as titles and descriptions, for root-cause classification? |
| RQ2 — Sufficiency and Selective Abstention | Can a model identify when a bug report contains insufficient information for a reliable diagnosis and abstain from making uncertain predictions? |
| RQ3 — Model Comparison | How do traditional machine learning approaches, few-shot learning methods, and large language models compare in root-cause classification? |
| RQ4 — Evidence-Grounded Earned Diagnosis | Can models identify decisive diagnostic evidence, faithfully support their predictions with evidence from bug reports, and improve their diagnosis when important missing information is restored? |

RQ4 is operationalized by two complementary components: RQ4-A information
restoration and RQ4-B the evaluated deterministic Evidence-Guided Diagnostic
Agent (EGDA). The approved question wording above remains unchanged. An
earlier F-013 version described restoration as the entire final evaluation,
that wording is historical, not the current scope. The optional
Qwen-controlled configuration has no evaluated results in this register.

### F-001 — Frozen gold and canonical evaluation [Verified]

Amadeus GitHub Bug Dataset ([Hirsch and Hofer dataset](https://doi.org/10.5281/zenodo.3973048)). The supplied gold CSV contains 369 unique URLs, 43 columns and 61 projects, class distribution: concurrency 122, memory 121, semantic 126. The README reports 371 originally labelled rows before URL deduplication (not independently checked against the raw labelled files here). Five canonical project-disjoint folds contain 85, 69, 67, 68 and 80 reports respectively. All canonical fold URLs match the supplied gold and no project spans multiple folds.

| Frozen artifact | SHA-256 |
|---|---|
| `data/processed/gold_v1.csv` | `5ae3365e515e22ceb986859cb84c65a2b1d376872bd11a804033eeebf505da8e` |
| `results/rq3/configs/canonical_rq3_folds.csv` (canonical copy in Qwen ZIP checked) | `8b73d39e6d9125366db2a59656207d82e42fb32dd95641a7cba7ece5c62ff95c` |
| Original masker (archived Qwen `inputs/masking.py`) | `31d80171d2e173298d0a1dce838c215e96daf95df35fc517e756ab627ce3699f` |
| Original lexicon (archived Qwen `inputs/constants.py`) | `04f36a0650a84d9b9114ee04b76447c132e1cab6c3876c271ec8c75eadc0705e` |

The existing RQ4 validation and the subsequent hybrid preflight recorded all 28 registered RQ4 inputs unchanged, see [validation.json](../../results/rq4/final/validation.json). Do not regenerate gold, canonical folds, registered RQ4 inputs, old predictions or annotations. New experiments use new IDs and outputs.

### F-002 — Archived data and structural views [Verified counts, reported preprocessing/provenance]

Gold contains 194 nonempty code fields and 135 nonempty stack fields, with corresponding binary indicators (194/135 positives). Cleaning removes extracted code and stack content from the narrative, residual technical traces may remain. The cleaned description is not equivalent to the entire raw issue body. Neither raw nor cleaned archived descriptions are verified filing-time snapshots. Archived comments may be later than filing. Linked fix evidence establishes labels, not permitted predictive inputs. The three fix-reference cases initially recorded as unreviewed have since undergone targeted source inspection, two contain solution-related prose in the cleaned description, and one contains a hypothetical reference in extracted stack text. See F-015 for case-specific qualifications. These observations are not independent adjudications and do not establish that cleaning eliminates contamination.

## 2. RQ1 — Field importance and selection artifacts

### F-003 — Selection-keyword predictive signal [Historical report, source configuration recovered]

An earlier audit reported a keyword-only macro-F1 of 0.773. The recovered [`src/shortcut_baseline.py`](../../src/shortcut_baseline.py) constructs two binary indicators from the concurrency and memory keyword regexes over title plus raw description, then uses five-fold `StratifiedGroupKFold` (`shuffle=True`, `random_state=42`) and default `LogisticRegression(max_iter=1000)`. It reads `data/processed/gold_369.csv` and prints macro-F1 rounded to three decimals. A direct URL-keyed comparison confirmed that all 369 rows match `gold_v1.csv` on project, label, title, raw description, and cleaned description. The source and referenced lexicon are available, but no original saved predictions or metric output were recovered. The original observation remains a historical report. The sample was selected in part through keyword search, so lexical information can correlate with class independently of broader diagnostic evidence. Keyword terms can also be genuine diagnostic evidence. The association is not evidence of pure spuriousness.

Subsequent post-freeze reproduction of the recovered configuration is recorded
separately as F-028, the original standalone output remains unavailable.

### F-004 — Placeholder-induced shortcut preservation [Historical report, standalone artifacts unavailable]

Earlier audits reported macro-F1 0.569 for a logistic regression using only `<KW>` presence/count, full-text placeholder presence by class was reported as 78.7% concurrency, 87.6% memory, and 12.7% semantic. Placeholder presence reportedly separated semantic from other classes with 84.6% accuracy. SetFit was reported to predict semantic for 74% of no-placeholder reports versus 5% with placeholders, consistent with, but not proof of, marker use. No standalone placeholder-only source, predictions, or metric artifact was recovered, so these remain historical reported diagnostics. The available full-text `<KW>` runs do not reproduce the placeholder-only configuration. Historical SetFit normal/placeholder macro-F1 was reported as approximately 0.797/0.792. This is not evidence of robustness to deletion.

**Interpretation:** A masking intervention may retain label-correlated information through the marker itself. This is a preprocessing-induced shortcut channel, not automatically train/test leakage. Historical masked results are preserved, excluded from the primary deletion comparison.

### F-005 — Fixed-point deletion repair [Verified at input level]

Single-pass deletion left residual matches. The earlier Colab preflight reported seven affected reports. Local repair now iterates the unchanged frozen regex to a fixed point, replacing each match by one space, rejecting empty spans and non-progressing substitution. The team reported six masking tests passed, then ten targeted tests passed after adding input-feature checks. All 369 in-memory report/full deletion keyword presence/count columns were zero. Original report diagnostics were nonzero on 187 reports. The later private `local_only/repair_inputs_hybrid_structural_fixed_v2.csv` was validated against frozen gold and folds before the F-010 runs. The historical masker, lexicon, and gold remain unchanged. Whole-source format-then-mask is used for comparable textual views. Independent field masking differed on two reports. These inputs are not assumed to be leakage-free. Deletion may remove legitimate evidence and alter phrasing, so it is interpreted as a sensitivity analysis.

### F-006 — Normal full vs report-only Qwen [Verified predictions, reviewed CI]

See F-009 for the four original scores. Normal full minus report macro-F1 = **+0.010613** (+1.0613 percentage points). Reviewed paired project-cluster 95% CI [-0.020990, +0.052200] (10,000 replicates, seed 20261202, CI imported from reviewed audit, not rerun in this session). 22 reports are correct only with full fields, 17 only without, 52 predictions differ. Neither this contrast nor the historical masked counterpart establishes a consistent positive comments benefit. Full input has a different header and more truncation (17 vs 1), 251/369 have visible comment characters. This is a retrospective full-input vs report-input comparison, not a causal estimate of comment content or prospective deployment gains. Existing SVM field ablations are recorded in F-014. Subsequent grouped
baselines and matched deletion evaluations are reported in F-017, F-018,
F-021, and F-023–F-024. Missing- or fabricated-field robustness was not
evaluated.

## 3. RQ2 — Diagnostic sufficiency and selective abstention

### F-007 — Confidence baseline and human study [Verified saved metrics, provenance-linked]

The [RQ2 results](RQ2_RESULTS.md) document 201 human-annotated reports from 47 projects and the same annotated OOF rows for all three rankings. AURC (lower is better): confidence 0.0897, predicted sufficiency 0.1831, sufficiency × confidence 0.0978. Confidence-minus-combined AURC was -0.0081 with saved bootstrap 95% CI [-0.0255, 0.0106]. The combined score did not improve on confidence alone. The evaluator's saved outputs are `results/rq2_oof.csv` and `results/rq2_evaluation_subset.csv`. No separate run ID is recorded. In the 50-report human sufficiency overlap, Human A and Human B agreed on 48/50 labels (96%, Cohen's κ=0.864499), as recorded in the [saved agreement summary](../../results/rq2_annotation_comparison/agreement_summary.csv). This is inter-annotator reliability for binary sufficiency, distinct from automated classifier performance and from RQ3's separate error-category review. Human sufficiency is not necessarily support for the classifier's particular proposed category.

### F-008 — Human category cross-check by selection-keyword presence [Verified saved aggregates]

Source: `results/rq2/runs/repair_human_crosscheck_v1/` and the team’s updated RQ2 documentation. Join existing 201 annotations to original report-view keyword diagnostic.

| Outcome | No keyword match | Keyword match |
|---|---:|---:|
| Agrees with gold | 54 | 83 |
| Categorizable but disagrees | 9 | 11 |
| Unresolved | 36 | 8 |
| Total | 99 | 102 |
| Agreement, counting unresolved as non-agreement | 54/99 = 54.5% | 83/102 = 81.4% |
| Categorizability | 63/99 = 63.6% | 94/102 = 92.2% |
| Agreement among categorizable judgments | 54/63 = 85.7% | 83/94 = 88.3% |

Keyword-present minus keyword-absent: +26.83 pp overall agreement, +28.52 pp categorizability, +2.58 pp conditional agreement. The saved 2,000-replicate project-cluster 95% intervals for overall agreement are [0.445780, 0.627277] without and [0.728395, 0.882988] with a keyword, for agreement among categorizable judgments they are [0.770492, 0.923077] and [0.828279, 0.932603], respectively. These are individual group intervals, not a paired interval for the differences. See [summary](../../results/rq2/runs/repair_human_crosscheck_v1/summary.csv), [class breakdown](../../results/rq2/runs/repair_human_crosscheck_v1/class_counts.csv), and [manifest](../../results/rq2/runs/repair_human_crosscheck_v1/manifest.json). The larger observed gap concerns whether a category is assigned rather than conditional correctness. Categorizability is distinct from the separate binary sufficiency label, and these intervals do not establish equivalence of conditional rates. The sample is stratified, class/project composition and selection can influence results. Annotators saw reports, not independent fix-based validation of gold labels.

The separate `repair_triage` helper reportedly generates deterministic clarification when an external policy abstains. It neither selects nor calibrates the threshold, interactive or developer benefit has not been evaluated.

## 4. RQ3 — Model comparison

### F-009 — Qwen3-8B original four-condition results [Verified]

Source: `CSI5187_Qwen3_8B_ALL_FOUR_CONDITIONS.zip`, original prediction CSVs, `QWEN3_8B_FOUR_CONDITION_RQ3_JOIN_READY.csv` and reviewed audit. Fresh check of ZIP integrity, frozen source hashes, all 1,476 prediction rows, URL/label/project/fold alignment, join-ready predictions, input hashes and statuses across files, and recomputation of macro-F1/accuracy/MCC passed. This is a record-level check, not a fresh GPU execution.

| Condition | n | Macro-F1 | Accuracy | MCC | Invalid outputs | Status |
|---|---:|---:|---:|---:|---:|---|
| full_normal | 369 | 0.756588 | 0.761518 | 0.653113 | 0 | Verified normal |
| report_normal | 369 | 0.745975 | 0.747967 | 0.635477 | 1 | Verified normal |
| full_masked | 369 | 0.600656 | 0.615176 | 0.458439 | 0 | Historical placeholder |
| report_masked | 369 | 0.604228 | 0.617886 | 0.461137 | 1 | Historical placeholder |

Invalid predictions remain incorrect, represented by `__invalid__` for joins and multiclass MCC. Reviewed historical masked contrasts: normal minus placeholder macro-F1 +0.155932 full and +0.141746 report. Reviewed project-cluster CIs respectively [0.118062, 0.199930] and [0.108989, 0.183421]. Historical full minus report masked = -0.003572, CI [-0.038690, 0.041309]. These are not corrected deletion findings. Prompt definitions contain selection-related terms, model-specific prompt sensitivity is a limitation.

Protocol: `CSI5187_QWEN3_8B_COLAB_V1`, `Qwen/Qwen3-8B` revision `b968826d9c46dd6066d109eabc6255188de91218`, 4-bit NF4, non-thinking, deterministic, 5,000 characters / 2,048 total chat-input tokens / max 16 output tokens. Prompt SHA-256 `d5527276d152da3f8adf54ef6bb05fd06676fe3f69930538b4a8319772a7c6c0`. Original inference did not supply explicit attention mask (warning, do not silently change comparison). Model sees no training demonstrations in zero-shot, fold IDs enable matched evaluation, not zero-shot training. Imported results validate saved records and input-text/chat hashes. They are not a fresh model execution.

Provenance discrepancy: uploaded ZIP SHA-256 `a942ca623d07151e7735da24bd54088fd28aa618bd2bace42db45bcd12d3f309`, reviewed audit source ZIP hash `c5151c08ceda51fb6ac61efd16ef7776c966827dd48a6e26374613a9bc7d6b0d`. Record-level alignment passed, reason for different archive hashes is not established. Preserve original audit and both hashes, see integration provenance documentation. Do not claim byte-identical ZIPs.

### F-010 — Matched hybrid fixed-structural sensitivity [Verified predictions, exploratory CI]

| Condition | Run ID | n | Macro-F1 | Weighted-F1 | MCC | Accuracy |
|---|---|---:|---:|---:|---:|---:|
| Normal | rq3_hybrid_fixed_structural_v2_normal | 369 | 0.757513 | 0.757795 | 0.639550 | 0.758808 |
| Fixed-point deletion | rq3_hybrid_fixed_structural_v2_delete | 369 | 0.644323 | 0.644513 | 0.467891 | 0.644986 |

Source: [normal predictions](../../results/rq3/runs/rq3_hybrid_fixed_structural_v2_normal/predictions.csv), [normal manifest](../../results/rq3/runs/rq3_hybrid_fixed_structural_v2_normal/manifest.json), [deletion predictions](../../results/rq3/runs/rq3_hybrid_fixed_structural_v2_delete/predictions.csv), and [deletion manifest](../../results/rq3/runs/rq3_hybrid_fixed_structural_v2_delete/manifest.json). Deletion minus normal is -0.113189 macro-F1 (rounding of displayed scores yields -0.113190), exploratory paired project bootstrap 5,000 resamples, seed 42, 95% CI [-0.154098, -0.062141]. Correct counts are 280 and 238. 109 predictions differ, 66 normal-only correct and 24 deletion-only correct. Derived paired counts: 214 both correct, 65 both incorrect. The 24 improvements motivate existing error coding, not proof of misleading cues without inspection.

Matched conditions use nested grouped training and the same feature policy. Qwen-style whole-source formatting does not imply identical tokenization/truncation. Frozen code/stack flags remain 194/135 positives. No raw code/stack text enters TF-IDF. Other text-derived features are recomputed. Deletion keyword counts are zero, and exception presence is normal 34 versus deletion 29. Structural flags can retain correlations with deleted terms. Models were trained separately, so this is sensitivity to a train-and-test input intervention conditional on fixed structural covariates, not an inference-only perturbation, causal claim, or proof of removal of all shortcuts. The structural-correction v1 outputs scored 0.767437 normal and 0.703271 with historical placeholder masking. Their saved comparison also reports the zeroed-column variants (0.769849 and 0.700329). These are separate from the fresh v2 normal control and fixed-point deletion pair. `rq3_hybrid_cleaned_view_v1_smoke` is superseded all-zero-code/stack smoke output, not primary evidence. The two fresh v2 outputs were independently matched to 369 gold labels and canonical folds. Their saved metrics and prediction hashes were checked.

### F-011 — Historical baseline source recovery [Reported, not executed]

Candidate local archived `data/raw/RUN_ml_experiment.py`, SHA-256 `adec5ad9ecc6aeb22ac5122f8ea7e9a087b4a21c3dfbeed0ea108bc49abeb8d7`, `InputDataCreator.py`, SHA-256 `3fa6f68210096b72f570b2b8a3a4ae12957b5183783ed118ef7fcddec0ee7624`. Candidate constructs title + raw issue body, Snowball stemming, English stop words, count vectorizer, TF normalization without IDF, reduced SVM grid. Exact correspondence to Hirsch–Hofer paper appendix release is unverified. Neither historical nor grouped reconstruction has been run. Do not call it exact reproduction. Preserve candidate source, document differences, including raw vs cleaned text and any cohort/dedup differences. Reconstruct historical evaluation (reported random 80/20 × 100 with inner tuning), then grouped variant, use historical weighted-F1 for original comparison and macro-F1/MCC for current project. Do not replace canonical folds. Source: team’s latest Remaining Repair V3 update, original paper DOI `10.1109/ISSREW51248.2020.00067`. Verify the actual archive/configuration before treating protocol details as reproduced.

**2026-12-03 update:** The preceding paragraph preserves the earlier status. The raw-body reconstruction remains blocked, but the separately authorized cleaned-input random and grouped adaptations have now run, see F-017.

## 5. RQ4 — Information restoration and evidence-guided diagnosis

### F-012 — RQ4-A retrospective information restoration [Verified saved report]

The evaluation covers 295 reports across 58 projects in five project-grouped folds, primary v2 excludes `comments_model`. B0 macro-F1 is 0.598062 and B3 is 0.607874, for a B3−B0 difference of +0.009812 (paired project-cluster 95% CI [-0.036973, +0.049015]), 43/295 reports use B0 after no matching unit was available. B1's ten-seed mean is 0.609321 (range 0.591361–0.630819), and full restoration is 0.627530 as a retrospective reference. B2/B4 are supplementary. B3 paired correctness changes were 25 beneficial, 21 harmful, and 249 unchanged. The three-case evaluation-only sensitivity gives B3−B0 +0.010099 (95% CI [-0.037004, +0.049735]). The estimate and interval are reported as observed, see the [primary table](../../results/rq4/final/table_primary.csv), [validation report](../../results/rq4/final/validation.json), and [final evaluation](FINAL_RQ4_DECISION.md).

### F-013 — RQ4 evaluation scope and evidence interpretation [Scope boundary]

RQ4-A evaluates retrospective information restoration, RQ4-B evaluates
classification with sufficiency assessment, source-linked attribution,
counterfactual verification and selective diagnosis. The original F-013
description of restoration as the scope of the final evaluation is retained
here as historical provenance, not as the current complete scope. Existing
human spans and sufficiency judgments are contextual references, not
entailment adjudications or verification of software causality. Report
availability at filing and developer-facing utility are not established.
See F-029–F-030 and the [integrated RQ4 results](RQ4_README.md).

### F-014 — Existing RQ1 SVM field ablations [Verified saved table, historical]

The saved [RQ1 table](../../results/rq1_final.csv) reports grouped five-fold SVM macro-F1 on the 369-report gold cohort. No separate run ID was recorded, the historical producer is [rq1_final.py](../../src/rq1_final.py). Full input is 0.689154. Hard leave-one-out scores are title 0.617909, description 0.668957, and comments 0.654642, hard leave-one-in scores are title 0.618876, description 0.533202, and comments 0.441079. Length-matched scores remain in the table, their filler can carry class-correlated length information and requires further audit. The historical full placeholder-masked score is 0.667101, not a deletion result. No confidence interval is present in this table. These are conditional field interventions on retrospective inputs, not a unique-information decomposition or a validated comparison across all model families.

### F-015 — Targeted fix-reference review [Verified local text, human review pending]

On 2026-12-03, three previously flagged archived descriptions were inspected locally using their recorded source offsets. This is an assistant review, not independent human adjudication or verification against issue edit history. The private `local_only/fix_reference_review_v1.csv` retains the exact matched strings and offsets.

| Issue | Affected gold fields | Review status |
|---|---|---|
| [netty/netty#440](https://github.com/netty/netty/issues/440) | `description`, `description_clean` | The raw issue body includes all five nonblank added lines from its linked public [commit](https://github.com/netty/netty/commit/6421bd388521945329b2bffa15a4636a59ca2b49) after whitespace normalization. None of its two added lines of at least 15 non-whitespace characters occurs in `description_clean` or `comments_model`. Cleaned model text retains solution-related prose. Final-fix correctness and filing-time provenance remain unverified. |
| [grpc/grpc-java#6850](https://github.com/grpc/grpc-java/issues/6850) | `description`, `stack_text` | The match is a hypothetical statement that a bug could be fixed in Netty, not an asserted completed fix. It appears in extracted stack text, not the cleaned description, raw stack text was not supplied to the hybrid. The frozen stack-presence flag remains a structural input. |
| [google/ExoPlayer#789](https://github.com/google/ExoPlayer/issues/789) | `description`, `description_clean` | The report proposes rearranging a calculation to fix the symptom. The fix-reference prose remains in cleaned model text, the code example was removed by cleaning. Whether the proposal was the final resolution or was present at filing is unverified. |

These are three cases from 369 archived reports, not a comprehensive search for resolution information. The two cleaned descriptions demonstrate that cleaning alone did not remove all fix/solution-related prose. This does not establish that gold labels leaked, that the proposed fixes were correct, or that the archived descriptions were edited after filing. The accepted F-010 hybrid results remain unchanged and retrospective, but must not be described as verified fix-free. The user authorized continued retrospective evaluation on the unchanged archive, with an evaluation-only exclusion sensitivity analysis using the [frozen three-URL list](../../results/sensitivity/contamination_exclusion_v1/excluded_urls.csv). Separately linked fixing commits and resolution artifacts remain excluded. A strict fix-free comparison requires an adjudicated information-boundary policy, frozen gold and existing predictions must not be altered. See [contamination risks](CONTAMINATION_RISKS.md).

The raw-body historical baseline reconstruction remains **blocked** by the user's patch-overlap stop criterion: its planned input would expose the netty issue's linked patch additions. This does not imply that the accepted cleaned-input hybrid exposed those code lines, or that all other archived inputs are patch-free. No raw-body model was trained. The separately authorized cleaned-input adaptation is reported in F-017.

### F-016 — Frozen three-case exclusion sensitivity [Verified saved-prediction evaluation]

Run `contamination_exclusion_v3` evaluates the preselected three URLs without retraining, changing input data, or altering primary predictions. RQ3 and RQ2 full OOF decrease from 369 reports / 61 projects to 366 / 61, RQ2 annotations from 201 / 47 to 198 / 47, and RQ4 from 295 / 58 to 292 / 58. Each reduced cohort loses one report from each root-cause class. Full counts, source hashes and all available condition metrics appear in the [case review](CONTAMINATION_RISKS.md#exclusion-sensitivity) and [run manifest](../../results/sensitivity/contamination_exclusion_v3/manifest.json).

Fixed hybrid deletion minus normal macro-F1 changes from -0.113189 (95% project CI [-0.154098, -0.062141]) to -0.113831 ([-0.152648, -0.065863]), Qwen full minus report normal changes from +0.010613 ([-0.020990, +0.052200]) to +0.011078 ([-0.020724, +0.052911]). RQ2 confidence minus combined AURC changes from -0.008115 ([-0.025497, +0.010602]) to -0.007322 ([-0.025290, +0.012138]), insufficient minus sufficient error rate changes from +0.153445 ([-0.021510, +0.382430]) to +0.162338 ([-0.016689, +0.394376]). RQ4 B3 minus B0 macro-F1 changes from +0.009812 ([-0.036973, +0.049015]) to +0.010099 ([-0.037004, +0.049735]). The qualitative conclusions do not change, but this is not proof of absent contamination: training-fold exposure and other unreviewed archive content remain possible. The Qwen original intervals, hybrid and RQ4 original intervals, and RQ2 original error-rate interval reconcile with their existing reports, invalid Qwen predictions remain incorrect.

The preliminary v1/v2 sensitivity outputs are retained as historical analyses: v1 did not reproduce the reviewed Qwen sampling sequence, and v2 omitted the RQ2 group-error contrast. RQ1/classical cases without URL-keyed condition-level predictions cannot be evaluated safely by positional or label-only alignment.

### F-017 — Cleaned-input historical baseline adaptation [Verified new runs, not exact replication]

On the frozen 369-report cohort, [random100](../../results/rq3/runs/hirsch_cleaned_random100_v1/manifest.json) produced 100 unstratified 80/20 holdouts, 74 test reports per split. Mean weighted-F1 is 0.720582, macro-F1 0.718297, MCC 0.582147, accuracy 0.719189, mean class F1 is 0.728891 concurrency, 0.756374 memory and 0.669627 semantic. The empirical 2.5–97.5 percentiles across overlapping splits are [0.638854, 0.791594] for weighted-F1 and [0.643278, 0.786835] for macro-F1. These describe split variation, not confidence intervals. The separate [grouped run](../../results/rq3/runs/hirsch_cleaned_grouped_v1/manifest.json) uses canonical project folds: weighted-F1 0.695155, macro-F1 0.695446, MCC 0.543611, accuracy 0.693767, and class F1 0.672340 / 0.735426 / 0.678571. Its exploratory 2,000-replicate project-bootstrap 95% macro-F1 interval is [0.656081, 0.737583].

The [source adaptation](../../src/hirsch_cleaned_adaptation.py) preserves the recovered Snowball analyzer, sklearn English stop-word removal, unigram/bigram count features, L2 TF without IDF, SVM C=1 / two loss functions and five-fold accuracy-scored tuning. The original source stems generated n-grams as whole strings. Historical inputs were title plus raw body and the source's cohort selection differs. This adaptation uses title plus cleaned description and frozen gold, deterministic seeds 0–99 instead of `random_state=None`, and current library versions. The recovered script's main loop runs nine iterations, 100 is the paper-reported protocol, not a claim that this source ran 100. Grouped tuning uses project-separated inner folds rather than the recovered random-row inner protocol. Published appendix correspondence remains unverified. These are retrospective adaptations, not exact replications.

The [evaluation-only sensitivity](../../results/sensitivity/hirsch_cleaned_exclusion_v1/summary.json) retains split identifiers and excludes the three URLs only from each test split: grouped macro-F1 0.695804 (95% project CI [0.655924, 0.739269]), random mean macro-F1 0.718744, with 71–74 reports per reduced test split. Training exposure is unchanged.

### F-018 — Matched report-only SVM and MiniLM deletion [Verified new runs, exploratory CIs]

The [SVM](../../results/rq3/runs/rq3_svm_report_delete_v1/manifest.json) and [MiniLM](../../results/rq3/runs/rq3_minilm_report_delete_v1/manifest.json) each use the same 369 URLs, canonical project folds and separately trained normal/deletion conditions. Their report text is Qwen-style title/cleaned-description formatting, with fixed-point deletion after formatting, MiniLM uses its locally cached recorded revision and separate normalized embeddings for each condition. Fresh normal controls were necessary because the earlier SVM and RQ2 MiniLM use different input constructions. SVM reuses the existing RQ3 classical TF-IDF/LinearSVC configuration, MiniLM uses the existing RQ2 balanced logistic regression settings.

SVM normal/deletion macro-F1 is 0.665995 / 0.555173, deletion minus normal is -0.110821 (paired project-cluster 95% CI [-0.145044, -0.066530]). MiniLM normal/deletion macro-F1 is 0.756124 / 0.632332, delta -0.123792 ([-0.163068, -0.089622]). The respective reduced-cohort deltas are -0.108711 ([-0.141133, -0.067140]) and -0.124905 ([-0.164223, -0.090620]), see [SVM sensitivity](../../results/sensitivity/rq3_svm_report_delete_v1_exclusion_v1/paired_macro_f1.csv) and [MiniLM sensitivity](../../results/sensitivity/rq3_minilm_report_delete_v1_exclusion_v1/paired_macro_f1.csv). These are train-and-test text interventions on retrospective reports, not evidence that the models are free of shortcuts. Evaluation-only exclusion cannot undo training exposure. The accepted F-010 hybrid was not rerun.

### F-019 — Canonical hard field ablations [Verified new runs, exploratory CIs]

Runs [SVM](../../results/rq1/runs/rq1_svm_hard_canonical_v1/manifest.json) and [MiniLM](../../results/rq1/runs/rq1_minilm_hard_canonical_v1/manifest.json) use all 369 reports, canonical project folds, and the same hard full / leave-one-out / leave-one-in field construction. Seven SVM macro-F1 values reproduce F-014's historical table. The new URL-keyed predictions permit paired uncertainty. Full / no-title / no-description / no-comments macro-F1 is 0.689154 / 0.617909 / 0.668957 / 0.654642 for SVM and 0.769432 / 0.704568 / 0.739566 / 0.758440 for MiniLM. No-title minus full is -0.071245 (paired project 95% CI [-0.103519, -0.031954]) for SVM and -0.064863 ([-0.116198, -0.023939]) for MiniLM. Other intervals and single-field scores are in [SVM](../../results/sensitivity/rq1_svm_hard_canonical_v1_exclusion_v1/paired_macro_f1.csv) and [MiniLM](../../results/sensitivity/rq1_minilm_hard_canonical_v1_exclusion_v1/paired_macro_f1.csv) sensitivity outputs.

On the 366-report evaluation-only cohort the no-title deltas are -0.068661 ([-0.100797, -0.031516]) and -0.065278 ([-0.116678, -0.024055]), respectively. Removing evaluation cases does not remove training exposure. These are exploratory conditional field-removal contrasts, not a decomposition of unique information. Archived comments can postdate filing. Historical length-matched filler remains separate and can encode length. This run uses no filler.

### F-020 — Creation-time retrospective holdout [Verified new run, provenance qualified]

The [temporal run](../../results/rq3/runs/rq3_temporal_report_v1/manifest.json) sorts frozen archived creation timestamps and uses the earliest test creation timestamp, 2018-08-15 14:18:55 UTC, as cutoff. Of 295 earlier-created issues, 288 have linked-commit timestamps before cutoff and train the models, seven are withheld because their linked-commit timestamps are later. The 74 later-created reports span 30 test projects, 21 projects overlap training, and 51 test reports are from seen projects. Archived `created` values originate in the project issue files, the linked commit timestamp is not verification that a human gold label or archived text existed at cutoff. Therefore this is retrospective creation-time ordering, not a validated deployment or strict chronological replay.

On the same 74 report-only test rows, SVM macro-F1 is 0.637530 and MiniLM macro-F1 is 0.757843. MiniLM minus SVM is +0.120313 with an exploratory 5,000-replicate paired project-cluster CI [0.019066, 0.218066]. Removing the one flagged URL present in this test set leaves 73 rows and gives +0.121453 [0.019729, 0.220497]. Two flagged URLs remain among training rows, so evaluation-only exclusion does not eliminate their training exposure. Full metrics and reduced outputs are in the [sensitivity run](../../results/sensitivity/rq3_temporal_report_v1_exclusion_v1/metrics.csv). This single temporal split is distinct from canonical grouped OOF evaluation.

### F-021 — Matched SetFit deletion [Verified saved predictions, provenance qualified]

The recovered [execution manifest](../../results/rq3/runs/setfit_delete_full_001/manifest.json)
and saved prediction hashes, all 369 URLs, labels, projects and canonical folds,
and individual fold files were checked. Normal/deletion macro-F1 is
0.794423/0.716168, deletion minus normal is -0.078255 with paired 95%
project-cluster bootstrap CI [-0.121584, -0.037150] (5,000 resamples, seed 42,
61 projects). Weighted-F1 is 0.794343/0.716081, MCC 0.691427/0.575003,
and accuracy 0.794038/0.715447. Per-class F1 and matrices are in
[RQ3 results](RQ3_RESULTS.md#matched-setfit-keyword-deletion-sensitivity).
The historical 0.797007 normal score is not the matched control.

The [evaluation-only exclusion](../../results/sensitivity/setfit_delete_full_001_exclusion_v3/paired_macro_f1.csv)
leaves 366 reports and yields -0.084413, CI [-0.127438, -0.046451]. It does
not remove possible training exposure. The shared execution manifest reports
the configuration and versions, and the recovered runner and reconstructed
normal/deletion input hashes match it. The original
[handoff report](../../results/rq3/runs/setfit_delete_full_001/SetFit_RQ3_Reproducibility_Report.md)
nevertheless says the notebook did not embed the source or print several
dependency versions. Thus the manifest supports, but does not independently
prove, runtime source and dependency equivalence. Archived inputs are not
verified filing-time snapshots. Preliminary exclusion v1 and v2 outputs are
non-final historical analyses, v1's original validator source bytes are not
retained. Use v3 for reproducibility.

### F-022 — RQ4 Netty patch overlap [Reconstructed inputs, provenance qualified]

In the frozen 295-report RQ4 v2 cohort, Netty issue 440 is in fold 3. Both
substantial added lines from its linked public patch occur after whitespace
normalization in reconstructed `code_text` and `description_p1`, all three
candidate-unit hashes match the saved [`unit_audit.csv`](../../results/rq4/v2/unit_audit.csv).
The [`control_match_audit.csv`](../../results/rq4/v2/control_match_audit.csv)
identifies `code_text` as B2. The registered runner restores it for B2 and B5,
and restores all eligible units for REF. Source-based reconstruction finds the
two lines in B4 and B1 seeds 1, 2, 4, 5, 6, 8, and 9. They are absent from B0
and B3 fallback. Reconstructed folds match all 295 assignments.

Saved predictions do not contain per-condition input text or most selection
IDs. B4/B1 therefore depend on source-based reconstruction and the current RNG,
not independent runtime text logs. This supports candidate availability under
the registered rules, not an independent record of the exact runtime inputs.
No conclusion follows about token retention, a prediction or metric effect,
post-filing edits, or final-fix correctness. No model was run, all 28 registered
RQ4 inputs remain unchanged. Evaluation-only exclusion cannot remove possible
training exposure. See the qualifications in
[`DATA_NOTES.md`](DATA_NOTES.md),
[`CONTAMINATION_RISKS.md`](CONTAMINATION_RISKS.md), and
[`FINAL_RQ4_DECISION.md`](FINAL_RQ4_DECISION.md).

### F-023 — Matched Qwen3 few-shot vs zero-shot [Verified saved outputs]

The [few-shot run](../../results/rq3/runs/qwen3_8b_fewshot_colab_v1/) contains
369 three-shot predictions and 369 matched-zero-shot predictions on 61
projects. All URLs, gold labels, projects, and folds align with the frozen
records. The matched conditions have identical target input hashes. The
three demonstrations per fold were independently reconstructed from training
projects only, one per class, with the three prespecified risk URLs excluded
from candidate selection, every saved row-level exemplar list matches its
manifest. The public manifest omits raw exemplar text but retains its hashes
and character counts, source outputs and sanitized derivatives have separate
hash records.

Matched zero-shot / three-shot macro-F1 is 0.745975 / 0.736327, weighted-F1 is
0.746265 / 0.736523, accuracy 0.747967 / 0.734417, and MCC 0.635477 / 0.604446.
Three-shot minus matched zero-shot macro-F1 is -0.009647, with a registered
paired project-cluster 95% interval [-0.065967, +0.055266] (5,000 integer
project-index draws, seed 42). There are 81 changed predictions: 240 both
correct, 31 few-shot only correct, 36 zero-shot only correct, and 62 both
wrong. The matched-zero-shot predictions agree with original V1 report-normal
on all 369 reports, but input hashes agree on 368/369, the matched control
remains separate from V1.

The three-shot condition recorded 207,615 input tokens, 881 generated tokens,
and 296.737446 seconds of per-report inference, versus 102,706 / 835 /
195.508836 for matched zero-shot. The input-token count is 2.021 times the
control and summed latency is 51.78% higher. These are measured Tesla T4
inference totals, not monetary or end-to-end costs. The paired interval is
conditional on saved predictions and selected examples and does not quantify
retraining or example-selection uncertainty. The results do not show a
reliable benefit from demonstrations. See the [import audit](../../results/rq3/runs/qwen3_8b_fewshot_colab_v1/import_audit.json)
and [evaluation-only sensitivity](../../results/sensitivity/qwen3_8b_fewshot_colab_v1_exclusion_v1/manifest.json).

### F-024 — Qwen3 fixed-point deletion and title-only outputs [Verified saved outputs]

The [V2 deletion run](../../results/rq3/runs/qwen3_8b_zeroshot_delete_v2_fixedpoint/)
contains 369 full-deletion, 369 report-deletion, and 369 title-only normal
predictions. All 1,107 rows align with frozen URLs, projects, labels, and
folds. The independent audit reports matching frozen-input and input-function
hashes, successful effective text/chat hash replay, zero residual
selection-keyword matches, and zero placeholders in deletion inputs. No
original V1 normal or placeholder-masked output was changed.

| View | Normal macro-F1 | Deletion macro-F1 | Difference | Registered paired project 95% CI |
|---|---:|---:|---:|---|
| Full | 0.756588 | 0.599754 | -0.156834 | [-0.203847, -0.119919] |
| Report | 0.745975 | 0.608460 | -0.137514 | [-0.192267, -0.099545] |

Repository intervals use sorted projects and 5,000 integer project-index
bootstrap draws with `default_rng(42)`. The independent audit used paired
multinomial project resampling and reported [-0.205221, -0.120407] for full
and [-0.193162, -0.099494] for report. Endpoint differences are below 0.0014,
the methods agree on direction and substantive conclusion. The three-case
evaluation-only contrasts are -0.157998 for full and -0.138767 for report,
their registered intervals are [-0.204757, -0.120686] and
[-0.192994, -0.100725], respectively. This exclusion does not eliminate
training-fold exposure.

Title-only normal macro-F1 is 0.725712 and is retained as supplementary RQ1
evidence. It was not rerun. Full/report deletion recorded 168,600 / 102,825
input tokens, 820 / 804 generated tokens, and 230.092355 / 185.300973 seconds
of per-report inference on Tesla T4. Deletion is a sensitivity intervention
that may remove legitimate evidence. It is not a causal demonstration of
keyword-independent reasoning. See the [registered bootstrap reconciliation](../../results/rq3/runs/qwen3_8b_zeroshot_delete_v2_fixedpoint/import_audit.json)
and [evaluation-only run](../../results/sensitivity/qwen3_8b_zeroshot_delete_v2_fixedpoint_exclusion_v1/manifest.json).

### F-025 — Wrong-description generation feasibility [Verified pilot outcomes]

The V2 and V3 source handoffs are preserved privately, the public
[closure summary](../../results/review_samples/repair_v1/wrong_description_pilots/closure_summary.json)
contains hashes and aggregate outcomes. A subsequently supplied V1 sheet has
five distinct URLs from the frozen sample, all from one project. Its titles,
cleaned descriptions, projects and fold IDs match the frozen records, all five
generated descriptions also match the V1 entries in the archived V2
comparison. The sheet records all five as pending human review, zero retries,
and a median latency of 10.8555 seconds, consistent with the earlier
teammate-reported 10.86 seconds and zero retries. The sheet's recorded prompt
hash and model revision are preserved in the closure summary. Its word and
selection-keyword counts match recomputation. The original notebook and
independent execution logs or runtime manifest remain unavailable, so the
sheet's recorded timing and model metadata are not independently verified
execution provenance. The available records do not include V2 approval
documentation. V3 used ten reports across six projects, and all
ten requests completed. Structural compliance was a prerequisite for
semantic-quality assessment: six outputs failed the word-count threshold and
four were structurally eligible but remained pending human review. Because
only four outputs were eligible, the predefined eight-of-ten acceptance
criterion could not be reached. This is a generation-feasibility assessment,
no semantic-quality acceptance outcome or classification-robustness estimate
was produced.

### F-026 — Independent coding of sampled Qwen3 errors [Pre-adjudication reviewer observations]

Two reviewers independently assigned primary error categories to the same 50
frozen Qwen3 report-only zero-shot errors from 25 projects. All report
identities, source fields, gold labels, predictions, and the invalid-output
status match the frozen sample and V1 records. Raw agreement was 33/50 (66%),
expected chance agreement 0.2484, and unweighted nominal Cohen's κ=0.547632.
The six category counts were A/B: insufficient evidence 12/17, category
ambiguity 13/12, observable-evidence misinterpretation 16/14, misleading
lexical cues 2/0, output-format failure 1/1, and other/unclear 6/6. The first
two categories account for 25/50 and 29/50 assessments, both reviewers used
one of them for the same 21 reports (18 exact category matches and three
cross-category assignments). The 17 disagreements and full matrix are in the
[versioned analysis directory](../../results/review_samples/repair_v1/human_evaluation_analysis_v1/).
These are sample-level reviewer observations, not adjudicated labels or
evidence of internal model reasoning. The separate 17-case machine-assisted
proposed adjudication remains pending team review and is excluded from all
agreement statistics. The two
reviewer-specific distributions remain the only reported category
distributions, no adjudicated distribution is reported pending team
confirmation or revision of that proposal. The analysis treats the separate
sheets as independent observations under the supplied protocol. The sheets
alone do not establish whether reviewers remained masked or did not
communicate, any manuscript statement about those procedures requires
confirmation from the review protocol.

### F-027 — Independent review of three archived reports [Source and patch checked, filing-time provenance unverified]

For Netty #440, gRPC-Java #6850, and ExoPlayer #789, both reviewers agreed on
all four structured judgments per case (12/12 matches across three reports).
The archived inputs and six Qwen report/full input hashes match the frozen
gold and V1 predictions. Source and linked-patch inspection distinguishes a
reported completed-fix claim and maintainer confirmation in Netty, a
description-derived unbinding proposal from comment-derived channel-cleanup
discussion in gRPC-Java, and an arithmetic-rearrangement proposal from
ExoPlayer's overflow-safe timestamp-scaling patch. The gRPC-Java patch instead
waits uninterruptibly for bind completion. It does not enact either proposed
unbind or explicit close. Reviewers rated patch correspondence Full for Netty
and Partial for the other two. All three filing-time judgments are “Not
verifiable”, archived issue and commit dates do not establish the text
available when reports were filed. The cases remain the unchanged
evaluation-only exclusion cohort, the existing sensitivity does not alter
training folds. Detailed case summaries are in
[CONTAMINATION_RISKS.md](CONTAMINATION_RISKS.md) and the
[versioned aggregate outputs](../../results/review_samples/repair_v1/human_evaluation_analysis_v1/).

### F-028 — Post-freeze lexical diagnostics [Verified new run]

Run [`lexical_diagnostics_postfreeze_v1`](../../results/rq3/runs/lexical_diagnostics_postfreeze_v1/)
uses the 369-report, 61-project gold cohort and canonical five project-disjoint
folds. The recovered keyword-only features are binary concurrency and memory
regex indicators over lowercased title plus raw description. In the current
environment, the historical seed-42 grouped split regenerated all 369
canonical fold assignments. The new placeholder-only configuration counts
`<KW>` after the historical masker processes title, cleaned description and
`comments_model`. It fits logistic regression using only binary presence and
count. Both classifiers use `LogisticRegression(max_iter=1000)` with other
defaults, a `most_frequent` reference is refit on each training fold. No
learned preprocessing uses held-out data.

| Condition | Macro-F1 | Weighted-F1 | MCC | Accuracy | F1 concurrency / memory / semantic |
|---|---:|---:|---:|---:|---|
| Keyword-only | 0.773189 | 0.773371 | 0.666155 | 0.775068 | 0.735426 / 0.789916 / 0.794224 |
| Placeholder-only | 0.558348 | 0.560693 | 0.411464 | 0.596206 | 0.300578 / 0.591549 / 0.782918 |
| Training-fold majority | 0.239706 | 0.241546 | -0.049419 | 0.308943 | 0 / 0.295720 / 0.423398 |

Placeholder presence was 92/122 concurrency, 106/121 memory and 16/126
semantic. Paired project-cluster macro-F1 differences versus majority were
+0.533483 (95% CI [0.459347, 0.586759]) for keyword-only and +0.318642
([0.212260, 0.394712]) for placeholder-only. Keyword-only minus placeholder-only
was +0.214840 ([0.155075, 0.294520]), but their input views differ, so this is
not an isolated masking contrast. Intervals use the registered integer-draw
project bootstrap (5,000 replicates, seed 42), conditional on the fitted OOF
predictions. Confusion matrices, URL-keyed predictions, source hashes and
full-precision outputs are in the run directory.

The original placeholder-only 0.569 and concurrency prevalence 78.7% remain
historical reports without recovered standalone artifacts. The new 0.558348
and 75.4% are not presented as reproductions of that unknown protocol. The
lexicon source is ignored raw material and must be obtained separately at the
recorded hash to rerun this diagnostic. Placeholder features demonstrate a
preprocessing artifact, not proof of train–test leakage or model reasoning.
Keywords may also carry genuine diagnostic information, fixed-point deletion
does not establish independence from every lexical signal.

### F-029 — Evidence-Guided Diagnostic Agent (EGDA) [Verified new run]

The [public deterministic EGDA run](../../results/rq4_supplementary/egda_component_ablation_v1/)
fits a unigram/bigram TF-IDF and LinearSVC classifier on each canonical
outer-training project set. A separate TF-IDF and class-balanced logistic
sufficiency model uses only training-project human annotations. Inputs are
title and cleaned description. One source-field unit is selected using
approximate normalized TF-IDF attribution to the predicted-versus-competing-
class score difference, repeated features are apportioned by occurrence and
cross-unit bigrams are not attributed. Source quotes and character offsets are
checked.
The same fitted classifier evaluates removal and evidence-only retention.
The fixed policy requires an original margin of at least 0.2, predicted
sufficiency, and a positive fixed-pair margin drop after selected-unit removal.
Margins are decision scores, not probabilities, policy parameters were
specified before evaluation, not optimized on held-out outcomes. Both
counterfactual scores use the original predicted and original competing
classes, the strongest alternative is not recomputed after perturbation.

On 369 reports, macro-F1 was 0.654642, weighted-F1 0.654225, MCC 0.480810
and accuracy 0.653117. Among 201 annotated reports, 133 were diagnosed and
68 received clarification: coverage 0.661692 and selective error 0.270677.
AURC was 0.206073 for the defined ordering of diagnoses first and margin
within decision groups. The separate sufficiency classifier agreed with
human judgments on 0.791045 of reports (κ=0.190293), insufficient-class
recall was 8/44 (0.181818). This is not the earlier RQ2 embedding model.
Full architecture, metric tables and limitations are in the
[RQ4-B results](RQ4B_RESULTS.md).
All 369 selected spans resolved to source offsets,
retaining only the selected unit preserved the original prediction for 360.
Mean selected removal reduced the fixed predicted-versus-competitor margin
by 0.321548. A matched random removal existed for 152 reports across 44
projects, selected minus random margin drop was 0.276753 (paired
project-cluster 95% CI [0.236511, 0.319804]), 217 were unmatched.

Human-span overlap was evaluable for 198/201 reports, three matches were
ambiguous. Mean character-overlap F1 was 0.234243 for selected units,
0.244085 for random spans and 0.119790 for first-sentence controls. Selected
minus random F1 was -0.009842 (95% project CI [-0.060881, 0.042598]) and
selected minus first was 0.114453 ([0.057640, 0.164212]). Alignment,
source grounding, and model-relative contribution are distinct from verified
software root-cause correctness. The paired intervals condition on fitted
out-of-fold predictions. All clarification requests use a fixed reproduction
question, no developer responses or real-world effectiveness were evaluated.
The first-unit control is shorter than selected evidence for 114/198 eligible
reports, annotations on insufficient reports do not establish support for a
specific category. See F-030 for the audit.
Recorded CPU inference latency summed to 8.870495 seconds, with a median of
22.116 ms per report. It excludes model fitting.

### F-030 — EGDA saved-output verification and matched coverage [Verified]

The [released aggregate saved-output audit](../../results/rq4_supplementary/egda_component_ablation_v1/inputs/core_egda_audit_summary.json)
uses the original 201 held-out annotated reports without refitting. Always
predicting yields 129/201 correct (accuracy 0.641791, macro-F1 0.643699).
Descending classification margin, with URL-ascending ties, accepts 133:
98 correct and 35 errors (risk 0.263158). The existing evidence-guided policy
accepts 133: 97 correct and 36 errors (risk 0.270677). EGDA minus margin risk
is +0.007519 (paired project-cluster 95% CI [-0.032807, 0.039631], 5,000
draws). The interval resamples projects and reweights the two fixed accepted
sets, coverage can differ between them within bootstrap draws. It is not
evidence of equivalence or an effect of an optimized threshold.

The always-sufficient reference is correct for 157/201 (0.781095). The EGDA
sufficiency classifier's accuracy is 0.791045, κ=0.190293, and confusion
matrix (human rows, prediction columns, 0 then 1) is `[[8, 36], [6, 151]]`,
insufficient recall is 8/44 (0.181818).

Using all 201 annotated reports and the predefined URL-ascending tie rule,
margin-only AURC is 0.201020 and EGDA AURC is 0.206073. AURC is mean risk
over all nonzero coverage points, the difference is descriptive and does not
replace the matched-coverage risk comparison. At each bootstrap draw, risks
are calculated separately for the two fixed accepted sets, so their coverage
can differ within a resample.

Selected spans have median 75 characters (Q1 47, Q3 133), original
title-newline-description inputs have median 412 (Q1 225, Q3 674). The
median selected proportion is 0.213592 (Q1 0.112385, Q3 0.379004). There
are 11 single-unit reports and 16 reports with a nonempty title and empty
cleaned description, 116 selections are in titles and 253 in descriptions.
Evidence-only construction retains the selected span and field separator,
not other report content. Prediction retention is 76/79, 126/129, 98/100,
and 60/61 for proportions ≤0.10, >0.10–0.25, >0.25–0.50 and >0.50–1.00,
respectively. These are descriptive strata.

Of 217 unmatched random-removal controls, 115 have no other same-field unit
and 102 have same-field alternatives outside the fixed length tolerance
`max(20 characters, 25% of selected length)`. Matched/unmatched reports have
median 11/4 total candidate units, 44/55 represented projects and class counts
48/47/57 versus 74/74/69 for concurrency/memory/semantic. The original
152-report matched contrast remains conditional on that cohort. The median
nearest same-field length gap is 6 characters for matched reports versus
64 for the 102 unmatched reports with same-field alternatives. Detailed
project- and class-level breakdowns remain in ignored local outputs and are
not part of the public verification bundle.

All 201 human evidence references are nonempty, 198 are uniquely locatable,
three ambiguous and none unlocatable. The eligible set includes 154
human-sufficient and 44 human-insufficient reports. Insufficient annotations
have no inferred category and require missing information, their spans do not
automatically support a predicted category. Among eligible sufficient reports,
the human category matches the model prediction for 115 and differs for 39.
Mean selected/random/first overlap F1 on those 154 is 0.216125/0.251439/0.111247.
Random spans have the same character budget as selected spans, first units
are shorter in 114/198 cases. These are human-reference overlap measures,
not independent proof of software causality.

The separate refit verification remains local and is excluded from the public
verification bundle. It documents the independently reproduced saved outputs
and their comparison boundaries.
Original sufficiency decision scores and probabilities were not saved.
Controller-specific clarification behavior and LLM performance are not part
of these findings.

### F-031 — RQ2 human-sufficiency oracle [Verified supplied run]

The versioned [oracle run](../../results/rq2/runs/rq2_sufficiency_oracle_v1/)
uses the saved 201-report, 47-project OOF subset. All five AURCs and all four
paired project-cluster comparisons were reproduced from the supplied source
script and outputs. The run uses 5,000 percentile project-cluster resamples,
seed 42, and URL-ascending tie-breaking. Human sufficiency is an exploratory
oracle unavailable at inference.

The AURCs for confidence, predicted sufficiency, confidence × predicted
sufficiency, human-sufficient then confidence, and confidence × human
sufficiency are 0.089718, 0.183121, 0.097833, 0.094653, and 0.092450.
The three AURC contrasts against confidence are +0.004934
([-0.017349, +0.021581]), +0.002731 ([-0.023000, +0.021137]), and +0.008115
([-0.011371, +0.025870]) for human-sufficient then confidence, confidence ×
human sufficiency, and confidence × predicted sufficiency, respectively.
Human-sufficient gate risk minus confidence top-157 risk is +0.025478
([-0.038097, +0.068066]). These intervals include zero. The oracle rankings
do not improve AURC over confidence.

The raw source input hash is
`d1aea03d7963fe7b4fd554383fbd1f0be8d46047f4a2c8ecace6f8c9ccf2cab6`.
After CRLF-to-LF normalization, its hash
`2f70ddd73386820c08ce0b86eed9c3385d20d80f6db19224723331a550a24a19`
matches the supplied manifest. The supplied result bytes were preserved.
The local Windows replay matched numerical output contents after line-ending
normalization. This run has separate provenance from F-007 and does not
replace its original bootstrap results.

### F-032 — EGDA component ablation [Verified exploratory saved-output analysis]

The [versioned run](../../results/rq4_supplementary/egda_component_ablation_v1/)
uses existing saved predictions and annotations for 201 reports across 47
projects. It does not refit a model or execute inference. At the fixed natural
thresholds, always-predict accepts 201/201 with risk 0.358209. Margin-only
accepts 145/201 with risk 0.268966. Sufficiency-only accepts 187/201 with
risk 0.358289. Evidence-contribution-only accepts 195/201 with risk 0.358974.
The combined margin-plus-sufficiency, margin-plus-evidence, and
sufficiency-plus-evidence policies accept 136, 142, and 181 reports with
risks 0.264706, 0.274648, and 0.359116. Complete EGDA accepts 133/201 with
97 correct, 36 errors, risk 0.270677, and accepted macro-F1 0.729075.

All three gates affect natural acceptance. Omitting margin, predicted
sufficiency, or evidence contribution adds 48, 9, or 3 accepted reports.
None is redundant at the natural operating point. Each matched-coverage
ranking selects 133 reports using gate pass first, original margin descending,
and URL ascending. Margin-only risk is 0.263158 versus EGDA risk 0.270677,
for a difference of -0.007519 (paired project-cluster 95% CI
[-0.039631, +0.032807]). The confidence interval does not establish an
improvement.

Replacing predicted sufficiency with human sufficiency accepts 119 reports,
with 95 correct, 24 errors, risk 0.201681, and accepted macro-F1 0.798308.
This oracle rejects all 44 human-insufficient cases at the natural operating
point, but is unavailable in deployment. At matched coverage, its risk
difference from EGDA is -0.030075 ([-0.060050, -0.001597]), with 14
non-oracle-gate-passing cases selected to reach 133. This is exploratory and
not an operational-policy estimate. Paired project-cluster intervals use
5,000 resamples with seed 42. The full tables, source hashes, validation
report, and public prediction export are in the run directory. The optional
annotation-excluding verification ZIP is excluded from Git by the existing
`*.zip` rule.

### F-033 — EGDA qualitative case review [Verified deterministic selection]

Four distinct reports were selected by recorded deterministic criteria from
the saved predictions and existing annotations. The cases include a correct
accepted prediction with maximum human-span overlap, a correct accepted
prediction with zero overlap and positive fixed-pair contribution, an
incorrect accepted prediction with high margin and positive contribution,
and a human-insufficient report clarified because its predicted-sufficiency
gate failed. The examples distinguish correctness, model-relative
contribution, human-reference overlap, and selective decisions. They are
purposive illustrations, not a representative sample or additional human
judgments. Case URLs, excerpts, offsets, and row-level annotation references
remain in ignored `local_only/egda_component_ablation_v1/` for team review.

### F-034 — EGDA human-sufficiency oracle versus margin ranking [Verified exploratory saved-output comparison]

The [versioned comparison](../../results/rq4_supplementary/egda_oracle_margin_comparison_v1/)
uses the existing 201 annotated reports across 47 projects. The natural
human-sufficiency oracle applies the fixed margin, human-sufficiency, and
source-verified positive fixed-pair contribution gates. It accepts 119/201
reports, with 95 correct, 24 errors, and risk 0.201681. Margin-only
top-119, ranked by original margin descending and URL ascending, has 90
correct, 29 errors, and risk 0.243697. Oracle-minus-margin risk difference
is -0.042017 (paired project-cluster 95% CI [-0.124798, +0.027851]).

At matched 133-report coverage, ranking oracle-gate-passing reports first,
then by original margin and URL, selects 101 correct and 32 incorrect
predictions, risk 0.240602. Margin-only top-133 has 98 correct, 35 errors,
and risk 0.263158. Oracle-ranked-minus-margin risk difference is -0.022556
(95% CI [-0.058538, +0.004935]). The oracle-first ranking adds 14 reports
that fail the natural oracle gates. Both intervals include zero. Each uses
5,000 paired project-cluster percentile resamples with seed 42. These are
exploratory comparisons, not evidence that human labels can improve a
deployable policy.

## 6. Evaluation Records and Review Materials

| Study | Findings | Main record |
|---|---|---|
| RQ1 — field construction and keyword sensitivity | F-003–F-006, F-014, F-019, F-024, F-028 | [RQ3 results](RQ3_RESULTS.md) |
| RQ2 — sufficiency and selective prediction | F-007–F-008, F-026 (context), F-031 (exploratory oracle) | [RQ2 results](RQ2_RESULTS.md) |
| RQ3 — supervised, LLM, and error analysis | F-009–F-011, F-017–F-021, F-023–F-027 | [RQ3 results](RQ3_RESULTS.md) |
| RQ4-A — information restoration | F-012, F-022 | [Integrated RQ4 results](RQ4_README.md) |
| RQ4-B — Evidence-Guided Diagnostic Agent | F-029–F-030, F-032–F-034 (exploratory) | [Detailed RQ4-B results](RQ4B_RESULTS.md) |
| Wrong-description generation feasibility | F-025 | [Aggregate closure record](../../results/review_samples/repair_v1/wrong_description_pilots/closure_summary.json) |
| Archived-report review and evaluation-cohort sensitivity | F-027 | [Contamination review](CONTAMINATION_RISKS.md) |

Completed source worksheets and detailed reviewer notes remain private, the
public analysis contains aggregate outputs and source hashes.

## 7. Key Findings for Manuscript

1. **RQ1 — Field importance and lexical sensitivity.** Removing titles
   reduced macro-F1 for SVM and MiniLM models. In the keyword-selected cohort,
   keyword-only features scored 0.7732 macro-F1, the repaired fixed-point
   deletion comparisons show sensitivity across supervised and LLM models,
   not proof of complete keyword independence or internal reasoning.
2. **RQ2 — Sufficiency and selective abstention.** The 201-report human
   sample showed a 0.153 observed insufficient-minus-sufficient error-rate
   difference (95% project CI [-0.022, 0.382]). Confidence × sufficiency did
   not improve AURC over confidence (difference -0.0081, 95% CI
   [-0.0255, 0.0106]). The interval includes zero. A separate exploratory
   human-sufficiency oracle analysis also found no AURC improvement over
   confidence, see F-031.
3. **RQ3 — Model comparison.** SetFit had the highest macro-F1 in the
   descriptive normal-condition table (0.7944, full view). Matched Qwen3
   three-shot minus zero-shot macro-F1 was -0.009647 (95% CI
   [-0.065967, +0.055266]), the interval spans zero. Across six matched
   deletion configurations, macro-F1 fell by 0.078255–0.156834.
4. **RQ4-A — Information restoration.** B3 minus B0 macro-F1 was +0.009812
   (95% CI [-0.036973, +0.049015]), ten random reveals ranged from 0.591361
   to 0.630819, and full restoration scored 0.627530 as a retrospective
   reference. The three-case evaluation-only sensitivity was +0.010099
   (95% CI [-0.037004, +0.049735]).
5. **RQ4-B — Evidence-Guided Diagnostic Agent (EGDA).** Across 369 reports,
   360 selected-evidence inputs retained the original prediction, full-input
   accuracy was 241/369 and evidence-only accuracy 236/369. Median evidence
   proportion was 21.36%. On 152 matched reports, selected-minus-random
   fixed-pair margin reduction was +0.276753 (95% CI [0.236511, 0.319804]).
   At 133/201 coverage, EGDA risk was 0.270677 versus 0.263158 for margin-only
   selection (difference +0.007519, 95% CI [-0.032807, +0.039631]). This does
   not establish improved selective performance. Human-span alignment does
   not verify software causality. Supplementary component ablations and a
   non-deployable human-sufficiency oracle are in F-032. Four purposively
   selected cases in F-033 illustrate the distinction among correctness,
   model-relative contribution, human evidence overlap, and selective action.
   F-034 compares the natural oracle with margin-only top-119 and compares
   oracle-first ranking with margin-only top-133. Both risk intervals include
   zero.
6. **Cross-cutting reviewer evidence.** Independent coding of sampled Qwen3
   errors showed 66% raw agreement (κ=0.548), both reviewers assigned
   insufficient evidence or category ambiguity to 21/50 reports. These are
   post-hoc descriptions of the sampled errors, not model reasoning.

## 8. Change log

| Date | Revision | Changes |
|---|---|---|
| 2026-12-03 | 1.0 | Initial register consolidates gold/fold checks, verified Qwen results and ZIP discrepancy, selection/placeholder findings, fixed-point repair, corrected structural policy and fresh hybrid results, RQ2 cross-check, candidate historical baseline source, frozen RQ4-A and pending RQ4-B. Distinguishes independently checked vs team-reported results. |
| 2026-12-03 | 1.1 | Preserved the supplied 1.0 findings. Upgraded F-005, F-008, F-010 and F-012 from reported or incomplete verification to the documented input/saved-artifact checks, recorded F-008 group intervals and full F-010 artifact links. Corrected F-006's statement that field ablations were unconfirmed by adding F-014 for the saved historical SVM table, other methods remain pending. Added the RQ4 primary anchor/context values and preserved its qualified interpretation. No experiments or RQ4 finalizer were run for this documentation update. |
| 2026-12-03 | 1.2 | Added F-015 and corrected F-002's previously pending review status after targeted local inspection of three fix-reference cases. Two cleaned descriptions contain solution-related prose, the third reference is hypothetical and in extracted stack text. Human adjudication, final-fix correspondence and filing-time provenance remain unverified. The accepted hybrid results and all frozen data remain unchanged. |
| 2026-12-03 | 1.3 | Recorded the decision to continue retrospective analyses using the unchanged archive and froze the three-URL exclusion list before examining sensitivity results. The primary cohorts and existing predictions remain unchanged, exclusion results are pending and cannot address training-time contamination. |
| 2026-12-03 | 1.4 | Verified that the netty raw issue body contains all five nonblank added lines of its archive-linked public patch after whitespace normalization. Stopped the raw-body historical reconstruction under the explicit patch stop criterion, no model was trained and the accepted cleaned-input hybrid remains unchanged. |
| 2026-12-03 | 1.5 | Added F-016 with the final v3 evaluation-only three-case exclusion. Documented v1 bootstrap reconciliation and v2's omitted group contrast without overwriting either preliminary output. Original cohorts and predictions remain authoritative, exclusions cannot eliminate possible training-time exposure. |
| 2026-12-03 | 1.6 | Accepted exclusion v3 as final for prior saved predictions. Added F-017 for the separately authorized cleaned-input random and grouped baseline adaptations and F-018 for matched SVM/MiniLM deletion runs and their new evaluation-only sensitivities. The raw-body reconstruction remains blocked, no historical source or frozen result was overwritten. |
| 2026-12-03 | 1.7 | Added F-019 for canonical hard field ablations and F-020 for the separate provenance-qualified temporal holdout, both with evaluation-only exclusion results. Froze review samples for the committed robustness probe and independent error coding, no generations or judgments are claimed. |
| 2026-12-03 | 1.8 | Normalized machine-specific source-path keys in 18 newly produced manifests to repository-relative paths. Recorded original and normalized manifest hashes in [manifest path normalization](../../results/sensitivity/manifest_path_normalization_v1.json), updated dependent manifest hashes, and preserved private originals locally. Scoped Git attributes preserve required checkout line endings for new artifacts and tracked inputs. Prediction data, metric values, recorded source hashes, frozen datasets and registered RQ4 inputs were not changed. |
| 2026-12-03 | 1.9 | Added F-021 for recovered matched SetFit predictions and paired three-case sensitivity, corrected the previous pending status without changing historical results. Recorded the source and dependency provenance qualification. |
| 2026-12-09 | 2.1 | Restored the historical RQ4 Netty patch-overlap finding as F-022 and shifted Qwen few-shot, Qwen deletion/title-only, and wrong-description closure to F-023–F-025. Applied the RQ4-B stop rule and marked RQ4 partially answered, documented recovered/missing shortcut-baseline artifacts. No model inference, retraining, or pilot generation was performed. |
| 2026-12-09 | 2.2 | Reframed manuscript-facing RQ4 documentation around the completed retrospective restoration evaluation, with its estimates, intervals, seed analysis, full-information reference, and exclusion sensitivity. Consolidated evaluation boundaries and presented the wrong-description pilots as a feasibility assessment. Numerical findings, registered artifacts, and historical provenance were not changed. |
| 2026-12-09 | 2.3 | Added F-026 and F-027 from the completed independent error-coding and archived-case reviews. Preserved original reviewer files and the unapproved third-pass proposal by hash, published only categorical aggregates, source-checked case summaries, and reproducible analysis. No model weights, inference, or local tokenizer dependencies were used. |
| 2026-12-09 | 2.4 | Reconciled the reported keyword-only and placeholder-only diagnostics with available source and saved outputs, clarified RQ3 input conditions and hybrid result lineage, separated comment coverage from field-level performance, expanded RQ2 agreement and selective-prediction metrics, and corrected the wrong-description feasibility gate. Independent reviewer distributions and the separate pending adjudication proposal remain unchanged. No model or annotation work was performed. |
| 2026-12-09 | 2.5 | Added F-028, a post-freeze CPU-only canonical-fold lexical diagnostic with saved predictions, metrics, prevalence and paired project-cluster intervals. Preserved historical reports and recorded the unknown original placeholder protocol, no frozen inputs or historical results were changed. |
| 2026-12-09 | 2.6 | Reconciled F-025 with the subsequently supplied five-row V1 sheet and archived V2 comparison. Recorded the sheet hash, matched fields and recorded timing while retaining the lack of independently verified runtime provenance, no new generation or review was performed. |
| 2026-12-09 | 2.7 | Added F-029 for a separately versioned CPU-only deterministic EGDA evaluation. Preserved RQ4-A inputs and results, froze a separate five-report pilot selection and prepared, but did not execute, the optional Qwen controller. |
| 2026-12-09 | 2.8 | Added F-030 for saved-output coverage, evidence, reference-alignment and random-control audits, recorded the separately authorized CPU fold-model refit and unavailable original sufficiency scores. Prepared targeted Qwen clarification without LLM execution or changes to F-029 outputs. |
| 2026-12-10 | 2.9 | Reconciled RQ4-A and RQ4-B across the research summaries, preserved F-013's earlier scope as historical provenance, added F-029/F-030 to manuscript findings, and removed obsolete pending-work references. No experiments or model inference were performed. |
| 2026-12-10 | 2.10 | Integrated EGDA architecture and results, verified margin-only AURC and latency, added an annotation-stripped public prediction export while keeping row-level annotation outputs ignored, and linked the run in the artifact index. Recomputed metrics from saved predictions and verified all 28 registered RQ4-A hashes, no model training or inference was performed. |
| 2026-12-11 | 2.11 | Added F-031 for the independently supplied RQ2 human-sufficiency oracle outputs and recorded the normalized input-hash check without rewriting the frozen source. Added F-032 and F-033 for saved-output EGDA component ablations and deterministic case selection. Preserved original results and local-only annotation details. No model fitting or inference was performed. |
| 2026-12-11 | 2.12 | Added F-034 for natural and matched-coverage EGDA oracle-versus-margin comparisons with paired project-cluster intervals. Updated publication links to use the public supplementary copies while retaining annotation, refit, and granular audit files as local-only. Preserved registered EGDA and RQ2 outputs. No model fitting or inference was performed. |

### Template for subsequent updates

```markdown
### F-0XX — Short descriptive title [Verified / Reported / Historical / Pending / Decision]
- Date and run ID:
- Source artifacts and hashes:
- Cohort, inputs, split, model and comparator:
- Metric, counts and uncertainty:
- Main interpretation:
- Limitations / alternative explanations:
- Impact on RQ and manuscript:
- Remaining verification:
```

Keep this file version-controlled. Update the relevant RQ results page and DATA_NOTES alongside substantive changes, add a change-log entry. Do not place raw session data, credentials, private chats or unreviewed source content in the register.
