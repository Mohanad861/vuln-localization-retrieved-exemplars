# Gate scores [q3b_lf_unix3] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.642 [0.607, 0.678] | -2.77 | -3.72 | 1.8% / 0.6% | 12.5% | 7.6% |
| retrieved | 0.595 [0.550, 0.641] | -0.49 | -1.07 | 43.5% / 29.4% | 8.7% | 5.4% |
| random | 0.592 [0.563, 0.619] | -1.94 | -2.69 | 17.7% / 12.0% | 4.5% | 2.9% |
| flipped | 0.575 [0.543, 0.608] | -0.76 | -1.29 | 33.6% / 25.4% | 8.4% | 5.2% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.657 [0.626, 0.684] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.673 [0.634, 0.715] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: -0.047 [-0.085, -0.008]
- random - no exemplar: -0.051 [-0.085, -0.018]
- flipped - no exemplar: -0.067 [-0.099, -0.035]
- retrieved - random: +0.004 [-0.044, +0.050]
- flipped - retrieved: -0.020 [-0.056, +0.016]
- retrieved model - kNN-label-only baseline: -0.061 [-0.110, -0.012]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.584 [0.538, 0.632] | 0.571 [0.489, 0.653] |
| random | 0.585 [0.554, 0.614] | 0.649 [0.579, 0.716] |
| flipped | 0.582 [0.546, 0.620] | 0.531 [0.469, 0.595] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL REDUCES RANKING QUALITY: AUC retrieved - none = -0.047 [-0.085, -0.008]
- INCONCLUSIVE (interval spans the +/-0.02 margin): flipped - retrieved = -0.020 [-0.056, +0.016]
- The model is WORSE than just copying the neighbour's label: retrieved model - kNN-label baseline = -0.061 [-0.110, -0.012]