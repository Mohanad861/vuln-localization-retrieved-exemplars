# Gate scores [q7b] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.669 [0.635, 0.704] | -7.99 | -8.59 | 0.0% / 0.0% | 17.1% | 10.1% |
| retrieved | 0.648 [0.598, 0.698] | -6.51 | -7.63 | 0.7% / 0.0% | 15.8% | 9.5% |
| random | 0.621 [0.584, 0.662] | -8.07 | -8.79 | 0.0% / 0.0% | 15.5% | 9.3% |
| flipped | 0.638 [0.602, 0.675] | -6.52 | -7.46 | 0.4% / 0.3% | 8.7% | 5.4% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: -0.021 [-0.058, +0.019]
- random - no exemplar: -0.048 [-0.071, -0.023]
- flipped - no exemplar: -0.031 [-0.062, +0.004]
- retrieved - random: +0.027 [-0.011, +0.066]
- flipped - retrieved: -0.010 [-0.042, +0.018]
- retrieved model - kNN-label-only baseline: +0.056 [-0.001, +0.118]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.675 [0.616, 0.735] | 0.657 [0.610, 0.705] |
| random | 0.599 [0.554, 0.646] | 0.670 [0.620, 0.722] |
| flipped | 0.573 [0.529, 0.622] | 0.654 [0.598, 0.708] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- INCONCLUSIVE (interval spans the +/-0.02 margin): AUC retrieved - none = -0.021 [-0.058, +0.019]
- INCONCLUSIVE (interval spans the +/-0.02 margin): flipped - retrieved = -0.010 [-0.042, +0.018]
- INCONCLUSIVE (interval spans the +/-0.02 margin): retrieved model - kNN-label baseline = +0.056 [-0.001, +0.118]