# Controls [ft_null_s22] - is the loss from retrieval caused by extra text, by the label, or by the retrieved code itself?

| Condition | AUC [95% CI] |
|---|---|
| null | 0.993 [0.988, 0.996] |
| retrieved | 0.885 [0.867, 0.904] |
| random | 0.887 [0.870, 0.905] |
| unannotated | 0.913 [0.896, 0.929] |
| filler | 0.992 [0.987, 0.996] |
| unannotated_random | 0.912 [0.896, 0.928] |

## AUC differences (paired bootstrap)

- retrieved - null: -0.107 [-0.125, -0.090]
- random - null: -0.105 [-0.121, -0.089]
- unannotated - null: -0.080 [-0.096, -0.065]
- filler - null: -0.001 [-0.002, +0.001]
- filler - random: +0.104 [+0.088, +0.121]
- unannotated - retrieved: +0.027 [+0.021, +0.034]
- unannotated - filler: -0.079 [-0.095, -0.064]
- retrieved - filler: -0.106 [-0.124, -0.089]
- unannotated_random - null: -0.081 [-0.095, -0.066]
- unannotated_random - filler: -0.080 [-0.094, -0.066]
- unannotated_random - random: +0.024 [+0.019, +0.030]
- unannotated - unannotated_random: +0.001 [-0.016, +0.018]

## Verdict (rules fixed before running: CI excludes 0 AND |dAUC| >= 0.02)

- IRRELEVANT TEXT ALONE: filler does not materially change ranking (filler - none = -0.001)
- RANDOM EXEMPLAR vs FILLER: filler is better than a random exemplar (random code is extra harmful) (filler - random = +0.104)
- LABEL / LISTED LINES: removing the label and listed lines IMPROVES ranking -> the annotation hurts (unannotated - retrieved = +0.027)
- RETRIEVED CODE vs FILLER: similar code (no label) is worse than irrelevant text (unannotated - filler = -0.079)
- RANDOM CODE (no label) vs FILLER: random code is worse than prose filler -> code in the context is itself more harmful than prose (unannotated_random - filler = -0.080)
- RETRIEVED CODE (no label) vs RANDOM CODE (no label): relevant and random code affect ranking alike -> relevance does not matter (unannotated - unannotated_random = +0.001)