# Results summary (auto-generated)
Test samples: 1910 (955 vulnerable), 410 CVE clusters, bootstrap B=10000.

## Conditions (mean over seeds; exact has a 95% cluster-bootstrap CI of the seed-averaged outcome; SD is across seeds)

| Condition | runs | F1 % (SD) | Exact % [95% CI] | Exact seed SD | Partial % | IoU % | Over % | Miss % | Unsupported lines % | Leak % | Copy % |
|---|---|---|---|---|---|---|---|---|---|---|---|
| null | 3 | 96.2 (0.2) | 79.6 [75.5, 83.9] | 0.7 | 90.9 | 86.9 | 7.3 | 5.3 | 0.1 | 0.0 | 0.0 |
| retrieved | 3 | 96.3 (0.1) | 79.8 [75.5, 84.2] | 0.3 | 91.2 | 87.5 | 7.0 | 4.9 | 0.1 | 1.4 | 1.3 |
| random | 3 | 96.3 (0.3) | 79.7 [75.6, 83.9] | 1.0 | 91.0 | 87.3 | 7.4 | 5.1 | 0.1 | 0.3 | 0.2 |
| unannotated | 3 | 96.1 (0.1) | 79.4 [75.1, 83.7] | 0.4 | 90.7 | 87.0 | 7.0 | 5.2 | 0.1 | 1.4 | 1.3 |
| comments | 3 | 96.0 (0.5) | 73.5 [69.1, 78.2] | 1.3 | 87.8 | 82.9 | 9.7 | 5.7 | 0.2 | 0.0 | 0.0 |
| neutral | 3 | 96.2 (0.2) | 78.4 [74.0, 83.0] | 0.5 | 90.4 | 85.9 | 7.5 | 6.0 | 0.1 | 0.0 | 0.0 |
| linenum | 3 | 96.2 (0.3) | 76.6 [72.2, 81.2] | 0.7 | 89.0 | 84.9 | 7.8 | 5.4 | 0.1 | 0.0 | 0.0 |
| vulonly_retrieved | 3 | 66.7 (0.0) | 82.1 [78.2, 86.1] | 0.9 | 94.3 | 90.4 | 8.7 | 0.0 | 0.1 | 1.4 | 1.3 |
| untuned_null | 1 | 4.9 | 0.0 [0.0, 0.0] |  | 0.2 | 0.1 | 2.2 | 97.5 | 4.1 | 0.0 | 0.0 |

## Pre-specified contrasts (exact match, percentage points; Holm-adjusted p within family)

| Family | A - B | diff | 95% CI | p | p (Holm) | seeds with A>B |
|---|---|---|---|---|---|---|
| retrieval | retrieved - null | +0.21 | [-0.97, 1.45] | 0.7292 | 1.0000 | 1 |
| retrieval | retrieved - random | +0.14 | [-1.07, 1.40] | 0.8066 | 1.0000 | 1 |
| retrieval | retrieved - unannotated | +0.45 | [-0.64, 1.69] | 0.4362 | 1.0000 | 2 |
| strategy | comments - null | -6.07 | [-8.10, -4.27] | 0.0000 | 0.0000 | 0 |
| strategy | neutral - null | -1.19 | [-2.39, -0.03] | 0.0462 | 0.0462 | 0 |
| strategy | linenum - null | -2.97 | [-5.31, -0.93] | 0.0032 | 0.0064 | 0 |
| secondary | retrieved - random | +0.14 | [-1.07, 1.40] | 0.8066 | nan |  |
| secondary | retrieved - unannotated | +0.45 | [-0.64, 1.69] | 0.4362 | nan |  |
| secondary | random - null | +0.07 | [-1.16, 1.24] | 0.8994 | nan |  |
| secondary | unannotated - null | -0.24 | [-1.72, 1.08] | 0.7610 | nan |  |
| secondary | vulonly_retrieved - retrieved | +2.27 | [-0.34, 4.94] | 0.0866 | nan |  |

## Retrieval audit
```
{
 "exact_by_similarity_tertile": [
  {
   "range": [
    0.37965118885040283,
    0.6098943948745728
   ],
   "n": 318,
   "exact": [
    0.7651991614255764,
    0.6896214910014639,
    0.8573389656134477
   ]
  },
  {
   "range": [
    0.6099177598953247,
    0.6891499757766724
   ],
   "n": 318,
   "exact": [
    0.7872117400419286,
    0.7385149542302463,
    0.834343588322247
   ]
  },
  {
   "range": [
    0.6897215843200684,
    0.9944682121276855
   ],
   "n": 319,
   "exact": [
    0.8422152560083596,
    0.7903560237349158,
    0.8885417472910215
   ]
  }
 ],
 "spearman_sim_exact": [
  0.06200167998951602,
  0.05544455594734931
 ],
 "spearman_sim_fp": [
  -0.050918309424117215,
  0.11583659492168541
 ],
 "p_pred_vulnerable_by_gold_and_exemplar_label": {
  "gold_1_exemplar_1": 0.9520426287744227,
  "gold_1_exemplar_0": 0.9498299319727891,
  "gold_0_exemplar_1": 0.03264604810996563,
  "gold_0_exemplar_0": 0.018224573780129334
 },
 "one_nn_label_classifier_accuracy": 0.5916230366492147,
 "leak_rate": 0.013612565445026177,
 "copy_rate": 0.01326352530541012,
 "median_exemplar_similarity": 0.6496491432189941
}
```