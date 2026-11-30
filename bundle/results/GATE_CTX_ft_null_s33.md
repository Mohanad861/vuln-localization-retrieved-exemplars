# Planted and oracle context - adapter [ft_null_s33] (955 vulnerable vs 955 clean test functions; 95% CVE-cluster bootstrap, B=10000, one shared set of resamples)

Oracle context differs from the retrieved context in 392 of 955 vulnerable and 388 of 955 clean queries.

| Condition | AUC | TPR at s>0 (vulnerable) | FPR at s>0 (clean) | mean score (vulnerable) |
|---|---|---|---|---|
| null | 0.991 [0.985, 0.996] | 94.8% | 1.8% | +11.65 |
| retrieved | 0.870 [0.850, 0.890] | 97.6% | 38.5% | +11.71 |
| planted | n/a (no clean arm) | 99.1% | n/a | +12.72 |
| oracle | 0.890 [0.871, 0.908] | 97.5% | 37.9% | +11.59 |

## Paired contrasts

- AUC oracle - retrieved: +0.019 [+0.013, +0.026]
- AUC oracle - no exemplar: -0.102 [-0.120, -0.084]
- detection planted - retrieved (points): +1.5 [+0.7, +2.4]
- detection planted - no exemplar (points): +4.3 [+2.5, +6.4]
- detection oracle - retrieved (points): -0.1 [-0.4, +0.2]
- false-alarm rate oracle - retrieved (points): -0.6 [-1.1, -0.2]
- detection oracle - retrieved, only queries whose block changed (points): -0.3 [-1.1, +0.6]
- false-alarm rate oracle - retrieved, only clean queries whose block changed (points): -1.5 [-2.9, -0.5]
- mean score planted - retrieved: +1.018 [+0.880, +1.147]

## Reading rule (fixed before looking). First-token scores measure detection, not which lines are listed. The adapter USES planted context if the paired mean score on vulnerable queries rises by at least 1.0 logit with the interval above 0.
Note: detection with the retrieved context is already 97.6% (ceiling), so a rise in detection rate cannot show use of the context; only the score shift can. Whether the adapter COPIES planted lines needs generated answers and is not tested here.
- planted: score rises: the adapter's first-token score responds to informative context.
- oracle AUC: the correct label does not materially raise ranking (decision rule: interval inside +-0.02 would be needed to call it immaterial; otherwise inconclusive).