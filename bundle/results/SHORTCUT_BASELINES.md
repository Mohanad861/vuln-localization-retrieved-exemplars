# Shortcut baselines on Big-Vul (trained on the study's training split, scored on its test split)

Training functions: 7806 (3903 vulnerable). Gate test set: 1910 functions (955 vulnerable). 95% CIs are CVE-cluster bootstrap (B=2000).

## A. Detection (AUC)

| Baseline | AUC [95% CI] |
|---|---|
| length_chars | 0.686 [0.651, 0.721] |
| n_lines | 0.659 [0.619, 0.698] |
| tfidf_word_LR | 0.720 [0.688, 0.751] |
| tfidf_char_LR | 0.812 [0.785, 0.837] |
| style_features_GBM | 0.895 [0.870, 0.919] |
| tfidf_cosine_kNN_k1 | 0.585 [0.558, 0.612] |
| tfidf_cosine_kNN_k5 | 0.670 [0.639, 0.703] |
| tfidf_cosine_kNN_k25 | 0.715 [0.679, 0.750] |

## B. Localisation on the vulnerable test functions (exact set match, line-F1)

| Baseline | exact % | line F1 % |
|---|---|---|
| all_lines | 0.0 | 25.9 |
| random_k | 1.4 | 13.6 |
| position_prior_top_bin | 4.0 | 16.4 |
| line_LR_top1 | 7.1 | 15.2 |
| line_LR_threshold | 5.5 | 22.1 |

## B2. Same comparison on sets of DISTINCT LINE TEXTS (like for like with the adapters) and by gold-set size

| Method | exact % | line F1 % | 1 line: exact / F1 | 2-3 lines | 4-9 lines | 10+ lines |
|---|---|---|---|---|---|---|
| all_lines | 0.0 | 27.9 | 0.0 / 13.9 | 0.0 / 28.0 | 0.0 / 49.8 | 0.0 / 77.1 |
| random_k | 1.5 | 14.2 | 1.8 / 8.8 | 2.2 / 17.3 | 0.0 / 21.7 | 0.0 / 17.5 |
| position_prior_top_bin | 4.0 | 17.2 | 8.2 / 13.0 | 0.4 / 17.7 | 0.0 / 24.5 | 0.0 / 26.8 |
| line_LR_top1 | 7.2 | 15.5 | 15.0 / 15.0 | 0.4 / 17.6 | 0.0 / 14.7 | 0.0 / 10.4 |
| line_LR_threshold | 5.8 | 22.7 | 9.5 / 17.5 | 3.3 / 25.0 | 1.6 / 30.6 | 0.0 / 28.3 |
| adapter:null_s11/generated_pr | 79.2 | 88.2 | 92.9 / 95.8 | 76.2 / 86.9 | 59.8 / 78.0 | 39.1 / 61.9 |
| adapter:null_s22/generated_pr | 80.5 | 89.3 | 94.9 / 96.9 | 77.3 / 87.9 | 59.2 / 78.5 | 43.5 / 65.2 |
| adapter:null_s33/generated_pr | 80.1 | 89.1 | 93.8 / 95.9 | 75.1 / 87.0 | 62.0 / 80.5 | 47.8 / 68.1 |

Stratum sizes: 1 line: 452, 2-3 lines: 273, 4-9 lines: 184, 10+ lines: 46

Reference (the study): LLM exact match on the same vulnerable test functions = 79.6 % (no-exemplar adapter, 3 seeds); detection AUC 0.992.
Reading rule: if a cheap baseline gets within a few points of the LLM, the headline is a dataset shortcut; if it is far below, the LLM is doing something surface statistics cannot.