# Gate scores - ROC analysis (adds ranking quality, not just yes/no counts)   ~30 min

Why: with hard answers the exemplar raised detection AND false alarms together (about x2.6 vs x2.8 ratio). That pattern means "threshold shift", not "more information".
A threshold-free metric (AUC) decides it: does the exemplar change how well the model RANKS vulnerable above clean functions?
Also tested: is the model any better than simply copying the retrieved neighbour's own label (a no-model baseline)?

## Steps (PowerShell, F:\New Results\study, venv active, same as before)
1. Copy gate_scores.py next to gate_study3.py. Prerequisites: both arms already run (runs\gate_* and runs\gatec_*), and runs\untuned_null.
2. python gate_scores.py score        -> 8 files in results\scores (null/retrieved/random/flipped x vul/clean). Resumable.
   WATCH the lines "agreement(argmax token vs saved hard answer)=..%". They must be ~100%. If any is below 99%, STOP and send me that screen: the prompt tokenisation does not match the original run.
   Out of memory? set a smaller budget first:  $env:GATE_TOKEN_BUDGET="3000"
3. python gate_scores.py analyze      -> results\GATE_SCORES.md, gate_scores.json, gate_roc.png
4. Send me GATE_SCORES.md and gate_roc.png (and the printed agreement lines).

## Rules fixed before running
- A difference counts only if its 95% CVE-cluster CI excludes 0 AND |dAUC| >= 0.02.
- AUC(retrieved) - AUC(no exemplar): >= +0.02 => retrieval adds ranking information; within +/-0.02 => it only shifts the operating point.
- AUC(flipped) - AUC(retrieved) <= -0.02 => a lying exemplar degrades ranking.
- AUC(retrieved model) - AUC(neighbour-label-only baseline): shows whether the model does more than copy the neighbour's label.
Caveats: one model, greedy-equivalent first-token score, 955 vs 955 balanced sample (AUC does not depend on prevalence; the precision column assumes 3.2%).
