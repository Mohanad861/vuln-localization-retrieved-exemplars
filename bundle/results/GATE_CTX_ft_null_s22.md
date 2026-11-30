# Planted and oracle context - adapter [ft_null_s22] (955 vulnerable vs 955 clean test functions; 95% CVE-cluster bootstrap, B=10000, one shared set of resamples)

Oracle context differs from the retrieved context in 392 of 955 vulnerable and 388 of 955 clean queries.

| Condition | AUC | TPR at s>0 (vulnerable) | FPR at s>0 (clean) | mean score (vulnerable) |
|---|---|---|---|---|
| null | 0.993 [0.988, 0.996] | 95.0% | 2.6% | +11.94 |
| retrieved | 0.885 [0.867, 0.903] | 98.0% | 42.2% | +11.78 |
| planted | n/a (no clean arm) | 99.8% | n/a | +13.12 |
| oracle | 0.921 [0.907, 0.936] | 98.7% | 40.6% | +11.80 |

## Paired contrasts

- AUC oracle - retrieved: +0.036 [+0.029, +0.043]
- AUC oracle - no exemplar: -0.071 [-0.085, -0.058]
- detection planted - retrieved (points): +1.8 [+0.7, +3.2]
- detection planted - no exemplar (points): +4.8 [+2.8, +7.1]
- detection oracle - retrieved (points): +0.7 [+0.2, +1.3]
- false-alarm rate oracle - retrieved (points): -1.6 [-2.6, -0.6]
- detection oracle - retrieved, only queries whose block changed (points): +1.8 [+0.6, +3.2]
- false-alarm rate oracle - retrieved, only clean queries whose block changed (points): -3.6 [-5.9, -1.4]
- mean score planted - retrieved: +1.342 [+1.193, +1.506]

## Reading rule (fixed before looking). First-token scores measure detection, not which lines are listed. The adapter USES planted context if the paired mean score on vulnerable queries rises by at least 1.0 logit with the interval above 0.
Note: detection with the retrieved context is already 98.0% (ceiling), so a rise in detection rate cannot show use of the context; only the score shift can. Whether the adapter COPIES planted lines needs generated answers and is not tested here.
- planted: score rises: the adapter's first-token score responds to informative context.
- oracle AUC: the correct label raises ranking (|dAUC| >= 0.02, interval excludes 0).