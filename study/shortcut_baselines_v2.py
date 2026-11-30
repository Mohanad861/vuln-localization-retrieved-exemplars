"""
SHORTCUT BASELINES on Big-Vul  (CPU only, ~5-15 min, no GPU, no LLM)

Question a reviewer will ask: "AUC 0.99 and 80% exact match from a 3B model - is that real vulnerability understanding,
or can a trivial model that only sees surface statistics of the Big-Vul split do nearly as well?"

This script trains cheap models on the SAME training functions (7,806) and scores the SAME test functions (1,910) as the LLM study.

PART A  detection (is the function vulnerable?)   metric: AUC, 95% CVE-cluster bootstrap CI, on the 955 + 955 gate set
    length_chars / n_lines        the size of the function only
    tfidf_word_LR                 bag of identifiers and symbols (1-2 grams), logistic regression
    tfidf_char_LR                 character 3-5 grams, logistic regression  (catches formatting / project style)
    style_features_GBM            gradient boosting on 12 formatting statistics (tabs vs spaces, brace style, comment rate, line length ...)
    tfidf_cosine_kNN              top-k neighbours in TF-IDF space, label vote (a retrieval-only classifier)
PART B  localisation (which lines?)   metric: exact set match and line-level F1 on the 955 vulnerable test functions
    all_lines                     answer = every line of the function
    random_k                      k random lines, k drawn from the training distribution of gold-line counts
    position_prior_top_bin        the relative-position decile that most often carries gold lines in training
    line_LR_top1 / line_LR_threshold   logistic regression over single lines (text + 1 neighbour each side)
Reference numbers from the study: LLM detection AUC 0.992 (no exemplar), exact match 79.6 % on the vulnerable test functions.

RUN (venv active; needs scikit-learn:  pip install scikit-learn)
    python shortcut_baselines.py --data F:\\phd_project\\study2\\full\\data --out F:\\phd_project\\study2\\full\\results
Inputs it reads from --data : train_base_null.json, test_base_null.json, meta_train.json, meta_test.json, gate_ids.json, gatec_ids.json
Output: SHORTCUT_BASELINES.md and shortcut_baselines.json in --out.   Send me SHORTCUT_BASELINES.md.
Add --quick for a 1-minute smoke test (subsamples).
"""
import json, argparse
from pathlib import Path
import numpy as np

CODE_MARK = "#Code snippet to inspect (CPP):\n"
def code_of(r): return r["input"].split(CODE_MARK, 1)[1]
def lines_of(r):
    L = code_of(r).split("\n")
    while L and L[-1] == "": L.pop()
    return L

def auc(y, s):
    from sklearn.metrics import roc_auc_score
    return float(roc_auc_score(y, s))

def cluster_ci(y, s, groups, B=2000, seed=11):
    """95% CVE-cluster bootstrap CI for AUC"""
    from sklearn.metrics import roc_auc_score
    rng = np.random.default_rng(seed); ug, inv = np.unique(groups, return_inverse=True); G = len(ug)
    idx_by = [np.where(inv == g)[0] for g in range(G)]; out = []
    for _ in range(B):
        pick = rng.integers(0, G, G); ii = np.concatenate([idx_by[g] for g in pick])
        if y[ii].min() == y[ii].max(): continue
        out.append(roc_auc_score(y[ii], s[ii]))
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))

