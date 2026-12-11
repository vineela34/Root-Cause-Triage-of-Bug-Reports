"""Compare saved EGDA oracle selections with margin-only rankings."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.egda_component_ablation import (
    GOLD,
    HUMAN_ALIGNMENT,
    PUBLIC_PREDICTIONS,
    ROOT,
    metric_row,
    verify_registered_egda_artifacts,
)


ANNOTATIONS = Path("data/interim/sufficiency_labels.csv")
DEFAULT_OUTPUT = Path(
    "results/rq4_supplementary/egda_oracle_margin_comparison_v1"
)
COMPONENT_RUN = Path(
    "results/rq4_supplementary/egda_component_ablation_v1"
)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rank_by_margin(frame, count):
    ranked = frame.sort_values(
        ["margin", "url"], ascending=[False, True], kind="stable"
    )
    return frame["url"].isin(ranked.head(count)["url"]).to_numpy()


def rank_oracle_first(frame, oracle_pass, count):
    ranked = frame.assign(_oracle_pass=oracle_pass).sort_values(
        ["_oracle_pass", "margin", "url"],
        ascending=[False, False, True],
        kind="stable",
    )
    return frame["url"].isin(ranked.head(count)["url"]).to_numpy()


def paired_project_bootstrap(frame, comparisons, draws=5000, seed=42):
    projects = sorted(frame["project"].unique())
    groups = [
        np.flatnonzero(frame["project"].to_numpy() == project)
        for project in projects
    ]
    errors = frame["prediction"].ne(frame["truth"]).to_numpy()
    rng = np.random.default_rng(seed)
    samples = {name: [] for name in comparisons}
    invalid = {name: 0 for name in comparisons}

    for _ in range(draws):
        project_draw = rng.integers(0, len(projects), size=len(projects))
        indices = np.concatenate([groups[index] for index in project_draw])
        for name, (left, right) in comparisons.items():
            left_indices = indices[left[indices]]
            right_indices = indices[right[indices]]
            if not len(left_indices) or not len(right_indices):
                invalid[name] += 1
                continue
            left_risk = errors[left_indices].mean()
            right_risk = errors[right_indices].mean()
            samples[name].append(float(left_risk - right_risk))

    rows = []
    for name, (left, right) in comparisons.items():
        left_risk = float(errors[left].mean())
        right_risk = float(errors[right].mean())
        values = np.asarray(samples[name], dtype=float)
        low, high = np.quantile(values, [0.025, 0.975])
        rows.append({
            "comparison": name,
            "left_reports": int(left.sum()),
            "right_reports": int(right.sum()),
            "left_coverage": float(left.mean()),
            "right_coverage": float(right.mean()),
            "left_risk": left_risk,
            "right_risk": right_risk,
            "risk_difference": left_risk - right_risk,
            "ci95_low": float(low),
            "ci95_high": float(high),
            "projects": len(projects),
            "draws": draws,
            "usable_draws": len(values),
            "invalid_draws": invalid[name],
            "seed": seed,
            "method": (
                "paired percentile bootstrap resampling projects with replacement"
            ),
        })
    return pd.DataFrame(rows)


def load_annotated_predictions():
    verify_registered_egda_artifacts()
    public = pd.read_csv(ROOT / PUBLIC_PREDICTIONS, keep_default_na=False)
    annotations = pd.read_csv(
        ROOT / ANNOTATIONS, keep_default_na=False
    )
    gold = pd.read_csv(ROOT / GOLD, keep_default_na=False)
    alignment = pd.read_csv(
        ROOT / HUMAN_ALIGNMENT, keep_default_na=False
    )

    if len(public) != 369 or public["url"].duplicated().any():
        raise ValueError("Expected 369 unique public EGDA predictions")
    if len(annotations) != 201 or annotations["url"].duplicated().any():
        raise ValueError("Expected 201 unique human sufficiency annotations")

    checked = public.merge(
        gold[["url", "project", "root_cause"]],
        on="url",
        how="left",
        validate="one_to_one",
        suffixes=("", "_gold"),
    )
    if (
        len(checked) != 369
        or checked[["project_gold", "root_cause"]].isna().any().any()
        or not checked["project"].eq(checked["project_gold"]).all()
        or not checked["truth"].eq(checked["root_cause"]).all()
    ):
        raise ValueError("Saved EGDA predictions do not match frozen gold")

    frame = public.merge(
        annotations[["url", "sufficient"]],
        on="url",
        how="inner",
        validate="one_to_one",
    ).merge(
        alignment[["url", "selected_f1", "status"]],
        on="url",
        how="left",
        validate="one_to_one",
    ).merge(
        gold[["url", "title", "description_clean"]],
        on="url",
        how="left",
        validate="one_to_one",
    )
    if len(frame) != 201 or frame["project"].nunique() != 47:
        raise ValueError("Annotated comparison cohort differs from 201 reports / 47 projects")
    if not frame["sufficient"].isin([0, 1]).all():
        raise ValueError("Human sufficiency labels must be binary")

    source_verified = frame["source_verified"].map(
        {"True": True, "False": False, True: True, False: False}
    )
    if source_verified.isna().any():
        raise ValueError("Saved source-verification flags are malformed")
    frame["source_verified"] = source_verified
    frame["human_sufficient"] = pd.to_numeric(
        frame["sufficient"], errors="raise"
    ).eq(1)
    frame["margin"] = pd.to_numeric(frame["margin"], errors="raise")
    frame["margin_drop"] = pd.to_numeric(
        frame["margin_drop"], errors="coerce"
    )
    return frame, annotations


def run(output_dir):
    if output_dir.exists():
        raise FileExistsError(f"Refusing to overwrite run directory: {output_dir}")
    output_dir.mkdir(parents=True)

    frame, _ = load_annotated_predictions()
    oracle_pass = (
        frame["margin"].ge(0.2)
        & frame["human_sufficient"]
        & frame["source_verified"]
        & frame["margin_drop"].gt(0)
    ).to_numpy()
    if int(oracle_pass.sum()) != 119:
        raise ValueError("Natural human-sufficiency oracle must accept 119 reports")

    selections = {
        "natural_human_sufficiency_oracle": oracle_pass,
        "margin_only_top_119": rank_by_margin(frame, 119),
        "human_sufficiency_oracle_ranked_top_133": rank_oracle_first(
            frame, oracle_pass, 133
        ),
        "margin_only_top_133": rank_by_margin(frame, 133),
    }
    if any(int(mask.sum()) != int(name.rsplit("_", 1)[-1])
           for name, mask in selections.items()
           if name.startswith(("margin_only_top_", "human_sufficiency_oracle_ranked_top_"))):
        raise ValueError("A ranked selection did not match its requested coverage")

    metrics = pd.DataFrame([
        metric_row(frame, name, mask)
        for name, mask in selections.items()
    ])
    metrics.to_csv(output_dir / "oracle_margin_policy_metrics.csv", index=False)
    comparisons = {
        "natural_human_sufficiency_oracle_minus_margin_only_top_119": (
            selections["natural_human_sufficiency_oracle"],
            selections["margin_only_top_119"],
        ),
        "human_sufficiency_oracle_ranked_top_133_minus_margin_only_top_133": (
            selections["human_sufficiency_oracle_ranked_top_133"],
            selections["margin_only_top_133"],
        ),
    }
    bootstrap = paired_project_bootstrap(frame, comparisons, draws=5000, seed=42)
    bootstrap.to_csv(output_dir / "paired_project_bootstrap.csv", index=False)

    margin_119_oracle_fail = int(
        (~oracle_pass & selections["margin_only_top_119"]).sum()
    )
    oracle_133_gate_fail = int(
        (~oracle_pass & selections["human_sufficiency_oracle_ranked_top_133"]).sum()
    )
    (output_dir / "validation_report.json").write_text(
        json.dumps({
            "validation_status": "passed",
            "cohort_reports": len(frame),
            "projects": int(frame["project"].nunique()),
            "natural_oracle_accepts": int(oracle_pass.sum()),
            "margin_only_top_119_reports": int(selections["margin_only_top_119"].sum()),
            "oracle_ranked_top_133_reports": int(
                selections["human_sufficiency_oracle_ranked_top_133"].sum()
            ),
            "margin_only_top_133_reports": int(
                selections["margin_only_top_133"].sum()
            ),
            "margin_only_top_119_failing_oracle_gates": margin_119_oracle_fail,
            "oracle_ranked_top_133_failing_oracle_gates": oracle_133_gate_fail,
            "all_predictions_match_frozen_gold": True,
            "registered_egda_hashes_verified": True,
            "model_fit_or_inference_performed": False,
            "annotations_in_public_outputs": False,
            "bootstrap_draws": 5000,
            "bootstrap_seed": 42,
        }, indent=2) + "\n",
        encoding="utf-8",
    )

    run_readme = """# EGDA Oracle-versus-Margin Comparison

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
"""
    (output_dir / "README.md").write_text(run_readme, encoding="utf-8")
    public_copy = output_dir / "inputs"
    public_copy.mkdir()
    copied_predictions = public_copy / "public_predictions.csv"
    copied_predictions.write_bytes((ROOT / PUBLIC_PREDICTIONS).read_bytes())

    source_paths = [
        ROOT / PUBLIC_PREDICTIONS,
        ROOT / ANNOTATIONS,
        ROOT / GOLD,
        ROOT / HUMAN_ALIGNMENT,
        ROOT / "scripts/egda_component_ablation.py",
        ROOT / "scripts/egda_oracle_margin_comparison.py",
        ROOT / "tests/test_egda_component_ablation.py",
        ROOT / "tests/test_egda_oracle_margin_comparison.py",
    ]
    source_hashes = {
        str(path.relative_to(ROOT)).replace("\\", "/"): sha256(path)
        for path in source_paths
    }
    outputs = [
        output_dir / "oracle_margin_policy_metrics.csv",
        output_dir / "paired_project_bootstrap.csv",
        output_dir / "validation_report.json",
        output_dir / "README.md",
        copied_predictions,
    ]
    manifest = {
        "run_id": output_dir.name,
        "status": "verified exploratory saved-output comparison",
        "cohort": {"reports": len(frame), "projects": int(frame.project.nunique())},
        "estimands": {
            "natural_oracle": "margin >= 0.2 AND human sufficient AND source-verified positive fixed-pair contribution",
            "oracle_top_133": "oracle-gate-passing reports first, then original margin descending, then URL ascending",
            "margin_top_n": "original classification margin descending, then URL ascending",
            "risk": "incorrect accepted root-cause predictions divided by accepted reports",
            "risk_difference": "left selection risk minus right selection risk",
        },
        "bootstrap": {
            "method": "paired percentile project-cluster resampling with replacement",
            "projects": int(frame.project.nunique()),
            "draws": 5000,
            "seed": 42,
            "invalid_draws": int(bootstrap["invalid_draws"].sum()),
        },
        "selection_counts": {
            "margin_only_top_119_failing_oracle_gates": margin_119_oracle_fail,
            "oracle_ranked_top_133_failing_oracle_gates": oracle_133_gate_fail,
        },
        "source_sha256": source_hashes,
        "output_sha256": {
            str(path.relative_to(output_dir)).replace("\\", "/"): sha256(path)
            for path in outputs
        },
    }
    (output_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )

    bundle_path = output_dir / "egda_supplementary_verification_v2.zip"
    component_bundle = ROOT / COMPONENT_RUN / "supplementary_analysis_bundle_v1.zip"
    if not component_bundle.is_file():
        raise FileNotFoundError(f"Missing component-ablation bundle: {component_bundle}")
    with zipfile.ZipFile(bundle_path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(component_bundle, "prior_component_ablation_bundle_v1.zip")
        for path in outputs:
            archive.write(
                path,
                f"egda_oracle_margin_comparison_v1/{path.relative_to(output_dir)}",
            )
        archive.write(
            output_dir / "manifest.json",
            "egda_oracle_margin_comparison_v1/manifest.json",
        )
        archive.write(
            ROOT / "scripts/egda_component_ablation.py",
            "scripts/egda_component_ablation.py",
        )
        archive.write(
            ROOT / "scripts/egda_oracle_margin_comparison.py",
            "scripts/egda_oracle_margin_comparison.py",
        )
        archive.write(
            ROOT / "tests/test_egda_component_ablation.py",
            "tests/test_egda_component_ablation.py",
        )
        archive.write(
            ROOT / "tests/test_egda_oracle_margin_comparison.py",
            "tests/test_egda_oracle_margin_comparison.py",
        )
    (output_dir / "bundle_sha256.txt").write_text(
        f"{sha256(bundle_path)}  {bundle_path.name}\n", encoding="utf-8"
    )
    return metrics, bootstrap, bundle_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    metrics, bootstrap, bundle = run(ROOT / args.output_dir)
    print(metrics.to_string(index=False))
    print(bootstrap.to_string(index=False))
    print(f"Bundle: {bundle.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
