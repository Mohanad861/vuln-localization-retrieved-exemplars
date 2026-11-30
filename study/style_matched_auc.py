"""
STYLE-MATCHED AUC  -  how much of the LLM's detection AUC is NOT explained by formatting style?   (CPU, ~5 min; needs the saved score files)

Finding that triggers this: 12 formatting statistics alone (style_features_GBM) reach AUC 0.895 on the Big-Vul gate set, so vulnerable and clean functions differ in style.
Question: does the LLM (AUC 0.99) beat that style shortcut by reading the code, or does it ride on it?
Method (all on the 955 + 955 gate set, scores from the saved .npy files):
  1. style score s_style = out-of-sample GBM score (trained on the TRAINING functions only, the same model as in shortcut_baselines.py)
  2. Spearman correlation between the LLM score and s_style, inside the vulnerable class and inside the clean class
  3. stratified AUC: split the 1,910 functions into 10 strata by s_style (deciles); AUC of the LLM score inside each stratum, combined with weights = number of vulnerable x clean pairs
     (this is the AUC the LLM would have if style gave no information). The same for the retrieved / random / flipped conditions.
RUN:
    python style_matched_auc.py --data F:\\phd_project\\study2\\full\\data --scores F:\\phd_project\\study2\\full\\results\\scores_multi\\ft_null_s11 --out F:\\phd_project\\study2\\full\\results
(repeat with  ...\\ft_retrieved_s11  and the frozen tags; the third argument decides the output name)   Send STYLE_MATCHED_<tag>.md
"""
import json, argparse
from pathlib import Path
import numpy as np
from shortcut_baselines import code_of, style_features

def strat_auc(y, s, strata):
    from sklearn.metrics import roc_auc_score
    num = den = 0.0
    for k in np.unique(strata):
        m = strata == k; yy = y[m]; n1, n0 = int(yy.sum()), int((1 - yy).sum())
        if n1 == 0 or n0 == 0: continue
        w = n1 * n0; num += w * roc_auc_score(yy, s[m]); den += w
    return num / den

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True); ap.add_argument("--scores", required=True); ap.add_argument("--out", required=True); a = ap.parse_args()
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.metrics import roc_auc_score
    from scipy.stats import spearmanr
    D = Path(a.data); S = Path(a.scores); tag = S.name; ld = lambda n: json.load(open(D / n, encoding="utf-8"))
    tr, te, mte = ld("train_base_null.json"), ld("test_base_null.json"), ld("meta_test.json"); vi, ci = ld("gate_ids.json"), ld("gatec_ids.json")
    gbm = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, random_state=0).fit(np.array([style_features(code_of(r)) for r in tr]), np.array([r["vul"] for r in tr]))
    idx = list(vi) + list(ci); y = np.array([1] * len(vi) + [0] * len(ci)); st = gbm.predict_proba(np.array([style_features(code_of(te[i])) for i in idx]))[:, 1]
    cuts = np.quantile(st, np.linspace(0, 1, 11)[1:-1]); strata = np.searchsorted(cuts, st)
    rows = ["# Style-matched AUC [" + tag + "]\n", f"Style score alone: AUC {roc_auc_score(y, st):.3f}.  Strata: 10 deciles of the style score (vulnerable x clean pairs as weights).\n",
            "| Condition | AUC | style-matched AUC | change | Spearman(score, style) vulnerable | Spearman(score, style) clean |", "|---|---|---|---|---|---|"]
    for c in ["null", "retrieved", "random", "flipped"]:
        fv, fc = S / f"{c}_vul.npy", S / f"{c}_clean.npy"
        if not (fv.exists() and fc.exists()): continue
        s = np.concatenate([np.load(fv)[:, 0], np.load(fc)[:, 0]]); assert len(s) == len(y), "score files and gate ids differ in length"
        auc, sm = roc_auc_score(y, s), strat_auc(y, s, strata); r1 = spearmanr(s[y == 1], st[y == 1])[0]; r0 = spearmanr(s[y == 0], st[y == 0])[0]
        rows.append(f"| {c} | {auc:.3f} | {sm:.3f} | {sm - auc:+.3f} | {r1:+.2f} | {r0:+.2f} |"); print(rows[-1])
    rows += ["", "Reading: if the style-matched AUC stays close to the plain AUC and the correlations are small, the model's ranking is not driven by style; a large drop means part of the headline AUC is a formatting shortcut."]
    out = Path(a.out) / f"STYLE_MATCHED_{tag}.md"; out.write_text("\n".join(rows), encoding="utf-8"); print("wrote", out)
if __name__ == "__main__": main()
