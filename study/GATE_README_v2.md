# Gate test v2 - add the CLEAN-function arm (about 45 minutes)

Why: the vulnerable arm showed that a frozen model follows the exemplar (retrieved 17.4% vs random 1.8% detection when both show a "vulnerable" exemplar; a "clean" lie on a vulnerable neighbour cuts detection by 15 points).
It cannot show whether this is real skill or just "say vulnerable whenever the exemplar says vulnerable". The clean arm answers that: on functions that are NOT vulnerable, how often does the exemplar's label make the model raise a false alarm?

## Steps (PowerShell, in F:\New Results\study, venv active)
1. Replace gate_study3.py with the new file (keep the old as gate_study3_old.py if you want). It still forces the FULL data folder.
   Make sure config.py line 25 ends with == "1" (fixed earlier).
2. python gate_study3.py build --arm clean     (seconds; adds gatec_* datasets; the vulnerable arm's files are not touched. Do NOT re-run build for the vulnerable arm.)
3. python gate_study3.py run --arm clean       (3 conditions x ~12-15 min; resumable)
4. python gate_study3.py analyze --arm clean   -> results\GATE_RESULTS_clean.md and gate_results_clean.json
5. python gate_study3.py analyze               -> re-writes the vulnerable-arm report, now WITH the stratified tables (no model rerun)
6. Send me both GATE_RESULTS*.md (and the 3 new generated_predictions.jsonl if you want a second independent check).

## Rules fixed BEFORE running (do not change after seeing results)
- LABEL-FOLLOWING = on clean functions, false-alarm rate with a shown-vulnerable exemplar minus with a shown-clean exemplar is >= 3 points with the 95% CI above 0, in the random OR the retrieved condition.
  If it holds in RANDOM, the model follows the label itself, regardless of relevance.
- A lying "vulnerable" label on a clean neighbour RAISES false alarms = flipped - retrieved on rows whose true neighbour is clean, CI above 0.
- Read both arms together: detection gain on vulnerable functions is only meaningful if it is not matched by a false-alarm rise on clean ones.
Caveats: greedy decoding, one model, one seed; no claim beyond this model family until replicated.
