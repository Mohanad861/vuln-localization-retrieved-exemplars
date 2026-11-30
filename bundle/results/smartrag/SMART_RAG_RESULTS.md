# Smart RAG - results (955 vulnerable vs 955 clean test functions; first-token AUC; 95% CVE-cluster bootstrap)

Rule fixed in advance: a Smart RAG candidate is an IMPROVEMENT only if it beats BOTH no context and simple RAG by >= 0.02 AUC with a 95% CI that excludes 0; EQUIVALENT if the whole CI lies inside +-0.02; otherwise INCONCLUSIVE.

## q3b_lf

| Context condition | AUC [95% CI] | detection / false alarms at s>0 |
|---|---|---|
| null | 0.642 [0.607, 0.678] | 1.8% / 0.6% |
| retrieved | 0.562 [0.522, 0.600] | 9.3% / 3.7% |
| random | 0.584 [0.555, 0.615] | 0.5% / 0.4% |
| flipped | 0.473 [0.436, 0.511] | 2.0% / 3.1% |
| simple_unixcoder | 0.609 [0.563, 0.655] | 9.6% / 3.0% |
| rerank | 0.589 [0.546, 0.633] | 10.7% / 4.2% |
| kl | 0.683 [0.635, 0.727] | 26.0% / 9.6% |
| kl_cwe | 0.704 [0.667, 0.740] | 56.6% / 27.5% |
| kl_lines | 0.678 [0.630, 0.721] | 30.5% / 11.2% |
| simple_gate | 0.650 [0.615, 0.687] |  |
| rerank_gate | 0.653 [0.612, 0.697] |  |

| Smart candidate | vs no context | vs simple RAG (article-2 retriever) | vs simple RAG (unixcoder) | verdict |
|---|---|---|---|---|
| simple_gate | +0.008 [-0.007, +0.021] INCONCLUSIVE | +0.088 [+0.056, +0.121] IMPROVES | +0.041 [-0.000, +0.083] INCONCLUSIVE | no improvement on both references (Holm p=0.549) |
| rerank | -0.053 [-0.098, -0.011] WORSE | +0.028 [-0.006, +0.060] INCONCLUSIVE | -0.020 [-0.044, +0.002] INCONCLUSIVE | no improvement on both references (Holm p=0.314) |
| rerank_gate | +0.011 [-0.012, +0.038] INCONCLUSIVE | +0.092 [+0.053, +0.131] IMPROVES | +0.044 [+0.007, +0.081] IMPROVES | no improvement on both references (Holm p=0.549) |
| kl | +0.041 [+0.005, +0.077] IMPROVES | +0.121 [+0.080, +0.164] IMPROVES | +0.074 [+0.033, +0.115] IMPROVES | improves but not after Holm (Holm p=0.150) |
| kl_cwe | +0.062 [+0.039, +0.084] IMPROVES | +0.143 [+0.096, +0.188] IMPROVES | +0.095 [+0.047, +0.145] IMPROVES | IMPROVEMENT on both references (Holm p=0.002) |
| kl_lines | +0.036 [-0.001, +0.071] INCONCLUSIVE | +0.116 [+0.076, +0.158] IMPROVES | +0.069 [+0.028, +0.110] IMPROVES | no improvement on both references (Holm p=0.232) |

## q7b

| Context condition | AUC [95% CI] | detection / false alarms at s>0 |
|---|---|---|
| null | 0.669 [0.635, 0.703] | 0.0% / 0.0% |
| retrieved | 0.648 [0.596, 0.696] | 0.7% / 0.0% |
| random | 0.621 [0.582, 0.660] | 0.0% / 0.0% |
| flipped | 0.638 [0.601, 0.675] | 0.4% / 0.3% |
| simple_unixcoder | 0.649 [0.594, 0.702] | 0.4% / 0.0% |
| rerank | 0.648 [0.599, 0.698] | 0.6% / 0.0% |
| kl | 0.705 [0.665, 0.747] | 2.1% / 0.6% |
| kl_cwe | 0.665 [0.628, 0.700] | 6.0% / 2.4% |
| kl_lines | 0.700 [0.657, 0.743] | 1.7% / 0.5% |
| simple_gate | 0.655 [0.620, 0.691] |  |
| rerank_gate | 0.653 [0.613, 0.696] |  |

| Smart candidate | vs no context | vs simple RAG (article-2 retriever) | vs simple RAG (unixcoder) | verdict |
|---|---|---|---|---|
| simple_gate | -0.014 [-0.032, +0.005] INCONCLUSIVE | +0.007 [-0.020, +0.036] INCONCLUSIVE | +0.007 [-0.029, +0.041] INCONCLUSIVE | no improvement on both references (Holm p=1.000) |
| rerank | -0.021 [-0.060, +0.017] INCONCLUSIVE | -0.000 [-0.027, +0.027] INCONCLUSIVE | -0.001 [-0.024, +0.022] INCONCLUSIVE | no improvement on both references (Holm p=1.000) |
| rerank_gate | -0.016 [-0.041, +0.010] INCONCLUSIVE | +0.005 [-0.026, +0.038] INCONCLUSIVE | +0.004 [-0.026, +0.036] INCONCLUSIVE | no improvement on both references (Holm p=1.000) |
| kl | +0.036 [+0.006, +0.067] IMPROVES | +0.057 [+0.025, +0.087] IMPROVES | +0.057 [+0.027, +0.086] IMPROVES | improves but not after Holm (Holm p=0.112) |
| kl_cwe | -0.004 [-0.030, +0.024] INCONCLUSIVE | +0.017 [-0.024, +0.058] INCONCLUSIVE | +0.016 [-0.030, +0.062] INCONCLUSIVE | no improvement on both references (Holm p=1.000) |
| kl_lines | +0.031 [-0.002, +0.063] INCONCLUSIVE | +0.052 [+0.020, +0.081] IMPROVES | +0.051 [+0.022, +0.078] IMPROVES | no improvement on both references (Holm p=0.310) |

## Consistency across seeds / models

| Group | candidate | tags where it improves on both references |
|---|---|---|
| q3b_lf | simple_gate | 0 of 1 (-) |
| q3b_lf | rerank | 0 of 1 (-) |
| q3b_lf | rerank_gate | 0 of 1 (-) |
| q3b_lf | kl | 0 of 1 (-) |
| q3b_lf | kl_cwe | 1 of 1 (q3b_lf) |
| q3b_lf | kl_lines | 0 of 1 (-) |
| q7b | simple_gate | 0 of 1 (-) |
| q7b | rerank | 0 of 1 (-) |
| q7b | rerank_gate | 0 of 1 (-) |
| q7b | kl | 0 of 1 (-) |
| q7b | kl_cwe | 0 of 1 (-) |
| q7b | kl_lines | 0 of 1 (-) |