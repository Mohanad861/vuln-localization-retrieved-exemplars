# Smart RAG - does the language model add anything to the neighbour vote? (first-token AUC; 95% CVE-cluster bootstrap)

## q3b_lf

| Score | AUC [95% CI] |
|---|---|
| vote | 0.703 [0.665, 0.739] |
| null | 0.642 [0.607, 0.678] |
| kl_count | 0.713 [0.677, 0.749] |
| combo | 0.709 [0.671, 0.747] |

| Contrast | difference [95% CI] | verdict |
|---|---|---|
| kl_count - vote | +0.010 [-0.010, +0.032] | INCONCLUSIVE |
| combo - vote | +0.006 [-0.012, +0.026] | INCONCLUSIVE |
| combo - null | +0.067 [+0.044, +0.088] | IMPROVES |
| combo - kl_count | -0.004 [-0.015, +0.008] | EQUIVALENT (|dAUC|<0.02) |

## q7b

| Score | AUC [95% CI] |
|---|---|
| vote | 0.703 [0.665, 0.739] |
| null | 0.669 [0.635, 0.703] |
| kl_count | 0.683 [0.648, 0.715] |
| combo | 0.729 [0.693, 0.766] |

| Contrast | difference [95% CI] | verdict |
|---|---|---|
| kl_count - vote | -0.020 [-0.049, +0.009] | INCONCLUSIVE |
| combo - vote | +0.026 [+0.007, +0.046] | IMPROVES |
| combo - null | +0.060 [+0.038, +0.081] | IMPROVES |
| combo - kl_count | +0.047 [+0.029, +0.064] | IMPROVES |
