import copy
import json
from pathlib import Path, PurePosixPath, PureWindowsPath

import pandas as pd
import pytest

from scripts import validate_setfit_handoff as handoff
from src.rq3_hybrid_deletion import FOLDS, GOLD


def test_normal_prediction_hash_mismatch_is_rejected():
    manifest = json.loads((handoff.RUN / "manifest.json").read_text(encoding="utf-8"))
    altered = copy.deepcopy(manifest)
    altered["metrics"]["normal"]["predictions_sha256"] = "0" * 64
    gold = pd.read_csv(GOLD, dtype=str, keep_default_na=False)
    folds = pd.read_csv(FOLDS, dtype=str, keep_default_na=False)
    with pytest.raises(ValueError, match="prediction hash"):
        handoff.validate_condition("normal", altered, gold, folds)


def test_normal_condition_matches_gold_folds_and_recorded_metrics():
    manifest = json.loads((handoff.RUN / "manifest.json").read_text(encoding="utf-8"))
    gold = pd.read_csv(GOLD, dtype=str, keep_default_na=False)
    folds = pd.read_csv(FOLDS, dtype=str, keep_default_na=False)
    frame = handoff.validate_condition("normal", manifest, gold, folds)
    assert len(frame) == 369 and frame.url.is_unique


def test_sensitivity_manifest_has_relative_reproducible_inputs():
    manifest = json.loads((handoff.OUTPUT / "manifest.json").read_text(encoding="utf-8"))
    for path, expected in manifest["input_sha256"].items():
        assert not PurePosixPath(path).is_absolute()
        assert not PureWindowsPath(path).is_absolute()
        assert handoff.digest(Path(path)) == expected
