# Exploratory RQ4-B Component Ablation

This run uses the existing saved predictions and annotations only. It does not
fit models, rerun inference, or alter frozen results.

## Reproduction

Run `python scripts/egda_component_ablation.py` from the repository root in the
existing project environment. The script requires the saved EGDA prediction
outputs and the local, ignored `data/interim/sufficiency_labels.csv`. It refuses
to overwrite an existing run. To reproduce elsewhere, pass a new `--output-dir`
and `--private-output-dir`.

The public ZIP contains the script, public prediction export, released
aggregate EGDA metrics, aggregate output tables, and the integrated RQ2 oracle
outputs. It excludes human annotation
rows and the four row-level case analyses. Human-group results require access to
the annotation source whose relative path and SHA-256 are in the manifest.

## Manuscript-to-artifact map

| Result | Artifact |
|---|---|
| Natural component ablations and human-sufficiency oracle | `component_ablation.csv` |
| Matched-coverage policy comparison | `matched_coverage_133.csv` |
| Paired project-cluster risk intervals | `paired_project_bootstrap.csv` |
| Gate redundancy | `condition_redundancy.csv` |
| Oracle summary table | `human_sufficiency_oracle.csv` |
| Four qualitative cases | Local-only review file, pending team approval |
| Reproduction details and source provenance | `RUN_README.md` and `manifest.json` |

## Policy and matched-coverage definitions

The fixed model gates are: original classification margin at least 0.2,
predicted sufficient, and source-verified positive fixed-class-pair margin
contribution. The human-sufficiency oracle substitutes the held-out human label
for predicted sufficiency and is not deployable.

Natural operating points apply only each configuration's stated gates.
Matched-coverage comparisons select 133 of 201 reports per configuration,
ranking gate-passing reports first, then original classification margin
descending, then URL ascending. This ordering was fixed before interpreting
results and does not tune thresholds.

The risk intervals are paired project-cluster percentile intervals using
5,000 draws and seed 42. For each resample, both risks are computed on the
same sampled projects. Macro-F1 uses the three fixed root-cause labels and is
undefined if a policy accepts no reports.

## Interpretation and boundaries

These are exploratory, retrospective comparisons conditional on frozen
out-of-fold predictions. The oracle uses held-out human sufficiency labels.
Counterfactual contribution holds the original predicted and competitor
classes fixed. Neither source grounding nor a positive fixed-pair contribution
establishes software-cause correctness. The detailed four-case analysis
contains row-level annotations and remains under `local_only/`.

## Manuscript-to-artifact mapping

| Analysis | Artifact |
|---|---|
| Natural component operating points and human rejection rates | `component_ablation.csv` |
| Predefined matched-coverage comparison | `matched_coverage_133.csv` |
| Paired project-cluster risk contrasts | `paired_project_bootstrap.csv` |
| Gate necessity and redundancy | `condition_redundancy.csv` |
| Human-sufficiency oracle operating points | `human_sufficiency_oracle.csv` |
| Deterministic case-selection rules | `case_selection_criteria.json` |
| Full four-case review with annotation excerpts | local-only review file, not in the ZIP |
| RQ2 oracle AURC and bootstrap comparisons | `../rq2/runs/rq2_sufficiency_oracle_v1/` |
