# Smart RAG - E6 dynamic knowledge-base update (queries with CVE year > 2015: 388 vulnerable, 395 clean)

KB_old = training functions up to the cut-off year; KB_new = KB_old + newer training functions, added WITHOUT retraining. Primary contrast: KB_new - KB_old. Rule: CI excludes 0 and |dAUC| >= 0.02.

## q3b_lf

| Condition | AUC [95% CI] (new-CVE queries) |
|---|---|
| null | 0.624 [0.571, 0.681] |
| kbold_std | 0.552 [0.498, 0.603] |
| kbnew_std | 0.558 [0.499, 0.616] |
| kbold_kl | 0.614 [0.569, 0.658] |
| kbnew_kl | 0.624 [0.574, 0.674] |

- [std] KB_new - KB_old (effect of updating): +0.006 [-0.040, +0.058]  INCONCLUSIVE
- [std] KB_new - no context: -0.067 [-0.126, -0.001]  WORSE
- [std] KB_old - no context: -0.072 [-0.138, -0.009]  WORSE
- [kl] KB_new - KB_old (effect of updating): +0.010 [-0.037, +0.055]  INCONCLUSIVE
- [kl] KB_new - no context: -0.001 [-0.040, +0.042]  INCONCLUSIVE
- [kl] KB_old - no context: -0.010 [-0.059, +0.038]  INCONCLUSIVE
