# Controls [q3b_chat] - is the loss from retrieval caused by extra text, by the label, or by the retrieved code itself?

| Condition | AUC [95% CI] |
|---|---|
| null | 0.638 [0.603, 0.675] |
| retrieved | 0.547 [0.505, 0.590] |
| random | 0.594 [0.565, 0.623] |
| unannotated | 0.560 [0.517, 0.604] |
| filler | 0.640 [0.607, 0.671] |

## AUC differences (paired bootstrap)

- retrieved - null: -0.092 [-0.135, -0.049]
- random - null: -0.044 [-0.079, -0.009]
- unannotated - null: -0.079 [-0.122, -0.036]
- filler - null: +0.001 [-0.023, +0.024]
- filler - random: +0.045 [+0.014, +0.076]
- unannotated - retrieved: +0.013 [-0.002, +0.028]
- unannotated - filler: -0.080 [-0.127, -0.032]
- retrieved - filler: -0.093 [-0.140, -0.045]

## Verdict (rules fixed before running: CI excludes 0 AND |dAUC| >= 0.02)

- IRRELEVANT TEXT ALONE: INCONCLUSIVE (interval spans the +/-0.02 margin) (filler - none = +0.001)
- RANDOM EXEMPLAR vs FILLER: filler is better than a random exemplar (random code is extra harmful) (filler - random = +0.045)
- LABEL / LISTED LINES: INCONCLUSIVE (interval spans the +/-0.02 margin) (unannotated - retrieved = +0.013)
- RETRIEVED CODE vs FILLER: similar code (no label) is worse than irrelevant text (unannotated - filler = -0.080)