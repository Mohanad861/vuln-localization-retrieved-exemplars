# Gate scores [dsc67] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.642 [0.589, 0.689] | +1.23 | +0.98 | 97.7% / 96.9% | 13.9% | 8.4% |
| retrieved | 0.561 [0.529, 0.593] | +2.84 | +2.70 | 100.0% / 100.0% | 6.3% | 4.0% |
| random | 0.495 [0.466, 0.523] | +2.75 | +2.77 | 100.0% / 100.0% | 5.3% | 3.4% |
| flipped | 0.510 [0.478, 0.541] | +2.82 | +2.81 | 100.0% / 100.0% | 5.9% | 3.7% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: -0.081 [-0.127, -0.035]
- random - no exemplar: -0.147 [-0.197, -0.093]
- flipped - no exemplar: -0.132 [-0.194, -0.067]
- retrieved - random: +0.066 [+0.026, +0.110]
- flipped - retrieved: -0.051 [-0.085, -0.015]
- retrieved model - kNN-label-only baseline: -0.031 [-0.067, +0.006]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.489 [0.447, 0.533] | 0.592 [0.548, 0.635] |
| random | 0.479 [0.442, 0.517] | 0.508 [0.470, 0.544] |
| flipped | 0.557 [0.509, 0.605] | 0.468 [0.420, 0.516] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL REDUCES RANKING QUALITY: AUC retrieved - none = -0.081 [-0.127, -0.035]
- A LYING EXEMPLAR DEGRADES RANKING: flipped - retrieved = -0.051 [-0.085, -0.015]
- INCONCLUSIVE (interval spans the +/-0.02 margin): retrieved model - kNN-label baseline = -0.031 [-0.067, +0.006]