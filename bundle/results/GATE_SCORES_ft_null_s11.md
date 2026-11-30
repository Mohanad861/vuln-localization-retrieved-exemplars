# Gate scores [ft_null_s11] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.991 [0.985, 0.995] | +12.22 | -5.59 | 94.1% / 1.4% | 95.3% | 38.7% |
| retrieved | 0.873 [0.854, 0.892] | +11.82 | +0.63 | 97.1% / 38.0% | 27.3% | 15.3% |
| random | 0.873 [0.855, 0.892] | +11.48 | +0.96 | 96.3% / 42.8% | 34.3% | 18.5% |
| flipped | 0.887 [0.868, 0.904] | +11.80 | +1.26 | 96.9% / 39.3% | 41.7% | 21.6% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: -0.118 [-0.136, -0.101]
- random - no exemplar: -0.118 [-0.135, -0.101]
- flipped - no exemplar: -0.104 [-0.122, -0.089]
- retrieved - random: -0.000 [-0.022, +0.021]
- flipped - retrieved: +0.014 [+0.007, +0.021]
- retrieved model - kNN-label-only baseline: +0.282 [+0.255, +0.309]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.698 [0.659, 0.735] | 0.980 [0.965, 0.993] |
| random | 0.745 [0.715, 0.776] | 0.986 [0.977, 0.993] |
| flipped | 0.979 [0.961, 0.992] | 0.750 [0.710, 0.785] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL REDUCES RANKING QUALITY: AUC retrieved - none = -0.118 [-0.136, -0.101]
- INCONCLUSIVE (interval spans the +/-0.02 margin): flipped - retrieved = +0.014 [+0.007, +0.021]
- The model does MORE than copy the neighbour's label: retrieved model - kNN-label baseline = +0.282 [+0.255, +0.309]