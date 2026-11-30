"""STEP 6 (revision) - analyse the inference-only experiments of step5.   python step6_analyze_revision.py [--runs-dir DIR] [--out DIR]
Reads  <RUNS_DIR>/<run>/pred/generated_predictions.jsonl  (or <run>/pred_compact.jsonl) for the original runs and the x_* runs.
Writes <RESULTS_DIR>/revision/revision_results.json and REVISION_SUMMARY.md.
Statistics are those of the main study: CVE-cluster bootstrap (B=BOOT_B, seed BOOT_SEED, blank CVE = singleton cluster) of seed-averaged,
function-paired differences; every number is also reported per seed. Vulnerable and clean test functions are always analysed separately."""
import argparse, json, sys
import numpy as np
from collections import Counter
import config as C
from common import *
from revision_defs import *

ap = argparse.ArgumentParser(); ap.add_argument("--runs-dir", default=str(C.RUNS_DIR)); ap.add_argument("--meta", default=str(C.DATA_DIR / "meta_test.json"))
ap.add_argument("--data-dir", default=str(C.DATA_DIR)); ap.add_argument("--out", default=str(C.RESULTS_DIR / "revision")); A = ap.parse_args()
from pathlib import Path
RUNS = Path(A.runs_dir); OUT = Path(A.out); OUT.mkdir(parents=True, exist_ok=True); M = load_json(A.meta)
pos = [i for i, m in enumerate(M) if m["vul"]]; neg = [i for i, m in enumerate(M) if not m["vul"]]
def clusters(idx):
    d = {}; out = []
    for k, i in enumerate(idx): out.append(d.setdefault(M[i]["cve"] or f"__blank{i}", len(d)))
    return np.array(out), len(d)
cP, nP = clusters(pos); cN, nN = clusters(neg); rng = np.random.default_rng(C.BOOT_SEED)
WP = rng.multinomial(nP, np.ones(nP) / nP, size=C.BOOT_B).astype(np.float32)[:, cP]
WN = rng.multinomial(nN, np.ones(nN) / nN, size=C.BOOT_B).astype(np.float32)[:, cN]
def boot(x, W, mask=None):
    x = np.asarray(x, float); m = np.ones(len(x), bool) if mask is None else np.asarray(mask, bool)
    w = W * m[None, :]; den = w.sum(1); ok = den > 0; b = (w @ x)[ok] / den[ok]
    return dict(est=float(x[m].mean() * 100), lo=float(np.percentile(b, 2.5) * 100), hi=float(np.percentile(b, 97.5) * 100), n=int(m.sum()))
exvul = np.array([M[i]["ex_vul"] for i in pos], bool); exvul_neg = np.array([M[i]["ex_vul"] for i in neg], bool)

def ctx_lines(prompt):
    a = prompt.find("#Context:"); b = prompt.find(QMARK)
    return {norm(l) for l in prompt[a + 9:b].split("\n") if l.strip()} if a >= 0 and b > a else set()

_cache = {}
def load_run(rid):
    if rid in _cache: return _cache[rid]
    f = RUNS / rid / "pred" / "generated_predictions.jsonl"
    if not f.exists(): f = RUNS / rid / "pred_compact.jsonl"
    if not f.exists(): _cache[rid] = None; return None
    rows = load_jsonl(f); assert len(rows) == len(M), f"{rid}: {len(rows)} predictions"
    strip = rid.startswith("linenum"); d = dict(pp=np.zeros(len(M)), ex=np.zeros(len(M)), iou=np.zeros(len(M)), bd=np.zeros(len(M)), copy=np.zeros(len(M)), sig=[])
    for i, r in enumerate(rows):
        assert (HEADER in r["label"]) == bool(M[i]["vul"]), f"{rid}: misaligned row {i}"
        pp = is_vuln(r["predict"], strip); d["pp"][i] = pp; Pl = lines_of(r["predict"], strip) if pp else []
        d["sig"].append(tuple(sorted(Pl)))
        if M[i]["vul"]:
            G = lines_of(r["label"], strip); d["ex"][i] = int(Counter(G) == Counter(Pl) and len(G) > 0); d["bd"][i] = bidir(G, Pl)
            u = set(G) | set(Pl); d["iou"][i] = len(set(G) & set(Pl)) / len(u) if u else 0.0
        if "prompt" in r and Pl:
            cx = ctx_lines(r["prompt"]); d["copy"][i] = int(bool(cx) and all(p in cx for p in Pl))
    _cache[rid] = d; return d

def avail(ids): return [i for i in ids if load_run(i) is not None]
def mean_over(ids, key, idx): return np.mean([load_run(i)[key][idx] for i in ids], axis=0)

