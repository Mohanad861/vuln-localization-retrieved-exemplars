# Style-matched AUC [ft_retrieved_s33]

Style score alone: AUC 0.895.  Strata: 10 deciles of the style score (vulnerable x clean pairs as weights).

| Condition | AUC | style-matched AUC | change | Spearman(score, style) vulnerable | Spearman(score, style) clean |
|---|---|---|---|---|---|
| null | 0.991 | 0.972 | -0.019 | +0.45 | +0.53 |
| retrieved | 0.993 | 0.979 | -0.014 | +0.44 | +0.50 |
| random | 0.990 | 0.969 | -0.021 | +0.41 | +0.49 |
| flipped | 0.989 | 0.967 | -0.022 | +0.46 | +0.51 |

Reading: if the style-matched AUC stays close to the plain AUC and the correlations are small, the model's ranking is not driven by style; a large drop means part of the headline AUC is a formatting shortcut.