"""Validate matched SetFit predictions and calculate evaluation-only sensitivity."""

import hashlib
import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import confusion_matrix

from scripts.contamination_sensitivity import classification, cohort, load_predictions, paired_record
from src.masking import load_selection_keywords
from src.rq3_hybrid_deletion import EXPECTED, FOLDS, GOLD, LEXICON, frozen_hashes
from src.rq3_setfit_delete import join_text, sha256_text, verify_fixed_point
from src.repair_masking import transform


RUN = Path("results/rq3/runs/setfit_delete_full_001")
EXCLUSIONS = Path("results/sensitivity/contamination_exclusion_v1/excluded_urls.csv")
OUTPUT = Path("results/sensitivity/setfit_delete_full_001_exclusion_v3")
EXCLUSION_SHA256 = "b3063ac06900dcb9d76dec8275329a06e5a71ec72417af338ad8b6a573f0a8d5"
LABELS = ["concurrency", "memory", "semantic"]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_condition(condition, manifest, gold, folds):
    path = RUN / f"rq3_setfit_{condition}.csv"
    expected_metrics = manifest["metrics"][condition]
    if digest(path) != expected_metrics["predictions_sha256"]:
        raise ValueError(f"{condition} prediction hash does not match manifest")
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    if not frame.condition.eq(condition).all() or not frame.status.eq("completed").all():
        raise ValueError(f"Invalid condition or status: {condition}")
    if not frame.experiment_id.eq(manifest["run_id"]).all():
        raise ValueError(f"Run ID mismatch: {condition}")
    if not frame.model_id.eq(manifest["model_id"]).all() or not frame.model_revision.eq(
        manifest["model_revision"]
    ).all():
        raise ValueError(f"Model identity mismatch: {condition}")
    aligned = frame.merge(folds[["url", "project", "fold_id"]],
                          on=["url", "project", "fold_id"], validate="one_to_one")
    if len(aligned) != 369 or aligned.groupby("project").fold_id.nunique().max() != 1:
        raise ValueError(f"Fold alignment or project separation failed: {condition}")
    for fold in range(1, 6):
        fold_file = RUN / f"rq3_setfit_{condition}_fold{fold}.csv"
        individual = pd.read_csv(fold_file, dtype=str, keep_default_na=False)
        combined = frame[frame.fold_id.eq(str(fold))]
        pd.testing.assert_frame_equal(individual.sort_values("url").reset_index(drop=True),
                                      combined.sort_values("url").reset_index(drop=True))
    result = load_predictions(path, gold)
    scores = classification(result.y_true, result.prediction)
    for metric in ("macro_f1", "weighted_f1", "accuracy", "mcc"):
        if abs(scores[metric] - expected_metrics[metric]) > 1e-12:
            raise ValueError(f"{condition} {metric} differs from manifest")
    for label, value in expected_metrics["per_class_f1"].items():
        if abs(scores[f"f1_{label}"] - value) > 1e-12:
            raise ValueError(f"{condition} per-class score differs from manifest")
    saved_metrics = json.loads((RUN / f"metrics_{condition}.json").read_text(encoding="utf-8"))
    if saved_metrics != expected_metrics:
        raise ValueError(f"{condition} metrics file differs from execution manifest")
    return result


