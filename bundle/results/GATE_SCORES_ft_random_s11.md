# Gate scores [ft_random_s11] - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)

Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token. AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.

| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |
|---|---|---|---|---|---|---|
| null | 0.990 [0.984, 0.995] | +10.93 | -5.51 | 94.0% / 1.4% | 95.0% | 38.6% |
| retrieved | 0.991 [0.986, 0.995] | +12.09 | -6.45 | 94.2% / 1.8% | 95.7% | 38.8% |
| random | 0.992 [0.988, 0.996] | +12.47 | -6.39 | 94.5% / 1.5% | 95.8% | 38.8% |
| flipped | 0.991 [0.986, 0.995] | +12.14 | -6.47 | 94.2% / 1.7% | 96.0% | 38.8% |
| *neighbour's own label only (kNN-label baseline, no model)* | 0.592 [0.565, 0.617] | | | | | |
| *neighbour label, ties broken by similarity (no model)* | 0.592 [0.558, 0.629] | | | | | |

## AUC contrasts (difference in AUC, paired bootstrap)

- retrieved - no exemplar: +0.000 [-0.003, +0.004]
- random - no exemplar: +0.002 [+0.000, +0.005]
- flipped - no exemplar: +0.001 [-0.002, +0.004]
- retrieved - random: -0.002 [-0.004, +0.000]
- flipped - retrieved: +0.000 [-0.000, +0.001]
- retrieved model - kNN-label-only baseline: +0.399 [+0.372, +0.426]

## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)

| Condition | shown 'vulnerable' | shown 'clean' |
|---|---|---|
| retrieved | 0.990 [0.984, 0.995] | 0.992 [0.985, 0.997] |
| random | 0.990 [0.984, 0.996] | 0.994 [0.990, 0.997] |
| flipped | 0.993 [0.987, 0.997] | 0.990 [0.984, 0.995] |

## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)

- RETRIEVAL DOES NOT MATERIALLY CHANGE RANKING QUALITY (|dAUC|<0.02): it shifts the operating point only: AUC retrieved - none = +0.000 [-0.003, +0.004]
- A lying exemplar does not materially change AUC (|dAUC|<0.02): flipped - retrieved = +0.000 [-0.000, +0.001]
- The model does MORE than copy the neighbour's label: retrieved model - kNN-label baseline = +0.399 [+0.372, +0.426]