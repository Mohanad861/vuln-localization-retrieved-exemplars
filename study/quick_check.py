"""QUICK CHECK - analyses ONLY the runs that have a REAL_PREDICTION.ok marker (default: null_s11, retrieved_s11, random_s11 and any other real run).
No GPU. Usage: python quick_check.py        -> prints a table and writes <WORK_DIR>/results/QUICK_CHECK.md"""
import json, sys
import numpy as np
from collections import Counter
import config as C
from common import *
import step2_run_experiments as S2
M = load_json(C.DATA_DIR / "meta_test.json")
real = [r for r in S2.plan() if S2.real_pred_ok(S2.paths(r))]
if not real: sys.exit("No run has a REAL_PREDICTION.ok marker yet. Run step2 first.")
ids = {r["id"]: r for r in real}; print("real runs found:", sorted(ids))
cl = {}; cpos = np.array([cl.setdefault(m["cve"] or m["id"], len(cl)) for m in M]); n = len(cl)
rng = np.random.default_rng(C.BOOT_SEED); SW = rng.multinomial(n, np.ones(n) / n, size=5000).astype(np.float32)[:, cpos]
vul = np.array([m["vul"] for m in M], bool)
def run_scores(r):
    strip = r["strategy"] == "linenum"; pred = load_jsonl(S2.paths(r)["pred"] / "generated_predictions.jsonl"); ex = np.zeros(len(M)); pp = np.zeros(len(M), bool); shapes = Counter()
    assert len(pred) == len(M), f"{r['id']}: {len(pred)} predictions vs {len(M)} test rows"
    for i, row in enumerate(pred):
        pp[i] = is_vuln(row["predict"], strip)
        if M[i]["vul"]:
            G = lines_of(row["label"], strip); P = lines_of(row["predict"], strip) if pp[i] else []; ex[i] = int(Counter(G) == Counter(P) and len(G) > 0)
            if not ex[i]: shapes["healthy" if not pp[i] else "plus_lines" if len(P) > len(G) else "fewer_lines" if len(P) < len(G) else "other_lines"] += 1
    tp = (pp & vul).sum(); fp = (pp & ~vul).sum(); fn = (~pp & vul).sum(); rt = None
    try: rt = json.load(open(S2.paths(r)["pred"] / "all_results.json")).get("predict_runtime")
    except Exception: pass
    return dict(ex=ex, f1=2 * tp / (2 * tp + fp + fn), fpr=fp / max(1, (~vul).sum()), exact=ex[vul].mean(), rt=rt, shapes=shapes, n_err_kinds=len(shapes))
S = {k: run_scores(r) for k, r in ids.items()}
def contrast(a, b):
    d = (S[a]["ex"] - S[b]["ex"]) * vul; w = SW * vul[None, :]; bs = (w @ d) / w.sum(1); est = d.sum() / vul.sum()
    return est, np.percentile(bs, 2.5), np.percentile(bs, 97.5), min(1.0, 2 * min((bs <= 0).mean(), (bs >= 0).mean()))
L = ["# QUICK CHECK (real predictions only)\n", f"{int(vul.sum())} vulnerable test samples, {n} CVE clusters, cluster bootstrap B=5000\n", "| run | exact % (vulnerable) | detection F1 % | FPR % | predict_runtime s | error shapes |", "|---|---|---|---|---|---|"]
for k, s in S.items(): L.append(f"| {k} | {100*s['exact']:.1f} | {100*s['f1']:.1f} | {100*s['fpr']:.1f} | {s['rt']} | {dict(s['shapes'])} |")
L.append("\n| contrast (A - B), same seed | diff pts | 95% CI | p |\n|---|---|---|---|")
for a, b in (("retrieved_s11", "null_s11"), ("retrieved_s11", "random_s11"), ("random_s11", "null_s11"), ("retrieved_s22", "null_s22"), ("retrieved_s33", "null_s33")):
    if a in S and b in S: e, lo, hi, p = contrast(a, b); L.append(f"| {a} - {b} | {100*e:+.1f} | [{100*lo:+.1f}, {100*hi:+.1f}] | {p:.4f} |")
bad = [k for k, s in S.items() if s["rt"] == 1000.0]
L.append("\n**Authenticity:** " + ("FAILED - synthetic runtime 1000.0 in " + ", ".join(bad) if bad else "runtime values are not the synthetic constant; error shapes above should be varied (real model errors include other_lines)."))
(C.RESULTS_DIR).mkdir(parents=True, exist_ok=True); open(C.RESULTS_DIR / "QUICK_CHECK.md", "w", encoding="utf-8").write("\n".join(L)); print("\n".join(L)); print("\nwritten:", C.RESULTS_DIR / "QUICK_CHECK.md")