def main():
    if OUTPUT.exists():
        raise FileExistsError(f"Refusing to overwrite {OUTPUT}")
    frozen_hashes()
    if digest(EXCLUSIONS) != EXCLUSION_SHA256:
        raise ValueError("Frozen exclusion-list digest mismatch")
    manifest = json.loads((RUN / "manifest.json").read_text(encoding="utf-8"))
    if manifest["run_id"] != RUN.name or manifest["status"] != "completed":
        raise ValueError("Unexpected execution manifest")
    for key, path in (("data", GOLD), ("canonical_folds", FOLDS), ("lexicon", LEXICON)):
        if manifest[key]["sha256"] != EXPECTED[path]:
            raise ValueError(f"Manifest {key} digest differs from frozen data")
    if manifest["historical_normal_reused"] is not False:
        raise ValueError("Manifest does not describe a fresh normal control")
    runner = Path("src/rq3_setfit_delete.py")
    masker = Path("src/repair_masking.py")
    if digest(runner) != manifest["script_sha256"] or digest(masker) != manifest["deletion_transform"]["source_sha256"]:
        raise ValueError("Recovered runner or masker differs from execution manifest")
    gold = pd.read_csv(GOLD, dtype=str, keep_default_na=False)
    folds = pd.read_csv(FOLDS, dtype=str, keep_default_na=False)
    normal_text = join_text(gold)
    _, pattern = load_selection_keywords()
    deletion_text = verify_fixed_point(normal_text, pattern, transform)
    if sha256_text("\n".join(normal_text)) != manifest["normal_text_sha256"]:
        raise ValueError("Normal text hash differs from execution manifest")
    if sha256_text("\n".join(deletion_text)) != manifest["delete_text_sha256"]:
        raise ValueError("Deletion text hash differs from execution manifest")
    frames = {name: validate_condition(name, manifest, gold, folds) for name in ("normal", "delete")}
    excluded = set(pd.read_csv(EXCLUSIONS).url)
    if len(excluded) != 3 or not excluded.issubset(set(gold.url)):
        raise ValueError("Invalid frozen exclusion list")
    rows = []
    for condition, frame in frames.items():
        for scope in ("original", "excluded"):
            part = frame if scope == "original" else frame[~frame.url.isin(excluded)]
            rows.append({"condition": condition, "cohort": scope, **cohort(part, "y_true"),
                         **classification(part.y_true, part.prediction)})
    paired = paired_record("setfit_delete_minus_normal", frames["normal"], frames["delete"],
                           excluded, seed=42, resamples=5000)
    joined = frames["normal"].merge(frames["delete"], on=["url", "project", "y_true"],
                                    validate="one_to_one", suffixes=("_normal", "_delete"))
    if len(joined) != 369:
        raise ValueError("Normal and deletion prediction rows do not align")
    details = {}
    for scope in ("original", "excluded"):
        part = joined if scope == "original" else joined[~joined.url.isin(excluded)]
        normal_correct = part.prediction_normal.eq(part.y_true)
        delete_correct = part.prediction_delete.eq(part.y_true)
        normal_scores = classification(part.y_true, part.prediction_normal)
        delete_scores = classification(part.y_true, part.prediction_delete)
        details[scope] = {
            "n": len(part),
            "confusion_matrix_labels": LABELS,
            "confusion_matrix_rows_truth_columns_prediction": {
                name: confusion_matrix(part.y_true, part[f"prediction_{name}"],
                                       labels=LABELS).tolist()
                for name in ("normal", "delete")
            },
            "per_class_f1_delete_minus_normal": {
                label: delete_scores[f"f1_{label}"] - normal_scores[f"f1_{label}"]
                for label in LABELS
            },
            "both_correct": int((normal_correct & delete_correct).sum()),
            "normal_only_correct": int((normal_correct & ~delete_correct).sum()),
            "delete_only_correct": int((~normal_correct & delete_correct).sum()),
            "both_incorrect": int((~normal_correct & ~delete_correct).sum()),
            "changed_predictions": int(part.prediction_normal.ne(part.prediction_delete).sum()),
        }
    frozen_hashes()
    files = [RUN / "manifest.json", GOLD, FOLDS, LEXICON, EXCLUSIONS, runner, masker,
             Path("scripts/validate_setfit_handoff.py")]
    for condition in frames:
        files.extend([RUN / f"rq3_setfit_{condition}.csv", RUN / f"metrics_{condition}.json"])
        files.extend(RUN / f"rq3_setfit_{condition}_fold{i}.csv" for i in range(1, 6))
    output_manifest = {
        "run_id": OUTPUT.name,
        "source_run": RUN.name,
        "evaluation_only": True,
        "training_time_exposure_removed": False,
        "input_sha256": {p.as_posix(): digest(p) for p in files},
        "bootstrap": {"unit": "project", "resamples": 5000, "seed": 42,
                      "interval": "95% percentile", "difference": "delete minus normal"},
        "validation": "369 unique URLs, gold labels, projects, canonical folds, per-fold "
                      "files, prediction hashes and saved metrics checked",
    }
    OUTPUT.mkdir()
    pd.DataFrame(rows).to_csv(OUTPUT / "metrics.csv", index=False, mode="x")
    pd.DataFrame(paired).to_csv(OUTPUT / "paired_macro_f1.csv", index=False, mode="x")
    with (OUTPUT / "paired_details.json").open("x", encoding="utf-8") as handle:
        json.dump(details, handle, indent=2)
        handle.write("\n")
    with (OUTPUT / "manifest.json").open("x", encoding="utf-8") as handle:
        json.dump(output_manifest, handle, indent=2)
        handle.write("\n")
    print(f"Saved validated sensitivity results in {OUTPUT}")


if __name__ == "__main__":
    main()
