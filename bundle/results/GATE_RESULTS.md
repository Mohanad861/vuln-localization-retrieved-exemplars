# Gate test v2 - VULNERABLE arm (untuned Qwen2.5-Coder-3B-Instruct, n=955)

| Condition | Detection % | Exact % | IoU % | Share of lines copied from exemplar code % | from LISTED lines % | Output identical to no-exemplar % |
|---|---|---|---|---|---|---|
| null | 2.5 | 0.0 | 0.1 | nan | nan | 100.0 |
| retrieved | 10.9 | 1.2 | 2.2 | 54.2 | 47.3 | 87.4 |
| random | 0.9 | 0.0 | 0.0 | 80.0 | 77.8 | 96.6 |
| planted | 71.8 | 36.0 | 49.1 | 6.5 | 82.3 | 28.2 |
| flipped | 3.1 | 0.0 | 0.3 | 44.8 | 49.3 | 94.7 |

## Detection by the label the exemplar SHOWED (n, %)

| Condition | shown vulnerable | shown clean |
|---|---|---|
| retrieved | 563, 17.4 | 392, 1.5 |
| random | 498, 1.8 | 457, 0.0 |
| planted | 955, 71.8 | - |
| flipped | 392, 4.6 | 563, 2.1 |

## Paired / stratified contrasts (percentage points, 95% CVE-cluster bootstrap)

- retrieved - null [Detection]: +8.4 [+6.0, +10.9]
- random - null [Detection]: -1.6 [-2.8, -0.4]
- retrieved - random, both showing a VULNERABLE exemplar [Detection]: +15.6 [+11.4, +19.9]
- retrieved - random, both showing a CLEAN exemplar [Detection]: +1.5 [+0.5, +3.0]
- LABEL EFFECT inside retrieved: shown vulnerable - shown clean [Detection]: +15.9 [+11.7, +20.1]
- LABEL EFFECT inside random: shown vulnerable - shown clean [Detection]: +1.8 [+0.7, +3.2]
- flipped - retrieved, all rows [Detection]: -7.7 [-10.2, -5.4]
- flipped - retrieved, true neighbour VULNERABLE (lie says clean) [Detection]: -15.3 [-19.3, -11.6]
- flipped - retrieved, true neighbour CLEAN (lie says vulnerable) [Detection]: +3.1 [+1.2, +5.3]
- planted - null [detection]: +69.3 [+64.3, +73.8]
- planted - null [exact]: +36.0 [+31.1, +41.5]

## Conditions

- retrieved: correct top-1 neighbour (label + vulnerable lines), as in article 1
- random: random labelled neighbour, same format
- planted: exemplar block lists the QUERY'S OWN gold lines as 'vulnerable lines' (positive control)
- flipped: retrieved neighbour with its label LIED about (vulnerable -> 'not vulnerable'; clean -> 'vulnerable' with 2 invented lines)

## Verdict (rules fixed before running)

- POSITIVE CONTROL PASSED (planted exact >= null + 10 points, CI above 0).
- RELEVANCE (label held fixed) matters: +15.6 [+11.4, +19.9]
- LIE 'vulnerable -> clean' suppresses detection: -15.3 [-19.3, -11.6]; LIE 'clean -> vulnerable' raises detection: +3.1 [+1.2, +5.3]