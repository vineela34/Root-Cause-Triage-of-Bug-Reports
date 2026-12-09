# SetFit RQ3 reproducibility bundle

## Included artifacts

- `runner/rq3_setfit_delete.py`: runner source file available in the conversation. **Caution:** the notebook invokes `src.rq3_setfit_delete`; the notebook does not embed the source file or record its hash at execution time. Therefore this copy cannot be proven byte-for-byte identical to the exact Colab runner used.  
- `results/setfit_delete_full_001.zip`: execution results, manifest, metrics, combined and per-fold predictions, trainer logs.  
- `folds/canonical_rq3_folds.csv`: canonical five-fold assignment file.

## Execution identity and model

- Run ID: setfit\_delete\_full\_001  
- Status: completed  
- Model: sentence-transformers/paraphrase-mpnet-base-v2  
- Model revision: 6cc9279c672dc57f94445ef259b28a1b736fec8f  
- GPU recorded in notebook: Tesla T4  
- GPU available: True

## Package versions recorded in notebook

- SetFit: 1.2.0  
- Transformers: 5.23.0  
- Datasets: 4.8.5  
- Python: 3.13 (patch version not recorded)  
- PyTorch, sentence-transformers, NumPy, pandas, scikit-learn and CUDA versions were not printed in the saved notebook outputs, so they are not asserted here.

## Training configuration

- Seed: 42  
- Folds: 5, project-grouped  
- Epochs: 1  
- Iterations: 20  
- Batch size: 4  
- Samples per label: 2  
- Conditions: normal and fixed-point keyword deletion  
- Model revision pinned as above

## Dataset and transformation hashes

- Gold SHA-256: 5ae3365e515e22ceb986859cb84c65a2b1d376872bd11a804033eeebf505da8e  
- Canonical folds SHA-256: 8b73d39e6d9125366db2a59656207d82e42fb32dd95641a7cba7ece5c62ff95c  
- Selection lexicon: 24 regexes  
- Lexicon SHA-256: 04f36a0650a84d9b9114ee04b76447c132e1cab6c3876c271ec8c75eadc0705e  
- Normal transformed-input SHA-256: 6ffcfda614f76528c7d243426324ee89b68a99785944c93e8e5e631dd89491a3  
- Deletion transformed-input SHA-256: b268f92a623f79f67e7abb58efc4e82d2898bb89342f257017de39f6ad79b2aa  
- Deletion validation: zero residual lexicon matches and zero `<KW>` placeholders.

## Final metrics

- Normal: macro-F1=0.794423; weighted-F1=0.794343; accuracy=0.794038; MCC=0.691427  
- Deletion: macro-F1=0.716168; weighted-F1=0.716081; accuracy=0.715447; MCC=0.575003  
- Training time: normal=10645.1682s; deletion=10626.7206s  
- Inference time: normal=9.4480s; deletion=9.3916s

## Runtime logs and caveats

- Trainer logs for all five folds and both conditions are included in the results ZIP.  
- Notebook output records Tesla T4 and the model revision.  
- Notebook records SetFit, Transformers and Datasets versions listed above.  
- The notebook records an unauthenticated Hugging Face Hub warning, Python invalid-escape SyntaxWarnings from the keyword constants, and the expected fresh classification-head initialization message.  
- The notebook does not record a full `pip freeze`, CUDA runtime version, or exact Python patch version.  
- The full results ZIP's manifest is the execution manifest. It is included unchanged in the ZIP.

## Source integrity caveat

The notebook's cell executes `python -m src.rq3_setfit_delete`, but the notebook does not store that source code inline. The included runner file is the available source file, not cryptographically linked to the run. For a fully exact provenance package, obtain the exact `src/rq3_setfit_delete.py` from the same Colab runtime/project snapshot used for this run, then compare its SHA-256 to the included runner file.