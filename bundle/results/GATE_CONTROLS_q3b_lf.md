# Controls [q3b_lf] - is the loss from retrieval caused by extra text, by the label, or by the retrieved code itself?

| Condition | AUC [95% CI] |
|---|---|
| null | 0.642 [0.607, 0.678] |
| retrieved | 0.562 [0.524, 0.600] |
| random | 0.584 [0.553, 0.614] |
| unannotated | 0.560 [0.516, 0.605] |
| filler | 0.635 [0.601, 0.668] |
| unannotated_random | 0.625 [0.595, 0.657] |

## AUC differences (paired bootstrap)

- retrieved - null: -0.081 [-0.120, -0.042]
- random - null: -0.058 [-0.094, -0.020]
- unannotated - null: -0.083 [-0.123, -0.041]
- filler - null: -0.007 [-0.027, +0.012]
- filler - random: +0.051 [+0.013, +0.090]
- unannotated - retrieved: -0.002 [-0.024, +0.021]
- unannotated - filler: -0.076 [-0.120, -0.031]
- retrieved - filler: -0.074 [-0.115, -0.031]
- unannotated_random - null: -0.017 [-0.045, +0.012]
- unannotated_random - filler: -0.010 [-0.041, +0.023]
- unannotated_random - random: +0.041 [+0.019, +0.063]
- unannotated - unannotated_random: -0.066 [-0.109, -0.021]

## Verdict (rules fixed before running: CI excludes 0 AND |dAUC| >= 0.02)

- IRRELEVANT TEXT ALONE: INCONCLUSIVE (interval spans the +/-0.02 margin) (filler - none = -0.007)
- RANDOM EXEMPLAR vs FILLER: filler is better than a random exemplar (random code is extra harmful) (filler - random = +0.051)
- LABEL / LISTED LINES: INCONCLUSIVE (interval spans the +/-0.02 margin) (unannotated - retrieved = -0.002)
- RETRIEVED CODE vs FILLER: similar code (no label) is worse than irrelevant text (unannotated - filler = -0.076)
- RANDOM CODE (no label) vs FILLER: INCONCLUSIVE (interval spans the +/-0.02 margin) (unannotated_random - filler = -0.010)
- RETRIEVED CODE (no label) vs RANDOM CODE (no label): relevant code is worse than random code (unannotated - unannotated_random = -0.066)