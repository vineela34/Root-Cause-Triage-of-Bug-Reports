import csv
import hashlib
import json

import pandas as pd
import pytest

from scripts.export_egda_public import export_public_predictions


def test_public_export_removes_row_level_annotation_fields(tmp_path):
    source = tmp_path / "predictions.csv"
    run_manifest = tmp_path / "run_manifest.json"
    output = tmp_path / "public_predictions.csv"
    release_manifest = tmp_path / "public_manifest.json"
    pd.DataFrame({
        "url": ["https://example.test/1"],
        "prediction": ["memory"],
        "annotated": [True],
        "human_sufficient": [0],
    }).to_csv(source, index=False)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    run_manifest.write_text(json.dumps({
        "run_id": "test",
        "output_sha256": {source.name: source_hash},
    }), encoding="utf-8")

    result = export_public_predictions(source, run_manifest, output, release_manifest)

    with output.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows == [{"url": "https://example.test/1", "prediction": "memory"}]
    assert result["removed_columns"] == ["annotated", "human_sufficient"]
    assert hashlib.sha256(output.read_bytes()).hexdigest() == result["public_sha256"]


def test_public_export_rejects_source_hash_mismatch(tmp_path):
    source = tmp_path / "predictions.csv"
    source.write_text("url,annotated,human_sufficient\nx,true,1\n", encoding="utf-8")
    run_manifest = tmp_path / "run_manifest.json"
    run_manifest.write_text(json.dumps({
        "run_id": "test",
        "output_sha256": {source.name: "0" * 64},
    }), encoding="utf-8")

    with pytest.raises(ValueError, match="hash"):
        export_public_predictions(
            source, run_manifest, tmp_path / "public.csv", tmp_path / "public.json"
        )
