# Style-matched AUC [ft_null_s11]

Style score alone: AUC 0.895.  Strata: 10 deciles of the style score (vulnerable x clean pairs as weights).

| Condition | AUC | style-matched AUC | change | Spearman(score, style) vulnerable | Spearman(score, style) clean |
|---|---|---|---|---|---|
| null | 0.991 | 0.971 | -0.020 | +0.49 | +0.59 |
| retrieved | 0.873 | 0.826 | -0.047 | +0.43 | +0.14 |
| random | 0.873 | 0.803 | -0.070 | +0.45 | +0.10 |
| flipped | 0.887 | 0.827 | -0.060 | +0.46 | +0.16 |

Reading: if the style-matched AUC stays close to the plain AUC and the correlations are small, the model's ranking is not driven by style; a large drop means part of the headline AUC is a formatting shortcut.