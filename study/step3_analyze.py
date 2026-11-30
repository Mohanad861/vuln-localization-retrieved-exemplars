"""STEP 3 - score every run and produce all numbers/tables for the article.   Usage: python step3_analyze.py
Outputs (in <WORK_DIR>/results): summary.json, RESULTS_SUMMARY.md, per_sample.csv, tables/*.csv
Statistics: cluster bootstrap over CVE identifiers (blank CVE = singleton clusters), B=BOOT_B, 95% percentile intervals;
paired contrasts on seed-averaged per-sample outcomes; Holm correction inside each pre-specified family (config.PRIMARY_CONTRASTS)."""
import json, math, sys, csv
import numpy as np
from collections import Counter
from scipy import stats
import config as C
from common import *
import step2_run_experiments as S2

def log(*a): print("[step3]", *a, flush=True)
meta = {s: load_json(C.DATA_DIR / f"meta_{s}.json") for s in ("train", "test")}; M = meta["test"]
pos_idx = [i for i, m in enumerate(M) if m["vul"]]; neg_idx = [i for i, m in enumerate(M) if not m["vul"]]
# ---- clusters + bootstrap weights
cl = {}; cpos = []
for k, i in enumerate(pos_idx):
    c = M[i]["cve"] or f"__blank{k}"; cpos.append(cl.setdefault(c, len(cl)))
cpos = np.array(cpos); NCL = len(cl); rng = np.random.default_rng(C.BOOT_SEED)
W = rng.multinomial(NCL, np.ones(NCL) / NCL, size=C.BOOT_B).astype(np.float32); SW = W[:, cpos]
def cb(x, mask=None):
    x = np.asarray(x, float); m = np.ones(len(x), bool) if mask is None else np.asarray(mask, bool)
    w = SW * m[None, :]; den = w.sum(1); ok = den > 0; b = (w @ x)[ok] / den[ok]
    return float(x[m].mean()), float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))
def cb_p(d):
    d = np.asarray(d, float); b = (SW @ d) / SW.sum(1); est = d.mean()
    return est, float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5)), float(min(1.0, 2 * min((b <= 0).mean(), (b >= 0).mean())))

def ctx_lines(prompt):
    a = prompt.find("#Context:"); b = prompt.find(QMARK)
    return {norm(l) for l in prompt[a + 9:b].split("\n") if l.strip()} if a >= 0 and b > a else set()
def code_lines(prompt):
    b = prompt.find(QMARK); return {norm(l) for l in prompt[b + len(QMARK):].split("\n") if l.strip()}

def score_run(run):
    pred = load_jsonl(S2.paths(run)["pred"] / "generated_predictions.jsonl"); strip = run["strategy"] == "linenum"; out = []
    for i, row in enumerate(pred):
        m = M[i]; gp = HEADER in row["label"]; assert gp == bool(m["vul"]), "label/meta misalignment"
        pp = is_vuln(row["predict"], strip); d = dict(i=i, gold_pos=gp, pred_pos=pp)
        if gp:
            G = lines_of(row["label"], strip); Pl = lines_of(row["predict"], strip) if pp else []
            gc, pc = Counter(G), Counter(Pl); Sg, Sp = set(G), set(Pl); cx = ctx_lines(row["prompt"]); cd = code_lines(row["prompt"])
            if strip: cd = {norm(LN.sub("", l)) for l in cd}
            d.update(exact=int(gc == pc and len(G) > 0), bidir=bidir(G, Pl), over=int(len(Pl) > len(G)), iou=(len(Sg & Sp) / len(Sg | Sp)) if (Sg | Sp) else 0.0,
                     idx_exact=int(indexed_pairs(row["label"]) == indexed_pairs(row["predict"])) if strip else -1,
                     leak=int(bool(cx) and all(g in cx for g in G)), copy=int(bool(cx) and bool(Pl) and all(p in cx for p in Pl)),
                     halluc=sum(1 for p in Sp if p not in cd and p not in cx), npred=len(Sp), n_gold=len(G), G=G, P=Pl)
        out.append(d)
    return out

