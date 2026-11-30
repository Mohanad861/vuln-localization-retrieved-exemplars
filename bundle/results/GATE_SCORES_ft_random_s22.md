# Gate scores [ft_random_s22] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.991 [0.985, 0.996] | +9.24 | -5.38 | 94.2% / 1.7% | 95.8% | 38.8% |
| retrieved | 0.990 [0.985, 0.995] | +10.58 | -5.90 | 94.6% / 2.4% | 95.9% | 38.8% |
| random | 0.992 [0.987, 0.996] | +10.70 | -5.70 | 95.2% / 2.0% | 96.5% | 39.0% |
| flipped | 0.991 [0.986, 0.995] | +10.61 | -5.94 | 94.7% / 2.3% | 96.1% | 38.9% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: -0.001 [-0.003, +0.002]
- random - no exemplar: +0.001 [-0.000, +0.003]
- flipped - no exemplar: +0.000 [-0.002, +0.003]
- retrieved - random: -0.002 [-0.004, +0.000]
- flipped - retrieved: +0.001 [+0.000, +0.002]
- retrieved model - kNN-label-only baseline: +0.399 [+0.372, +0.426]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.990 [0.983, 0.995] | 0.991 [0.985, 0.997] |
| random | 0.990 [0.983, 0.996] | 0.995 [0.990, 0.998] |
| flipped | 0.993 [0.987, 0.997] | 0.990 [0.983, 0.995] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL DOES NOT MATERIALLY CHANGE RANKING QUALITY (|dAUC|<0.02): it shifts the operating point only: AUC retrieved - none = -0.001 [-0.003, +0.002]
- A lying exemplar does not materially change AUC (|dAUC|<0.02): flipped - retrieved = +0.001 [+0.000, +0.002]
- The model does MORE than copy the neighbour's label: retrieved model - kNN-label baseline = +0.399 [+0.372, +0.426]