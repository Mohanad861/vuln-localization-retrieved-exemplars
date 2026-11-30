# Planted and oracle context - adapter [ft_random_s11] (955 vulnerable vs 955 clean test functions; 95% CVE-cluster bootstrap, B=10000, one shared set of resamples)

Oracle context differs from the retrieved context in 392 of 955 vulnerable and 388 of 955 clean queries.

| Condition | AUC | TPR at s>0 (vulnerable) | FPR at s>0 (clean) | mean score (vulnerable) |
|---|---|---|---|---|
| null | 0.990 [0.985, 0.995] | 94.0% | 1.4% | +10.93 |
| retrieved | 0.991 [0.986, 0.995] | 94.2% | 1.8% | +12.09 |
| planted | n/a (no clean arm) | 95.4% | n/a | +11.29 |
| oracle | 0.991 [0.986, 0.995] | 94.2% | 2.0% | +12.07 |

## Paired contrasts

- AUC oracle - retrieved: +0.000 [-0.000, +0.001]
- AUC oracle - no exemplar: +0.001 [-0.002, +0.004]
- detection planted - retrieved (points): +1.2 [+0.4, +2.1]
- detection planted - no exemplar (points): +1.4 [+0.1, +3.0]
- detection oracle - retrieved (points): +0.0 [+0.0, +0.0]
- false-alarm rate oracle - retrieved (points): +0.2 [+0.0, +0.5]
- detection oracle - retrieved, only queries whose block changed (points): +0.0 [+0.0, +0.0]
- false-alarm rate oracle - retrieved, only clean queries whose block changed (points): +0.5 [+0.0, +1.4]
- mean score planted - retrieved: -0.801 [-0.900, -0.703]

## Reading rule (fixed before looking). First-token scores measure detection, not which lines are listed. The adapter USES planted context if the paired mean score on vulnerable queries rises by at least 1.0 logit with the interval above 0.
- planted: no clear response of the first-token score to planted gold lines.
- oracle AUC: the correct label does not materially raise ranking (decision rule: interval inside +-0.02 would be needed to call it immaterial; otherwise inconclusive).