# ---------------------------------------------------------------- run everything
runs = [r for r in S2.plan() if (S2.paths(r)["pred"] / "generated_predictions.jsonl").exists()]
_unreal = [r["id"] for r in runs if not S2.real_pred_ok(S2.paths(r))]
if _unreal: sys.exit("[step3] STOP: these prediction files were NOT produced by step2 with the real model (no REAL_PREDICTION.ok marker; possibly synthetic self-test files): " + ", ".join(_unreal) + "\n  Run step2_run_experiments.py to regenerate them.")
log("scoring", len(runs), "runs"); R = {}; per_sample_rows = []
for r in runs:
    sc = score_run(r); P = [sc[i] for i in pos_idx]; N = [sc[i] for i in neg_idx]
    TP = sum(x["pred_pos"] for x in P); FN = len(P) - TP; FP = sum(x["pred_pos"] for x in N); TN = len(N) - FP
    pre = TP / (TP + FP) if TP + FP else 0.0; rec = TP / (TP + FN); f1 = 2 * pre * rec / (pre + rec) if pre + rec else 0.0
    rt = None; ar = S2.paths(r)["pred"] / "all_results.json"
    if ar.exists(): rt = json.load(open(ar)).get("predict_runtime")
    R[r["id"]] = dict(run=r, TP=TP, FN=FN, FP=FP, TN=TN, acc=(TP + TN) / (len(P) + len(N)), pre=pre, rec=rec, f1=f1, fpr=FP / len(N), runtime=rt,
                      exact=np.array([x["exact"] for x in P], float), partial=np.array([1.0 if (x["exact"] or x["bidir"] >= C.PARTIAL_TAU) else 0.0 for x in P]),
                      bidir=np.array([x["bidir"] for x in P]), over=np.array([x["over"] for x in P], float), iou=np.array([x["iou"] for x in P]),
                      miss=np.array([0.0 if x["pred_pos"] else 1.0 for x in P]), idx_exact=np.array([x["idx_exact"] for x in P], float),
                      leak=np.array([x["leak"] for x in P], float), copy=np.array([x["copy"] for x in P], float),
                      halluc=sum(x["halluc"] for x in P) / max(1, sum(x["npred"] for x in P)), predpos_all=np.array([x["pred_pos"] for x in sc], float), sc=sc, P=P, N=N)
    for i, x in enumerate(sc): per_sample_rows.append([r["id"], i, int(x["gold_pos"]), int(x["pred_pos"]), x.get("exact", ""), round(x.get("bidir", 0), 4) if x["gold_pos"] else "", round(x.get("iou", 0), 4) if x["gold_pos"] else ""])
conds = {}
for rid, v in R.items(): conds.setdefault(v["run"]["cond"], []).append(rid)
out = dict(meta=dict(n_test=len(M), n_pos=len(pos_idx), n_clusters=NCL, B=C.BOOT_B, seeds=C.SEEDS, conditions=list(conds)), per_run={}, conditions={}, contrasts={}, audits={})
for rid, v in R.items():
    out["per_run"][rid] = {k: v[k] for k in ("TP", "FN", "FP", "TN", "acc", "pre", "rec", "f1", "fpr", "runtime", "halluc")} | dict(exact=float(v["exact"].mean()), partial=float(v["partial"].mean()), over=float(v["over"].mean()), iou=float(v["iou"].mean()), miss=float(v["miss"].mean()))
# ---- per condition (seed aggregation)
for c, ids in conds.items():
    ex = np.mean([R[i]["exact"] for i in ids], 0); pa = np.mean([R[i]["partial"] for i in ids], 0); iou = np.mean([R[i]["iou"] for i in ids], 0)
    runv = lambda k: [out["per_run"][i][k] for i in ids]; sd = lambda a: float(np.std(a, ddof=1)) if len(a) > 1 else None
    tpr = float(np.mean([R[i]["rec"] for i in ids])); fpr = float(np.mean([R[i]["fpr"] for i in ids]))
    pv = {str(pi): (tpr * pi / (tpr * pi + fpr * (1 - pi)) if (tpr * pi + fpr * (1 - pi)) > 0 else None) for pi in (0.5, 0.1, 0.05, 0.032, 0.01)}
    nex = np.sum([R[i]["exact"] for i in ids], 0)
    out["conditions"][c] = dict(n_runs=len(ids), exact=cb(ex), exact_seed_mean=float(np.mean(runv("exact"))), exact_seed_sd=sd(runv("exact")), partial=cb(pa), iou=cb(iou),
        f1_mean=float(np.mean(runv("f1"))), f1_sd=sd(runv("f1")), recall=tpr, fpr=fpr, acc=float(np.mean(runv("acc"))), over=float(np.mean(runv("over"))), miss=float(np.mean(runv("miss"))),
        halluc=float(np.mean(runv("halluc"))), leak=float(np.mean([R[i]["leak"].mean() for i in ids])), copy=float(np.mean([R[i]["copy"].mean() for i in ids])),
        precision_at_prevalence=pv, seed_consistency=[int((nex == k).sum()) for k in range(len(ids) + 1)],
        idx_exact=(cb(np.mean([R[i]["idx_exact"] for i in ids], 0)) if R[ids[0]]["idx_exact"][0] >= 0 else None), runtime_sec_mean=(float(np.mean([x for x in runv("runtime") if x])) if any(runv("runtime")) else None))
