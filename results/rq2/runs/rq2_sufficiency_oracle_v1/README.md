# RQ2 Human-Sufficiency Oracle

This supplementary analysis is exploratory and post hoc. It uses saved
out-of-fold predictions for 201 reports from 47 projects. Human sufficiency
is used as an oracle unavailable at inference, not as a deployable policy.
The analysis did not fit models or tune thresholds.

## Input and reproduction

The source is `results/rq2_diagnostic_subset.csv`. Its raw CRLF file hash is
`d1aea03d7963fe7b4fd554383fbd1f0be8d46047f4a2c8ecace6f8c9ccf2cab6`.
After normalizing CRLF to LF, its SHA-256 is
`2f70ddd73386820c08ce0b86eed9c3385d20d80f6db19224723331a550a24a19`,
matching the supplied run manifest. The frozen source was not rewritten.

The original oracle script is included. From the repository root, run:

```text
python results/rq2/runs/rq2_sufficiency_oracle_v1/rq2_sufficiency_oracle.py
```

The supplied numerical outputs are preserved byte-for-byte. A replay in the
local Windows environment reproduced all numerical contents after line-ending
normalization. Its text writers emitted CRLF, while the supplied files use LF.
See `integration_validation.json` for source and output hashes and the exact
replay check.

## AURC results

Risk is cumulative root-cause error among reports retained by each ranking.
Each ranking uses URL-ascending tie-breaking.

| Ranking | Oracle | AURC |
|---|---:|---:|
| Confidence | No | 0.089718 |
| Predicted sufficiency | No | 0.183121 |
| Confidence × predicted sufficiency | No | 0.097833 |
| Human sufficient, then confidence | Yes | 0.094653 |
| Confidence × human sufficiency | Yes | 0.092450 |

## Paired project-cluster comparisons

Intervals use 5,000 percentile project-cluster bootstrap replicates with seed
42. Positive differences indicate higher AURC or risk for the first policy.

| Contrast | Difference | 95% CI |
|---|---:|---:|
| Human-sufficient then confidence minus confidence AURC | +0.004934 | [-0.017349, +0.021581] |
| Confidence × human sufficiency minus confidence AURC | +0.002731 | [-0.023000, +0.021137] |
| Confidence × predicted sufficiency minus confidence AURC | +0.008115 | [-0.011371, +0.025870] |
| Human-sufficient gate risk minus confidence top-157 risk | +0.025478 | [-0.038097, +0.068066] |

The human-sufficient gate accepts 157 reports and has risk 0.210191. Confidence
at the same coverage has risk 0.184713. Human sufficiency has ROC-AUC 0.571160
for root-cause correctness. The human oracle does not improve the confidence
ranking in these estimates, and the intervals include zero.

Human-sufficiency discrimination is separate from predictive sufficiency:
confidence ROC-AUC is 0.679502 and model-predicted-sufficiency ROC-AUC is
0.794007 for human sufficiency. There were 49 root-cause errors overall and 16
among the 44 human-insufficient reports.

## Provenance distinction

The original RQ2 evaluation and its earlier bootstrap remain unchanged in
`docs/final/RQ2_RESULTS.md` and the original evaluation artifacts. This oracle
run has its own script, bootstrap protocol, outputs, and provenance. Its
confidence-minus-combined comparison is not substituted for the original
bootstrap result.
