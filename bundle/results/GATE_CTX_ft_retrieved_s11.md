# Planted and oracle context - adapter [ft_retrieved_s11] (955 vulnerable vs 955 clean test functions; 95% CVE-cluster bootstrap, B=10000, one shared set of resamples)

Oracle context differs from the retrieved context in 392 of 955 vulnerable and 388 of 955 clean queries.

| Condition | AUC | TPR at s>0 (vulnerable) | FPR at s>0 (clean) | mean score (vulnerable) |
|---|---|---|---|---|
| null | 0.988 [0.981, 0.993] | 94.8% | 3.1% | +10.39 |
| retrieved | 0.991 [0.986, 0.995] | 95.0% | 2.1% | +11.76 |
| planted | n/a (no clean arm) | 99.5% | n/a | +11.81 |
| oracle | 0.993 [0.988, 0.996] | 95.3% | 1.8% | +11.98 |

## Paired contrasts

- AUC oracle - retrieved: +0.002 [+0.001, +0.003]
- AUC oracle - no exemplar: +0.005 [+0.001, +0.008]
- detection planted - retrieved (points): +4.5 [+2.4, +6.9]
- detection planted - no exemplar (points): +4.7 [+2.7, +7.1]
- detection oracle - retrieved (points): +0.3 [+0.0, +0.7]
- false-alarm rate oracle - retrieved (points): -0.3 [-0.8, +0.1]
- detection oracle - retrieved, only queries whose block changed (points): +0.8 [+0.0, +1.8]
- false-alarm rate oracle - retrieved, only clean queries whose block changed (points): -0.8 [-2.0, +0.3]
- mean score planted - retrieved: +0.046 [-0.133, +0.229]

## Reading rule (fixed before looking). First-token scores measure detection, not which lines are listed. The adapter USES planted context if the paired mean score on vulnerable queries rises by at least 1.0 logit with the interval above 0.
- planted: no clear response of the first-token score to planted gold lines.
- oracle AUC: the correct label does not materially raise ranking (decision rule: interval inside +-0.02 would be needed to call it immaterial; otherwise inconclusive).