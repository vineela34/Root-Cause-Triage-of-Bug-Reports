"""Exploratory RQ2 oracle analysis: does human-judged sufficiency improve selective prediction over confidence?

Human sufficiency labels are an ORACLE (unavailable at inference). Uses saved OOF predictions only.
No model is trained and no threshold is tuned on held-out correctness.
Run from repository root: python results/rq2/runs/rq2_sufficiency_oracle_v1/rq2_sufficiency_oracle.py
"""
import hashlib, json, platform
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score

SRC = Path("results/rq2_diagnostic_subset.csv")
OUT = Path("results/rq2/runs/rq2_sufficiency_oracle_v1")
SEED, DRAWS = 42, 5000

RANKINGS = {  # higher score = accepted first; ties broken by URL ascending
    "confidence": lambda d: d.confidence.to_numpy(),
    "predicted_sufficiency": lambda d: d.p_sufficient.to_numpy(),
    "confidence_x_predicted_sufficiency": lambda d: (d.confidence * d.p_sufficient).to_numpy(),
    "ORACLE_human_sufficient_then_confidence": lambda d: (2 * d.sufficient + d.confidence).to_numpy(),
    "ORACLE_confidence_x_human_sufficiency": lambda d: (d.confidence * d.sufficient).to_numpy(),
}

def risk_curve(d, name):
    order = np.lexsort((d.url.astype(str).to_numpy(), -RANKINGS[name](d)))
    errors = 1 - d.correct.to_numpy()[order]
    return np.cumsum(errors) / np.arange(1, len(errors) + 1)

def aurc(d, name):
    return float(risk_curve(d, name).mean())

def gate_minus_confidence(d):
    accepted = d.sufficient == 1
    k = int(accepted.sum())
    return float(1 - d.correct[accepted].mean()) - float(risk_curve(d, "confidence")[k - 1])

def main():
    d = pd.read_csv(SRC)
    assert len(d) == 201 and d.url.is_unique and set(d.sufficient) == {0, 1}
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [{"ranking": n, "oracle": n.startswith("ORACLE"), "aurc": aurc(d, n)} for n in RANKINGS]
    projects = sorted(d.project.unique())
    groups = {p: d[d.project == p] for p in projects}
    rng = np.random.default_rng(SEED)
    contrasts = ["ORACLE_human_sufficient_then_confidence", "ORACLE_confidence_x_human_sufficiency",
                 "confidence_x_predicted_sufficiency"]
    boot = {c: [] for c in contrasts}; gate = []
    for _ in range(DRAWS):
        x = pd.concat([groups[projects[i]] for i in rng.integers(0, len(projects), len(projects))],
                      ignore_index=True)
        base = aurc(x, "confidence")
        for c in contrasts:
            boot[c].append(aurc(x, c) - base)
        gate.append(gate_minus_confidence(x))
    paired = [{"contrast": f"{c} minus confidence (AURC)", "estimate": aurc(d, c) - aurc(d, "confidence"),
               "ci95_low": float(np.percentile(boot[c], 2.5)), "ci95_high": float(np.percentile(boot[c], 97.5))}
              for c in contrasts]
    accepted = d.sufficient == 1; k = int(accepted.sum())
    paired.append({"contrast": "ORACLE accept human-sufficient minus confidence top-k risk (k=157)",
                   "estimate": gate_minus_confidence(d),
                   "ci95_low": float(np.percentile(gate, 2.5)), "ci95_high": float(np.percentile(gate, 97.5))})
    diagnostics = {
        "reports": len(d), "projects": len(projects), "errors": int((1 - d.correct).sum()),
        "errors_on_human_insufficient": int((1 - d.correct[~accepted]).sum()),
        "human_sufficient_gate": {"accepted": k, "errors": int((1 - d.correct[accepted]).sum()),
                                  "risk": float(1 - d.correct[accepted].mean()),
                                  "confidence_topk_risk": float(risk_curve(d, "confidence")[k - 1])},
        "roc_auc_confidence_for_human_sufficiency": float(roc_auc_score(d.sufficient, d.confidence)),
        "roc_auc_predicted_sufficiency_for_human_sufficiency": float(roc_auc_score(d.sufficient, d.p_sufficient)),
        "roc_auc_human_sufficiency_for_correctness": float(roc_auc_score(d.correct, d.sufficient)),
    }
    pd.DataFrame(rows).to_csv(OUT / "aurc.csv", index=False)
    pd.DataFrame(paired).to_csv(OUT / "paired_project_bootstrap.csv", index=False)
    (OUT / "diagnostics.json").write_text(json.dumps(diagnostics, indent=2))
    (OUT / "manifest.json").write_text(json.dumps({
        "run_id": "rq2_sufficiency_oracle_v1", "status": "exploratory post-hoc diagnostic, not prespecified",
        "input": str(SRC), "input_sha256": hashlib.sha256(SRC.read_bytes()).hexdigest(),
        "bootstrap": {"type": "paired project-cluster percentile", "draws": DRAWS, "seed": SEED},
        "tie_break": "URL ascending", "oracle_note": "human sufficiency labels are unavailable at inference",
        "python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__}, indent=2))
    print(pd.DataFrame(rows).to_string(index=False)); print(pd.DataFrame(paired).to_string(index=False))
    print(json.dumps(diagnostics, indent=2))

if __name__ == "__main__":
    main()