# ---- pre-specified contrasts with Holm
def seedavg(c, k): return np.mean([R[i][k] for i in conds[c]], 0)
for fam, pairs in C.PRIMARY_CONTRASTS:
    rows = []
    for a, b in pairs:
        if a in conds and b in conds:
            est, lo, hi, p = cb_p(seedavg(a, "exact") - seedavg(b, "exact"))
            per_seed = [float(R[x]["exact"].mean() - R[y]["exact"].mean()) for x, y in zip(sorted(conds[a]), sorted(conds[b]))]
            rows.append(dict(a=a, b=b, diff=est, lo=lo, hi=hi, p=p, per_seed=per_seed, seeds_positive=int(sum(d > 0 for d in per_seed))))
    order = sorted(range(len(rows)), key=lambda k: rows[k]["p"]); m = len(rows); run_max = 0
    for rank, k in enumerate(order): run_max = max(run_max, min(1.0, (m - rank) * rows[k]["p"])); rows[k]["p_holm"] = run_max
    out["contrasts"][fam] = rows
extra = []
for a, b in [("retrieved", "random"), ("retrieved", "unannotated"), ("random", "null"), ("unannotated", "null"), ("vulonly_retrieved", "retrieved")]:
    if a in conds and b in conds: extra.append(dict(a=a, b=b, **dict(zip(("diff", "lo", "hi", "p"), cb_p(seedavg(a, "exact") - seedavg(b, "exact"))))))
out["contrasts"]["secondary"] = extra
# ---- retrieval audit on the retrieved condition (+ others that carry context)
aud = {}
if "retrieved" in conds:
    ids = conds["retrieved"]; sim = np.array([M[i]["ex_sim"] for i in pos_idx]); ex = np.mean([R[i]["exact"] for i in ids], 0)
    q = np.percentile(sim, [33.3, 66.6]); terc = np.digitize(sim, q); rho = stats.spearmanr(sim, ex)
    aud["exact_by_similarity_tertile"] = [dict(range=(float(sim[terc == t].min()), float(sim[terc == t].max())), n=int((terc == t).sum()), exact=cb(ex, terc == t)) for t in range(3)]
    aud["spearman_sim_exact"] = (float(rho.statistic), float(rho.pvalue))
    nsim = np.array([M[i]["ex_sim"] for i in neg_idx]); fp = np.mean([[R[j]["predpos_all"][i] for i in neg_idx] for j in ids], 0)
    aud["spearman_sim_fp"] = tuple(map(float, stats.spearmanr(nsim, fp))); 
    evul = np.array([M[i]["ex_vul"] for i in range(len(M))], bool); pp = np.mean([R[j]["predpos_all"] for j in ids], 0)
    gold = np.array([m["vul"] for m in M], bool)
    aud["p_pred_vulnerable_by_gold_and_exemplar_label"] = {f"gold_{int(g)}_exemplar_{int(e)}": float(pp[(gold == g) & (evul == e)].mean()) for g in (1, 0) for e in (1, 0) if ((gold == g) & (evul == e)).any()}
    aud["one_nn_label_classifier_accuracy"] = float((evul == gold).mean()); aud["leak_rate"] = out["conditions"]["retrieved"]["leak"]; aud["copy_rate"] = out["conditions"]["retrieved"]["copy"]
    aud["median_exemplar_similarity"] = float(np.median([m["ex_sim"] for m in M]))
