# Controls [q15b] - is the loss from retrieval caused by extra text, by the label, or by the retrieved code itself?

| Condition | AUC [95% CI] |
|---|---|
| null | 0.695 [0.661, 0.728] |
| retrieved | 0.623 [0.580, 0.665] |
| random | 0.636 [0.607, 0.667] |
| unannotated | 0.633 [0.589, 0.676] |
| filler | 0.647 [0.613, 0.684] |

## AUC differences (paired bootstrap)

- retrieved - null: -0.072 [-0.097, -0.047]
- random - null: -0.059 [-0.082, -0.035]
- unannotated - null: -0.062 [-0.087, -0.036]
- filler - null: -0.048 [-0.068, -0.028]
- filler - random: +0.011 [-0.013, +0.037]
- unannotated - retrieved: +0.011 [+0.001, +0.021]
- unannotated - filler: -0.014 [-0.042, +0.014]
- retrieved - filler: -0.025 [-0.051, +0.002]

## Verdict (rules fixed before running: CI excludes 0 AND |dAUC| >= 0.02)

- IRRELEVANT TEXT ALONE: length / irrelevant text alone LOWERS ranking quality -> distraction (filler - none = -0.048)
- RANDOM EXEMPLAR vs FILLER: INCONCLUSIVE (interval spans the +/-0.02 margin) (filler - random = +0.011)
- LABEL / LISTED LINES: INCONCLUSIVE (interval spans the +/-0.02 margin) (unannotated - retrieved = +0.011)
- RETRIEVED CODE vs FILLER: INCONCLUSIVE (interval spans the +/-0.02 margin) (unannotated - filler = -0.014)