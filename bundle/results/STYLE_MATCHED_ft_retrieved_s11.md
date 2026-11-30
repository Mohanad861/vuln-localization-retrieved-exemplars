# Style-matched AUC [ft_retrieved_s11]

Style score alone: AUC 0.895.  Strata: 10 deciles of the style score (vulnerable x clean pairs as weights).

| Condition | AUC | style-matched AUC | change | Spearman(score, style) vulnerable | Spearman(score, style) clean |
|---|---|---|---|---|---|
| null | 0.988 | 0.959 | -0.029 | +0.46 | +0.56 |
| retrieved | 0.991 | 0.971 | -0.020 | +0.49 | +0.54 |
| random | 0.989 | 0.963 | -0.026 | +0.46 | +0.55 |
| flipped | 0.986 | 0.954 | -0.032 | +0.49 | +0.55 |

Reading: if the style-matched AUC stays close to the plain AUC and the correlations are small, the model's ranking is not driven by style; a large drop means part of the headline AUC is a formatting shortcut.