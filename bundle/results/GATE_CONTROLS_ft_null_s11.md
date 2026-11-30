# Controls [ft_null_s11] - is the loss from retrieval caused by extra text, by the label, or by the retrieved code itself?

| Condition | AUC [95% CI] |
|---|---|
| null | 0.991 [0.986, 0.996] |
| retrieved | 0.873 [0.853, 0.892] |
| random | 0.873 [0.855, 0.892] |
| unannotated | 0.888 [0.869, 0.907] |
| filler | 0.991 [0.985, 0.995] |
| unannotated_random | 0.891 [0.873, 0.909] |

## AUC differences (paired bootstrap)

- retrieved - null: -0.118 [-0.137, -0.100]
- random - null: -0.118 [-0.136, -0.101]
- unannotated - null: -0.103 [-0.121, -0.086]
- filler - null: -0.001 [-0.002, +0.001]
- filler - random: +0.117 [+0.101, +0.135]
- unannotated - retrieved: +0.015 [+0.008, +0.022]
- unannotated - filler: -0.102 [-0.120, -0.086]
- retrieved - filler: -0.117 [-0.136, -0.099]
- unannotated_random - null: -0.100 [-0.117, -0.084]
- unannotated_random - filler: -0.099 [-0.116, -0.083]
- unannotated_random - random: +0.018 [+0.012, +0.024]
- unannotated - unannotated_random: -0.003 [-0.022, +0.016]

## Verdict (rules fixed before running: CI excludes 0 AND |dAUC| >= 0.02)

- IRRELEVANT TEXT ALONE: filler does not materially change ranking (filler - none = -0.001)
- RANDOM EXEMPLAR vs FILLER: filler is better than a random exemplar (random code is extra harmful) (filler - random = +0.117)
- LABEL / LISTED LINES: INCONCLUSIVE (interval spans the +/-0.02 margin) (unannotated - retrieved = +0.015)
- RETRIEVED CODE vs FILLER: similar code (no label) is worse than irrelevant text (unannotated - filler = -0.102)
- RANDOM CODE (no label) vs FILLER: random code is worse than prose filler -> code in the context is itself more harmful than prose (unannotated_random - filler = -0.099)
- RETRIEVED CODE (no label) vs RANDOM CODE (no label): INCONCLUSIVE (interval spans the +/-0.02 margin) (unannotated - unannotated_random = -0.003)