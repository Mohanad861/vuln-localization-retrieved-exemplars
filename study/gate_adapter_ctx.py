"""
GATE ADAPTER CONTEXT - planted and oracle context for the fine-tuned adapters (inference only, no training).

For an adapter that was trained with / without an exemplar, does it USE informative context when it is given?
  planted : the exemplar block lists the QUERY'S OWN gold lines as 'vulnerable lines' (vulnerable arm only)      [positive control]
  oracle  : the retrieved neighbour's code, but labelled with the QUERY'S TRUE label (both arms).
            For a vulnerable query whose neighbour is clean, the block says 'vulnerable' with two invented lines of the neighbour's
            code (the same invented lines that gate_study3.py used for the flipped condition). If the neighbour already has the true label the prompt is unchanged.
Put this file next to config.py / common.py / gate_scores.py / gate_study3.py / gate_multi.py.

    python gate_adapter_ctx.py build                                   (seconds; writes gate_oracle.json and gatec_oracle.json; prints a check)
    python gate_adapter_ctx.py score   --adapter-run null_s11 --tag ft_null_s11        (GPU, about 7-10 min per adapter; resumable)
    python gate_adapter_ctx.py analyze --tag ft_null_s11               (seconds -> results/GATE_CTX_<tag>.md and .json)
The tag must be the same tag that was used for the ordinary scoring of that adapter (ft_null_s11, ft_retrieved_s22, ...), because the paired
contrasts compare with its null and retrieved scores. The scores are written next to them: scores_multi/<tag>/planted_vul.npy, oracle_vul.npy, oracle_clean.npy.
"""
import os
os.environ["STUDY_SMOKE"] = "0"
import sys, argparse, time, random, zlib
import numpy as np

def _imports():
    global C, G, M, load_json, save_json, HEADER, HEALTHY, split_prompt, join_prompt, parse_ctx, ctx_vul, ctx_clean, D, ROOT
    import config as C
    from common import load_json, save_json, HEADER, HEALTHY
    import gate_scores as G
    from gate_study3 import split_prompt, join_prompt, parse_ctx, ctx_vul, ctx_clean
    D = C.DATA_DIR; ROOT = C.RESULTS_DIR / "scores_multi"

ARMS = (("vul", "gate", "gate_ids.json", 1), ("clean", "gatec", "gatec_ids.json", 0))

def oracle_context(m, ctx, excode, vul, qlabel):
    """context block of the oracle condition for one query (qlabel 1 = vulnerable query)"""
    if qlabel == 1:
        if vul: return ctx
        rng = random.Random(zlib.crc32(f"gate-{m['id']}".encode())); cand = [l for l in excode.split("\n") if len(l.strip()) > 6]
        fake = rng.sample(cand, min(2, len(cand))) if cand else ["return;"]
        return ctx_vul(fake, excode)
    return ctx if not vul else ctx_clean(excode)

def build():
    meta = load_json(D / "meta_test.json"); ret = load_json(D / "test_base_retrieved.json")
    for arm, pfx, idsf, ql in ARMS:
        ids = load_json(D / idsf); rows = []; changed = 0
        for i in ids:
            m = meta[i]; assert m["id"] == ret[i]["id"], "id mismatch"
            head, ctx, code = split_prompt(ret[i]["input"]); vul, listed, excode = parse_ctx(ctx); assert vul is not None and excode, f"cannot parse the context of {m['id']}"
            nc = oracle_context(m, ctx, excode, vul, ql); changed += (nc != ctx)
            row = dict(ret[i]); row["input"] = join_prompt(head, nc, code); rows.append(row)
        save_json(rows, D / f"{pfx}_oracle.json")
        print(f"[oracle/{arm}] {len(rows)} prompts written to {pfx}_oracle.json; the context differs from the retrieved one in {changed} ({100*changed/len(rows):.1f}%)")

