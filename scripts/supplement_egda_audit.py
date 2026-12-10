"""Extend the saved EGDA audit with annotation and cross-field summaries."""

import json
from pathlib import Path

import pandas as pd

from scripts.evaluate_egda import ROOT, digest, load_inputs
from src.egda import units


RUN = ROOT / "results/rq4b/deterministic_egda_v1"
AUDIT = ROOT / "results/rq4b/deterministic_egda_audit_v1"


def main():
    output = AUDIT / "supplement.json"
    manifest_path = AUDIT / "supplementary_manifest.json"
    if output.exists() or manifest_path.exists():
        raise FileExistsError("Audit supplement already exists")
    data, human = load_inputs()
    predictions = pd.read_csv(RUN / "predictions_and_counterfactuals.csv")
    alignment = pd.read_csv(RUN / "human_alignment.csv")
    merged = alignment.merge(
        human[["url", "sufficient", "inferred_category"]], on="url", validate="one_to_one"
    ).merge(predictions[["url", "prediction"]], on="url", validate="one_to_one")
    groups = {}
    for sufficient in (0, 1):
        part = merged[(merged.sufficient == sufficient) & merged.status.eq("unique_whitespace_normalized")]
        groups[str(sufficient)] = {
            "n": len(part), "human_category_matches_prediction": int(part.inferred_category.eq(part.prediction).sum()),
            "human_category_differs_from_prediction": int(part.inferred_category.ne(part.prediction).sum()),
            "mean_metrics": {f"{control}_{metric}": float(part[f"{control}_{metric}"].mean())
                             for control in ("selected", "random", "first")
                             for metric in ("precision", "recall", "f1")},
        }
    joined = predictions.merge(data[["url", "title", "description_clean"]], on="url", validate="one_to_one")
    counts = {"no_same_field_other_field_units": 0, "no_same_field_no_other_field_units": 0,
              "length_mismatch_has_other_field_units": 0}
    for row in joined[joined.random_start.isna()].itertuples(index=False):
        spans = units({"title": row.title, "description_clean": row.description_clean})
        same = [span for span in spans if span.field == row.field and (span.start, span.end) != (row.start, row.end)]
        other = any(span.field != row.field for span in spans)
        if not same:
            key = "no_same_field_other_field_units" if other else "no_same_field_no_other_field_units"
            counts[key] += 1
        elif other:
            counts["length_mismatch_has_other_field_units"] += 1
    result = {"human_alignment_by_sufficiency": groups, "unmatched_cross_field_units": counts}
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    sources = [RUN / "predictions_and_counterfactuals.csv", RUN / "human_alignment.csv",
               AUDIT / "manifest.json", ROOT / "data/interim/sufficiency_labels.csv",
               ROOT / "data/processed/gold_v1.csv", ROOT / "src/egda.py", Path(__file__).resolve()]
    manifest_path.write_text(json.dumps({
        "source_sha256": {str(p.relative_to(ROOT)).replace("\\", "/"): digest(p) for p in sources},
        "supplement_sha256": digest(output),
    }, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
