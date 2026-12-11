# EGDA Oracle-versus-Margin Comparison

This exploratory comparison reuses the saved EGDA predictions and existing
human sufficiency annotations. It performs no model fitting or inference.
The private annotation source is required to reproduce the oracle selections
and is deliberately excluded from the verification bundle.

## Comparisons

The natural human-sufficiency oracle applies all three fixed EGDA conditions:
classification margin at least 0.2, human-assessed sufficient information,
and source-verified positive fixed-pair counterfactual contribution. It
accepts 119 of 201 reports and is not deployable.

The first comparison matches that natural coverage with the top 119 reports
ranked by original classification margin descending and URL ascending. This
margin-only set is a ranking at the oracle's coverage, not an operating
threshold policy.

The second comparison ranks oracle-gate-passing reports first, then original
margin descending, then URL ascending, and takes the top 133. This ranking
includes reports that fail the oracle gates to match the evaluated EGDA
coverage. It is not the natural oracle policy. The comparator is the top 133
reports ranked by margin descending and URL ascending.

## Uncertainty and reproduction

Risk is incorrect accepted predictions divided by accepted reports. Paired
95% percentile intervals resample the same 47 projects with replacement for
both selections, using 5,000 replicates and seed 42. Inputs are checked
against the registered EGDA hashes and frozen gold. The bundle contains
annotation-stripped predictions and aggregate outputs, but not human
annotations. Reproduction requires the local annotation source matching the
SHA-256 recorded in `manifest.json`.

Run `python -m scripts.egda_oracle_margin_comparison` from the repository root
in the existing project environment. The script refuses to overwrite an
existing run directory. The verification ZIP is ready for review but is not
Git-tracked under the repository-wide `*.zip` ignore rule. Its SHA-256 is
recorded in `bundle_sha256.txt`.
