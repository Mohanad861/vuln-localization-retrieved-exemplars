# Gate scores [ft_null_s33] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.991 [0.985, 0.996] | +11.65 | -5.82 | 94.8% / 1.8% | 95.9% | 38.8% |
| retrieved | 0.870 [0.850, 0.890] | +11.71 | +0.94 | 97.6% / 38.5% | 28.3% | 15.7% |
| random | 0.876 [0.856, 0.894] | +11.31 | +1.12 | 96.3% / 42.9% | 37.9% | 20.0% |
| flipped | 0.888 [0.869, 0.907] | +11.61 | +1.59 | 97.2% / 44.0% | 36.4% | 19.4% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: -0.121 [-0.141, -0.102]
- random - no exemplar: -0.116 [-0.133, -0.098]
- flipped - no exemplar: -0.103 [-0.121, -0.086]
- retrieved - random: -0.005 [-0.028, +0.018]
- flipped - retrieved: +0.018 [+0.011, +0.026]
- retrieved model - kNN-label-only baseline: +0.279 [+0.250, +0.308]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.703 [0.661, 0.743] | 0.983 [0.971, 0.993] |
| random | 0.758 [0.726, 0.789] | 0.985 [0.976, 0.992] |
| flipped | 0.980 [0.965, 0.992] | 0.770 [0.731, 0.808] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL REDUCES RANKING QUALITY: AUC retrieved - none = -0.121 [-0.141, -0.102]
- INCONCLUSIVE (interval spans the +/-0.02 margin): flipped - retrieved = +0.018 [+0.011, +0.026]
- The model does MORE than copy the neighbour's label: retrieved model - kNN-label baseline = +0.279 [+0.250, +0.308]