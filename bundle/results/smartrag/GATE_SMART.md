# Smart RAG - E1 confidence-gated retrieval (feature: agree; 955 vulnerable vs 955 clean test functions)

Gated score = retrieved-context score if the gate opens, else no-context score. Threshold tuned by 2-fold CVE cross-fitting (R=10 repeats); 95% CVE-cluster bootstrap, B=3000. Rule fixed in advance: improvement only if the 95% CI of the AUC difference excludes 0 and the difference is >= 0.02.

| Model / adapter | AUC none | AUC simple RAG | AUC gated | gate open | gated - none | gated - simple RAG | oracle gate (ceiling) | oracle - none |
|---|---|---|---|---|---|---|---|---|
| cl7b | 0.395 | 0.421 | 0.416 | 87% | +0.021 [-0.008, +0.049] INCONCLUSIVE | -0.005 [-0.012, +0.002] EQUIVALENT (|dAUC|<0.02) | 0.367 | -0.027 [-0.048, -0.007] |
| dsc67 | 0.642 | 0.561 | 0.580 | 33% | -0.062 [-0.094, -0.029] WORSE | +0.019 [-0.022, +0.063] INCONCLUSIVE | 0.577 | -0.065 [-0.110, -0.021] |
| ft_null_s11 | 0.991 | 0.873 | 0.977 | 22% | -0.014 [-0.021, -0.009] INCONCLUSIVE | +0.104 [+0.087, +0.122] IMPROVES | 0.996 | +0.004 [+0.002, +0.008] |
| ft_null_s22 | 0.993 | 0.885 | 0.978 | 22% | -0.014 [-0.020, -0.009] EQUIVALENT (|dAUC|<0.02) | +0.093 [+0.077, +0.109] IMPROVES | 0.995 | +0.002 [-0.000, +0.005] |
| ft_null_s33 | 0.991 | 0.870 | 0.975 | 22% | -0.016 [-0.023, -0.011] INCONCLUSIVE | +0.105 [+0.087, +0.124] IMPROVES | 0.995 | +0.003 [+0.001, +0.007] |
| ft_random_s11 | 0.990 | 0.991 | 0.990 | 72% | -0.000 [-0.003, +0.003] EQUIVALENT (|dAUC|<0.02) | -0.000 [-0.001, +0.001] EQUIVALENT (|dAUC|<0.02) | 0.990 | -0.000 [-0.003, +0.002] |
| ft_random_s22 | 0.991 | 0.990 | 0.990 | 68% | -0.001 [-0.003, +0.001] EQUIVALENT (|dAUC|<0.02) | -0.000 [-0.001, +0.001] EQUIVALENT (|dAUC|<0.02) | 0.990 | -0.001 [-0.003, +0.001] |
| ft_random_s33 | 0.991 | 0.989 | 0.990 | 34% | -0.001 [-0.002, +0.000] EQUIVALENT (|dAUC|<0.02) | +0.001 [-0.001, +0.003] EQUIVALENT (|dAUC|<0.02) | 0.989 | -0.002 [-0.004, -0.001] |
| ft_retrieved_s11 | 0.988 | 0.991 | 0.991 | 82% | +0.003 [+0.000, +0.006] EQUIVALENT (|dAUC|<0.02) | -0.000 [-0.001, +0.001] EQUIVALENT (|dAUC|<0.02) | 0.991 | +0.003 [+0.000, +0.006] |
| ft_retrieved_s22 | 0.991 | 0.993 | 0.992 | 87% | +0.001 [-0.001, +0.004] EQUIVALENT (|dAUC|<0.02) | -0.000 [-0.001, +0.000] EQUIVALENT (|dAUC|<0.02) | 0.993 | +0.002 [-0.000, +0.004] |
| ft_retrieved_s33 | 0.991 | 0.993 | 0.992 | 78% | +0.001 [-0.001, +0.004] EQUIVALENT (|dAUC|<0.02) | -0.001 [-0.001, +0.000] EQUIVALENT (|dAUC|<0.02) | 0.993 | +0.002 [-0.001, +0.005] |
| phi35 | 0.634 | 0.610 | 0.643 | 23% | +0.009 [-0.005, +0.023] INCONCLUSIVE | +0.032 [+0.005, +0.059] IMPROVES | 0.741 | +0.107 [+0.085, +0.129] |
| phi35_pno | 0.662 | 0.635 | 0.671 | 22% | +0.009 [-0.005, +0.022] INCONCLUSIVE | +0.036 [+0.012, +0.060] IMPROVES | 0.788 | +0.126 [+0.107, +0.146] |
| q14b | 0.654 | 0.662 | 0.660 | 58% | +0.006 [-0.010, +0.024] INCONCLUSIVE | -0.002 [-0.016, +0.012] EQUIVALENT (|dAUC|<0.02) | 0.663 | +0.009 [-0.013, +0.032] |
| q15b | 0.695 | 0.623 | 0.682 | 22% | -0.013 [-0.024, -0.001] INCONCLUSIVE | +0.059 [+0.036, +0.081] IMPROVES | 0.666 | -0.029 [-0.048, -0.009] |
| q3b_chat | 0.638 | 0.547 | 0.604 | 22% | -0.035 [-0.060, -0.011] WORSE | +0.057 [+0.021, +0.092] IMPROVES | 0.596 | -0.043 [-0.082, -0.002] |
| q3b_lf | 0.642 | 0.562 | 0.622 | 22% | -0.020 [-0.040, -0.001] WORSE | +0.061 [+0.029, +0.091] IMPROVES | 0.668 | +0.026 [-0.008, +0.059] |
| q3b_lf_code3 | 0.642 | 0.574 | 0.622 | 22% | -0.020 [-0.050, +0.013] INCONCLUSIVE | +0.048 [+0.016, +0.081] IMPROVES | 0.569 | -0.073 [-0.105, -0.041] |
| q3b_lf_unix3 | 0.642 | 0.595 | 0.617 | 30% | -0.025 [-0.057, +0.011] INCONCLUSIVE | +0.022 [-0.012, +0.055] INCONCLUSIVE | 0.581 | -0.061 [-0.093, -0.027] |
| q7b | 0.669 | 0.648 | 0.651 | 45% | -0.018 [-0.040, +0.005] INCONCLUSIVE | +0.003 [-0.022, +0.028] INCONCLUSIVE | 0.563 | -0.106 [-0.142, -0.070] |

Reading guide: 'gated - simple RAG' is the claim that matters for the paper (is the gate better than blindly retrieving?). 'oracle - none' is the most that ANY gate could add on these exemplars; if it is small, selecting among top-1 exemplars cannot help and the improvement must come from better retrieval (E2/E3) or knowledge-level context (E4), or from RAG-aware training (E5).