# RQ4 — Information Restoration and Evidence-Guided Diagnosis

RQ4 comprises two complementary evaluations: **RQ4-A — Information
Restoration** and **RQ4-B — Evidence-Guided Diagnostic Agent (EGDA)**.
They address different parts of evidence-grounded root-cause diagnosis and
should not be interpreted as interchangeable measures.

## RQ4-A — Information Restoration

The retrospective study covers 295 reports across 58 projects using five
project-grouped folds. The B3 same-type, nearest-available-length unit
matched 252 reports and used the B0 no-reveal prediction for 43. B3 macro-F1
was 0.6079 versus 0.5981 for B0. The difference was +0.0098
(paired project-cluster 95% CI [-0.036973, +0.049015]). Ten random reveals
averaged 0.6093 macro-F1 (range 0.5914–0.6308), full restoration scored
0.6275 as a retrospective reference. The three-case evaluation-only
sensitivity was +0.0101 (95% CI [-0.037004, +0.049735]).

The interval spans zero and does not establish an average benefit under this
protocol. The complete design, condition table, results, provenance and
manuscript-ready synthesis are in the [final RQ4 evaluation](FINAL_RQ4_DECISION.md).

## RQ4-B — Evidence-Guided Diagnostic Agent (EGDA)

The evaluated deterministic EGDA combines root-cause classification,
sufficiency assessment, source-linked evidence attribution, fixed-pair
counterfactual verification and selective diagnosis. Across 369 reports,
source offsets were verified for all selected spans, 360/369 evidence-only
inputs retained the original prediction, and median selected evidence was
21.36% of report text. In 152 matched reports, selected-minus-random
fixed-pair margin reduction was +0.2768 (95% CI [0.236511, 0.319804]).

At 133/201 coverage, EGDA risk was 0.2707 versus 0.2632 for margin-only
selection. The difference (+0.0075, 95% CI [-0.032807, 0.039631]) does
not establish an improvement. Human-span overlap F1 was 0.234243 for
selected evidence and 0.2441 for random spans. Recorded CPU inference
totaled 8.8705 seconds, excluding fitting. The [RQ4-B results](RQ4B_RESULTS.md)
provide the architecture, full metrics, control eligibility, limitations and
saved-output provenance.

## Scope and reproducibility

RQ4-A uses candidate metadata from complete archived reports, filing-time
availability is not established, and derived code/stack units can overlap
description text. RQ4-B's random-control result is conditional on 152/369
eligible reports. Human evidence spans are contextual references, not
independent verification of software causality. Archived reports are not
verified filing-time snapshots. No performance from the optional
LLM-controlled configuration is included.

RQ4-A inputs and hashes are listed in the
[artifact register](../rq4/RQ4_ARTIFACT_REGISTER.md). The RQ4-B run, audit and
refit records are linked from the [artifact index](../../results/ARTIFACT_INDEX.csv).
The [source audit](RQ4_V2_SOURCE_AUDIT.md) and
[legacy inventory](RQ4_LEGACY_INVENTORY.md) retain historical RQ4-A details.
