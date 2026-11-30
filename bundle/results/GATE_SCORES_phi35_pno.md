# Gate scores [phi35, alt score] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = -log P(first answer token = 'No'): any answer that does not open with the clean answer counts as vulnerable-leaning (the 's>0' and precision-at-0 columns are not meaningful for this score). AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.662 [0.626, 0.698] | +1.27 | +0.62 | 100.0% / 100.0% | 14.2% | 8.6% |
| retrieved | 0.635 [0.595, 0.673] | +2.00 | +1.17 | 100.0% / 99.1% | 14.2% | 8.6% |
| random | 0.625 [0.597, 0.654] | +0.94 | +0.52 | 99.4% / 97.6% | 10.4% | 6.4% |
| flipped | 0.549 [0.507, 0.591] | +1.39 | +1.27 | 99.7% / 99.6% | 5.1% | 3.3% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: -0.027 [-0.054, -0.000]
- random - no exemplar: -0.038 [-0.064, -0.013]
- flipped - no exemplar: -0.114 [-0.143, -0.080]
- retrieved - random: +0.010 [-0.023, +0.045]
- flipped - retrieved: -0.086 [-0.122, -0.047]
- retrieved model - kNN-label-only baseline: +0.043 [+0.008, +0.076]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.578 [0.517, 0.634] | 0.619 [0.573, 0.663] |
| random | 0.600 [0.561, 0.636] | 0.691 [0.651, 0.732] |
| flipped | 0.555 [0.511, 0.601] | 0.620 [0.560, 0.679] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL REDUCES RANKING QUALITY: AUC retrieved - none = -0.027 [-0.054, -0.000]
- A LYING EXEMPLAR DEGRADES RANKING: flipped - retrieved = -0.086 [-0.122, -0.047]
- The model does MORE than copy the neighbour's label: retrieved model - kNN-label baseline = +0.043 [+0.008, +0.076]