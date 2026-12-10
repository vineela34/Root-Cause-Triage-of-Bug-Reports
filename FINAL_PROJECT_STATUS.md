# Final Project Evaluation

The [approved research questions](docs/final/FROZEN_RQS.md),
[findings register](docs/final/FINDINGS_REGISTER.md), and
[data notes](docs/final/DATA_NOTES.md) provide scope and provenance.

## Key Findings

- **RQ1 — Field importance:** Hard title removal reduced macro-F1 by 0.0712
  for the SVM (95% paired project-cluster CI [-0.103519, -0.031954]) and
  0.0649 for MiniLM plus logistic regression ([-0.116198, -0.023939]).
  These are conditional field-ablation effects, not unique-information
  decompositions. Qwen3 title-only macro-F1 was 0.7257 and is retained as
  supplementary evidence. Six matched deletion contrasts fell by
  0.0783–0.1568, with all paired intervals excluding zero. Keyword-only
  macro-F1 was 0.7732, placeholder presence/count scored 0.5583 versus
  0.2397 for training-fold majority. See [F-028](docs/final/FINDINGS_REGISTER.md#f-028--post-freeze-lexical-diagnostics-verified-new-run).
- **RQ2 — Sufficiency and selective abstention:** In the 201-report
  human-annotated sample, insufficient reports had a +0.153 observed
  root-cause error-rate difference from sufficient reports (95% project CI
  [-0.022, +0.382]). Confidence ranking had AURC 0.0897 versus 0.0978 for
  confidence × sufficiency. The confidence-minus-combined difference was
  -0.0081 (95% CI [-0.0255, +0.0106]). The intervals do not establish that
  the observed group-error difference is nonzero or that combined ranking
  improves on confidence. Human annotators agreed on 48/50 sufficiency labels
  (96%, κ=0.864499). The held-out sufficiency classifier had ROC-AUC 0.794,
  with insufficient-class recall 0.477 and average precision 0.558 at
  prevalence 0.219. Details and risk–coverage results are in
  [RQ2_RESULTS.md](docs/final/RQ2_RESULTS.md).
- **RQ3 — Model comparison:** The descriptive
  [performance and deletion tables](docs/final/RQ3_RESULTS.md) distinguish
  report/full views and supervised/LLM protocols. SetFit had the strongest
  normal-condition macro-F1 (0.7944, full view). Qwen3 deletion-minus-normal
  macro-F1 was -0.1568 for full view and -0.1375 for report view, with
  repository-standard paired project-cluster intervals excluding zero.
  Three-shot minus matched zero-shot was -0.0096
  (95% CI [-0.065967, +0.055266]). Three-shot input tokens were 2.021 times
  the matched zero-shot count and summed per-report latency was 51.78% higher
  on Tesla T4. The RQ3 report distinguishes model inputs and hybrid lineage.
- **RQ4 — Information restoration and evidence-guided diagnosis:**
  RQ4-A compared retrospective information-restoration conditions on 295
  reports across 58 projects. B3 matched 252 reports and used B0 for 43.
  B3−B0 macro-F1 was +0.009812 (95% CI [-0.036973, +0.049015]). Ten random
  reveals averaged 0.609321 macro-F1, and full restoration scored 0.627530.
  RQ4-B evaluated the deterministic Evidence-Guided Diagnostic Agent (EGDA)
  on 369 reports: all selected evidence was source-grounded, and the original
  prediction was retained for 360/369 evidence-only inputs (accuracy 236/369,
  macro-F1 0.6546 on full inputs).
  Median selected evidence was 21.36% of report text. On 152 matched reports,
  selected-minus-random fixed-pair margin reduction was +0.276753 (95% CI
  [0.236511, 0.319804]). Human-span F1 was 0.234243 for selected versus
  0.244085 for random spans. At 133/201 coverage, EGDA risk was 0.270677
  versus 0.263158 for margin-only selection. The risk difference was
  +0.007519 (95% CI [-0.032807, +0.039631]), not an established improvement.
  CPU inference totaled 8.870495 seconds across 369 reports, excluding model
  fitting. See [RQ4 results](docs/final/RQ4_README.md), [RQ4-B results](docs/final/RQ4B_RESULTS.md)
  and findings [F-029](docs/final/FINDINGS_REGISTER.md#f-029--evidence-guided-diagnostic-agent-egda-verified-new-run)–[F-030](docs/final/FINDINGS_REGISTER.md#f-030--egda-saved-output-verification-and-matched-coverage-verified).

## Experimental Scope

RQ4-A and RQ4-B are complementary empirical components, not interchangeable
measures: archived-information restoration, source grounding, classifier
counterfactual contribution, human evidence alignment and correct software
diagnosis have distinct interpretations. Archived report availability at
filing is unverified, and the evaluated dataset is keyword selected. Detailed
methods and limitations are in the [integrated RQ4 results](docs/final/RQ4_README.md).

The wrong-description pilot was a generation-feasibility assessment, not a
classification experiment. In V3, six of ten outputs failed the word-count
threshold. The four eligible outputs were pending review, so the predefined
eight-of-ten criterion was not met. A five-row V1 sheet records a 10.8555 s
median and zero retries and matches available frozen/V2 inputs, but lacks
independent runtime provenance. V2 approval is also undocumented. Full
methods and outcomes are preserved in [F-025](docs/final/FINDINGS_REGISTER.md#f-025--wrong-description-generation-feasibility-verified-pilot-outcomes)
and the [closure record](results/review_samples/repair_v1/wrong_description_pilots/closure_summary.json).

## Methodological Considerations

Archived report text is not verified as a filing-time snapshot. The
evaluation-only contamination exclusion changes evaluation membership but not
training-fold exposure. The reconstructed Netty patch-overlap evidence and its
limits are recorded in [F-022](docs/final/FINDINGS_REGISTER.md#f-022--rq4-netty-patch-overlap-reconstructed-inputs-provenance-qualified)
and [CONTAMINATION_RISKS.md](docs/final/CONTAMINATION_RISKS.md).

## Reproducibility Notes

The [RQ3 results](docs/final/RQ3_RESULTS.md),
[RQ4 artifact overview](docs/final/RQ4_README.md), and
[validation report](results/rq4/final/validation.json) link saved outputs and
registered hashes.

## Independent Human Review

Two reviewers coded 50 frozen Qwen3 report-only errors across 25 projects.
They agreed on 33/50 primary categories (66%, unweighted nominal Cohen's
κ=0.548). Insufficient evidence or root-cause ambiguity was assigned by both
reviewers to 21 reports. The separate 17-case machine-assisted proposal is
not an independent review or adjudication and remains pending team approval.
The [versioned aggregate analysis](results/review_samples/repair_v1/human_evaluation_analysis_v1/)
preserves separate reviewer results and source hashes, original sheets and
detailed reviewer notes remain private.

The prespecified three-case review found solution-related information in the
archived inputs, with the report/full views differing for gRPC-Java #6850.
Reviewers agreed on all four structured judgments in each case. The results
are presented with the existing [evaluation-cohort sensitivity](docs/final/CONTAMINATION_RISKS.md#exclusion-sensitivity),
filing-time availability is not established.

The frozen three-case inventory remains
[excluded_urls.csv](results/sensitivity/contamination_exclusion_v1/excluded_urls.csv).
