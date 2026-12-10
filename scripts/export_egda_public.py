"""Export per-report EGDA predictions without row-level human annotations."""

import hashlib
import json
from pathlib import Path

import pandas as pd


PRIVATE_COLUMNS = ("annotated", "human_sufficient")


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def export_public_predictions(source_path, run_manifest_path, output_path, release_manifest_path):
    source_path = Path(source_path)
    run_manifest_path = Path(run_manifest_path)
    output_path = Path(output_path)
    release_manifest_path = Path(release_manifest_path)
    if output_path.exists() or release_manifest_path.exists():
        raise FileExistsError("Public EGDA export already exists")

    run_manifest = json.loads(run_manifest_path.read_text(encoding="utf-8"))
    expected_hash = run_manifest.get("output_sha256", {}).get(source_path.name)
    if expected_hash is None or sha256(source_path) != expected_hash:
        raise ValueError("Saved EGDA prediction hash does not match its run manifest")

    predictions = pd.read_csv(source_path)
    missing = [column for column in PRIVATE_COLUMNS if column not in predictions.columns]
    if missing:
        raise ValueError(f"Expected private annotation columns are missing: {missing}")
    public = predictions.drop(columns=list(PRIVATE_COLUMNS))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    public.to_csv(output_path, index=False)
    release_manifest = {
        "run_id": run_manifest["run_id"],
        "scope": "saved per-report predictions with row-level human annotation fields removed; no model execution",
        "source_file": source_path.name,
        "source_sha256": expected_hash,
        "removed_columns": list(PRIVATE_COLUMNS),
        "public_file": output_path.name,
        "public_sha256": sha256(output_path),
        "reports": len(public),
    }
    release_manifest_path.write_text(
        json.dumps(release_manifest, indent=2) + "\n", encoding="utf-8"
    )
    return release_manifest


def main():
    root = Path(__file__).resolve().parents[1]
    run = root / "results/rq4b/egda_v1"
    manifest = export_public_predictions(
        run / "predictions_and_counterfactuals.csv",
        run / "manifest.json",
        run / "public_predictions.csv",
        run / "public_release_manifest.json",
    )
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
