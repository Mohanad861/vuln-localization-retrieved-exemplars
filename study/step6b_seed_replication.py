"""STEP 6b - PROSPECTIVE SEED REPLICATION (seeds 44 and 55) and 5-seed pooled contrasts.  python step6b_seed_replication.py
Same statistics and the same load/compare code as step6 (CVE-cluster bootstrap of seed-averaged, function-paired differences). Margin fixed in advance: +-2.5 points of exact match.
Writes <RESULTS_DIR>/revision/seed_replication.json and SEED_REPLICATION.md"""
import numpy as np
from collections import Counter
import config as C
from common import *
from revision_defs import *

import argparse, json, sys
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


MARGIN = 2.5   # points of exact match, fixed before the replication runs (README step 4)
def call(b, m=MARGIN):
    if b["lo"] > 0 and b["est"] >= m: return "BENEFIT (CI > 0 and >= margin)"
    if b["hi"] < 0 and b["est"] <= -m: return "HARM (CI < 0 and <= -margin)"
    if b["lo"] > -m and b["hi"] < m: return f"EQUIVALENT (CI inside +-{m})"
    return "INCONCLUSIVE"
SETS = {"replication seeds 44+55 (prospective)": [44, 55], "all five seeds 11,22,33,44,55": [11, 22, 33, 44, 55], "original seeds 11,22,33": [11, 22, 33]}
PAIRS = [("retrieved", "null"), ("retrieved", "random"), ("random", "null")]
fmt = lambda b: f"{b['est']:+.1f} [{b['lo']:+.1f}, {b['hi']:+.1f}]"
fm = lambda b: f"{b['est']:.1f} [{b['lo']:.1f}, {b['hi']:.1f}]"
out = {}; L = ["# Seed replication (exact match, vulnerable test functions; points)\n", f"Margin fixed in advance: +-{MARGIN} points. 95% CVE-cluster bootstrap (B={C.BOOT_B}) of seed-averaged, function-paired differences.\n"]
for sname, seeds in SETS.items():
    L += [f"## {sname}\n", "| Contrast | seeds found | Exact: variant | Exact: reference | Exact diff [95% CI] | verdict | per-seed exact diff | Detection diff | FPR (clean) diff |", "|---|---|---|---|---|---|---|---|---|"]
    for a, b in PAIRS:
        r = compare([f"{a}_s{s}" for s in seeds], [f"{b}_s{s}" for s in seeds], f"{a} - {b}")
        if r is None: L.append(f"| {a} - {b} | none | | | | | | | |"); continue
        v = r["vulnerable"]; out[f"{sname} | {a}-{b}"] = r
        L.append(f"| {a} - {b} | {r['n_seeds']} | {fm(v['exact_variant'])} | {fm(v['exact_reference'])} | {fmt(v['exact_diff'])} | {call(v['exact_diff'])} | {', '.join(f'{x:+.1f}' for x in v['per_seed_exact_diff'])} | {fmt(v['detection_diff'])} | {fmt(r['clean']['fpr_diff'])} |")
    L.append("")
for rid in ("null_s44", "null_s55", "retrieved_s44", "retrieved_s55", "random_s44", "random_s55"):
    L.append(f"- run {rid}: {'found' if load_run(rid) is not None else 'MISSING'}")
json.dump(out, open(OUT / "seed_replication.json", "w"), indent=1); open(OUT / "SEED_REPLICATION.md", "w", encoding="utf-8").write("\n".join(L) + "\n"); print("\n".join(L)); print("\nwritten to", OUT)
