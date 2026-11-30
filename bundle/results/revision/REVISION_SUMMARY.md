# Revision experiments (inference-only)

Differences are percentage points, variant minus reference; intervals are 95% CVE-cluster bootstrap of seed-averaged, function-paired differences.

## Interventions on the same trained checkpoint

| Comparison | n seeds | Exact, vulnerable (diff) | when exemplar vulnerable | when exemplar clean | Detection (diff) | Identical output % | FPR, clean (diff) | FPR diff, exemplar vulnerable |
|---|---|---|---|---|---|---|---|---|
| retrieved-trained checkpoint: exemplar removed (empty context) vs original exemplar | 3 | -0.1 [-1.4, +1.2] | -0.7 [-2.5, +0.9] | +0.8 [-0.7, +2.2] | +0.6 [-0.2, +1.4] | 91.8 [89.8, 93.7] | +2.7 [+1.6, +3.9] | +2.7 [+1.2, +4.4] |
| retrieved-trained checkpoint: vulnerable exemplar relabelled as not vulnerable vs original exemplar | 3 | -0.8 [-1.4, -0.2] | -1.2 [-2.2, -0.3] | -0.2 [-0.5, +0.2] | -0.6 [-1.0, -0.2] | 97.4 [96.6, 98.2] | -0.3 [-0.6, +0.0] | -0.7 [-1.5, +0.0] |
| retrieved-trained checkpoint: vulnerable exemplar lists wrong lines vs original exemplar | 3 | -0.2 [-0.8, +0.3] | -0.3 [-1.1, +0.7] | -0.2 [-0.5, +0.2] | -0.0 [-0.4, +0.4] | 97.2 [96.3, 98.0] | +0.6 [+0.2, +1.0] | +1.4 [+0.5, +2.4] |
| retrieved-trained checkpoint: positive control: context = the query's true label and true lines vs original exemplar | 3 | +5.7 [+2.9, +8.4] | +5.4 [+2.0, +9.0] | +6.0 [+2.6, +9.7] | +4.7 [+2.7, +6.9] | 81.1 [77.4, 84.7] | -1.0 [-1.7, -0.4] | -1.5 [-2.7, -0.3] |
| retrieved-trained checkpoint: exemplar replaced by a random one vs original exemplar | 3 | -1.0 [-2.0, -0.1] | -1.9 [-3.4, -0.6] | +0.3 [-0.9, +1.4] | -0.3 [-0.9, +0.1] | 91.7 [89.8, 93.5] | -0.7 [-1.2, -0.2] | -0.9 [-1.7, -0.2] |
| retrieved-trained checkpoint: exemplar code without label and lines vs original exemplar | 3 | -0.5 [-1.0, +0.1] | -0.9 [-1.8, -0.0] | +0.2 [-0.5, +0.8] | -0.2 [-0.6, +0.2] | 96.7 [95.8, 97.6] | +2.2 [+1.3, +3.1] | +0.0 [-0.7, +0.6] |
| null-trained checkpoint shown a retrieved exemplar at test time vs its own empty-context prompt | 3 | -32.1 [-35.7, -28.7] | -53.5 [-58.6, -48.6] | -1.4 [-2.9, -0.0] | +3.0 [+1.5, +4.8] | 54.0 [50.1, 57.6] | +37.5 [+33.8, +41.1] | +87.5 [+84.1, +90.4] |
| null-trained checkpoint shown a oracle context at test time vs its own empty-context prompt | 3 | -58.9 [-64.3, -53.6] | -54.2 [-60.1, -48.2] | -65.6 [-72.7, -58.7] | +3.5 [+2.1, +5.1] | 20.9 [18.2, 23.9] | -0.7 [-1.3, -0.1] | -1.5 [-2.6, -0.4] |

## Crossed comment design (exact match, % of vulnerable functions)

| Quantity | Estimate [95% CI] |
|---|---|
| train_orig_test_orig | 79.6 [75.5, 83.9] |
| train_orig_test_strip | 65.1 [60.8, 69.7] |
| train_strip_test_orig | 74.9 [70.4, 79.5] |
| train_strip_test_strip | 73.5 [69.1, 78.2] |
| train_effect_at_original_test (orig-strip) | +4.7 [+3.1, +6.5] |
| train_effect_at_stripped_test (orig-strip) | -8.5 [-12.2, -5.4] |
| test_effect_for_original_training (orig-strip) | +14.6 [+11.2, +18.5] |
| test_effect_for_stripped_training (orig-strip) | +1.3 [+0.2, +2.5] |
| interaction (train x test) | +13.2 [+10.0, +17.0] |
| train_effect_at_original_test, with comments | +7.2 [+4.8, +9.8] |
| interaction, with comments | +21.5 [+17.0, +25.9] |
| train_effect_at_original_test, without comments | +0.9 [-0.9, +2.6] |
| interaction, without comments | +0.2 [-0.3, +0.7] |

## Untuned model, prompting only

| Prompt | Exact % [95% CI] | Recall % | FPR % | F1 % | Copy of context % |
|---|---|---|---|---|---|
| untuned_null | 0.0 [0.0, 0.0] | 2.5 | 0.9 | 4.9 | 0.0 |
| x_untuned__retrieved | 1.2 [0.5, 1.9] | 10.5 | 4.3 | 18.2 | 4.8 |
| x_untuned__random | 0.0 [0.0, 0.0] | 0.7 | 0.4 | 1.4 | 0.6 |
| x_untuned__oracle | 40.3 [35.4, 45.9] | 81.6 | 0.2 | 89.7 | 69.1 |
