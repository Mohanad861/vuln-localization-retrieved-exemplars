# Gate scores [ft_retrieved_s22] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.991 [0.986, 0.995] | +10.08 | -4.98 | 95.4% / 2.9% | 95.9% | 38.8% |
| retrieved | 0.993 [0.988, 0.996] | +11.30 | -6.18 | 94.8% / 2.1% | 95.7% | 38.8% |
| random | 0.990 [0.985, 0.995] | +11.15 | -6.40 | 94.9% / 1.5% | 95.8% | 38.8% |
| flipped | 0.987 [0.980, 0.993] | +11.19 | -5.71 | 94.6% / 3.5% | 94.6% | 38.5% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: +0.002 [-0.001, +0.004]
- random - no exemplar: -0.001 [-0.002, +0.001]
- flipped - no exemplar: -0.004 [-0.007, -0.001]
- retrieved - random: +0.002 [-0.000, +0.005]
- flipped - retrieved: -0.005 [-0.009, -0.002]
- retrieved model - kNN-label-only baseline: +0.401 [+0.374, +0.428]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.993 [0.989, 0.997] | 0.991 [0.985, 0.996] |
| random | 0.988 [0.981, 0.995] | 0.993 [0.987, 0.997] |
| flipped | 0.988 [0.979, 0.995] | 0.992 [0.986, 0.996] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL DOES NOT MATERIALLY CHANGE RANKING QUALITY (|dAUC|<0.02): it shifts the operating point only: AUC retrieved - none = +0.002 [-0.001, +0.004]
- A lying exemplar does not materially change AUC (|dAUC|<0.02): flipped - retrieved = -0.005 [-0.009, -0.002]
- The model does MORE than copy the neighbour's label: retrieved model - kNN-label baseline = +0.401 [+0.374, +0.428]