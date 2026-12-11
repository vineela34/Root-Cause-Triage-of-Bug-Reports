# Dataset and experiment notes

## Study Scope and Information Boundaries

The cumulative [findings register](FINDINGS_REGISTER.md) records empirical
results, methodological corrections, and provenance across all four RQs.

Gold v1: 369 unique URLs / 61 projects, 122 concurrency, 121 memory,
126 semantic. SHA256:
`5ae3365e515e22ceb986859cb84c65a2b1d376872bd11a804033eeebf505da8e`.
Canonical RQ3 folds SHA256:
`8b73d39e6d9125366db2a59656207d82e42fb32dd95641a7cba7ece5c62ff95c`.
These are the registered reference inputs, derived runs are stored separately.

### RQ3 input-condition definitions

- **Report-only:** title plus `description_clean`, comments and extracted
  code/stack text are not part of this text view.
- **Full-view:** the run-specific report representation with additional
  archived information. Qwen3 full-view includes screened `comments_model`,
  the hybrid uses formatted full-source text and separate code/stack flags.
  The term does not imply identical text, fields, or truncation across models.
- **Title-only:** title text alone, the Qwen3 result is supplementary RQ1
  evidence.
- **Historical placeholder-masked:** legacy replacement of matched keywords
  with visible `<KW>` markers. These outputs retain a marker channel and are
  not deletion robustness results.
- **Fixed-point deletion:** repeated application of the frozen keyword lexicon
  to the formatted input until no matches remain, replacing matches with
  spaces. These fresh, versioned normal/deletion pairs are distinct from the
  historical placeholder runs.

RQ2 annotated subset: 201 reports / 47 projects. RQ4 primary restoration
cohort: 295 reports / 58 projects with a separate fold map. Report-only text is
archived title + `description_clean`, not a verified filing-time snapshot.
Full view adds `comments_model` under existing leak screening and remains
retrospective. All archived report fields share this unverified filing-time
provenance limitation. Neither cleaning nor screening proves they are
leakage-free.

The reviewed Qwen3 handoff under
`results/rq3/runs/qwen3_8b_zeroshot_colab_v1/review/` has been matched by URL
to frozen gold, folds, and all four original prediction files. Both normal
conditions are verified at the record level. The original placeholder-masked
conditions are historical, not robustness evidence. One invalid prediction
in each report-only condition remains an error. The independent audit's
source ZIP hash differs from the original import's recorded ZIP hash, see
[integration provenance](../../results/rq3/runs/qwen3_8b_zeroshot_colab_v1/review/INTEGRATION_PROVENANCE.md).

Historical placeholder masking is preserved for provenance and is not
robustness evidence. Fixed-point deletion results use separate run IDs and do
not overwrite the placeholder runs. Deletion is a sensitivity analysis, not a
causal proof of model reasoning.

The versioned [Qwen3 fixed-point deletion run](../../results/rq3/runs/qwen3_8b_zeroshot_delete_v2_fixedpoint/)
has 369 full-view and 369 report-view predictions aligned with frozen URLs,
projects, labels, and folds. The independent audit checked frozen-input
hashes, input-function identity, text/chat hash replay, and absence of residual
selection-keyword matches and placeholders. The repository-standard paired
project intervals differ slightly from the independent audit's multinomial
resampling intervals, both implementations and endpoint differences are
preserved in the import audit. The original V1 normal and placeholder results
remain unchanged.

The separate [Qwen3 few-shot run](../../results/rq3/runs/qwen3_8b_fewshot_colab_v1/)
contains matched zero-shot and three-shot conditions, each with 369
predictions. Demonstrations were selected from training projects only, one per
class, with the three prespecified risk URLs excluded from demonstration
candidates. All 738 rows align to frozen identities, and both conditions have
identical target input hashes. Their macro-F1 values are 0.745975 and 0.736327,
the registered paired 95% project interval for the difference is
[-0.065967, +0.055266]. Raw demonstration text is excluded from the public
manifest, source and derivative hashes are recorded with the run.

The repair input builder uses repeated applications of the unchanged lexicon
until no matches remain, a single pass left residual matches in seven report
views. This fixed-point variant is distinct from the original one-pass
placeholder protocol.
The builder's `kw_present` and `kw_count` are original report-view diagnostic
values, not deletion-model inputs. The separate `report_delete_kw_present`,
`report_delete_kw_count`, `full_delete_kw_present`, and `full_delete_kw_count`
are computed from their respective transformed text and are zero in the
registered deletion inputs.
An existing private repair-input CSV created before these columns were added
is not deletion-experiment-ready.

