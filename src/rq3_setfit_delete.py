"""RQ3 SetFit fixed-point keyword-deletion experiment.

Run from the repository root. This is a NEW runner: it does not replace or
modify the historical rq3_setfit.py / placeholder-based results.

Default execution trains matched fresh NORMAL and DELETE conditions.
The DELETE condition uses src.repair_masking.transform(..., mode="delete").
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import random
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score, classification_report, f1_score, matthews_corrcoef
)

SEED = 42
LABELS = ("concurrency", "memory", "semantic")
EXPECTED_CLASS_COUNTS = {"concurrency": 122, "memory": 121, "semantic": 126}
EXPECTED_REPORTS = 369
EXPECTED_PROJECTS = 61

MODEL_ID = "sentence-transformers/paraphrase-mpnet-base-v2"
TEXT_COLUMNS = ("title", "description_clean", "comments_model")
GOLD_PATH = Path("data/processed/gold_v1.csv")
FOLDS_PATH = Path("results/rq3/configs/canonical_rq3_folds.csv")
LEXICON_PATH = Path("data/raw/keywordSearch/constants.py")
OUTPUT_ROOT = Path("results/rq3/setfit_deletion")

# Frozen provenance hashes registered for this RQ3 dataset/configuration.
EXPECTED_GOLD_SHA256 = "5ae3365e515e22ceb986859cb84c65a2b1d376872bd11a804033eeebf505da8e"
EXPECTED_FOLDS_SHA256 = "8b73d39e6d9125366db2a59656207d82e42fb32dd95641a7cba7ece5c62ff95c"
EXPECTED_LEXICON_SHA256 = "04f36a0650a84d9b9114ee04b76447c132e1cab6c3876c271ec8c75eadc0705e"

HISTORICAL_NORMAL_MANIFEST = Path(
    "results/rq3/setfit_verified/setfit_canonical_normal_004/manifest.json"
)
HISTORICAL_NORMAL_TEXT_SHA256 = (
    "6ffcfda614f76528c7d243426324ee89b68a99785944c93e8e5e631dd89491a3"
)
HISTORICAL_NORMAL_CONFIG = {
    "model_id": MODEL_ID,
    "model_revision": "UNPINNED",
    "seed": 42,
    "num_epochs": 1,
    "num_iterations": 20,
    "batch_size": 4,
    "samples_per_label": 2,
    "text_columns": list(TEXT_COLUMNS),
    "sampling_note": "historical manifest did not establish a fully pinned sampling implementation",
}

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def clean(value: Any) -> str:
    return "" if pd.isna(value) else str(value)

def package_versions() -> dict[str, str]:
    packages = ["setfit", "sentence-transformers", "transformers", "datasets",
                "torch", "numpy", "pandas", "scikit-learn", "huggingface-hub"]
    out = {}
    for name in packages:
        try:
            out[name] = version(name)
        except PackageNotFoundError:
            out[name] = "not installed"
    return out

def git_info() -> dict[str, Any]:
    def git(args):
        try:
            return subprocess.check_output(
                ["git", *args], stderr=subprocess.DEVNULL, text=True
            ).strip()
        except (OSError, subprocess.CalledProcessError):
            return None
    commit = git(["rev-parse", "HEAD"])
    return {"commit": commit, "dirty": bool(git(["status", "--porcelain"])) if commit else None}

def seed_all(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    try:
        import torch
        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)
    except ImportError:
        pass

def validate_gold(df: pd.DataFrame) -> None:
    required = {"url", "project", "root_cause", *TEXT_COLUMNS}
    missing = sorted(required - set(df.columns))
    if missing:
        raise ValueError(f"Gold file missing required columns: {missing}")
    if len(df) != EXPECTED_REPORTS:
        raise ValueError(f"Expected {EXPECTED_REPORTS} reports; found {len(df)}")
    if df["project"].nunique() != EXPECTED_PROJECTS:
        raise ValueError(f"Expected {EXPECTED_PROJECTS} projects; found {df['project'].nunique()}")
    if df["url"].isna().any() or df["url"].astype(str).str.strip().eq("").any():
        raise ValueError("Gold contains blank URLs")
    if df["project"].isna().any() or df["project"].astype(str).str.strip().eq("").any():
        raise ValueError("Gold contains blank project names")
    if df["url"].duplicated().any():
        raise ValueError("Gold URLs must be unique")
    counts = df["root_cause"].value_counts().to_dict()
    if counts != EXPECTED_CLASS_COUNTS:
        raise ValueError(f"Frozen class distribution mismatch: {counts}; expected {EXPECTED_CLASS_COUNTS}")
    if set(counts) != set(LABELS):
        raise ValueError(f"Unexpected labels: {sorted(counts)}")
    if df[list(TEXT_COLUMNS)].isna().all(axis=1).any():
        raise ValueError("At least one report has all selected text fields missing")

def join_text(df: pd.DataFrame) -> list[str]:
    values = [
        " ".join(clean(v) for v in row)
        for row in df[list(TEXT_COLUMNS)].itertuples(index=False, name=None)
    ]
    if any(not x.strip() for x in values):
        raise ValueError("At least one report has empty concatenated text")
    return values

def validate_folds(df: pd.DataFrame, folds: pd.DataFrame) -> pd.DataFrame:
    required = {"url", "project", "fold_id"}
    if not required.issubset(folds.columns):
        raise ValueError(f"Canonical folds missing columns: {sorted(required - set(folds.columns))}")
    folds = folds[["url", "project", "fold_id"]].copy()
    if folds.isna().any().any() or folds["url"].duplicated().any():
        raise ValueError("Canonical folds contain missing values or duplicate URLs")
    numeric = pd.to_numeric(folds["fold_id"], errors="coerce")
    if numeric.isna().any() or not np.equal(numeric, np.floor(numeric)).all():
        raise ValueError("fold_id must contain integers")
    folds["fold_id"] = numeric.astype(int)
    if set(folds["fold_id"]) != {1, 2, 3, 4, 5}:
        raise ValueError("Canonical fold IDs must be exactly 1..5")
    joined = df[["url", "project", "root_cause"]].merge(
        folds, on="url", how="outer", suffixes=("_gold", "_fold"),
        validate="one_to_one", indicator=True
    )
    if not joined["_merge"].eq("both").all():
        raise ValueError("Canonical folds do not contain exactly the gold report URLs")
    if not joined["project_gold"].astype(str).equals(joined["project_fold"].astype(str)):
        raise ValueError("Project identity mismatch between gold and canonical folds")
    if joined.groupby("project_gold")["fold_id"].nunique().gt(1).any():
        raise ValueError("Project leakage: a project appears in multiple folds")
    aligned = df[["url"]].merge(folds[["url", "fold_id"]], on="url",
                                how="left", validate="one_to_one")
    if aligned["fold_id"].isna().any():
        raise ValueError("Missing fold assignment")
    for fold_id in range(1, 6):
        test = joined[joined.fold_id == fold_id]
        train = joined[joined.fold_id != fold_id]
        if test.empty or set(train.root_cause) != set(LABELS):
            raise ValueError(f"Invalid train/test partition for fold {fold_id}")
    return aligned

def load_exact_deletion_transform(lexicon_path: Path):
    canonical = LEXICON_PATH.resolve()
    supplied = lexicon_path.resolve()
    if supplied != canonical:
        raise ValueError(
            f"Lexicon path must be the canonical loader source {canonical}; got {supplied}. "
            "No alternate configurable lexicon is accepted."
        )
    if not canonical.is_file():
        raise FileNotFoundError(f"Canonical lexicon not found: {canonical}")
    actual_hash = sha256_file(canonical)
    if actual_hash != EXPECTED_LEXICON_SHA256:
        raise ValueError(
            f"Frozen lexicon hash mismatch: {actual_hash}; expected {EXPECTED_LEXICON_SHA256}"
        )
    # Load the exact same canonical file via the project's established loader.
    from src.masking import load_selection_keywords
    from src.repair_masking import transform
    keywords, regex = load_selection_keywords()
    if len(keywords) != 24:
        raise ValueError(f"Expected 24 frozen selection regexes; loaded {len(keywords)}")
    # Ensure src.masking's hard-coded CONST points at the file just hashed.
    import src.masking as masking_module
    loader_path = Path(masking_module.CONST).resolve()
    if loader_path != canonical:
        raise ValueError(f"src.masking loads {loader_path}, not hashed file {canonical}")
    return regex, transform, actual_hash, len(keywords)

def verify_fixed_point(texts: list[str], regex: re.Pattern, transform) -> list[str]:
    deleted = [transform(text, regex, "delete") for text in texts]
    residual = sum(1 for text in deleted for _ in regex.finditer(text))
    placeholders = sum(text.count("<KW>") for text in deleted)
    if residual != 0:
        raise AssertionError(f"Deletion left {residual} residual lexicon matches")
    if placeholders != 0:
        raise AssertionError(f"Deletion output contains {placeholders} <KW> placeholders")
    if not any(a != b for a, b in zip(texts, deleted)):
        raise ValueError("Deletion changed no text; verify frozen lexicon and input columns")
    return deleted

def decode_predictions(values: Any, expected: int) -> list[str]:
    if hasattr(values, "tolist"):
        values = values.tolist()
    if isinstance(values, (str, int, np.integer)):
        values = [values]
    if len(values) != expected:
        raise ValueError(f"Expected {expected} predictions, received {len(values)}")
    decoded = []
    for value in values:
        if isinstance(value, str):
            label = value
        elif isinstance(value, (int, np.integer)) and 0 <= int(value) < len(LABELS):
            label = LABELS[int(value)]
        else:
            raise ValueError(f"Unsupported prediction value: {value!r}")
        if label not in LABELS:
            raise ValueError(f"Unexpected predicted label: {label}")
        decoded.append(label)
    return decoded

def folds_for(mapping: pd.DataFrame, smoke_fold: int | None):
    fold_ids = [smoke_fold] if smoke_fold else list(range(1, 6))
    assignments = mapping["fold_id"].to_numpy(dtype=int)
    return [
        (fid, np.flatnonzero(assignments != fid), np.flatnonzero(assignments == fid))
        for fid in fold_ids
    ]

def run_one_fold(df, texts, fold, condition, cfg, out_dir):
    from datasets import Dataset
    from setfit import SetFitModel, Trainer, TrainingArguments

    fold_id, train_idx, test_idx = fold
    seed_all(cfg.seed)
    labels = df["root_cause"].tolist()
    ds = Dataset.from_dict({
        "text": [texts[i] for i in train_idx],
        "label": [LABELS.index(labels[i]) for i in train_idx],
    })
    model_kwargs = {"labels": list(LABELS)}
    if cfg.model_revision:
        model_kwargs["revision"] = cfg.model_revision
    model = SetFitModel.from_pretrained(cfg.model_id, **model_kwargs)
    args = TrainingArguments(
        output_dir=str(out_dir / "trainer_logs" / condition / f"fold_{fold_id}"),
        num_epochs=cfg.num_epochs,
        num_iterations=cfg.num_iterations,
        batch_size=cfg.batch_size,
        seed=cfg.seed,
        samples_per_label=cfg.samples_per_label,
        report_to=[],
        save_strategy="no",
    )
    trainer = Trainer(model=model, args=args, train_dataset=ds)
    print(f"[{condition}] fold {fold_id}: train={len(train_idx)} test={len(test_idx)}", flush=True)
    start = time.perf_counter()
    trainer.train()
    train_seconds = time.perf_counter() - start
    start = time.perf_counter()
    predictions = decode_predictions(model.predict([texts[i] for i in test_idx]), len(test_idx))
    inference_seconds = time.perf_counter() - start

    records = []
    for idx, pred in zip(test_idx, predictions):
        records.append({
            "url": str(df.iloc[idx].url),
            "project": str(df.iloc[idx].project),
            "fold_id": int(fold_id),
            "y_true": labels[idx],
            "prediction": pred,
            "condition": condition,
            "experiment_id": cfg.run_id,
            "model_id": cfg.model_id,
            "model_revision": cfg.model_revision or "UNPINNED",
            "train_seconds_fold": round(train_seconds, 4),
            "inference_seconds_fold": round(inference_seconds, 4),
            "status": "completed",
        })
    pred_path = out_dir / f"rq3_setfit_{condition}_fold{fold_id}.csv"
    pd.DataFrame(records).to_csv(pred_path, index=False)
    return pd.DataFrame(records), {
        "condition": condition, "fold_id": fold_id,
        "train_n": len(train_idx), "test_n": len(test_idx),
        "train_seconds": train_seconds, "inference_seconds": inference_seconds,
        "prediction_file": pred_path.name,
    }

def score_condition(df, mapping, condition, frames, out_dir, expected_folds):
    result = pd.concat(frames, ignore_index=True)
    expected_rows = int((mapping.fold_id.isin(expected_folds)).sum())
    if len(result) != expected_rows or result.url.nunique() != expected_rows:
        raise RuntimeError(f"Incomplete OOF predictions for {condition}")
    gold = df[["url", "project", "root_cause"]].merge(
        result[["url", "project", "fold_id", "y_true", "prediction"]],
        on=["url", "project"], how="inner", validate="one_to_one"
    )
    if len(gold) != expected_rows or not gold.root_cause.equals(gold.y_true):
        raise RuntimeError("Predictions do not align with the expected gold subset")
    if not gold.prediction.isin(LABELS).all():
        raise RuntimeError("Unknown predicted class")
    expected_map = df[["url"]].merge(mapping, on="url", validate="one_to_one")
    expected_map = expected_map[expected_map.fold_id.isin(expected_folds)]
    check = gold[["url", "fold_id"]].merge(expected_map, on="url", suffixes=("", "_expected"))
    if not (check.fold_id == check.fold_id_expected).all():
        raise RuntimeError("Prediction fold IDs disagree with canonical folds")
    report = classification_report(
        gold.root_cause, gold.prediction, labels=list(LABELS),
        output_dict=True, zero_division=0
    )
    per_class = {label: float(report[label]["f1-score"]) for label in LABELS}
    total_train = sum(float(x["train_seconds_fold"]) for x in result.drop_duplicates("fold_id").to_dict("records"))
    total_infer = sum(float(x["inference_seconds_fold"]) for x in result.drop_duplicates("fold_id").to_dict("records"))
    # Per-fold timing is repeated on each row; use one value per fold.
    metrics = {
        "condition": condition,
        "n_reports": int(len(result)),
        "n_projects": int(result.project.nunique()),
        "macro_f1": float(f1_score(gold.root_cause, gold.prediction, labels=list(LABELS), average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(gold.root_cause, gold.prediction, labels=list(LABELS), average="weighted", zero_division=0)),
        "accuracy": float(accuracy_score(gold.root_cause, gold.prediction)),
        "mcc": float(matthews_corrcoef(gold.root_cause, gold.prediction)),
        "per_class_f1": per_class,
        "classification_report": report,
        "training_duration_seconds": round(total_train, 4),
        "inference_duration_seconds": round(total_infer, 4),
        "prediction_file": f"rq3_setfit_{condition}.csv",
    }
    ordered = result.copy()
    order = {url: i for i, url in enumerate(df.url)}
    ordered["_order"] = ordered.url.map(order)
    ordered.sort_values("_order").drop(columns="_order").to_csv(
        out_dir / metrics["prediction_file"], index=False
    )
    metrics["predictions_sha256"] = sha256_file(out_dir / metrics["prediction_file"])
    (out_dir / f"metrics_{condition}.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    return metrics

def compare_historical_normal(manifest_path: Path, current: dict[str, Any]) -> dict[str, Any]:
    """Conservative equivalence audit; no historical result is reused by this runner."""
    if not manifest_path.is_file():
        return {"manifest_found": False, "equivalent": False, "reason": "historical manifest not found"}
    old = json.loads(manifest_path.read_text(encoding="utf-8"))
    checks = {
        "normal_text_sha256": old.get("normal_text_sha256") == current["normal_text_sha256"],
        "model_id": old.get("model_id") == current["model_id"],
        "model_revision": old.get("model_revision") == current["model_revision"],
        "seed": old.get("seed") == current["seed"],
        "training": old.get("training") == current["training"],
        "text_columns": old.get("text_columns") == current["text_columns"],
        "folds_sha256": old.get("folds_sha256") == current["folds_sha256"],
        "versions": old.get("versions") == current["versions"],
    }
    return {
        "manifest_found": True,
        "equivalent": all(checks.values()),
        "checks": checks,
        "reuse_policy": "No reuse performed; fresh paired normal/delete runs are the default.",
    }

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=GOLD_PATH)
    parser.add_argument("--folds-file", type=Path, default=FOLDS_PATH)
    parser.add_argument("--lexicon-path", type=Path, default=LEXICON_PATH)
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--setting", choices=("normal", "delete", "both"), default="both")
    parser.add_argument("--smoke-fold", type=int, choices=(1, 2, 3, 4, 5),
                        help="Run only this held-out fold for a smoke test; not a final result")
    parser.add_argument("--run-id", type=str)
    parser.add_argument("--output-root", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--model-id", default=MODEL_ID)
    parser.add_argument("--model-revision", default="",
                        help="Pinned Hugging Face commit SHA; strongly recommended")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--num-epochs", type=int, default=1)
    parser.add_argument("--num-iterations", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--samples-per-label", type=int, default=2)
    cfg = parser.parse_args(argv)

    if cfg.seed < 0 or min(cfg.num_epochs, cfg.num_iterations, cfg.batch_size, cfg.samples_per_label) < 1:
        parser.error("seed must be nonnegative and training parameters must be positive")
    if not cfg.check_only and not cfg.run_id:
        parser.error("--run-id is required for training")
    if cfg.run_id and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{2,99}", cfg.run_id):
        parser.error("--run-id must be 3-100 alphanumeric, underscore, or hyphen characters")
    if cfg.run_id and ("delete" not in cfg.run_id.lower() and cfg.setting in ("delete", "both")):
        parser.error("Use an explicit deletion run ID containing 'delete' (e.g. setfit_delete_pinned_001)")

    if not cfg.data.is_file() or not cfg.folds_file.is_file():
        raise FileNotFoundError("Gold or canonical fold file not found; run from repository root")
    gold_hash = sha256_file(cfg.data)
    folds_hash = sha256_file(cfg.folds_file)
    if gold_hash != EXPECTED_GOLD_SHA256:
        raise ValueError(f"Gold SHA-256 mismatch: {gold_hash}; expected {EXPECTED_GOLD_SHA256}")
    if folds_hash != EXPECTED_FOLDS_SHA256:
        raise ValueError(f"Canonical folds SHA-256 mismatch: {folds_hash}; expected {EXPECTED_FOLDS_SHA256}")

    df = pd.read_csv(cfg.data)
    validate_gold(df)
    mapping = validate_folds(df, pd.read_csv(cfg.folds_file))
    texts = join_text(df)
    normal_hash = sha256_text("\n".join(texts))
    regex, transform, lex_hash, keyword_count = load_exact_deletion_transform(cfg.lexicon_path)
    delete_texts = verify_fixed_point(texts, regex, transform)
    delete_hash = sha256_text("\n".join(delete_texts))

    print(f"Gold: {len(df)} reports / {df.project.nunique()} projects / {df.root_cause.value_counts().to_dict()}")
    print(f"Gold SHA256: {gold_hash}")
    print(f"Canonical folds SHA256: {folds_hash}; fold sizes={mapping.fold_id.value_counts().sort_index().to_dict()}")
    print(f"Lexicon: {keyword_count} regexes; SHA256={lex_hash}")
    print(f"Fixed-point deletion verified: zero residual matches; zero <KW> placeholders")
    print(f"Normal text SHA256: {normal_hash}")
    print(f"Deletion text SHA256: {delete_hash}")

    settings = ("normal", "delete") if cfg.setting == "both" else (cfg.setting,)
    versions_now = package_versions()
    current_config = {
        "normal_text_sha256": normal_hash,
        "model_id": cfg.model_id,
        "model_revision": cfg.model_revision or "UNPINNED",
        "seed": cfg.seed,
        "training": {
            "trainer": "setfit.Trainer",
            "num_epochs": cfg.num_epochs,
            "num_iterations": cfg.num_iterations,
            "batch_size": cfg.batch_size,
            "samples_per_label": cfg.samples_per_label,
            "sampling_note": "SetFit Trainer sampling implementation; package versions recorded in manifest",
        },
        "text_columns": list(TEXT_COLUMNS),
        "folds_sha256": folds_hash,
        "versions": versions_now,
    }
    historical_audit = compare_historical_normal(HISTORICAL_NORMAL_MANIFEST, current_config)
    print("Historical normal equivalence audit:")
    print(json.dumps(historical_audit, indent=2))
    if cfg.check_only:
        print("CHECK PASSED. No model training performed.")
        return

    out_dir = cfg.output_root / cfg.run_id
    if out_dir.exists():
        raise FileExistsError(f"Refusing to overwrite existing run directory: {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=False)
    fold_list = folds_for(mapping, cfg.smoke_fold)
    manifest = {
        "run_id": cfg.run_id,
        "status": "running",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "data": {"path": str(cfg.data), "sha256": gold_hash,
                 "n_reports": len(df), "n_projects": int(df.project.nunique()),
                 "class_counts": EXPECTED_CLASS_COUNTS},
        "canonical_folds": {"path": str(cfg.folds_file), "sha256": folds_hash,
                            "fold_sizes": mapping.fold_id.value_counts().sort_index().to_dict()},
        "lexicon": {"path": str(LEXICON_PATH), "sha256": lex_hash,
                    "selection_regex_count": keyword_count},
        "deletion_transform": {
            "function": "src.repair_masking.transform",
            "mode": "delete",
            "source_sha256": sha256_file(Path("src/repair_masking.py")),
            "assertions": {"zero_residual_matches": True, "zero_kw_placeholders": True},
        },
        "model_id": cfg.model_id,
        "model_revision": cfg.model_revision or "UNPINNED",
        "seed": cfg.seed,
        "training": current_config["training"],
        "text_columns": list(TEXT_COLUMNS),
        "normal_text_sha256": normal_hash,
        "delete_text_sha256": delete_hash,
        "versions": versions_now,
        "python": platform.python_version(),
        "git": git_info(),
        "script_sha256": sha256_file(Path(__file__)),
        "historical_normal_equivalence_audit": historical_audit,
        "historical_normal_reused": False,
        "smoke_test_only": cfg.smoke_fold is not None,
        "fold_runs": [],
        "metrics": {},
    }
    manifest_path = out_dir / "manifest.json"
    def persist():
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    persist()

    input_texts = {"normal": texts, "delete": delete_texts}
    try:
        for condition in settings:
            condition_frames = []
            for fold in fold_list:
                frame, detail = run_one_fold(df, input_texts[condition], fold, condition, cfg, out_dir)
                condition_frames.append(frame)
                manifest["fold_runs"].append(detail)
                persist()
            manifest["metrics"][condition] = score_condition(
                df, mapping, condition, condition_frames, out_dir,
                [fold[0] for fold in fold_list]
            )
            persist()
        manifest["status"] = "completed_smoke_test" if cfg.smoke_fold else "completed"
        persist()
        print(f"RUN COMPLETE: {out_dir}")
        for condition, metrics in manifest["metrics"].items():
            print(f"{condition}: macro-F1={metrics['macro_f1']:.4f}, "
                  f"weighted-F1={metrics['weighted_f1']:.4f}, "
                  f"MCC={metrics['mcc']:.4f}, accuracy={metrics['accuracy']:.4f}")
    except Exception as exc:
        manifest["status"] = "FAILED; outputs may be incomplete"
        manifest["error"] = f"{type(exc).__name__}: {exc}"
        persist()
        raise

if __name__ == "__main__":
    main()
