# Style-matched AUC [ft_null_s22]

Style score alone: AUC 0.895.  Strata: 10 deciles of the style score (vulnerable x clean pairs as weights).

| Condition | AUC | style-matched AUC | change | Spearman(score, style) vulnerable | Spearman(score, style) clean |
|---|---|---|---|---|---|
| null | 0.993 | 0.976 | -0.017 | +0.51 | +0.56 |
| retrieved | 0.885 | 0.836 | -0.050 | +0.40 | +0.14 |
| random | 0.887 | 0.818 | -0.069 | +0.40 | +0.12 |
| flipped | 0.913 | 0.856 | -0.058 | +0.42 | +0.18 |

Reading: if the style-matched AUC stays close to the plain AUC and the correlations are small, the model's ranking is not driven by style; a large drop means part of the headline AUC is a formatting shortcut.