# Gate scores [ft_retrieved_s11] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.988 [0.981, 0.993] | +10.39 | -4.81 | 94.8% / 3.1% | 95.1% | 38.6% |
| retrieved | 0.991 [0.986, 0.995] | +11.76 | -6.12 | 95.0% / 2.1% | 96.0% | 38.8% |
| random | 0.989 [0.983, 0.994] | +11.70 | -5.98 | 94.7% / 2.0% | 95.5% | 38.7% |
| flipped | 0.986 [0.979, 0.992] | +11.68 | -5.79 | 94.3% / 3.9% | 95.0% | 38.6% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: +0.003 [+0.000, +0.007]
- random - no exemplar: +0.001 [-0.001, +0.003]
- flipped - no exemplar: -0.002 [-0.004, +0.000]
- retrieved - random: +0.002 [-0.001, +0.006]
- flipped - retrieved: -0.005 [-0.008, -0.002]
- retrieved model - kNN-label-only baseline: +0.399 [+0.372, +0.427]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.992 [0.987, 0.996] | 0.990 [0.983, 0.996] |
| random | 0.988 [0.981, 0.994] | 0.990 [0.982, 0.995] |
| flipped | 0.988 [0.979, 0.995] | 0.990 [0.983, 0.994] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL DOES NOT MATERIALLY CHANGE RANKING QUALITY (|dAUC|<0.02): it shifts the operating point only: AUC retrieved - none = +0.003 [+0.000, +0.007]
- A lying exemplar does not materially change AUC (|dAUC|<0.02): flipped - retrieved = -0.005 [-0.008, -0.002]
- The model does MORE than copy the neighbour's label: retrieved model - kNN-label baseline = +0.399 [+0.372, +0.427]