def compare(var_ids, ref_ids, name, note=""):
    """variant minus reference, function-paired, seed-averaged. var_ids/ref_ids are lists of run ids in the same seed order."""
    var_ids, ref_ids = avail(var_ids), avail(ref_ids)
    if not var_ids or not ref_ids: return None
    R = dict(name=name, note=note, n_seeds=len(var_ids))
    ex_v, ex_r = mean_over(var_ids, "ex", pos), mean_over(ref_ids, "ex", pos); d = ex_v - ex_r
    R["vulnerable"] = dict(exact_variant=boot(ex_v, WP), exact_reference=boot(ex_r, WP), exact_diff=boot(d, WP),
                           exact_diff_when_exemplar_vulnerable=boot(d, WP, exvul), exact_diff_when_exemplar_clean=boot(d, WP, ~exvul),
                           per_seed_exact_diff=[float((np.mean(load_run(a)["ex"][pos]) - np.mean(load_run(b)["ex"][pos])) * 100) for a, b in zip(var_ids, ref_ids)])
    det_v, det_r = mean_over(var_ids, "pp", pos), mean_over(ref_ids, "pp", pos)
    R["vulnerable"]["detection_diff"] = boot(det_v - det_r, WP)
    # localisation among functions detected by BOTH variant and reference in every seed
    both = np.all([load_run(i)["pp"][pos] for i in var_ids + ref_ids], axis=0).astype(bool)
    if both.sum() > 20: R["vulnerable"]["exact_diff_among_always_detected"] = boot(d, WP, both)
    R["vulnerable"]["iou_diff"] = boot(mean_over(var_ids, "iou", pos) - mean_over(ref_ids, "iou", pos), WP)
    ident = np.mean([[load_run(a)["sig"][i] == load_run(b)["sig"][i] for i in pos] for a, b in zip(var_ids, ref_ids)], axis=0)
    R["vulnerable"]["identical_output_share"] = boot(ident, WP)
    R["vulnerable"]["identical_output_share_when_exemplar_vulnerable"] = boot(ident, WP, exvul)
    cp = mean_over(var_ids, "copy", pos)
    if cp.any(): R["vulnerable"]["copy_share_of_context"] = boot(cp, WP)
    # clean functions: false positives, paired
    fp_v, fp_r = mean_over(var_ids, "pp", neg), mean_over(ref_ids, "pp", neg)
    R["clean"] = dict(fpr_variant=boot(fp_v, WN), fpr_reference=boot(fp_r, WN), fpr_diff=boot(fp_v - fp_r, WN),
                      fpr_diff_when_exemplar_vulnerable=boot(fp_v - fp_r, WN, exvul_neg), fpr_diff_when_exemplar_clean=boot(fp_v - fp_r, WN, ~exvul_neg),
                      per_seed_fpr_diff=[float((np.mean(load_run(a)["pp"][neg]) - np.mean(load_run(b)["pp"][neg])) * 100) for a, b in zip(var_ids, ref_ids)],
                      flips_to_flagged=float(np.sum((fp_v > fp_r) )), flips_to_clean=float(np.sum(fp_v < fp_r)))
    return R

res = {"comparisons": []}
SE = C.SEEDS
ids = lambda fmt: [fmt.format(s=s) for s in SE]
labels = {"iv_remove": "exemplar removed (empty context)", "iv_random": "exemplar replaced by a random one", "iv_unannot": "exemplar code without label and lines",
          "iv_relabel": "vulnerable exemplar relabelled as not vulnerable", "iv_wronglines": "vulnerable exemplar lists wrong lines",
          "iv_oracle": "positive control: context = the query's true label and true lines"}
for v in TIER1 + TIER2:
    c = compare(ids("x_%s__retrieved_s{s}" % v), ids("retrieved_s{s}"), f"retrieved-trained checkpoint: {labels[v]} vs original exemplar", note=v)
    if c: res["comparisons"].append(c)
for v, lab in (("retrieved", "retrieved exemplar"), ("oracle", "oracle context")):
    c = compare(ids("x_nulladapter_%s__null_s{s}" % v), ids("null_s{s}"), f"null-trained checkpoint shown a {lab} at test time vs its own empty-context prompt", note="nulladapter_" + v)
    if c: res["comparisons"].append(c)

# ---- crossed original/stripped comment design (2 x 2, seed-averaged, function-paired)
cells = {("orig", "orig"): ids("null_s{s}"), ("orig", "strip"): ids("x_cross_orig_to_strip__null_s{s}"),
         ("strip", "orig"): ids("x_cross_strip_to_orig__comments_s{s}"), ("strip", "strip"): ids("comments_s{s}")}   # (train, test)
