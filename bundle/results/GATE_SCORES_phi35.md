# Gate scores [phi35] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.634 [0.600, 0.670] | -4.59 | -8.47 | 28.4% / 16.4% | 8.0% | 5.0% |
| retrieved | 0.610 [0.571, 0.648] | -5.50 | -9.64 | 28.3% / 19.7% | 8.6% | 5.4% |
| random | 0.607 [0.579, 0.635] | -9.41 | -13.56 | 11.1% / 7.9% | 6.3% | 4.0% |
| flipped | 0.530 [0.492, 0.572] | -5.79 | -7.11 | 21.2% / 23.7% | 3.1% | 2.0% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: -0.024 [-0.056, +0.007]
- random - no exemplar: -0.028 [-0.057, -0.001]
- flipped - no exemplar: -0.105 [-0.140, -0.066]
- retrieved - random: +0.004 [-0.033, +0.042]
- flipped - retrieved: -0.081 [-0.121, -0.037]
- retrieved model - kNN-label-only baseline: +0.019 [-0.017, +0.055]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.533 [0.476, 0.589] | 0.599 [0.553, 0.643] |
| random | 0.569 [0.533, 0.608] | 0.676 [0.634, 0.719] |
| flipped | 0.532 [0.487, 0.575] | 0.619 [0.563, 0.673] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- INCONCLUSIVE (interval spans the +/-0.02 margin): AUC retrieved - none = -0.024 [-0.056, +0.007]
- A LYING EXEMPLAR DEGRADES RANKING: flipped - retrieved = -0.081 [-0.121, -0.037]
- INCONCLUSIVE (interval spans the +/-0.02 margin): retrieved model - kNN-label baseline = +0.019 [-0.017, +0.055]