out["audits"]["retrieval"] = aud
# ---- strata + sweeps + taxonomy for the main conditions
nq = np.array([M[i]["n_lines"] for i in pos_idx]); ng = np.array([M[i]["n_gold"] for i in pos_idx]); cwes = [M[i]["cwe"] or "No CWE label" for i in pos_idx]
q1, q2 = np.percentile(nq, [33.3, 66.6]); strata = {}
for c in [x for x in ("null", "retrieved", "random", "unannotated") if x in conds]:
    ex = seedavg(c, "exact"); bd = np.mean([R[i]["bidir"] for i in conds[c]], 0)
    strata[c] = dict(one_gold=cb(ex, ng == 1), multi_gold=cb(ex, ng > 1), short=cb(ex, nq <= q1), medium=cb(ex, (nq > q1) & (nq <= q2)), long=cb(ex, nq > q2),
        threshold_sweep={str(t): cb(np.mean([np.where((R[i]["exact"] == 1) | (R[i]["bidir"] >= t), 1.0, 0.0) for i in conds[c]], 0)) for t in (0.5, 0.6, 0.7, 0.75, 0.8, 0.9, 1.0)},
        cwe={k: dict(n=int(n), exact=cb(ex, np.array([x == k for x in cwes]))) for k, n in Counter(cwes).most_common(8)})
    cat = Counter()
    for i in conds[c]:
        for x in R[i]["P"]:
            G, Pl = set(x["G"]), set(x["P"])
            cat["not detected" if not x["pred_pos"] else "exact" if x["exact"] else "same lines, different counts" if G == Pl else "gold plus extra lines" if G < Pl else "some gold lines missing" if Pl < G else "partial overlap" if G & Pl else "near miss" if x["bidir"] >= C.PARTIAL_TAU else "wrong lines"] += 1
    strata[c]["error_taxonomy"] = dict(cat)
out["strata"] = strata; out["strata_cuts"] = dict(length_cuts=(float(q1), float(q2)))
C.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
json.dump(out, open(C.RESULTS_DIR / "summary.json", "w"), indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
with open(C.RESULTS_DIR / "per_sample.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["run", "test_row", "gold_vulnerable", "pred_vulnerable", "exact", "bidir_similarity", "iou"]); w.writerows(per_sample_rows)
# ---- human-readable summary
pct = lambda x, d=1: f"{100*x:.{d}f}"
L = ["# Results summary (auto-generated)", f"Test samples: {len(M)} ({len(pos_idx)} vulnerable), {NCL} CVE clusters, bootstrap B={C.BOOT_B}.", "",
     "## Conditions (mean over seeds; exact has a 95% cluster-bootstrap CI of the seed-averaged outcome; SD is across seeds)", "",
     "| Condition | runs | F1 % (SD) | Exact % [95% CI] | Exact seed SD | Partial % | IoU % | Over % | Miss % | Unsupported lines % | Leak % | Copy % |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for c, v in out["conditions"].items():
    sdv = "" if v["exact_seed_sd"] is None else pct(v["exact_seed_sd"]); fsd = "" if v["f1_sd"] is None else f" ({pct(v['f1_sd'])})"
    L.append(f"| {c} | {v['n_runs']} | {pct(v['f1_mean'])}{fsd} | {pct(v['exact'][0])} [{pct(v['exact'][1])}, {pct(v['exact'][2])}] | {sdv} | {pct(v['partial'][0])} | {pct(v['iou'][0])} | {pct(v['over'])} | {pct(v['miss'])} | {pct(v['halluc'])} | {pct(v['leak'])} | {pct(v['copy'])} |")
L += ["", "## Pre-specified contrasts (exact match, percentage points; Holm-adjusted p within family)", "", "| Family | A - B | diff | 95% CI | p | p (Holm) | seeds with A>B |", "|---|---|---|---|---|---|---|"]
for fam, rows in out["contrasts"].items():
    for r_ in rows: L.append(f"| {fam} | {r_['a']} - {r_['b']} | {100*r_['diff']:+.2f} | [{100*r_['lo']:.2f}, {100*r_['hi']:.2f}] | {r_['p']:.4f} | {r_.get('p_holm', float('nan')):.4f} | {r_.get('seeds_positive', '')} |")
L += ["", "## Retrieval audit", "```", json.dumps(aud, indent=1, default=str), "```"]
open(C.RESULTS_DIR / "RESULTS_SUMMARY.md", "w", encoding="utf-8").write("\n".join(L)); log("DONE ->", C.RESULTS_DIR)