The historical hybrid runners remain unchanged and do not implement deletion.
The new matched hybrid comparison formats the complete full-view source first,
using Qwen's field headers, then applies fixed-point deletion before TF-IDF.
Its exception, description-length, and selection-keyword features are derived
from each condition's text, keyword presence and counts are zero for deletion.
It holds frozen `has_code` (194 reports) and `has_stack` (135 reports) fixed
across conditions and retains comment-count metadata. The flags match the
nonempty extracted code/stack fields but those raw fields are not model inputs.
These covariates can retain information correlated with deleted keywords,
the experiment is keyword-deletion sensitivity **conditional on fixed
structural covariates**, not a keyword-free or causal test. Full-view text
uses the Qwen source format but does not claim Qwen's tokenizer or truncation
policy. The new normal control is not a replay of the historical hybrid.

Three raw descriptions match an existing fix-reference pattern, two matches
also occur in cleaned descriptions and one in extracted stack text. These are
potential contamination risks. Targeted local inspection found that the two
cleaned descriptions contain solution-related prose, one describes a fix as
made and the other proposes one. The extracted-stack match is hypothetical.
This does not prove that the proposals were final fixes, that gold labels
leaked, or that the text was added after filing. The minimal private
URL/field/matched-string list is `local_only/fix_reference_review_v1.csv`,
case-level computational findings are recorded in
[F-015](FINDINGS_REGISTER.md#f-015--targeted-fix-reference-review-verified-local-text-human-review-pending),
with the later two-reviewer assessment in
[F-027](FINDINGS_REGISTER.md#f-027--independent-review-of-three-archived-reports-source-and-patch-checked-filing-time-provenance-unverified).
The approved retrospective-input policy and frozen exclusion list are in
[CONTAMINATION_RISKS.md](CONTAMINATION_RISKS.md), primary descriptions and
cohorts are unchanged. The Netty raw description reproduces the nonblank added
lines of its archive-linked public patch after whitespace normalization. The
raw-body variant is therefore not included in the reported model analyses, the
two longer added lines were not found in its cleaned description or modeled
comments.

Separately, RQ4 v2 reconstructs Netty issue 440 in fold 3, with matching
candidate-unit hashes for the linked-patch additions in `code_text` and
`description_p1`. The missing per-condition input text and most selection IDs
mean B4/B1 are source-reconstructed rather than independently logged runtime
inputs. This qualification limits claims about exact runtime text, token
retention, prediction effects, or chronology. The 28 registered RQ4 inputs
remain unchanged, the full conditions and seed-level details are in
[F-022](FINDINGS_REGISTER.md#f-022--rq4-netty-patch-overlap-reconstructed-inputs-provenance-qualified)
and the [final evaluation](FINAL_RQ4_DECISION.md).

The Qwen deletion audit replays effective input-text and chat-message hashes,
it does not report tokenizer IDs.

Evaluation-only run [contamination_exclusion_v3](../../results/sensitivity/contamination_exclusion_v3/manifest.json)
removes the three prespecified cases from each applicable evaluation cohort,
not training sets. The [case review](CONTAMINATION_RISKS.md#exclusion-sensitivity)
reports class counts, original and reduced metrics, and project-cluster
intervals, the primary cohorts, RQ4 freeze and saved predictions are unchanged.
This sensitivity check does not establish that the remaining archive is clean.
The user accepted `contamination_exclusion_v3` as final for the previously
available predictions. New cleaned-baseline, SVM and MiniLM outputs have
separate versioned evaluation-only sensitivities in
[F-017](FINDINGS_REGISTER.md#f-017--cleaned-input-historical-baseline-adaptation-verified-new-runs-not-exact-replication)
and [F-018](FINDINGS_REGISTER.md#f-018--matched-report-only-svm-and-minilm-deletion-verified-new-runs-exploratory-cis).
The cleaned historical adaptation does not use raw issue bodies and is not an
exact reconstruction of the original dataset or protocol.
It requires the `nltk` package and its public `stopwords` corpus
(`python -m nltk.downloader stopwords`). Its manifest records the NLTK version
and English corpus digest, along with recovered source and frozen input hashes.
The [manifest normalization record](../../results/sensitivity/manifest_path_normalization_v1.json)
tracks a metadata-only conversion of machine-specific source keys to relative
paths and updated dependent manifest hashes. Private original manifests and
repair inputs remain excluded from Git, predictions and metrics are unchanged.
The two `hirsch_cleaned_*_smoke_v1` manifests record the pre-optimization
runner's source hash, the current runner is the later cached-stemming version
and therefore does not match that historical hash. The v2 smoke runs and full
runs record the current runner hash, and v1/v2 smoke predictions and selected
hyperparameters were checked identical. The scoped Git attributes preserve
the recorded line endings of the newly registered artifacts and their tracked
inputs, local-only dependencies still require byte-identical copies.
The earlier `rq3_hybrid_cleaned_view_v1_smoke` runs
used a superseded all-zero structural policy and are not full-run results.

The silver focused set (454 rows) is weak-labeled and two-class. Author
validation is not part of this release, so it is not headline gold-evaluation
evidence.

## 1. Dataset provenance and freeze

The extracted release contains 54,755 issues from 103 projects. Of these,
19,641 have `commitsDetails`, the stricter source benchmark cites 10,459
issues. The 369-report gold set contains 122 concurrency, 121 memory, and 126
semantic reports across 61 projects and 369 unique URLs.

The source training tables overlap completely with the gold labels and are
not independent silver data. The dataset was selected using keyword search
and manual examination, so keyword presence is a selection artifact rather
than an independent test target.

The frozen gold file is `data/processed/gold_v1.csv`:

```text
rows=369  columns=43
sha256_16=5ae3365e515e22ce
comments with a fix-revealing phrase masked: 143
empty descriptions kept: 21
bot authors kept: 5
exact/near/cross-label duplicates: 0/0/0
```

Raw `comments_clean` remains available for inspection, models use
`comments_model`. The frozen-file test passed.

## 2. RQ2 sufficiency and selective abstention

The supplied evaluator was added as `src/rq2_eval.py`. It uses frozen
`all-MiniLM-L6-v2` embeddings, project-grouped five-fold OOF evaluation, and
the paired project-cluster bootstrap described in the evaluator. The required
runtime dependency `sentence-transformers` was added to `requirements.txt`
and installed in the repository `.venv`.

The evaluator was syntax-checked successfully and run from the repository
root with:

```text
.venv\Scripts\python.exe src\rq2_eval.py
```

The completed human file passed structural validation: 201 unique URLs with
the required columns `url`, `sufficient`, `inferred_category`,
`evidence_span`, and `missing_info`. It contains 157 sufficient and 44
insufficient reports (sufficient rate 0.781). The sample is stratified by gold
root-cause class and spans 47 projects. It is not naturally representative.

The v3 protocol setup produced the following annotation templates:

```text
data/interim/sufficiency_sheet.csv
data/interim/pilot_overlap_template.csv
```

The generated sheets contain no root-cause labels. The completed master is
Human A, `pilot_A.csv` is the independent Human B overlap, `pilot_B.csv` is
GPT-6, and `pilot_C.csv` is Claude Haiku 5.5. All four sources aligned on the
same 50 URLs. These LLM comparisons are supplementary model agreement, not
inter-human reliability, and LLM labels remain separate from the human master.

Pilot agreement on 50 aligned reports:

```text
comparison                         agreement  Cohen kappa
Human A vs Human B                    0.960       0.864
Human A vs GPT-6                      0.860       0.636
Human A vs Claude Haiku 5.5            0.960       0.875
GPT-6 vs Claude Haiku 5.5              0.900       0.749
```

Human A and Human B matched on 48/50 sufficiency judgments. The LLM results
do not establish model accuracy or replace independent human labels. The
comparison outputs are `results/rq2_annotation_comparison/agreement_summary.csv`,
`confusion_matrices.csv`, and `disagreements.csv`, 11 reports had at least one
pairwise disagreement.

The completed RQ2 evaluation ran with five project-grouped folds, random state
42, title plus cleaned description, and the frozen `all-MiniLM-L6-v2` encoder:

```text
Gold reports: 369
Annotated/evaluated: 201
Evaluation projects: 47
Human sufficient-rate: 0.781
Root-cause macro-F1, all gold OOF: 0.761
Root-cause macro-F1, annotated subset: 0.756
Construct cross-check: 137/157 = 0.873 category matches among sufficient reports
Sufficient reports by gold class: memory=58, semantic=53, concurrency=46
Sufficiency classifier F1 at p>=0.5: 0.861
Sufficiency classifier ROC-AUC: 0.794
```

Selective prediction used the same 201 annotated held-out reports and the same
root-cause predictions:

```text
policy       AURC    error@90%  error@80%  error@70%
confidence   0.0897    0.215      0.199      0.156
sufficiency  0.1831    0.221      0.193      0.199
combined     0.0978    0.227      0.199      0.142
```

Observed paired project-bootstrap differences, baseline minus combined:

```text
baseline      metric  observed delta       95% bootstrap CI
confidence    AURC       -0.0081          [-0.0255, +0.0106]
confidence    err@80%   +0.0000          [-0.0357, +0.0292]
sufficiency   AURC       +0.0853          [+0.0444, +0.1187]
sufficiency   err@80%   -0.0062          [-0.0255, +0.0323]
```

The pilot does not support a claim that the combined ranking improves on
classifier confidence: its AURC is slightly worse and the interval includes
zero. It improves observed AURC over sufficiency-only, while the error@80%
comparison is inconclusive. The product remains a parameter-free ranking
heuristic, not a calibrated probability or novel algorithm. Sufficiency F1 and
ROC-AUC above were computed from the saved held-out `p_sufficient` scores, the
evaluator itself reports selective-ranking metrics and does not fit a calibrated
probability model.

The archived text is treated as title-and-description-only, not a verified
filing-time snapshot. These are grouped OOF results rather than an untouched
independent test set. Human sufficiency labels remain a judgment construct,
and the category cross-check is not proof that evidence spans establish the
diagnosis. Results were written to `results/rq2_oof.csv` and
`results/rq2_evaluation_subset.csv`.

## 3. Gold join and comment recovery

All 369 gold URLs joined to project issue JSON. Twenty-five fix dates
preceded issue creation dates and were retained as an audit note.

Comment recovery completed without request errors:

```text
issues requested: 369
fetch ok: 369
issues with any comment: 286
comments total: 1939
human comments before fix: 254/369 (69%)
```

Coverage was 254/369 using authored dates, 262/369 using commit dates, and
252/369 using closed dates. The authored-date coverage led to the static RQ4
decision. A leakage scan found 106 reports with at least one flagged pre-fix
comment, 143 comment values were masked in the frozen model field.

## 4. RQ1 final

The later [canonical hard-field comparison](FINDINGS_REGISTER.md#f-019--canonical-hard-field-ablations-verified-new-runs-exploratory-cis)
adds URL-keyed SVM and MiniLM predictions, paired project-cluster intervals,
and separate three-case evaluation-only sensitivities. The seven SVM hard
scores reproduce the earlier saved table. The MiniLM results are new.
The new comparison does not use length-matched filler. Full-view comments
remain retrospective and their filing-time availability is unverified.

The separate [creation-time holdout](FINDINGS_REGISTER.md#f-020--creation-time-retrospective-holdout-verified-new-run-provenance-qualified)
uses archived creation and linked-commit timestamps. It is not proof that the
archived text or human labels were available at the temporal cutoff.

### Frozen review samples

[repair_v1](../../results/review_samples/repair_v1/manifest.json) freezes
100 gold URLs stratified by class (33 concurrency, 33 memory, 34 semantic) and
50 sampled errors from the 93 Qwen report-normal errors, seed 42. The 50-error
subset has completed two-reviewer coding, the frozen source validation,
category distributions, agreement, and disagreements are documented in
[F-026](FINDINGS_REGISTER.md#f-026--independent-coding-of-sampled-qwen3-errors-pre-adjudication-reviewer-observations)
and the [versioned analysis](../../results/review_samples/repair_v1/human_evaluation_analysis_v1/).
The 100-URL robustness frame is a separate sample and is not included in the
error-coding results. No additional corruption or classification predictions
were generated. V1/V2/V3 wrong-description pilot records are documented in
[`wrong_description_pilots/closure_summary.json`](../../results/review_samples/repair_v1/wrong_description_pilots/closure_summary.json),
the V1 sheet matches the frozen sample and V2 comparison, while its recorded
timings lack independent execution logs. Raw text-bearing handoffs are not
included in the public run. Reviewer
categories are assigned from observable evidence. They do not establish the
model's internal reasoning or convert generated corruption into a verified
label.

Project-grouped five-fold results using title, cleaned description, and
leak-masked comments:

```text
setting                    mode    macro_f1
full                       -       0.689
loo_title                  hard    0.618
loi_title                  hard    0.619
loo_description_clean      hard    0.669
loi_description_clean      hard    0.533
loo_comments_model         hard    0.655
loi_comments_model         hard    0.441
loo_title                  length  0.629
loi_title                  length  0.639
loo_description_clean      length  0.682
loi_description_clean      length  0.544
loo_comments_model         length  0.641
loi_comments_model         length  0.457
full_keyword_masked        mask    0.667
```

The SVM's normal-to-historical-placeholder macro-F1 drop was 0.022. Original
standalone prediction and metric outputs were not recovered for the reported
keyword-only 0.773 or placeholder-only 0.569. The post-freeze
[F-028 diagnostic](FINDINGS_REGISTER.md#f-028--post-freeze-lexical-diagnostics-verified-new-run)
reproduced the recovered keyword-only feature definitions on the frozen
canonical folds (macro-F1 0.773189). Its original source uses `gold_369.csv`,
the corresponding URL-keyed title, raw description, project, and label fields
match `gold_v1.csv`, and its regenerated folds matched all 369 canonical
assignments in the current environment. The new placeholder-only configuration
uses the historical full-text masker and scores 0.558348. It does not verify
the missing original 0.569 protocol. The `full_keyword_masked` SVM result is
a different full-text condition, not either two-feature diagnostic.

Comment availability and field-level classification performance are separate
observations. Under the authored-date-before-fix cutoff, 254/369 reports had a
human comment (69%), 286/369 had any archived comment. These archive counts do
not establish filing-time availability. In the grouped hard-feature analysis,
removing comments yielded macro-F1 0.655 and using comments alone yielded
0.441, the corresponding length-matched results were 0.641 and 0.457. The
coverage percentage does not make the comment-only score a lower bound.

After fixing the InfoGain stopword bug, the top terms were:

```text
url, user, issue, fix, problem, using, thanks, version, code, use, like, case
```

These are report-vocabulary terms, not the C/M selection keywords.

## 5. RQ3 classical and hybrid

The detailed RQ3 report is [RQ3_RESULTS.md](RQ3_RESULTS.md). The four
saved OOF tables are organized under `results/rq3/tables/`, their schemas and
369-row contents are unchanged. SetFit canonical outputs and imported Qwen3
zero-shot, deletion, title-only, few-shot, and matched-control outputs are
present as separate versioned runs. Import validation checks saved records and
hashes. It does not rerun inference.

Grouped five-fold classical results:

```text
setting  method    macro-F1  concurrency  memory  semantic
normal   majority  0.240     0.000        0.296   0.423
normal   svm       0.689     0.656        0.723   0.689
normal   knn       0.555     0.593        0.643   0.429
normal   tree      0.595     0.543        0.682   0.561
masked   majority  0.240     0.000        0.296   0.423
masked   svm       0.667     0.622        0.667   0.712
masked   knn       0.545     0.574        0.613   0.447
masked   tree      0.587     0.511        0.564   0.686
```

Normal-to-masked drops were SVM 0.022, KNN 0.010, and tree 0.008.

The historical nested grouped-CV hybrid used word and character features,
structural features, and explicit keyword/exception features in normal mode:

```text
normal hybrid: macro-F1=0.770
  per-class: concurrency=0.774, memory=0.790, semantic=0.746
masked hybrid: macro-F1=0.700
  per-class: concurrency=0.655, memory=0.712, semantic=0.734
hybrid-normal vs plain-SVM McNemar exact p=0.0005
```

These archived values are historical normal and placeholder-masked results,
preserved in the [normal](../../results/rq3/tables/rq3_oof_hybrid_normal.csv)
and [placeholder](../../results/rq3/tables/rq3_oof_hybrid_masked.csv) tables.
The placeholder result remains above the majority baseline (0.240). The new
keyword-only result uses a different representation and is not a matched
hybrid comparator.

## 6. Silver: final design, per-LF validation, focused build

Silver is restricted to concurrency and memory, semantic remains gold-only.
The pool is the 19,641 benchmark-complete issue records. Only fix-side LFs
meeting 0.70 accuracy on gold are trusted.

Final context-anchored validation:

```text
lf                    coverage  accuracy_where_fires  fires
lf_commit_keywords    0.339     0.920                  125
lf_changed_paths      0.035     0.538                   13
lf_changed_methods    0.111     0.610                   41
lf_exception_type     0.125     0.543                   46
lf_report_keywords    0.455     0.702                  168
trusted fix LFs: lf_commit_keywords
```

The source-file/non-bug filter produced 486 rows before focus filtering:
244 concurrency and 242 memory. The focused build adds merge detection,
at most two referenced issues, at most 20 changed files, and the real-source
requirement. It removed 6,451 of 19,270 wild reports and produced:

```text
focused silver: 454 rows
concurrency: 212
memory: 242
near-duplicates removed against gold: 0
```

Both `silver_unfiltered.csv` and `silver_focused.csv` are preserved for the
before/after validation. The 40-row sheets
`review_unfiltered.csv` and `review_focused.csv` contain blank `my_label`
fields. Author labels are unavailable, so no precision result is reported.

## 7. Commit tangling sub-finding

Tangling is defined here as a merge commit, more than two referenced issue
numbers, or more than 20 changed files. The contrast is prominent:

```text
wild benchmark-complete pool: 17.3% tangled
gold:                         1.6% tangled
```

The gold check matched exactly 369 records using `(normalized URL, project)`
from `gold_joined.csv`. Two duplicate URLs were found, both duplicate commit
payloads were identical and the first deterministic record was retained.

Top wild project tangling rates were:

```text
mozilla/MozStumbler                  0.900
Netflix/Hystrix                      0.714
eclipse/kura                         0.662
apache/incubator-dolphinscheduler    0.624
apache/druid                         0.553
junit-team/junit4                    0.540
antlr/antlr4                         0.500
eclipse/deeplearning4j               0.493
oracle/graal                         0.480
hazelcast/hazelcast                  0.479
```

The before/after precision comparison requires author labels from the two
40-row sheets. It is single-annotator author validation, not two-coder
agreement.

## 8. Threats to validity

- The gold cohort was keyword selected, so its label distribution and lexical
  diagnostics may not represent a wild-pool population.
- Grouped-by-project cross-validation is the headline protocol, any random-CV
  controls are historical diagnostics and not primary evidence.
- Under the authored-date-before-fix cutoff, 254/369 reports had a human
  comment. This archive-coverage statistic is separate from field-ablation
  performance and does not establish filing-time availability.
- The silver labels are weak supervision from commit evidence, not
  independent ground truth.
- Tangled commits can mix concerns and transfer a misleading keyword across
  several issues, the focus filter is a practical mitigation, not a novel
  tangling detector.
- The structure-only probe reached 0.39 macro-F1 versus 0.29 random, but its
  signal was dominated by fix size and confounded with class-dependent
  sampling, so it was not adopted.
- LLM validation and author labels for the silver review sheets are
  unavailable, no LLM agreement or precision statistic is reported.

## 9. RQ2 diagnostic closure

The corrected audit instantiated the local `all-MiniLM-L6-v2` model and found
`max_seq_length=256` and tokenizer `model_max_length=256`. It reproduced the
title-plus-cleaned-description construction and found 53/369 truncated gold
reports and 30/201 truncated annotated reports. For annotated reports, the
status counts by human sufficiency were:

```text
sufficient=0: inside=42, outside=2
sufficient=1: inside=151, uncertain=3, partially_truncated=1, outside=2
```

All 157 sufficient reports had nonempty spans. Three sufficient reports had
supporting spans partially or wholly beyond the encoder window, and three
additional spans were conservatively marked uncertain because exact location
was ambiguous. Empty spans are tracked separately and are never counted as
inside. The corrected per-report audit is
`results/rq2_embedding_truncation_audit_corrected.csv`, the previous audit is
preserved unchanged.

The saved-OOF association, class-specific metrics, ranking results, and
uncertainty are reported in [RQ2_RESULTS.md](RQ2_RESULTS.md) and
`results/rq2_diagnostic_summary.csv`. The association is not causal.

## 10. Structural correction and RQ3 evaluations

The archived hybrid implementation used nonexistent
`description_has_stack`/`description_has_code` columns and therefore supplied
all-zero values for those intended features. Gold has nonconstant `has_stack`
and `has_code` fields corresponding to extracted stack and code from the
archived description, not from `description_clean`. A separate
`rq3_hybrid_structural_corrected_v1` runner was evaluated and saved under
`results/rq3/tables/` without changing archived RQ3 files. Its five-fold
outer/four-fold inner grouped comparison, seed 42, yielded macro-F1 0.767437
normal and 0.703271 with the historical placeholder transform. The saved
[feature comparison](../../results/rq3/tables/rq3_structural_feature_comparison.csv)
contrasts zeroed versus populated structural columns:
normal 0.769849 versus 0.767437, and placeholder-masked 0.700329 versus
0.703271. Its manifest cautions that this comparison does not establish exact
equivalence to the archived 0.770 run.

The fresh `rq3_hybrid_fixed_structural_v2` normal/deletion pair is a third,
separate configuration: macro-F1 0.757513/0.644323, with frozen
`has_code`/`has_stack` flags held fixed. This is the matched hybrid
fixed-point sensitivity reported in [RQ3_RESULTS.md](RQ3_RESULTS.md), not a
replay of either historical hybrid.

SetFit canonical and imported Qwen3 zero-shot, deletion, title-only, and
few-shot artifacts are present in repository outputs. ECCR is outside the
evaluated method set summarized here.

The fresh matched SetFit normal and deletion predictions in
[`setfit_delete_full_001`](../../results/rq3/runs/setfit_delete_full_001/manifest.json)
match the manifest hashes and frozen URLs, labels, projects and folds. Replayed
input text hashes agree with the manifest, and deletion has zero residual
selection-keyword matches or placeholders. The normal/deletion macro-F1 values
are 0.794423/0.716168, the paired difference is -0.078255 (95% project CI
[-0.121584, -0.037150]). The 366-report evaluation-only sensitivity is
-0.084413 ([-0.127438, -0.046451]), training exposure remains possible.
See [F-021](FINDINGS_REGISTER.md#f-021--matched-setfit-deletion-verified-saved-predictions-provenance-qualified)
for runtime provenance limitations and [RQ3 results](RQ3_RESULTS.md) for
per-class metrics and confusion matrices. Earlier canonical normal and
placeholder runs are preserved separately.

## 11. RQ4 — Cohort, Design, and Findings

The frozen master dataset is `data/processed/gold_v1.csv`: 369 labeled bug
reports across concurrency, memory, and semantic root-cause classes. Not every
report is eligible for every analysis.

The original RQ4 v1 feasibility screen identified 311 reports across 59
projects under the original unit criteria. It included candidate
`comments_model` units and is a preliminary feasibility screen, not the
primary RQ4 evaluation. The audited v2 evaluation uses 295 reports across 58
projects after excluding `comments_model` and recomputing eligibility over
description, code, and stack units. This is the same frozen master dataset,
not a newly sampled or independent dataset.

The archived `description_clean` text is not verified as the exact
filing-time snapshot and may have been edited after filing. `comments_model`
is excluded from primary RQ4 because a cutoff before fix authorship or closure
does not establish that a comment was available at filing. This RQ4 exclusion does not mean comments are absent from every other RQ.
RQ1's full-field setting uses title, cleaned description, and leak-masked
comments, RQ2 uses title and cleaned description. RQ3 includes distinct
report-only, full-view, and supplementary title-only inputs, as well as
historical placeholder and fixed-point deletion conditions, constructions
vary by model and are specified in [RQ3_RESULTS.md](RQ3_RESULTS.md).

RQ4 candidate units are description paragraphs plus `code_text` and
`stack_text`, which are derived from original descriptions rather than
independent new sources. Some excerpts overlap with description text, and
exact source offsets are not always reconstructible. Containment/overlap flags
do not prove independent diagnostic evidence.

The v2 selectors do not use held-out unit text, embeddings, labels, errors, or
margins to choose a unit. However, unit existence, source type, position/count,
and character length are extracted retrospectively from the complete archived
report. This is metadata-visible synthetic information restoration, not a
deployable real-time acquisition policy or a tested clarification agent.
Evaluation uses five project-grouped folds on the 295-report RQ4 cohort. This
fold mapping is not the canonical 369-report RQ3 fold mapping.

Across 295 reports and 58 projects, the five-fold project-grouped evaluation
estimated B3 minus B0 macro-F1 at +0.009812 (paired project-cluster 95% CI
[-0.036973, +0.049015]). B3 matched 252 description units and used B0 for 43
reports. The ten-seed B1 mean was 0.609321 (range 0.591361–0.630819), and
full restoration reached 0.627530 as a retrospective reference. In the
three-case evaluation-only sensitivity, B3 minus B0 was +0.010099 (95% CI
[-0.037004, +0.049735]). See the [source audit](RQ4_V2_SOURCE_AUDIT.md),
[artifact register](../rq4/RQ4_ARTIFACT_REGISTER.md),
[final evaluation](FINAL_RQ4_DECISION.md), and
[validation output](../../results/rq4/final/validation.json).

## 12. Human review of classifier errors and archived cases

The completed reviewer files were validated against the original blank
worksheets, the frozen 50-error sample, `gold_v1.csv`, and the saved Qwen3 V1
report-normal predictions. All 50 unique reports are errors across 25
projects, source text, project, gold category, prediction, status, and raw
output were preserved. One invalid output remains counted as an error. Both
completed case worksheets match the prepared source fields, and all six
report/full input-text hashes match the corresponding saved V1 predictions.

Reviewer-specific counts, nominal agreement statistics, the 6×6 matrix, and
the 17-record disagreement inventory are generated by the
[versioned analysis script](../../results/review_samples/repair_v1/human_evaluation_analysis_v1/analyze_human_review.py).
The analysis treats the separate Reviewer A and B worksheets as independent
observations under the supplied protocol, the files alone do not establish
whether the reviewers remained masked from one another.
The [source hash ledger](../../results/review_samples/repair_v1/human_evaluation_analysis_v1/source_hash_ledger.json)
records the five supplied source-file hashes and validation references. Raw
report text and detailed reviewer notes remain under the ignored
`local_only/` directory, only categorical disagreements and aggregate case
summaries are published. The supplied `CSI5187_Human_Review_Results.md` prior
summary was not present in the Results directory, so all reported statistics
were recomputed directly from the source worksheets.

The separate 17-record third-pass file is a machine-assisted proposal, not an
independent reviewer or approved adjudication. Its three adjudication fields
remain blank and every student-review status remains “Pending team approval.”
It was not used to calculate the reviewer distributions, agreement, or
disagreement inventory.

## 13. RQ4-B — Evidence-Guided Diagnostic Agent (EGDA)

The deterministic EGDA uses the frozen 369-report dataset and canonical
project-held-out folds, with title and cleaned description as input. Each
fold fits the root-cause classifier on training projects, a separate
sufficiency classifier uses only training-project human annotations.
Held-out labels and annotations are evaluation references. The full
architecture and results are in [RQ4B_RESULTS.md](RQ4B_RESULTS.md).

Selected evidence was source-grounded in 369/369 reports and retained the
original prediction in 360/369 evidence-only inputs. On 152 matched reports,
selected-minus-random reduction in the fixed original predicted-versus-
competing-class margin was +0.276753 (95% CI [0.236511, 0.319804]). At
133/201 coverage, EGDA risk was 0.270677 versus 0.263158 for margin-only
selection, the difference (+0.007519, 95% CI [-0.032807, 0.039631]) does
not establish improved selective performance.

The random-control contrast applies only to its 152 eligible reports, 217
were unmatched. Human evidence spans are contextual references, including
for the 44 insufficient annotations, and are not independent verification of
software causality. Archived reports are not verified filing-time snapshots.
Source grounding, model-relative contribution, human-span alignment and
correct root-cause diagnosis are distinct outcomes. The run, audit and refit
records are linked from the [artifact index](../../results/ARTIFACT_INDEX.csv)
and documented in [F-029](FINDINGS_REGISTER.md#f-029--evidence-guided-diagnostic-agent-egda-verified-new-run)–[F-030](FINDINGS_REGISTER.md#f-030--egda-saved-output-verification-and-matched-coverage-verified).

## 14. Supplementary exploratory analyses

The [RQ2 human-sufficiency oracle run](../../results/rq2/runs/rq2_sufficiency_oracle_v1/)
uses the saved 201-report, 47-project diagnostic subset. The raw CRLF
SHA-256 of `results/rq2_diagnostic_subset.csv` is
`d1aea03d7963fe7b4fd554383fbd1f0be8d46047f4a2c8ecace6f8c9ccf2cab6`.
After CRLF-to-LF normalization, its hash is
`2f70ddd73386820c08ce0b86eed9c3385d20d80f6db19224723331a550a24a19`,
matching the supplied manifest. The frozen input was not rewritten. The
supplied numerical outputs are preserved exactly. A local replay matched
their contents after line-ending normalization because local Windows text
writers emitted CRLF. This run uses 5,000 project-cluster bootstrap draws
with seed 42 and URL-ascending tie-breaking. Human sufficiency is an
exploratory oracle unavailable at inference. The original RQ2 results and
their bootstrap provenance remain separate.

The [EGDA component-ablation run](../../results/rq4_supplementary/egda_component_ablation_v1/)
is a saved-output-only analysis of the existing 201 annotated reports. It
preserves the 0.2 margin threshold and the saved predicted-sufficiency and
fixed-pair evidence-contribution gates. It does not refit models or execute
inference. Matched-coverage risk intervals use 5,000 paired project-cluster
bootstrap draws with seed 42. The held-out human-sufficiency substitution is
an oracle analysis. Four row-level case reviews, including annotation text,
remain under ignored `local_only/`.

The original EGDA run files under `results/rq4b/` are excluded by the current
`.gitignore` rule and are not present in the remote `main` tree. The
supplementary run provides an annotation-stripped prediction export,
approved aggregate metrics, reproducible analysis code, hashes, and an
independent-verification ZIP outside that ignored directory. The existing
repository-wide `*.zip` rule currently excludes the bundle from Git. The
private annotation source remains local and is not included in the ZIP.

The separate [EGDA oracle-versus-margin run](../../results/rq4_supplementary/egda_oracle_margin_comparison_v1/)
uses the natural human-sufficiency gate at 119 reports and two predefined
margin rankings. The top-133 oracle-first ranking adds 14 reports that fail
the natural oracle gates to match EGDA coverage. Paired project-cluster
intervals use 5,000 resamples with seed 42. The annotation source is recorded
by hash but remains private and is excluded from the verification ZIP.

## Repository validation caveats

The legacy archived raw-tree test imports a pretrained `artifact_detection.joblib`
model that is intentionally absent from the repository because of its size.
Current RQ analyses do not depend on it. The original RQ4 V2 audit note remains
unchanged. Its registered SHA-256 is
`7a3190b81580026b36a4fa2470407799cac85c585dd8ccc4e40adf0fd1bdeb9d`, while
the tracked file hashes to
`b50779a9942f589617163809579a74ae9942f49b10b139ee1610fa55b868e5f4`.
line-ending normalization does not reconcile the mismatch. The audit file and
registered hash are preserved as-is.
