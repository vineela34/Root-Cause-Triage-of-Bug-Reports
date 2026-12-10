"""Freeze five non-annotated, project-disjoint EGDA pilot reports."""

import hashlib
import json
from pathlib import Path

from scripts.evaluate_egda import ANNOTATIONS, FOLDS, GOLD, ROOT, digest, load_inputs


OUTPUT = ROOT / "results/rq4b/llm_pilot_v1"


def main():
    if OUTPUT.exists():
        raise FileExistsError("Pilot selection already exists")
    data, human = load_inputs()
    pool = data[
        ~data.url.isin(set(human.url)) & ~data.project.isin(set(human.project))
    ].sort_values(["project", "url"], kind="stable")
    selected = pool.drop_duplicates("project").head(5)[["url", "project", "fold_id"]]
    if len(selected) != 5:
        raise ValueError("Fewer than five eligible non-annotated projects")
    source_paths = [GOLD, FOLDS, ANNOTATIONS, Path(__file__).resolve()]
    source_hashes = {str(p.relative_to(ROOT)).replace("\\", "/"): digest(p) for p in source_paths}
    OUTPUT.mkdir(parents=True)
    selection = OUTPUT / "pilot_selection.csv"
    selected.to_csv(selection, index=False)
    manifest = {
        "status": "selection frozen; pilot not executed",
        "selection_rule": "sort by project and URL, take first report from each of first five projects absent from annotated cohort",
        "reports": len(selected), "annotated_url_overlap": 0, "annotated_project_overlap": 0,
        "input_sha256": source_hashes,
        "selection_sha256": hashlib.sha256(selection.read_bytes()).hexdigest(),
    }
    (OUTPUT / "selection_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print("Frozen five pilot reports from projects absent from the annotated cohort.")


if __name__ == "__main__":
    main()