if all(avail(v) for v in cells.values()):
    E = {k: mean_over(avail(v), "ex", pos) for k, v in cells.items()}
    cr = {f"train_{k[0]}_test_{k[1]}": boot(E[k], WP) for k in cells}
    did = (E[("orig", "orig")] - E[("strip", "orig")]) - (E[("orig", "strip")] - E[("strip", "strip")])
    cr["train_effect_at_original_test (orig-strip)"] = boot(E[("orig", "orig")] - E[("strip", "orig")], WP)
    cr["train_effect_at_stripped_test (orig-strip)"] = boot(E[("orig", "strip")] - E[("strip", "strip")], WP)
    cr["test_effect_for_original_training (orig-strip)"] = boot(E[("orig", "orig")] - E[("orig", "strip")], WP)
    cr["test_effect_for_stripped_training (orig-strip)"] = boot(E[("strip", "orig")] - E[("strip", "strip")], WP)
    cr["interaction (train x test)"] = boot(did, WP)
    try:   # functions that contain comments (input differs between the two test sets)
        a, b = load_json(Path(A.data_dir) / "test_base_null.json"), load_json(Path(A.data_dir) / "test_comments_null.json")
        has = np.array([split_prompt(a[i]["input"])[1] != split_prompt(b[i]["input"])[1] for i in pos]); cr["n_functions_with_comments"] = int(has.sum())
        for nm, mk in (("with comments", has), ("without comments", ~has)):
            cr[f"train_effect_at_original_test, {nm}"] = boot(E[("orig", "orig")] - E[("strip", "orig")], WP, mk)
            cr[f"interaction, {nm}"] = boot(did, WP, mk)
    except Exception as e: cr["comment_split_unavailable"] = str(e)
    res["crossed_comments"] = cr
# ---- untuned prompting control
unt = {}
for rid in ("untuned_null", "x_untuned__retrieved", "x_untuned__random", "x_untuned__oracle"):
    d = load_run(rid)
    if d is None: continue
    tp = d["pp"][pos].mean(); fp = d["pp"][neg].mean(); pre = tp / (tp + fp) if tp + fp else 0
    unt[rid] = dict(exact=boot(d["ex"][pos], WP), recall=float(tp * 100), fpr=float(fp * 100), f1=float(2 * pre * tp / (pre + tp) * 100) if pre + tp else 0.0, copy_share=float(d["copy"][pos].mean() * 100))
res["untuned_prompting"] = unt
json.dump(res, open(OUT / "revision_results.json", "w"), indent=1)

def f(b): return f"{b['est']:+.1f} [{b['lo']:+.1f}, {b['hi']:+.1f}]"
def g(b): return f"{b['est']:.1f} [{b['lo']:.1f}, {b['hi']:.1f}]"
L = ["# Revision experiments (inference-only)\n", "Differences are percentage points, variant minus reference; intervals are 95% CVE-cluster bootstrap of seed-averaged, function-paired differences.\n",
     "## Interventions on the same trained checkpoint\n", "| Comparison | n seeds | Exact, vulnerable (diff) | when exemplar vulnerable | when exemplar clean | Detection (diff) | Identical output % | FPR, clean (diff) | FPR diff, exemplar vulnerable |", "|---|---|---|---|---|---|---|---|---|"]
for c in res["comparisons"]:
    v, k = c["vulnerable"], c["clean"]
    L.append(f"| {c['name']} | {c['n_seeds']} | {f(v['exact_diff'])} | {f(v['exact_diff_when_exemplar_vulnerable'])} | {f(v['exact_diff_when_exemplar_clean'])} | {f(v['detection_diff'])} | {g(v['identical_output_share'])} | {f(k['fpr_diff'])} | {f(k['fpr_diff_when_exemplar_vulnerable'])} |")
if "crossed_comments" in res:
    L += ["\n## Crossed comment design (exact match, % of vulnerable functions)\n", "| Quantity | Estimate [95% CI] |", "|---|---|"]
    for k, b in res["crossed_comments"].items():
        if isinstance(b, dict): L.append(f"| {k} | {g(b) if k.startswith('train_') and 'effect' not in k else f(b)} |")
if unt:
    L += ["\n## Untuned model, prompting only\n", "| Prompt | Exact % [95% CI] | Recall % | FPR % | F1 % | Copy of context % |", "|---|---|---|---|---|---|"]
    for k, v in unt.items(): L.append(f"| {k} | {g(v['exact'])} | {v['recall']:.1f} | {v['fpr']:.1f} | {v['f1']:.1f} | {v['copy_share']:.1f} |")
open(OUT / "REVISION_SUMMARY.md", "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L)); print("\nwritten to", OUT)
