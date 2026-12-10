"""Verify saved EGDA summaries and record supplementary sufficiency metrics."""

import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, cohen_kappa_score, confusion_matrix

from scripts.evaluate_egda import ROOT, digest


RUN = ROOT / "results/rq4b/deterministic_egda_v1"


def main():
    summary = json.loads((RUN / "summary.json").read_text())
    comparisons = pd.read_csv(RUN / "statistical_comparisons.csv")
    expected = [
        summary["evidence"]["selected_minus_random_drop"],
        summary["human_alignment"]["selected_minus_random_f1"],
        summary["human_alignment"]["selected_minus_first_f1"],
    ]
    for row, item in zip(comparisons.itertuples(index=False), expected, strict=True):
        if (row.n != item["n"] or row.projects != item["projects"] or
                any(abs(getattr(row, column) - item[key]) > 1e-14
                    for column, key in (("mean_difference", "mean"), ("ci_low", "ci_low"), ("ci_high", "ci_high"))) or
                row.bootstrap_draws != item["draws"] or row.seed != item["seed"]):
            raise ValueError(f"Comparison table mismatch: {row.comparison}")
    validation = json.loads((RUN / "validation.json").read_text())
    if validation["run_manifest_sha256"] != digest(RUN / "manifest.json"):
        raise ValueError("Validation points to a different run manifest")
    data = pd.read_csv(RUN / "predictions_and_counterfactuals.csv")
    annotated = data[data.annotated]
    if len(annotated) != 201 or annotated.human_sufficient.isna().any():
        raise ValueError("Invalid annotated cohort")
    truth = annotated.human_sufficient.astype(int)
    predicted = annotated.predicted_sufficient.astype(int)
    metrics = {
        "n": len(annotated),
        "interpretation": "Outer-project-held-out predicted sufficiency against human labels; not the separate RQ2 embedding model.",
        "accuracy": float(accuracy_score(truth, predicted)),
        "cohen_kappa": float(cohen_kappa_score(truth, predicted, labels=[0, 1])),
        "confusion_matrix_rows_human_columns_predicted_order_0_1": confusion_matrix(truth, predicted, labels=[0, 1]).tolist(),
        "class_metrics": classification_report(truth, predicted, labels=[0, 1], target_names=["insufficient", "sufficient"], output_dict=True, zero_division=0),
    }
    output = RUN / "sufficiency_metrics.json"
    with output.open("x", encoding="utf-8") as handle:
        json.dump(metrics, handle, indent=2)
        handle.write("\n")
    paths = [RUN / "manifest.json", RUN / "summary.json",
             RUN / "predictions_and_counterfactuals.csv", RUN / "statistical_comparisons.csv",
             RUN / "validation.json", output, Path(__file__).resolve()]
    hashes = {str(path.relative_to(ROOT)).replace("\\", "/"): digest(path) for path in paths}
    with (RUN / "supplementary_manifest.json").open("x", encoding="utf-8") as handle:
        json.dump({"purpose": "Saved-output statistical and validation supplement", "sha256": hashes}, handle, indent=2)
        handle.write("\n")
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