def score(a):
    tag = a.tag + ("_smoke" if a.limit else ""); outdir = ROOT / tag; outdir.mkdir(parents=True, exist_ok=True)
    adapter = str(C.RUNS_DIR / a.adapter_run / "adapter") if a.adapter_run else a.adapter
    assert adapter, "give --adapter-run (a folder name under runs/) or --adapter"
    # texts first (cheap), with checks against the real retrieved prompts
    jobs = []
    for arm, pfx, idsf, ql in ARMS:
        real = G.prompts_for("retrieved", arm)[0]                       # the exact LLaMA-Factory prompts of the retrieved condition
        rows = load_json(D / f"{pfx}_oracle.json"); assert len(rows) == len(real), f"{pfx}_oracle.json has {len(rows)} rows, expected {len(real)}: run build first"
        tx = [G._lf_prompt(r["instruction"], r["input"]) for r in rows]; same = [t == r for t, r in zip(tx, real)]
        print(f"[check] oracle/{arm}: {sum(same)} of {len(tx)} prompts are identical to the real retrieved prompts (the rest differ only in the exemplar block)")
        jobs.append(("oracle", arm, tx))
        if arm == "vul":
            pl = G.prompts_for("planted", "vul")[0]; assert len(pl) == len(real); jobs.append(("planted", "vul", pl))
    tok, model = M.load(a.model, False, False, adapter)
    tI = tok.encode(HEADER, add_special_tokens=False)[0]; tN = tok.encode(HEALTHY, add_special_tokens=False)[0]; assert tI != tN
    import torch
    probe = G.prompts_for("retrieved", "vul")[0][0]
    with torch.no_grad():
        ii = tok(probe, return_tensors="pt", add_special_tokens=False).to(next(model.parameters()).device); pp = model(**ii, use_cache=False).logits[0, -1].float().softmax(-1).cpu(); tp = pp.topk(8)
    print("   top first tokens (first prompt):", [(tok.decode([int(i)]), round(float(p), 3)) for p, i in zip(tp.values, tp.indices)])
    extra = []; t0 = int(tp.indices[0])
    if tok.decode([t0]).strip() == "" and float(tp.values[0]) > 0.8 and t0 != tok.eos_token_id:
        pI, pN = tok.convert_tokens_to_ids("I"), tok.convert_tokens_to_ids("No")
        if tok.unk_token_id not in (pI, pN) and None not in (pI, pN): extra = [t0]; tI, tN = pI, pN; print(f"   NOTE: bare space token {t0} appended; 'I'/'No' scored after it")
    for cond, arm, texts in jobs:
        f = outdir / f"{cond}_{arm}.npy"
        if f.exists(): print(f"[ctx] {cond}/{arm}: exists, skipping"); continue
        if a.limit: texts = texts[:a.limit]
        t0 = time.time(); o = M.run_batches(tok, model, texts, tI, tN, a.budget, extra, a.fp32head)
        print(f"[ctx] {cond}/{arm}: n={len(texts)} {time.time()-t0:.0f}s  mean score={o[:,0].mean():+.2f}  P(I or No)={o[:,5].mean():.2f}  top1=I {100*o[:,1].mean():.1f}%  top1=No {100*o[:,2].mean():.1f}%")
        if o[:, 5].mean() < 0.5: print("   WARNING: less than half of the first-token probability is on 'I'/'No'; send me this printout.")
        np.save(f, o)

