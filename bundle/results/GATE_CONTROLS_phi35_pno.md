# Controls [phi35] - is the loss from retrieval caused by extra text, by the label, or by the retrieved code itself?

| Condition | AUC [95% CI] |
|---|---|
| null | 0.662 [0.625, 0.698] |
| retrieved | 0.635 [0.595, 0.672] |
| random | 0.625 [0.595, 0.653] |
| unannotated | 0.611 [0.571, 0.652] |
| filler | 0.649 [0.616, 0.682] |

## AUC differences (paired bootstrap)

- retrieved - null: -0.027 [-0.053, +0.001]
- random - null: -0.038 [-0.065, -0.013]
- unannotated - null: -0.052 [-0.079, -0.024]
- filler - null: -0.014 [-0.031, +0.004]
- filler - random: +0.024 [-0.003, +0.052]
- unannotated - retrieved: -0.024 [-0.049, +0.001]
- unannotated - filler: -0.038 [-0.069, -0.006]
- retrieved - filler: -0.014 [-0.042, +0.014]

## Verdict (rules fixed before running: CI excludes 0 AND |dAUC| >= 0.02)

- IRRELEVANT TEXT ALONE: INCONCLUSIVE (interval spans the +/-0.02 margin) (filler - none = -0.014)
- RANDOM EXEMPLAR vs FILLER: INCONCLUSIVE (interval spans the +/-0.02 margin) (filler - random = +0.024)
- LABEL / LISTED LINES: INCONCLUSIVE (interval spans the +/-0.02 margin) (unannotated - retrieved = -0.024)
- RETRIEVED CODE vs FILLER: similar code (no label) is worse than irrelevant text (unannotated - filler = -0.038)