def style_features(code):
    L = code.split("\n"); n = max(1, len(L)); ne = [l for l in L if l.strip()]; m = max(1, len(ne))
    tabs = sum(l.startswith("\t") for l in ne) / m; sp = sum(l.startswith("  ") for l in ne) / m
    return [len(code), n, np.mean([len(l) for l in ne]) if ne else 0, max([len(l) for l in L] + [0]),
            tabs, sp, sum("/*" in l or "//" in l for l in L) / n, sum(l.strip() == "{" for l in L) / n,
            sum(l.rstrip().endswith("{") for l in L) / n, code.count("(") / max(1, len(code)) * 100, sum(l.endswith(" ") for l in L) / n,
            sum(l.strip() == "" for l in L) / n]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True); ap.add_argument("--out", required=True); ap.add_argument("--quick", action="store_true"); ap.add_argument("--adapter-preds", default="", help="comma-separated generated_predictions.jsonl files of adapters (1910 rows, test order)"); a = ap.parse_args()
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.ensemble import HistGradientBoostingClassifier
    D = Path(a.data); O = Path(a.out); O.mkdir(parents=True, exist_ok=True)
    ld = lambda n: json.load(open(D / n, encoding="utf-8"))
    tr, te, mtr, mte = ld("train_base_null.json"), ld("test_base_null.json"), ld("meta_train.json"), ld("meta_test.json")
    assert [r["id"] for r in tr] == [r["id"] for r in mtr] and [r["id"] for r in te] == [r["id"] for r in mte], "data and meta rows are not aligned"
    try: gv, gc = ld("gate_ids.json"), ld("gatec_ids.json"); gate = np.array(sorted(list(gv) + list(gc)))
    except Exception: gate = np.arange(len(te)); print("gate ids not found: using all test functions")
    if a.quick:
        rng = np.random.default_rng(0); tri = rng.choice(len(tr), 1500, replace=False); tr = [tr[i] for i in tri]; mtr = [mtr[i] for i in tri]
        gate = rng.choice(gate, 400, replace=False)
    Xtr = [code_of(r) for r in tr]; Xte = [code_of(r) for r in te]; ytr = np.array([r["vul"] for r in tr]); yte = np.array([r["vul"] for r in te])
    cve_te = np.array([(m["cve"] or f"__blank{i}") for i, m in enumerate(mte)])
    ys, gs = yte[gate], cve_te[gate]
    M = ["# Shortcut baselines on Big-Vul (trained on the study's training split, scored on its test split)\n",
         f"Training functions: {len(tr)} ({int(ytr.sum())} vulnerable). Gate test set: {len(gate)} functions ({int(ys.sum())} vulnerable). 95% CIs are CVE-cluster bootstrap (B=2000).\n",
         "## A. Detection (AUC)\n", "| Baseline | AUC [95% CI] |", "|---|---|"]
    R = {}
    def add(name, s):
        s = np.asarray(s, float)[gate]; lo, hi = cluster_ci(ys, s, gs); R[name] = [auc(ys, s), lo, hi]; M.append(f"| {name} | {R[name][0]:.3f} [{lo:.3f}, {hi:.3f}] |"); print(M[-1])
    add("length_chars", [len(x) for x in Xte]); add("n_lines", [x.count("\n") + 1 for x in Xte])
    v = TfidfVectorizer(token_pattern=r"[A-Za-z_]\w*|\S", ngram_range=(1, 2), min_df=2, sublinear_tf=True, max_features=300000); A = v.fit_transform(Xtr)
    add("tfidf_word_LR", LogisticRegression(C=3, max_iter=3000).fit(A, ytr).decision_function(v.transform(Xte)))
    vc = TfidfVectorizer(analyzer="char", ngram_range=(3, 5), min_df=3, sublinear_tf=True, max_features=300000); Ac = vc.fit_transform(Xtr)
    add("tfidf_char_LR", LogisticRegression(C=3, max_iter=3000).fit(Ac, ytr).decision_function(vc.transform(Xte)))
    F = np.array([style_features(x) for x in Xtr]); Ft = np.array([style_features(x) for x in Xte])
    add("style_features_GBM", HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, random_state=0).fit(F, ytr).predict_proba(Ft)[:, 1])
    S = (v.transform(Xte) @ A.T).tocsr()   # cosine (tf-idf rows are L2-normalised)
    for k in (1, 5, 25):
        sc = np.zeros(len(Xte))
        for i in range(len(Xte)):
            row = S.getrow(i); idx = row.indices; val = row.data
            if len(val) == 0: continue
            o = np.argsort(-val)[:k]; top, w = idx[o], val[o]; sc[i] = (w * (2 * ytr[top] - 1)).sum() / max(w.sum(), 1e-9)
        add(f"tfidf_cosine_kNN_k{k}", sc)
    # ---------- B. localisation
    M += ["", "## B. Localisation on the vulnerable test functions (exact set match, line-F1)\n", "| Baseline | exact % | line F1 % |", "|---|---|---|"]
    vt = [i for i in range(len(te)) if mte[i]["vul"] == 1]
    if a.quick: vt = vt[:300]
    gold_te = {i: set(mte[i]["gold_idx"]) for i in vt}
    def line_f1(p, g):
        if not p: return 0.0
        tp = len(p & g); return 0.0 if tp == 0 else 2 * tp / (len(p) + len(g))
    def txt(i, S): L = [x.strip() for x in lines_of(te[i])]; return {L[j] for j in S if 0 <= j < len(L)}
    gold_tx = {i: txt(i, gold_te[i]) for i in vt}
    STR = [("1 line", 1, 1), ("2-3 lines", 2, 3), ("4-9 lines", 4, 9), ("10+ lines", 10, 10**6)]
    TXT = {}   # name -> (all exact, all F1, [strata (n, exact, F1)])
    def met(preds_tx, ids):
        return (np.mean([preds_tx[i] == gold_tx[i] for i in ids]) * 100, np.mean([line_f1(preds_tx[i], gold_tx[i]) for i in ids]) * 100)
    def report_tx(name, preds_tx):
        a_ = met(preds_tx, vt); st = []
        for nm, lo, hi in STR:
            ids = [i for i in vt if lo <= len(gold_te[i]) <= hi]; st.append((nm, len(ids)) + met(preds_tx, ids))
        TXT[name] = [a_[0], a_[1]] + [list(x) for x in st]
        L1 = f"| {name} | {a_[0]:.1f} | {a_[1]:.1f} | " + " | ".join(f"{x[2]:.1f} / {x[3]:.1f}" for x in st) + " |"; TXT_LINES.append(L1); print(L1)
    TXT_LINES = []
    def report(name, preds):
        ex = np.mean([preds[i] == gold_te[i] for i in vt]) * 100; f1 = np.mean([line_f1(preds[i], gold_te[i]) for i in vt]) * 100
        R["loc_" + name] = [ex, f1]; M.append(f"| {name} | {ex:.1f} | {f1:.1f} |"); print(M[-1])
        report_tx(name, {i: txt(i, preds[i]) for i in vt})
    nL = {i: len(lines_of(te[i])) for i in vt}
    report("all_lines", {i: set(range(nL[i])) for i in vt})
    rng = np.random.default_rng(5); kd = [len(m["gold_idx"]) for m in mtr if m["vul"] == 1]
    report("random_k", {i: set(rng.choice(nL[i], min(nL[i], int(rng.choice(kd))), replace=False).tolist()) for i in vt})
    rel = []
    for r, m in zip(tr, mtr):
        if m["vul"] == 1:
            n = max(1, len(lines_of(r))); rel += [gi / n for gi in m["gold_idx"]]
    hist, edges = np.histogram(rel, bins=10, range=(0, 1), density=True); b = int(np.argmax(hist))
    report("position_prior_top_bin", {i: {j for j in range(nL[i]) if edges[b] <= j / max(1, nL[i]) < edges[b + 1]} for i in vt})
    def line_docs(r):
        L = lines_of(r); docs = []
        for j, l in enumerate(L):
            p = L[j - 1] if j > 0 else ""; q = L[j + 1] if j + 1 < len(L) else ""
            docs.append(l.strip() + " ||| " + p.strip() + " ||| " + q.strip())
        return docs
    trv = [i for i in range(len(tr)) if mtr[i]["vul"] == 1]
    if a.quick: trv = trv[:400]
    docs, lab = [], []
    for i in trv:
        d = line_docs(tr[i]); g = set(mtr[i]["gold_idx"]); docs += d; lab += [1 if j in g else 0 for j in range(len(d))]
    lv = TfidfVectorizer(token_pattern=r"[A-Za-z_]\w*|\S", ngram_range=(1, 2), min_df=2, sublinear_tf=True, max_features=300000); Al = lv.fit_transform(docs); lab = np.array(lab)
    clf = LogisticRegression(C=2, max_iter=3000, class_weight="balanced").fit(Al, lab)
    P = {i: clf.decision_function(lv.transform(line_docs(te[i]))) for i in vt}
    report("line_LR_top1", {i: {int(np.argmax(P[i]))} for i in vt})
    best = None; ptr = clf.decision_function(Al)   # threshold tuned on training lines only
    for th in np.linspace(np.percentile(ptr, 50), np.percentile(ptr, 99), 25):
        pr = ptr > th; tp = (pr & (lab == 1)).sum(); f = 2 * tp / max(1, pr.sum() + lab.sum())
        if best is None or f > best[0]: best = (f, th)
    th = best[1]; report("line_LR_threshold", {i: ({j for j, s in enumerate(P[i]) if s > th} or {int(np.argmax(P[i]))}) for i in vt})
    for fpath in [x for x in a.adapter_preds.split(",") if x.strip()]:
        rows_ = [json.loads(l) for l in open(fpath.strip(), encoding="utf-8")]; assert len(rows_) == len(te), f"{fpath}: {len(rows_)} rows, expected {len(te)}"
        pt = {}
        for i in vt:
            p_ = rows_[i]["predict"]; pt[i] = set() if not p_.startswith("I found") else {x.strip() for x in p_.split("\n")[1:] if x.strip()}
        report_tx("adapter:" + Path(fpath.strip()).parent.parent.name + "/" + Path(fpath.strip()).name[:12], pt)
    M += ["", "## B2. Same comparison on sets of DISTINCT LINE TEXTS (like for like with the adapters) and by gold-set size", "",
          "| Method | exact % | line F1 % | 1 line: exact / F1 | 2-3 lines | 4-9 lines | 10+ lines |", "|---|---|---|---|---|---|---|"] + TXT_LINES
    M += ["", "Stratum sizes: " + ", ".join(f"{nm}: {sum(1 for i in vt if lo <= len(gold_te[i]) <= hi)}" for nm, lo, hi in STR)]
    R["loc_text_sets"] = TXT
    M += ["", "Reference (the study): LLM exact match on the same vulnerable test functions = 79.6 % (no-exemplar adapter, 3 seeds); detection AUC 0.992.",
          "Reading rule: if a cheap baseline gets within a few points of the LLM, the headline is a dataset shortcut; if it is far below, the LLM is doing something surface statistics cannot."]
    (O / "SHORTCUT_BASELINES.md").write_text("\n".join(M), encoding="utf-8"); json.dump(R, open(O / "shortcut_baselines.json", "w"), indent=1); print("\nwrote", O / "SHORTCUT_BASELINES.md")

if __name__ == "__main__": main()
