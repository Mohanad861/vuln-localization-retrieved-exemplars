# Controls [ft_retrieved_s22] - is the loss from retrieval caused by extra text, by the label, or by the retrieved code itself?

| Condition | AUC [95% CI] |
|---|---|
| null | 0.991 [0.986, 0.995] |
| retrieved | 0.993 [0.988, 0.996] |
| random | 0.990 [0.985, 0.995] |
| unannotated | 0.989 [0.983, 0.994] |
| filler | 0.991 [0.987, 0.995] |
| unannotated_random | 0.989 [0.983, 0.994] |

## AUC differences (paired bootstrap)

- retrieved - null: +0.002 [-0.001, +0.004]
- random - null: -0.001 [-0.002, +0.001]
- unannotated - null: -0.002 [-0.005, +0.001]
- filler - null: +0.000 [-0.001, +0.002]
- filler - random: +0.001 [-0.001, +0.003]
- unannotated - retrieved: -0.003 [-0.006, -0.001]
- unannotated - filler: -0.002 [-0.005, +0.001]
- retrieved - filler: +0.001 [-0.001, +0.004]
- unannotated_random - null: -0.002 [-0.004, -0.000]
- unannotated_random - filler: -0.002 [-0.004, -0.000]
- unannotated_random - random: -0.001 [-0.003, -0.000]
- unannotated - unannotated_random: +0.000 [-0.003, +0.003]

## Verdict (rules fixed before running: CI excludes 0 AND |dAUC| >= 0.02)

- IRRELEVANT TEXT ALONE: filler does not materially change ranking (filler - none = +0.000)
- RANDOM EXEMPLAR vs FILLER: random exemplar is no worse than irrelevant text -> the loss is a context effect (filler - random = +0.001)
- LABEL / LISTED LINES: annotation makes no material difference (unannotated - retrieved = -0.003)
- RETRIEVED CODE vs FILLER: similar code carries no measurable information beyond filler (unannotated - filler = -0.002)
- RANDOM CODE (no label) vs FILLER: code and prose of the same length affect ranking alike -> the code-vs-prose confound is excluded (unannotated_random - filler = -0.002)
- RETRIEVED CODE (no label) vs RANDOM CODE (no label): relevant and random code affect ranking alike -> relevance does not matter (unannotated - unannotated_random = +0.000)