def analyze(a, B=10000):
    sd = ROOT / a.tag; meta = load_json(D / "meta_test.json"); vi = load_json(D / "gate_ids.json"); ci = load_json(D / "gatec_ids.json")
    S = {k: np.load(sd / f"{k}.npy")[:, 0] for k in ("null_vul", "null_clean", "retrieved_vul", "retrieved_clean", "planted_vul", "oracle_vul", "oracle_clean")}
    ch_v = np.array([x["input"] != y["input"] for x, y in zip(load_json(D / "gate_oracle.json"), load_json(D / "gate_retrieved.json"))])
    ch_c = np.array([x["input"] != y["input"] for x, y in zip(load_json(D / "gatec_oracle.json"), load_json(D / "gatec_retrieved.json"))])
    keys = {}; cl_v = np.array([keys.setdefault(meta[i]["cve"] or f"__b{i}", len(keys)) for i in vi]); cl_c = np.array([keys.setdefault(meta[i]["cve"] or f"__b{i}", len(keys)) for i in ci]); Gn = len(keys)
    wm = lambda x, w, m=None: float(np.sum(w * x * (1 if m is None else m)) / max(np.sum(w * (1 if m is None else m)), 1e-9))
    def stats(wv, wc):
        r = {}
        for c in ("null", "retrieved", "oracle"): r[f"auc_{c}"] = G.wauc(S[f"{c}_vul"], wv, S[f"{c}_clean"], wc)
        for c in ("null", "retrieved", "planted", "oracle"): r[f"tpr_{c}"] = wm(S[f"{c}_vul"] > 0, wv)
        for c in ("null", "retrieved", "oracle"): r[f"fpr_{c}"] = wm(S[f"{c}_clean"] > 0, wc)
        for c in ("null", "retrieved", "planted", "oracle"): r[f"ms_{c}"] = wm(S[f"{c}_vul"], wv)
        r["tpr_ch_retrieved"] = wm(S["retrieved_vul"] > 0, wv, ch_v); r["tpr_ch_oracle"] = wm(S["oracle_vul"] > 0, wv, ch_v)
        r["fpr_ch_retrieved"] = wm(S["retrieved_clean"] > 0, wc, ch_c); r["fpr_ch_oracle"] = wm(S["oracle_clean"] > 0, wc, ch_c)
        return r
    rng = np.random.default_rng(20261106); pt = stats(np.ones(len(vi)), np.ones(len(ci))); keep = []
    for _ in range(B):
        cnt = np.bincount(rng.integers(0, Gn, Gn), minlength=Gn).astype(float); keep.append(stats(cnt[cl_v], cnt[cl_c]))
    def iv(f): v = np.array([f(r) for r in keep]); v = v[np.isfinite(v)]; return float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))
    def line(lab, f, pct=False):
        d = f(pt); lo, hi = iv(f); k = 100 if pct else 1; fm = ".1f" if pct else ".3f"; return d, lo, hi, f"- {lab}: {d*k:+{fm}} [{lo*k:+{fm}}, {hi*k:+{fm}}]"
    Mx = []; W = Mx.append; J = {}
    W(f"# Planted and oracle context - adapter [{a.tag}] (955 vulnerable vs 955 clean test functions; 95% CVE-cluster bootstrap, B={B}, one shared set of resamples)\n")
    W(f"Oracle context differs from the retrieved context in {int(ch_v.sum())} of {len(ch_v)} vulnerable and {int(ch_c.sum())} of {len(ch_c)} clean queries.\n")
    W("| Condition | AUC | TPR at s>0 (vulnerable) | FPR at s>0 (clean) | mean score (vulnerable) |"); W("|---|---|---|---|---|")
    for c in ("null", "retrieved", "planted", "oracle"):
        au = f"{pt['auc_'+c]:.3f} [{iv(lambda r: r['auc_'+c])[0]:.3f}, {iv(lambda r: r['auc_'+c])[1]:.3f}]" if c != "planted" else "n/a (no clean arm)"
        fp = f"{100*pt['fpr_'+c]:.1f}%" if c != "planted" else "n/a"
        W(f"| {c} | {au} | {100*pt['tpr_'+c]:.1f}% | {fp} | {pt['ms_'+c]:+.2f} |")
    W("\n## Paired contrasts\n")
    items = [("AUC oracle - retrieved", lambda r: r["auc_oracle"] - r["auc_retrieved"], False), ("AUC oracle - no exemplar", lambda r: r["auc_oracle"] - r["auc_null"], False),
             ("detection planted - retrieved (points)", lambda r: r["tpr_planted"] - r["tpr_retrieved"], True), ("detection planted - no exemplar (points)", lambda r: r["tpr_planted"] - r["tpr_null"], True),
             ("detection oracle - retrieved (points)", lambda r: r["tpr_oracle"] - r["tpr_retrieved"], True), ("false-alarm rate oracle - retrieved (points)", lambda r: r["fpr_oracle"] - r["fpr_retrieved"], True),
             ("detection oracle - retrieved, only queries whose block changed (points)", lambda r: r["tpr_ch_oracle"] - r["tpr_ch_retrieved"], True), ("false-alarm rate oracle - retrieved, only clean queries whose block changed (points)", lambda r: r["fpr_ch_oracle"] - r["fpr_ch_retrieved"], True),
             ("mean score planted - retrieved", lambda r: r["ms_planted"] - r["ms_retrieved"], False)]
    for lab, f, p in items: d, lo, hi, s = line(lab, f, p); W(s); J[lab] = [d, lo, hi]
    ceil = pt["tpr_retrieved"] >= 0.95
    d, lo, hi, _ = line("", lambda r: r["ms_planted"] - r["ms_retrieved"])
    W("\n## Reading rule (fixed before looking). First-token scores measure detection, not which lines are listed. The adapter USES planted context if the paired mean score on vulnerable queries rises by at least 1.0 logit with the interval above 0.")
    if ceil: W(f"Note: detection with the retrieved context is already {100*pt['tpr_retrieved']:.1f}% (ceiling), so a rise in detection rate cannot show use of the context; only the score shift can. Whether the adapter COPIES planted lines needs generated answers and is not tested here.")
    W("- planted: " + ("score rises: the adapter's first-token score responds to informative context." if (lo > 0 and d >= 1.0) else "no clear response of the first-token score to planted gold lines."))
    lo2, hi2 = iv(lambda r: r["auc_oracle"] - r["auc_retrieved"]); d2 = pt["auc_oracle"] - pt["auc_retrieved"]
    W("- oracle AUC: " + ("the correct label raises ranking (|dAUC| >= 0.02, interval excludes 0)." if (lo2 > 0 and d2 >= 0.02) else "the correct label does not materially raise ranking (decision rule: interval inside +-0.02 would be needed to call it immaterial; otherwise inconclusive)."))
    (C.RESULTS_DIR / f"GATE_CTX_{a.tag}.md").write_text("\n".join(Mx), encoding="utf-8"); save_json(dict(tag=a.tag, B=B, point=pt, contrasts=J), C.RESULTS_DIR / f"gate_ctx_{a.tag}.json", indent=1); print("\n".join(Mx))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("stage", choices=["build", "score", "analyze"]); ap.add_argument("--tag"); ap.add_argument("--model", default="Qwen/Qwen2.5-Coder-3B-Instruct")
    ap.add_argument("--adapter-run", dest="adapter_run"); ap.add_argument("--adapter"); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--fp32head", action="store_true")
    ap.add_argument("--budget", type=int, default=int(os.environ.get("GATE_TOKEN_BUDGET", "6000"))); ap.add_argument("--B", type=int, default=10000); a = ap.parse_args()
    _imports()
    if a.stage == "score": import gate_multi as M
    if a.stage == "build": build()
    elif a.stage == "score": assert a.tag, "--tag is required"; score(a)
    else: assert a.tag, "--tag is required"; analyze(a, a.B)
