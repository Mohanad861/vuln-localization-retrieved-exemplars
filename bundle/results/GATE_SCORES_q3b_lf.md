# Gate scores [q3b_lf] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.642 [0.607, 0.678] | -2.77 | -3.72 | 1.8% / 0.6% | 12.5% | 7.6% |
| retrieved | 0.562 [0.524, 0.600] | -3.38 | -3.91 | 9.3% / 3.7% | 11.9% | 7.3% |
| random | 0.584 [0.554, 0.614] | -5.44 | -5.98 | 0.5% / 0.4% | 8.2% | 5.1% |
| flipped | 0.473 [0.437, 0.512] | -4.06 | -3.84 | 2.0% / 3.1% | 4.6% | 3.0% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: -0.081 [-0.120, -0.040]
- random - no exemplar: -0.058 [-0.095, -0.021]
- flipped - no exemplar: -0.169 [-0.214, -0.123]
- retrieved - random: -0.023 [-0.068, +0.025]
- flipped - retrieved: -0.089 [-0.124, -0.054]
- retrieved model - kNN-label-only baseline: -0.030 [-0.072, +0.014]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.562 [0.510, 0.615] | 0.485 [0.437, 0.532] |
| random | 0.550 [0.510, 0.589] | 0.630 [0.590, 0.671] |
| flipped | 0.428 [0.384, 0.476] | 0.595 [0.553, 0.638] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL REDUCES RANKING QUALITY: AUC retrieved - none = -0.081 [-0.120, -0.040]
- A LYING EXEMPLAR DEGRADES RANKING: flipped - retrieved = -0.089 [-0.124, -0.054]
- INCONCLUSIVE (interval spans the +/-0.02 margin): retrieved model - kNN-label baseline = -0.030 [-0.072, +0.014]