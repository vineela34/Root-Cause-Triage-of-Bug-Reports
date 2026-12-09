# Qwen3 Few-Shot Import Provenance

The saved three-shot and matched-zero-shot prediction files were imported
without running inference. Their six source ZIP members matched the supplied
SHA-256 values; the prediction and metric outputs are byte-identical to the
source members. The original source manifest is preserved privately because it
contains raw demonstration text. The public manifest records the exemplar
URLs, projects, labels, text hashes, and character counts instead.

The executed notebook's original SHA-256 is recorded in `source_hashes.json`.
Its public derivative is at
[`notebooks/qwen3_8b_fewshot_colab_v1.ipynb`](../../../../notebooks/qwen3_8b_fewshot_colab_v1.ipynb);
execution outputs and widget state were removed after privacy review. The
source archive, notebook, and original manifest are not part of the public
run directory.

`import_audit.json` records URL-keyed alignment, frozen input hashes,
demonstration selection checks, recomputed metrics, and the repository's
registered paired-bootstrap interval. `source_hashes.json` separates original
member hashes from the sanitized public derivatives. The matched zero-shot
condition is retained separately from the original V1 report-normal condition:
predictions match on all 369 reports, while target input hashes match on
368/369.

This is a saved-output integration, not a new inference run. The bootstrap
interval is conditional on the saved predictions and selected demonstrations;
it does not measure retraining or demonstration-selection uncertainty.
