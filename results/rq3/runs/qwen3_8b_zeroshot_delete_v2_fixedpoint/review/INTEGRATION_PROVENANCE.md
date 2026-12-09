# Qwen3 Fixed-Point Deletion Import Provenance

This versioned run contains the three saved conditions supplied with the
fixed-point deletion handoff: full deletion, report deletion, and title-only
normal. All 1,107 prediction rows align by URL with frozen gold labels,
projects, and canonical folds. The independent audit's frozen-input hashes,
notebook input-function hash, effective text/chat hash replay, zero residual
selection-keyword matches, and zero deletion-input placeholders are recorded
in `import_audit.json`. The original V1 normal and placeholder-masked outputs
remain unchanged.

The three prediction CSVs, their metric JSON files, the run manifest, and
summary table are byte-identical to their source ZIP members. The source
notebook and independent audit are preserved privately; a public notebook
derivative with execution outputs removed is available at
[`notebooks/qwen3_8b_zeroshot_delete_v2_fixedpoint.ipynb`](../../../../../notebooks/qwen3_8b_zeroshot_delete_v2_fixedpoint.ipynb).
Source and
derivative hashes are in `source_hashes.json`. The public import passed checks
for machine-specific paths, credentials, personal email addresses, and
private IP addresses.

Repository-standard paired intervals use sorted project identifiers and
5,000 integer project-index bootstrap draws with NumPy `default_rng(42)`.
The independent audit used paired multinomial project resampling. The two
interval implementations produce slightly different endpoints; both support
the same direction and substantive conclusion. Registered intervals are
reported in the research tables and both sets of endpoints are retained in
`import_audit.json`.

The audit verifies saved files and text/chat hashes; it does not reproduce
model generation. Deletion is a sensitivity intervention that can remove
legitimate diagnostic evidence as well as selection-associated terms.
Archived text is not verified to be a filing-time snapshot.
