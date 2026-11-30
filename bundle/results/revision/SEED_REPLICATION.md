# Seed replication (exact match, vulnerable test functions; points)

Margin fixed in advance: +-2.5 points. 95% CVE-cluster bootstrap (B=10000) of seed-averaged, function-paired differences.

## replication seeds 44+55 (prospective)

| Contrast | seeds found | Exact: variant | Exact: reference | Exact diff [95% CI] | verdict | per-seed exact diff | Detection diff | FPR (clean) diff |
|---|---|---|---|---|---|---|---|---|
| retrieved - null | 2 | 79.9 [75.6, 84.3] | 79.6 [75.4, 83.8] | +0.3 [-1.2, +1.9] | EQUIVALENT (CI inside +-2.5) | +0.6, +0.0 | +0.0 [-0.9, +0.9] | -0.3 [-1.4, +0.6] |
| retrieved - random | 2 | 79.9 [75.6, 84.3] | 79.7 [75.6, 83.9] | +0.2 [-1.2, +1.7] | EQUIVALENT (CI inside +-2.5) | +0.1, +0.2 | +0.1 [-0.4, +0.6] | -0.5 [-1.3, +0.3] |
| random - null | 2 | 79.7 [75.6, 83.9] | 79.6 [75.4, 83.8] | +0.2 [-1.4, +1.9] | EQUIVALENT (CI inside +-2.5) | +0.5, -0.2 | -0.1 [-0.7, +0.6] | +0.2 [-0.7, +1.1] |

## all five seeds 11,22,33,44,55

| Contrast | seeds found | Exact: variant | Exact: reference | Exact diff [95% CI] | verdict | per-seed exact diff | Detection diff | FPR (clean) diff |
|---|---|---|---|---|---|---|---|---|
| retrieved - null | 5 | 79.9 [75.6, 84.2] | 79.6 [75.6, 83.8] | +0.3 [-0.7, +1.3] | EQUIVALENT (CI inside +-2.5) | +1.4, -0.5, -0.2, +0.6, +0.0 | +0.2 [-0.4, +0.9] | +0.0 [-0.8, +0.7] |
| retrieved - random | 5 | 79.9 [75.6, 84.2] | 79.7 [75.6, 83.9] | +0.1 [-0.8, +1.2] | EQUIVALENT (CI inside +-2.5) | +1.6, -0.8, -0.3, +0.1, +0.2 | +0.1 [-0.3, +0.7] | -0.1 [-0.7, +0.5] |
| random - null | 5 | 79.7 [75.6, 83.9] | 79.6 [75.6, 83.8] | +0.1 [-0.7, +1.0] | EQUIVALENT (CI inside +-2.5) | -0.2, +0.3, +0.1, +0.5, -0.2 | +0.1 [-0.3, +0.5] | +0.1 [-0.5, +0.7] |

## original seeds 11,22,33

| Contrast | seeds found | Exact: variant | Exact: reference | Exact diff [95% CI] | verdict | per-seed exact diff | Detection diff | FPR (clean) diff |
|---|---|---|---|---|---|---|---|---|
| retrieved - null | 3 | 79.8 [75.5, 84.2] | 79.6 [75.5, 83.9] | +0.2 [-1.0, +1.5] | EQUIVALENT (CI inside +-2.5) | +1.4, -0.5, -0.2 | +0.4 [-0.2, +1.1] | +0.2 [-0.5, +0.8] |
| retrieved - random | 3 | 79.8 [75.5, 84.2] | 79.7 [75.6, 83.9] | +0.1 [-1.1, +1.4] | EQUIVALENT (CI inside +-2.5) | +1.6, -0.8, -0.3 | +0.2 [-0.3, +0.8] | +0.2 [-0.5, +0.9] |
| random - null | 3 | 79.7 [75.6, 83.9] | 79.6 [75.5, 83.9] | +0.1 [-1.2, +1.2] | EQUIVALENT (CI inside +-2.5) | -0.2, +0.3, +0.1 | +0.2 [-0.3, +0.7] | -0.0 [-0.5, +0.6] |

- run null_s44: found
- run null_s55: found
- run retrieved_s44: found
- run retrieved_s55: found
- run random_s44: found
- run random_s55: found
