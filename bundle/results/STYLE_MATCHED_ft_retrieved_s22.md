# Style-matched AUC [ft_retrieved_s22]

Style score alone: AUC 0.895.  Strata: 10 deciles of the style score (vulnerable x clean pairs as weights).

| Condition | AUC | style-matched AUC | change | Spearman(score, style) vulnerable | Spearman(score, style) clean |
|---|---|---|---|---|---|
| null | 0.991 | 0.972 | -0.019 | +0.39 | +0.50 |
| retrieved | 0.993 | 0.977 | -0.016 | +0.40 | +0.45 |
| random | 0.990 | 0.970 | -0.021 | +0.36 | +0.46 |
| flipped | 0.987 | 0.961 | -0.027 | +0.41 | +0.47 |

Reading: if the style-matched AUC stays close to the plain AUC and the correlations are small, the model's ranking is not driven by style; a large drop means part of the headline AUC is a formatting shortcut.