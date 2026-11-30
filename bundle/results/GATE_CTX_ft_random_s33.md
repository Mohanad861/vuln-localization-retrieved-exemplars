# Planted and oracle context - adapter [ft_random_s33] (955 vulnerable vs 955 clean test functions; 95% CVE-cluster bootstrap, B=10000, one shared set of resamples)

Oracle context differs from the retrieved context in 392 of 955 vulnerable and 388 of 955 clean queries.

| Condition | AUC | TPR at s>0 (vulnerable) | FPR at s>0 (clean) | mean score (vulnerable) |
|---|---|---|---|---|
| null | 0.991 [0.986, 0.995] | 94.6% | 1.4% | +10.39 |
| retrieved | 0.989 [0.983, 0.994] | 94.6% | 1.6% | +11.25 |
| planted | n/a (no clean arm) | 94.7% | n/a | +10.47 |
| oracle | 0.989 [0.983, 0.994] | 94.6% | 1.6% | +11.26 |

## Paired contrasts

- AUC oracle - retrieved: -0.000 [-0.001, +0.000]
- AUC oracle - no exemplar: -0.002 [-0.005, -0.000]
- detection planted - retrieved (points): +0.1 [-1.1, +1.0]
- detection planted - no exemplar (points): +0.1 [-1.1, +1.1]
- detection oracle - retrieved (points): +0.0 [+0.0, +0.0]
- false-alarm rate oracle - retrieved (points): +0.0 [-0.3, +0.3]
- detection oracle - retrieved, only queries whose block changed (points): +0.0 [+0.0, +0.0]
- false-alarm rate oracle - retrieved, only clean queries whose block changed (points): +0.0 [-0.8, +0.8]
- mean score planted - retrieved: -0.779 [-0.893, -0.666]

## Reading rule (fixed before looking). First-token scores measure detection, not which lines are listed. The adapter USES planted context if the paired mean score on vulnerable queries rises by at least 1.0 logit with the interval above 0.
- planted: no clear response of the first-token score to planted gold lines.
- oracle AUC: the correct label does not materially raise ranking (decision rule: interval inside +-0.02 would be needed to call it immaterial; otherwise inconclusive).