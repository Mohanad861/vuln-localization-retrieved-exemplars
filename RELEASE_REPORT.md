# Release report v1.0.0

created 2026-11-29 11:28:24 UTC; python 3.10.0

## Counts

- study (scripts): 47
- revision: 10
- analysis: 13
- template: 1
- audit_lists: 3
- bundle/data: 82
- bundle/configs: 113
- bundle/logs: 110
- bundle/results: 525
- runs: 74
- adapters (weight files): 33
- files with the Windows user name replaced by USER: 110

## Items requested by the reviewers

| Item | Files | Status |
|---|---|---|
| Preparation ledger and exclusion masks | 1 (e.g. bundle/data/data_report.json) | OK |
| CVE and duplicate group assignments | 5 (e.g. audit_lists/gold_in_exemplar_queries_13.csv) | OK |
| Exact train/test indices | 6 (e.g. bundle/data/meta_test.json) | OK |
| Prompts and retrieved neighbours (+ similarity) | 14 (e.g. bundle/data/gate_retrieved.json) | OK |
| Random-exemplar draws | 9 (e.g. meta_test.json field: rnd_id) | OK |
| Transformed gold lines / transformed inputs | 9 (e.g. bundle/data/test_base_unannotated.json) | OK |
| Training configurations (checkpoint rule: adapter after the final epoch) | 33 (e.g. bundle/configs/comments_s11_train.yaml) | OK |
| Prediction configurations | 74 (e.g. bundle/configs/comments_s11_predict.yaml) | OK |
| Raw generated predictions | 71 (e.g. bundle/runs/comments_s11/pred/generated_predictions.jsonl) | OK |
| Scorer and its tests | 4 (e.g. analysis/scorer_independent.py) | OK |
| Cluster and seed inference scripts | 5 (e.g. analysis/stats1.py) | OK |
| Run identifiers, logs and run status | 145 (e.g. bundle/logs/comments_s11_predict.log) | OK |
| Hashes and provenance | 2 (e.g. PROVENANCE.json) | OK |

## Runs released on log/runtime evidence instead of the marker file

These runs have no REAL_PREDICTION.ok marker (it was introduced for the main runs). Their predictions are released because the prediction log, a positive predict_runtime and non-empty predictions are present. State this in the paper/README.

- null_s44
- null_s55
- random_s44
- random_s55
- retrieved_s44
- retrieved_s55
- x_cross_orig_to_strip__null_s11
- x_cross_orig_to_strip__null_s22
- x_cross_orig_to_strip__null_s33
- x_cross_strip_to_orig__comments_s11
- x_cross_strip_to_orig__comments_s22
- x_cross_strip_to_orig__comments_s33
- x_iv_oracle__retrieved_s11
- x_iv_oracle__retrieved_s22
- x_iv_oracle__retrieved_s33
- x_iv_random__retrieved_s11
- x_iv_random__retrieved_s22
- x_iv_random__retrieved_s33
- x_iv_relabel__retrieved_s11
- x_iv_relabel__retrieved_s22
- x_iv_relabel__retrieved_s33
- x_iv_remove__retrieved_s11
- x_iv_remove__retrieved_s22
- x_iv_remove__retrieved_s33
- x_iv_unannot__retrieved_s11
- x_iv_unannot__retrieved_s22
- x_iv_unannot__retrieved_s33
- x_iv_wronglines__retrieved_s11
- x_iv_wronglines__retrieved_s22
- x_iv_wronglines__retrieved_s33
- x_nulladapter_oracle__null_s11
- x_nulladapter_oracle__null_s22
- x_nulladapter_oracle__null_s33
- x_nulladapter_retrieved__null_s11
- x_nulladapter_retrieved__null_s22
- x_nulladapter_retrieved__null_s33
- x_untuned__oracle
- x_untuned__random
- x_untuned__retrieved

## Independent scorer check

runs in per_sample.csv: 25; runs without raw/compact predictions: 0 [] | items re-scored: 47750; mismatches: 0

## Problems that need your attention

- run 'klcwe_s11': predictions present but NO REAL_PREDICTION.ok marker -> predictions left OUT of the package
- run 'klcwe_s22': predictions present but NO REAL_PREDICTION.ok marker -> predictions left OUT of the package
- run 'klcwe_s33': predictions present but NO REAL_PREDICTION.ok marker -> predictions left OUT of the package
