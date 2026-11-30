# Controls [q7b] - is the loss from retrieval caused by extra text, by the label, or by the retrieved code itself?

| Condition | AUC [95% CI] |
|---|---|
| null | 0.669 [0.634, 0.704] |
| retrieved | 0.648 [0.600, 0.698] |
| random | 0.621 [0.582, 0.663] |
| unannotated | 0.661 [0.619, 0.705] |
| filler | 0.625 [0.590, 0.665] |

## AUC differences (paired bootstrap)

- retrieved - null: -0.021 [-0.059, +0.017]
- random - null: -0.048 [-0.071, -0.025]
- unannotated - null: -0.008 [-0.041, +0.026]
- filler - null: -0.044 [-0.062, -0.024]
- filler - random: +0.004 [-0.022, +0.030]
- unannotated - retrieved: +0.014 [-0.005, +0.031]
- unannotated - filler: +0.036 [-0.004, +0.077]
- retrieved - filler: +0.023 [-0.019, +0.065]

## Verdict (rules fixed before running: CI excludes 0 AND |dAUC| >= 0.02)

- IRRELEVANT TEXT ALONE: length / irrelevant text alone LOWERS ranking quality -> distraction (filler - none = -0.044)
- RANDOM EXEMPLAR vs FILLER: INCONCLUSIVE (interval spans the +/-0.02 margin) (filler - random = +0.004)
- LABEL / LISTED LINES: INCONCLUSIVE (interval spans the +/-0.02 margin) (unannotated - retrieved = +0.014)
- RETRIEVED CODE vs FILLER: INCONCLUSIVE (interval spans the +/-0.02 margin) (unannotated - filler = +0.036)