# Gate scores [ft_null_s22] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.993 [0.988, 0.997] | +11.94 | -7.03 | 95.0% / 2.6% | 96.0% | 38.8% |
| retrieved | 0.885 [0.867, 0.903] | +11.78 | +1.13 | 98.0% / 42.2% | 33.3% | 18.0% |
| random | 0.887 [0.869, 0.906] | +11.09 | +0.96 | 96.6% / 45.8% | 43.9% | 22.5% |
| flipped | 0.913 [0.897, 0.929] | +11.60 | +1.81 | 97.9% / 51.4% | 53.3% | 26.1% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: -0.107 [-0.125, -0.091]
- random - no exemplar: -0.105 [-0.121, -0.088]
- flipped - no exemplar: -0.079 [-0.094, -0.065]
- retrieved - random: -0.002 [-0.023, +0.018]
- flipped - retrieved: +0.028 [+0.021, +0.035]
- retrieved model - kNN-label-only baseline: +0.294 [+0.267, +0.322]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.727 [0.688, 0.765] | 0.984 [0.973, 0.993] |
| random | 0.776 [0.743, 0.809] | 0.983 [0.974, 0.992] |
| flipped | 0.980 [0.963, 0.993] | 0.803 [0.765, 0.838] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL REDUCES RANKING QUALITY: AUC retrieved - none = -0.107 [-0.125, -0.091]
- FLIPPED-LABEL EXEMPLAR IMPROVES RANKING (unexpected): flipped - retrieved = +0.028 [+0.021, +0.035]
- The model does MORE than copy the neighbour's label: retrieved model - kNN-label baseline = +0.294 [+0.267, +0.322]