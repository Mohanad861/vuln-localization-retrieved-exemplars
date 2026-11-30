# Controls [ft_null_s33] - is the loss from retrieval caused by extra text, by the label, or by the retrieved code itself?

| Condition | AUC [95% CI] |
|---|---|
| null | 0.991 [0.985, 0.996] |
| retrieved | 0.870 [0.849, 0.891] |
| random | 0.876 [0.856, 0.894] |
| unannotated | 0.898 [0.877, 0.916] |
| filler | 0.988 [0.980, 0.993] |
| unannotated_random | 0.900 [0.883, 0.917] |

## AUC differences (paired bootstrap)

- retrieved - null: -0.121 [-0.142, -0.102]
- random - null: -0.116 [-0.134, -0.098]
- unannotated - null: -0.094 [-0.112, -0.076]
- filler - null: -0.004 [-0.006, -0.001]
- filler - random: +0.112 [+0.096, +0.130]
- unannotated - retrieved: +0.027 [+0.020, +0.035]
- unannotated - filler: -0.090 [-0.108, -0.072]
- retrieved - filler: -0.118 [-0.138, -0.098]
- unannotated_random - null: -0.091 [-0.107, -0.076]
- unannotated_random - filler: -0.088 [-0.103, -0.073]
- unannotated_random - random: +0.024 [+0.018, +0.031]
- unannotated - unannotated_random: -0.002 [-0.020, +0.016]

## Verdict (rules fixed before running: CI excludes 0 AND |dAUC| >= 0.02)

- IRRELEVANT TEXT ALONE: filler does not materially change ranking (filler - none = -0.004)
- RANDOM EXEMPLAR vs FILLER: filler is better than a random exemplar (random code is extra harmful) (filler - random = +0.112)
- LABEL / LISTED LINES: removing the label and listed lines IMPROVES ranking -> the annotation hurts (unannotated - retrieved = +0.027)
- RETRIEVED CODE vs FILLER: similar code (no label) is worse than irrelevant text (unannotated - filler = -0.090)
- RANDOM CODE (no label) vs FILLER: random code is worse than prose filler -> code in the context is itself more harmful than prose (unannotated_random - filler = -0.088)
- RETRIEVED CODE (no label) vs RANDOM CODE (no label): INCONCLUSIVE (interval spans the +/-0.02 margin) (unannotated - unannotated_random = -0.002)