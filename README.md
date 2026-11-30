<!-- release v1.0.0 -->
Archive DOI: https://doi.org/10.5281/zenodo.24686406

Code repository: https://github.com/Mohanad861/vuln-localization-retrieved-exemplars

# Reproduction package: retrieved exemplars for line-level vulnerability localization
IJIES Paper ID 20267279 (revised version).

## Contents
- `study/` original pipeline: data build (step1), 25 training/inference runs (step2), analysis (step3), packaging (step4), selftest. LLaMA-Factory is required for training (`find_llamafactory_python.py`, `requirements.txt`).
- `revision/` scripts for the reviewer-requested analyses (see below).
- `analysis/` the exact scripts that produced the numbers in the revised manuscript (statistics, estimator/margin sensitivity, dataset audit, project/year strata, precision projection) with their JSON outputs; `FINDINGS_NOTES.md` lists every computed value.
- `bundle/` genuine results of the 25 runs: `data/` (ledger, train/test metadata with CVE groups, dataset report), `results/` (per_sample.csv, summary, sensitivity, hardware, status), `configs/`, `runs/<run>/pred_compact.jsonl` (raw compact predictions), training logs and run results. Adapter weight files are not included (size); regenerate by running step2, or obtain them from the release page.
- `audit_lists/` machine-readable listings of the 19 high-similarity pairs (Appendix C) and the 13 gold-in-exemplar queries (Appendix D).

## Provenance
Run `python revision/make_manifest.py` in the full working directory (with adapters present) to write `PROVENANCE.json` with SHA-256 of every dataset, configuration, adapter and prediction file. `bundle/runs/status.json` records runtime and prompt audit per run. The pipeline refuses to analyse a prediction file without the marker written by genuine inference. Earlier synthetic placeholder predictions are not part of this package.

## Reproducing the paper's numbers (CPU only, minutes)
Place `bundle/` as the results folder used by `analysis/lib1.py`, then run `analysis/stats3.py`, `est_tab.py`, `audit1.py`, `audit2.py`. Paths at the top of `lib1.py` may need adjusting.

## Revision experiments (need the GPU and the adapters; RTX 3080 Ti 16 GB reference)
1. `python revision/step5_revision_runs.py --build` then `--dry-run --tier 1` (check the plan: 20 runs).
2. `python revision/step5_revision_runs.py --tier 1` : inference-only interventions (remove, replace, relabel, wrong lines, oracle), crossed comment cells and the untuned prompting control; each run is about 30-50 min; resumable.
3. `python revision/step5_revision_runs.py --tier 2` : adds more cells (33 runs in total).
4. Optional training runs: `--heavy vulonly_null` (vulnerable-only without exemplar, three seeds, 6-10 h each) and `--heavy seeds` (seeds 44 and 55 for null, retrieved, random; retrieved up to about 30 h each). Fix the margin (+-2.5) before running.
5. `python revision/step6_analyze_revision.py` : writes `revision_results.json` and `REVISION_SUMMARY.md` (paired cluster bootstrap, crossed 2x2 table with interaction, untuned control).
6. `python revision/step7_audit_split.py` : cross-split audit after the four transformations (exact and semantic duplicates, function-name overlap, blank CVE, project listing). `step7b_sensitivity.py` : strata sensitivity.
7. `python revision/step8_manual_audit.py` : 60-item stratified sample sheet, codebook and Cohen's kappa for two raters.

## Chat template
`template/vuln_detector_template.py` contains the complete definition of the custom `vuln_detector` template (LLaMA-Factory 0.9.5.dev0). Append it to `src/llamafactory/data/template.py` of your LLaMA-Factory checkout before running any `llamafactory-cli` configuration; all YAML files refer to it by name (`template: vuln_detector`). Packing is off and `cutoff_len` is 3328 in the YAML files.

## Known environment issue
With torch 2.6.0+cu124, LLaMA-Factory fails to start (`OSError: [WinError 127]` while importing torchaudio) if torchaudio is a different version. Install the matching one: `pip install torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu124`.


## Verify this release (CPU, minutes)
- `python analysis/scorer_independent.py --bundle bundle` re-scores every released prediction with an independent implementation and compares with `bundle/results/per_sample.csv` (result of the check at build time: `bundle/results/independent_scorer_check.txt`).
- `SHA256SUMS` lists the SHA-256 of every file; check one file with `Get-FileHash <file> -Algorithm SHA256` (Windows) or `sha256sum -c SHA256SUMS` (Linux).
- `PROVENANCE.json` gives, per run, whether the genuine-inference marker was present, the number of raw prediction rows and the hashes of the raw predictions, compact predictions and adapter.
- Adapter weight files are in the separate archive `adapters` (hashes in `SHA256SUMS_adapters.txt`).
- `RELEASE_REPORT.md` maps every item requested by the reviewers to the files that contain it.
