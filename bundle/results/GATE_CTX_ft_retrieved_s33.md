# Planted and oracle context - adapter [ft_retrieved_s33] (955 vulnerable vs 955 clean test functions; 95% CVE-cluster bootstrap, B=10000, one shared set of resamples)

Oracle context differs from the retrieved context in 392 of 955 vulnerable and 388 of 955 clean queries.

| Condition | AUC | TPR at s>0 (vulnerable) | FPR at s>0 (clean) | mean score (vulnerable) |
|---|---|---|---|---|
| null | 0.991 [0.986, 0.995] | 96.1% | 6.6% | +10.04 |
| retrieved | 0.993 [0.988, 0.996] | 95.3% | 2.6% | +11.30 |
| planted | n/a (no clean arm) | 99.8% | n/a | +11.43 |
| oracle | 0.994 [0.990, 0.997] | 95.4% | 2.3% | +11.39 |

## Paired contrasts

- AUC oracle - retrieved: +0.001 [+0.000, +0.002]
- AUC oracle - no exemplar: +0.003 [+0.000, +0.006]
- detection planted - retrieved (points): +4.5 [+2.6, +6.7]
- detection planted - no exemplar (points): +3.7 [+2.0, +5.7]
- detection oracle - retrieved (points): +0.1 [-0.2, +0.5]
- false-alarm rate oracle - retrieved (points): -0.3 [-0.9, +0.2]
- detection oracle - retrieved, only queries whose block changed (points): +0.3 [-0.6, +1.2]
- false-alarm rate oracle - retrieved, only clean queries whose block changed (points): -0.8 [-2.2, +0.5]
- mean score planted - retrieved: +0.133 [-0.038, +0.304]

## Reading rule (fixed before looking). First-token scores measure detection, not which lines are listed. The adapter USES planted context if the paired mean score on vulnerable queries rises by at least 1.0 logit with the interval above 0.
Note: detection with the retrieved context is already 95.3% (ceiling), so a rise in detection rate cannot show use of the context; only the score shift can. Whether the adapter COPIES planted lines needs generated answers and is not tested here.
- planted: no clear response of the first-token score to planted gold lines.
- oracle AUC: the correct label does not materially raise ranking (decision rule: interval inside +-0.02 would be needed to call it immaterial; otherwise inconclusive).