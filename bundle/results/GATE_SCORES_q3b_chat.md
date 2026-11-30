# Gate scores [q3b_chat] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.638 [0.601, 0.676] | -1.83 | -2.46 | 1.8% / 0.8% | 10.7% | 6.6% |
| retrieved | 0.547 [0.505, 0.590] | -3.89 | -4.28 | 3.8% / 1.7% | 10.7% | 6.6% |
| random | 0.594 [0.566, 0.624] | -6.02 | -6.53 | 0.0% / 0.0% | 10.3% | 6.4% |
| flipped | 0.516 [0.479, 0.555] | -4.31 | -4.43 | 1.2% / 1.2% | 6.0% | 3.8% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: -0.092 [-0.134, -0.048]
- random - no exemplar: -0.044 [-0.079, -0.008]
- flipped - no exemplar: -0.123 [-0.167, -0.078]
- retrieved - random: -0.047 [-0.096, +0.002]
- flipped - retrieved: -0.031 [-0.056, -0.007]
- retrieved model - kNN-label-only baseline: -0.045 [-0.095, +0.007]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.604 [0.547, 0.659] | 0.455 [0.407, 0.503] |
| random | 0.569 [0.533, 0.605] | 0.624 [0.582, 0.666] |
| flipped | 0.452 [0.409, 0.498] | 0.608 [0.562, 0.654] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL REDUCES RANKING QUALITY: AUC retrieved - none = -0.092 [-0.134, -0.048]
- A LYING EXEMPLAR DEGRADES RANKING: flipped - retrieved = -0.031 [-0.056, -0.007]
- INCONCLUSIVE (interval spans the +/-0.02 margin): retrieved model - kNN-label baseline = -0.045 [-0.095, +0.007]