# Style-matched AUC [ft_null_s33]

Style score alone: AUC 0.895.  Strata: 10 deciles of the style score (vulnerable x clean pairs as weights).

| Condition | AUC | style-matched AUC | change | Spearman(score, style) vulnerable | Spearman(score, style) clean |
|---|---|---|---|---|---|
| null | 0.991 | 0.973 | -0.018 | +0.45 | +0.54 |
| retrieved | 0.870 | 0.829 | -0.042 | +0.37 | +0.15 |
| random | 0.876 | 0.814 | -0.061 | +0.42 | +0.13 |
| flipped | 0.888 | 0.834 | -0.054 | +0.41 | +0.15 |

Reading: if the style-matched AUC stays close to the plain AUC and the correlations are small, the model's ranking is not driven by style; a large drop means part of the headline AUC is a formatting shortcut.