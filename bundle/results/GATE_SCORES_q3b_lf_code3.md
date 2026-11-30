# Gate scores [q3b_lf_code3] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.642 [0.607, 0.678] | -2.77 | -3.72 | 1.8% / 0.6% | 12.5% | 7.6% |
| retrieved | 0.574 [0.542, 0.610] | -0.69 | -1.17 | 38.6% / 28.7% | 8.1% | 5.1% |
| random | 0.608 [0.581, 0.635] | -1.80 | -2.67 | 18.3% / 11.8% | 8.0% | 5.0% |
| flipped | 0.566 [0.536, 0.600] | -0.84 | -1.22 | 34.7% / 24.3% | 6.9% | 4.4% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.619] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.579 [0.542, 0.616] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: -0.068 [-0.102, -0.033]
- random - no exemplar: -0.034 [-0.070, +0.002]
- flipped - no exemplar: -0.076 [-0.110, -0.042]
- retrieved - random: -0.034 [-0.073, +0.004]
- flipped - retrieved: -0.008 [-0.040, +0.022]
- retrieved model - kNN-label-only baseline: -0.017 [-0.060, +0.027]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.580 [0.546, 0.618] | 0.546 [0.473, 0.624] |
| random | 0.608 [0.580, 0.638] | 0.648 [0.567, 0.726] |
| flipped | 0.564 [0.531, 0.600] | 0.568 [0.493, 0.642] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL REDUCES RANKING QUALITY: AUC retrieved - none = -0.068 [-0.102, -0.033]
- INCONCLUSIVE (interval spans the +/-0.02 margin): flipped - retrieved = -0.008 [-0.040, +0.022]
- INCONCLUSIVE (interval spans the +/-0.02 margin): retrieved model - kNN-label baseline = -0.017 [-0.060, +0.027]