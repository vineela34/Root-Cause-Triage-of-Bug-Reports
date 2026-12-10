"""Reproduce the five EGDA fold models and serialize them for the pilot."""

import json
import platform
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn

from scripts.evaluate_egda import ROOT, digest, fit_models, load_inputs
from src.egda import diagnose, report_text


ORIGINAL = ROOT / "results/rq4b/deterministic_egda_v1"
PUBLIC = ROOT / "results/rq4b/egda_refit_v1"
PRIVATE = ROOT / "local_only/rq4b_egda_refit_v1"
RTOL = 1e-10
ATOL = 1e-10


def main():
    if PUBLIC.exists() or PRIVATE.exists():
        raise FileExistsError("Refit run or private model directory already exists")
    original_manifest = json.loads((ORIGINAL / "manifest.json").read_text())
    for path, expected in original_manifest["input_sha256"].items():
        if digest(ROOT / path) != expected:
            raise ValueError(f"Original input hash mismatch: {path}")
    for name, expected in original_manifest["output_sha256"].items():
        if digest(ORIGINAL / name) != expected:
            raise ValueError(f"Original output hash mismatch: {name}")
    versions = {"python": platform.python_version(), "numpy": np.__version__,
                "pandas": pd.__version__, "scikit_learn": sklearn.__version__}
    if versions != original_manifest["versions"]:
        raise ValueError("Current runtime versions differ from the original run")
    data, human = load_inputs()
    saved = pd.read_csv(ORIGINAL / "predictions_and_counterfactuals.csv").set_index("url")
    PRIVATE.mkdir(parents=True)
    rows, differences, model_hashes, fold_training = [], [], {}, []
    numeric_columns = ("margin", "attribution", "margin_drop", "random_margin_drop",
                       "score_concurrency", "score_memory", "score_semantic")
    max_diffs = {key: 0.0 for key in numeric_columns}
    for fold in range(1, 6):
        classifier, sufficiency, train_n, annotation_n = fit_models(data, human, fold)
        path = PRIVATE / f"fold_{fold}.joblib"
        joblib.dump({"classifier": classifier, "sufficiency": sufficiency}, path, compress=3)
        model_hashes[path.name] = digest(path)
        loaded = joblib.load(path)
        classifier, sufficiency = loaded["classifier"], loaded["sufficiency"]
        fold_training.append({"fold": fold, "training_reports": train_n, "training_annotations": annotation_n})
        for row in data[data.fold_id == fold].itertuples(index=False):
            report = {"title": row.title, "description_clean": row.description_clean}
            result = diagnose(classifier, sufficiency, report, row.url)
            pred, span, control = result["prediction"], result["selected"], result["control"]
            if span is None:
                raise ValueError("Original evaluation requires a selected evidence span")
            model_text = [report_text(report)]
            suff_score = float(sufficiency.decision_function(model_text)[0])
            classes = list(sufficiency.named_steps["clf"].classes_)
            suff_probability = float(sufficiency.predict_proba(model_text)[0, classes.index(1)])
            current = {
                "url": row.url, "project": row.project, "fold": fold,
                "prediction": pred["label"], "competitor": pred["competitor"],
                "margin": pred["margin"], **{f"score_{k}": v for k, v in pred["scores"].items()},
                "predicted_sufficient": result["sufficient"], "sufficiency_decision_score": suff_score,
                "sufficiency_probability": suff_probability, "decision": result["decision"]["action"],
                "field": span.field, "start": span.start, "end": span.end,
                "attribution": result["attribution"], "margin_drop": result["margin_drop"],
                "random_margin_drop": result["control_drop"],
                "removed_prediction": result["removed_prediction"],
                "retained_prediction": result["retained_prediction"],
                "random_field": control.field if control else None,
                "random_start": control.start if control else None,
                "random_end": control.end if control else None,
            }
            old = saved.loc[row.url]
            failures = []
            for key in ("prediction", "competitor", "predicted_sufficient", "decision", "field",
                        "start", "end", "removed_prediction", "retained_prediction",
                        "random_field", "random_start", "random_end"):
                new_value, old_value = current[key], old[key]
                if pd.isna(new_value) and pd.isna(old_value):
                    continue
                if new_value != old_value:
                    failures.append(key)
            for key in numeric_columns:
                new_value, old_value = current[key], old[key]
                if pd.isna(new_value) and pd.isna(old_value):
                    continue
                if pd.isna(new_value) or pd.isna(old_value):
                    failures.append(key)
                    continue
                diff = abs(float(new_value) - float(old_value))
                max_diffs[key] = max(max_diffs[key], diff)
                if not np.isclose(new_value, old_value, rtol=RTOL, atol=ATOL):
                    failures.append(key)
            if failures:
                differences.append({"url": row.url, "fold": fold, "fields": failures})
            rows.append(current)
    frame = pd.DataFrame(rows)
    if len(frame) != 369 or not frame.url.is_unique or set(frame.url) != set(saved.index):
        raise ValueError("Refit output membership mismatch")
    PUBLIC.mkdir(parents=True)
    frame.to_csv(PUBLIC / "refit_predictions.csv", index=False)
    (PUBLIC / "discrepancies.json").write_text(json.dumps(differences, indent=2) + "\n", encoding="utf-8")
    summary = {
        "reports": len(frame), "folds": 5, "reports_with_discrepancies": len(differences),
        "maximum_absolute_differences": max_diffs, "rtol": RTOL, "atol": ATOL,
        "original_sufficiency_scores_available": False,
        "sufficiency_score_note": "Original run saved hard predictions only; refit decision scores and probabilities are recorded but cannot be compared to unavailable original scores.",
        "identical_instances": "Serialized refit pipelines are shared by both pilot controllers; numerical agreement does not establish byte identity with the unpersisted original models.",
        "fold_training": fold_training,
    }
    (PUBLIC / "verification.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    sources = [ORIGINAL / "manifest.json", ORIGINAL / "predictions_and_counterfactuals.csv",
               ROOT / "src/egda.py", ROOT / "src/repair_triage.py",
               ROOT / "scripts/evaluate_egda.py", Path(__file__).resolve(),
               ROOT / "data/processed/gold_v1.csv", ROOT / "data/interim/sufficiency_labels.csv",
               ROOT / "results/rq3/configs/canonical_rq3_folds.csv"]
    output_hashes = {path.name: digest(path) for path in PUBLIC.iterdir()}
    manifest = {
        "run_id": "egda_refit_v1", "purpose": "Authorized CPU-only reconstruction for common controller models",
        "configuration": {"classifier": original_manifest["classifier"], "sufficiency": original_manifest["sufficiency"],
                          "input": original_manifest["input"], "folds": fold_training},
        "versions": versions, "joblib": joblib.__version__, "rtol": RTOL, "atol": ATOL,
        "source_sha256": {str(p.relative_to(ROOT)).replace("\\", "/"): digest(p) for p in sources},
        "output_sha256": output_hashes, "private_model_directory": "local_only/rq4b_egda_refit_v1",
        "model_sha256": model_hashes, "original_sufficiency_scores_available": False,
    }
    (PUBLIC / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    if differences:
        raise ValueError("Refit discrepancies require separate comparator review before pilot")


if __name__ == "__main__":
    main()
