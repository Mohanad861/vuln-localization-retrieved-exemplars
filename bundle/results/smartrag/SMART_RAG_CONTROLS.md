# Smart RAG - controls for the knowledge-level context (first-token AUC; 95% CVE-cluster bootstrap)

## q3b_lf

| Condition | AUC [95% CI] |
|---|---|
| null | 0.642 [0.607, 0.678] |
| kl_cwe | 0.704 [0.667, 0.740] |
| kl_count | 0.713 [0.677, 0.749] |
| kl_cwe_only | 0.638 [0.598, 0.677] |
| kl_cwe_shuf | 0.620 [0.587, 0.652] |
| kl_count_shuf | 0.622 [0.590, 0.654] |
| simple_unixcoder | 0.609 [0.563, 0.655] |

| Contrast | difference [95% CI] | verdict |
|---|---|---|
| kl_cwe - kl_cwe_shuf | +0.084 [+0.060, +0.108] | IMPROVES |
| kl_count - kl_count_shuf | +0.091 [+0.068, +0.115] | IMPROVES |
| kl_cwe - kl_count | -0.009 [-0.018, -0.000] | EQUIVALENT (|dAUC|<0.02) |
| kl_cwe - kl_cwe_only | +0.067 [+0.038, +0.106] | IMPROVES |
| kl_cwe_shuf - null | -0.022 [-0.046, +0.000] | INCONCLUSIVE |
| kl_count_shuf - null | -0.020 [-0.045, +0.001] | INCONCLUSIVE |

## q7b

| Condition | AUC [95% CI] |
|---|---|
| null | 0.669 [0.635, 0.703] |
| kl_cwe | 0.665 [0.628, 0.700] |
| kl_count | 0.683 [0.648, 0.715] |
| kl_cwe_only | 0.642 [0.606, 0.677] |
| kl_cwe_shuf | 0.595 [0.560, 0.630] |
| kl_count_shuf | 0.611 [0.577, 0.645] |
| simple_unixcoder | 0.649 [0.594, 0.702] |

| Contrast | difference [95% CI] | verdict |
|---|---|---|
| kl_cwe - kl_cwe_shuf | +0.070 [+0.045, +0.095] | IMPROVES |
| kl_count - kl_count_shuf | +0.072 [+0.051, +0.092] | IMPROVES |
| kl_cwe - kl_count | -0.017 [-0.034, +0.000] | INCONCLUSIVE |
| kl_cwe - kl_cwe_only | +0.024 [+0.008, +0.043] | IMPROVES |
| kl_cwe_shuf - null | -0.074 [-0.096, -0.051] | WORSE |
| kl_count_shuf - null | -0.058 [-0.077, -0.040] | WORSE |
