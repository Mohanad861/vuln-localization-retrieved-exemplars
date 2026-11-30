# Gate scores [q15b] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.695 [0.663, 0.729] | -2.93 | -3.68 | 0.0% / 0.0% | 15.6% | 9.4% |
| retrieved | 0.623 [0.581, 0.665] | -2.67 | -3.17 | 0.0% / 0.0% | 9.0% | 5.6% |
| random | 0.636 [0.606, 0.668] | -3.14 | -3.70 | 0.0% / 0.0% | 10.8% | 6.7% |
| flipped | 0.636 [0.596, 0.677] | -2.67 | -3.28 | 0.2% / 0.4% | 11.1% | 6.8% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: -0.072 [-0.097, -0.047]
- random - no exemplar: -0.059 [-0.082, -0.036]
- flipped - no exemplar: -0.059 [-0.082, -0.033]
- retrieved - random: -0.014 [-0.045, +0.017]
- flipped - retrieved: +0.013 [+0.001, +0.026]
- retrieved model - kNN-label-only baseline: +0.031 [-0.014, +0.076]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.606 [0.548, 0.661] | 0.601 [0.556, 0.648] |
| random | 0.613 [0.575, 0.652] | 0.663 [0.622, 0.702] |
| flipped | 0.600 [0.559, 0.644] | 0.612 [0.552, 0.669] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL REDUCES RANKING QUALITY: AUC retrieved - none = -0.072 [-0.097, -0.047]
- INCONCLUSIVE (interval spans the +/-0.02 margin): flipped - retrieved = +0.013 [+0.001, +0.026]
- INCONCLUSIVE (interval spans the +/-0.02 margin): retrieved model - kNN-label baseline = +0.031 [-0.014, +0.076]