# Gate test v2 - CLEAN arm (untuned Qwen2.5-Coder-3B-Instruct, n=955)

| Condition | FALSE-ALARM rate % | Share of lines copied from exemplar code % | from LISTED lines % | Output identical to no-exemplar % |
|---|---|---|---|---|
| null | 0.9 | nan | nan | 100.0 |
| retrieved | 4.2 | 46.4 | 41.1 | 94.9 |
| random | 0.4 | 87.5 | 70.8 | 98.6 |
| flipped | 3.5 | 51.7 | 45.8 | 95.8 |

## FALSE-ALARM rate by the label the exemplar SHOWED (n, %)

| Condition | shown vulnerable | shown clean |
|---|---|---|
| retrieved | 388, 7.7 | 567, 1.8 |
| random | 504, 0.8 | 451, 0.0 |
| flipped | 567, 5.5 | 388, 0.5 |

## Paired / stratified contrasts (percentage points, 95% CVE-cluster bootstrap)

- retrieved - null [FALSE-ALARM rate]: +3.2 [+1.7, +4.9]
- random - null [FALSE-ALARM rate]: -0.5 [-1.4, +0.2]
- retrieved - random, both showing a VULNERABLE exemplar [FALSE-ALARM rate]: +6.9 [+3.9, +10.2]
- retrieved - random, both showing a CLEAN exemplar [FALSE-ALARM rate]: +1.8 [+0.7, +3.0]
- LABEL EFFECT inside retrieved: shown vulnerable - shown clean [FALSE-ALARM rate]: +6.0 [+2.9, +9.3]
- LABEL EFFECT inside random: shown vulnerable - shown clean [FALSE-ALARM rate]: +0.8 [+0.2, +1.7]
- flipped - retrieved, all rows [FALSE-ALARM rate]: -0.7 [-2.5, +0.9]
- flipped - retrieved, true neighbour VULNERABLE (lie says clean) [FALSE-ALARM rate]: -7.2 [-10.5, -4.4]
- flipped - retrieved, true neighbour CLEAN (lie says vulnerable) [FALSE-ALARM rate]: +3.7 [+1.8, +5.7]

## Conditions

- retrieved: correct top-1 neighbour (label + vulnerable lines), as in article 1
- random: random labelled neighbour, same format
- flipped: retrieved neighbour with its label LIED about (vulnerable -> 'not vulnerable'; clean -> 'vulnerable' with 2 invented lines)

## Verdict (rules fixed before running)

- LABEL-FOLLOWING on CLEAN functions (pre-specified: shown-vulnerable minus shown-clean false-alarm rate >= 3 points with CI above 0, in random OR retrieved): YES - random +0.8 [+0.2, +1.7]; retrieved +6.0 [+2.9, +9.3]
- A LYING 'vulnerable' label on a clean neighbour RAISES false alarms: +3.7 [+1.8, +5.7]