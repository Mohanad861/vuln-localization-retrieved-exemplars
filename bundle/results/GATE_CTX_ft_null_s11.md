# Planted and oracle context - adapter [ft_null_s11] (955 vulnerable vs 955 clean test functions; 95% CVE-cluster bootstrap, B=10000, one shared set of resamples)

Oracle context differs from the retrieved context in 392 of 955 vulnerable and 388 of 955 clean queries.

| Condition | AUC | TPR at s>0 (vulnerable) | FPR at s>0 (clean) | mean score (vulnerable) |
|---|---|---|---|---|
| null | 0.991 [0.986, 0.996] | 94.1% | 1.4% | +12.22 |
| retrieved | 0.873 [0.853, 0.892] | 97.1% | 38.0% | +11.82 |
| planted | n/a (no clean arm) | 98.7% | n/a | +12.86 |
| oracle | 0.889 [0.870, 0.906] | 97.5% | 36.2% | +11.79 |

## Paired contrasts

- AUC oracle - retrieved: +0.015 [+0.008, +0.022]
- AUC oracle - no exemplar: -0.103 [-0.121, -0.086]
- detection planted - retrieved (points): +1.7 [+0.9, +2.6]
- detection planted - no exemplar (points): +4.6 [+2.7, +6.9]
- detection oracle - retrieved (points): +0.4 [+0.0, +1.0]
- false-alarm rate oracle - retrieved (points): -1.8 [-2.7, -1.0]
- detection oracle - retrieved, only queries whose block changed (points): +0.8 [-0.3, +2.0]
- false-alarm rate oracle - retrieved, only clean queries whose block changed (points): -4.4 [-6.6, -2.4]
- mean score planted - retrieved: +1.042 [+0.877, +1.197]

## Reading rule (fixed before looking). First-token scores measure detection, not which lines are listed. The adapter USES planted context if the paired mean score on vulnerable queries rises by at least 1.0 logit with the interval above 0.
Note: detection with the retrieved context is already 97.1% (ceiling), so a rise in detection rate cannot show use of the context; only the score shift can. Whether the adapter COPIES planted lines needs generated answers and is not tested here.
- planted: score rises: the adapter's first-token score responds to informative context.
- oracle AUC: the correct label does not materially raise ranking (decision rule: interval inside +-0.02 would be needed to call it immaterial; otherwise inconclusive).