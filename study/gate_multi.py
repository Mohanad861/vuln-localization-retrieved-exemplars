"""
GATE MULTI - repeat the first-token ROC analysis on OTHER frozen models (and on the 3B through the standard chat template), with no LLaMA-Factory.

Prompts are rebuilt from the SAME data files the gate test used (system = 'instruction', user = 'input'), formatted with each model's OWN chat template.
Per model one forward pass per prompt; the same 8 prompt sets as gate_scores.py (null/retrieved/random/flipped x vulnerable/clean arms).

    python gate_multi.py score --model Qwen/Qwen2.5-Coder-1.5B-Instruct --tag q15b
    python gate_multi.py score --model Qwen/Qwen2.5-Coder-3B-Instruct   --tag q3b_chat       (bridge: same model as before, standard chat template)
    python gate_multi.py score --model Qwen/Qwen2.5-Coder-7B-Instruct   --tag q7b --4bit     (needs: pip install bitsandbytes)
    python gate_multi.py score --model deepseek-ai/deepseek-coder-6.7b-instruct --tag dsc67 --4bit
    python gate_multi.py analyze --tag q15b          (per model: results/GATE_SCORES_<tag>.md, gate_roc_<tag>.png)
    python gate_multi.py summary                      (all tags side by side -> results/GATE_MULTI_SUMMARY.md)
Add --limit 40 for a 2-minute smoke test (writes to tag_smoke, never mixed with real results).
Scores are valid only if the model really starts its answer with 'I' or 'No': the script prints the share of first-token probability on those two tokens
and a few real generations. If that share is below 0.5, the model needs another scoring rule - send me the printout.
"""
import os
os.environ["STUDY_SMOKE"] = "0"
import sys, json, time, argparse
from pathlib import Path
import numpy as np
import config as C
from common import load_json, save_json, HEADER, HEALTHY
import gate_scores as G
from gate_study3 import split_prompt, join_prompt, parse_ctx
EXTRA = ["unannotated", "unannotated_random", "filler"]   # unannotated_random = RANDOM code, no label / lines: separates "code vs prose" from "relevant vs irrelevant"
FILLER = ("The regional transport committee met on Tuesday to review the timetable for the coming season. Several members raised concerns about the cost of "
          "winter maintenance, while others pointed out that ridership had recovered faster than expected. A short presentation described how the new ticketing "
          "scheme would be introduced in stages, beginning with the busiest routes. The chair thanked the volunteers who had helped with the survey, and the "
          "minutes of the previous meeting were approved without amendment. Refreshments were provided by the local bakery, which has supplied the committee for many years. ")
def make_filler(tok, target_tokens):
    ids = tok(FILLER, add_special_tokens=False)["input_ids"]; reps = ids * (target_tokens // max(1, len(ids)) + 1)
    return tok.decode(reps[:max(1, target_tokens)])

D = C.DATA_DIR; ROOT = C.RESULTS_DIR / "scores_multi"
def rows_for(cond, arm, tok=None):
    pfx, idsf = G.ARMS[arm]; ids = load_json(D / idsf)
    if cond == "null": base = load_json(D / "test_base_null.json"); return [base[i] for i in ids]
    if cond in EXTRA:
        out = []
        for r in load_json(D / f"{pfx}_{'random' if cond == 'unannotated_random' else 'retrieved'}.json"):
            head, ctx, code = split_prompt(r["input"]); vul, listed, excode = parse_ctx(ctx)
            if cond in ("unannotated", "unannotated_random"): nc = "Similar code found in the knowledge base:\n" + excode
            else:
                hdr = "Additional notes from the knowledge base:\n"; n = len(tok(ctx, add_special_tokens=False)["input_ids"]) - len(tok(hdr, add_special_tokens=False)["input_ids"])
                nc = hdr + make_filler(tok, n)
            out.append(dict(r, input=join_prompt(head, nc, code)))
        return out
    rows = load_json(D / f"{pfx}_{cond}{G.VS}.json"); assert len(rows) == len(ids); return rows
def chat(tok, system, user):
    try: msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]; return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    except Exception: return tok.apply_chat_template([{"role": "user", "content": system + "\n\n" + user}], tokenize=False, add_generation_prompt=True)   # templates without a system role

def load(model, q4, remote=False, adapter=None):
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM
    tok = AutoTokenizer.from_pretrained(model, trust_remote_code=remote); tok.padding_side = "left"
    if tok.pad_token is None: tok.pad_token = tok.eos_token
    kw = dict(trust_remote_code=remote)
    if q4:
        from transformers import BitsAndBytesConfig
        kw["quantization_config"] = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_compute_dtype=torch.bfloat16, bnb_4bit_quant_type="nf4"); kw["device_map"] = {"": 0}
    else: kw["torch_dtype"] = torch.bfloat16 if torch.cuda.is_available() else torch.float32
    m = AutoModelForCausalLM.from_pretrained(model, **kw).eval()
    if not q4: m.to("cuda" if torch.cuda.is_available() else "cpu")
    if adapter:
        from peft import PeftModel
        m = PeftModel.from_pretrained(m, adapter).merge_and_unload().eval(); print(f"[multi] LoRA adapter merged: {adapter}")
    return tok, m

def run_batches(tok, model, texts, tI, tN, budget, extra=(), fp32head=False):
    import torch
    Wf = model.lm_head.weight.float() if fp32head else None   # --fp32head: logits from the final hidden state in float32 (bf16 output rounding is 0.06-0.13 per logit)
    dev = next(model.parameters()).device; enc = [tok(t, add_special_tokens=False)["input_ids"] + list(extra) for t in texts]
    order = np.argsort([len(e) for e in enc]); out = np.zeros((len(texts), 7)); i = 0
    while i < len(order):
        j = i; mx = 0
        while j < len(order):
            mx2 = max(mx, len(enc[order[j]]))
            if (j - i + 1) * mx2 > budget and j > i: break
            mx = mx2; j += 1
        idx = order[i:j]; L = max(len(enc[k]) for k in idx)
        ids = torch.full((len(idx), L), tok.pad_token_id, dtype=torch.long); att = torch.zeros((len(idx), L), dtype=torch.long)
        for r, k in enumerate(idx): e = enc[k]; ids[r, L - len(e):] = torch.tensor(e); att[r, L - len(e):] = 1
        with torch.no_grad():
            h = model.model(input_ids=ids.to(dev), attention_mask=att.to(dev), use_cache=False).last_hidden_state[:, -1]; lg = ((h.float() @ Wf.T) if fp32head else model.lm_head(h).float()).cpu()
        lsm = lg.log_softmax(-1); pr = lsm.exp(); top = lg.argmax(-1)
        for r, k in enumerate(idx): out[k] = [float(lg[r, tI] - lg[r, tN]), float(top[r] == tI), float(top[r] == tN), float(lg[r, tI]), float(lg[r, tN]), float(pr[r, tI] + pr[r, tN]), float(lsm[r, tN])]
        i = j
    return out

def score(a):
    import torch
    tag = a.tag + ("_smoke" if a.limit else ""); outdir = ROOT / tag; outdir.mkdir(parents=True, exist_ok=True)
    adapter = str(C.RUNS_DIR / a.adapter_run / 'adapter') if a.adapter_run else a.adapter
    tok, model = load(a.model, a.q4, a.remote, adapter); tI = tok.encode(HEADER, add_special_tokens=False)[0]; tN = tok.encode(HEALTHY, add_special_tokens=False)[0]
    print(f"[multi] {a.model}: vulnerable-answer token {tI} {tok.decode([tI])!r}, clean-answer token {tN} {tok.decode([tN])!r}"); assert tI != tN
    # generation probe: what does the model really start with?
    probe = (G.prompts_for("retrieved", "vul")[0][:3] + G.prompts_for("retrieved", "clean")[0][:3]) if a.lf else [chat(tok, r["instruction"], r["input"]) for r in rows_for("retrieved", "vul")[:3] + rows_for("retrieved", "clean")[:3]]
    with torch.no_grad():
        ii = tok(probe[0], return_tensors="pt", add_special_tokens=False).to(next(model.parameters()).device); pp = model(**ii, use_cache=False).logits[0, -1].float().softmax(-1).cpu(); tp = pp.topk(8)
    print("   top first tokens (first prompt):", [(tok.decode([int(i)]), round(float(p), 3)) for p, i in zip(tp.values, tp.indices)])
    extra = []; t0 = int(tp.indices[0])
    if tok.decode([t0]).strip() == "" and float(tp.values[0]) > 0.8 and t0 != tok.eos_token_id:
        pI, pN = tok.convert_tokens_to_ids("I"), tok.convert_tokens_to_ids("No")
        if tok.unk_token_id not in (pI, pN) and None not in (pI, pN):
            extra = [t0]; tI, tN = pI, pN; print(f"   NOTE: the model first emits a bare space token (id {t0}); it is appended to every prompt and 'I'/'No' are scored right after it (ids {tI}, {tN}).")
    for t in probe[:4]:
        ids = tok(t, return_tensors="pt", add_special_tokens=False).to(next(model.parameters()).device)
        with torch.no_grad(): g = model.generate(**ids, max_new_tokens=25, do_sample=False)
        print("   probe answer:", repr(tok.decode(g[0, ids["input_ids"].shape[1]:], skip_special_tokens=True)))
    conds = EXTRA if a.controls else G.CONDS
    for arm in G.ARMS:
        for cond in conds:
            f = outdir / f"{cond}_{arm}.npy"
            if f.exists(): print(f"[multi] {cond}/{arm}: exists, skipping"); continue
            if a.lf and cond in EXTRA: texts = [G._lf_prompt(r["instruction"], r["input"]) for r in rows_for(cond, arm, tok)]   # controls through the LLaMA-Factory template (adapters)
            elif a.lf: texts = G.prompts_for(cond, arm)[0]
            else: texts = [chat(tok, r["instruction"], r["input"]) for r in rows_for(cond, arm, tok)]
            if a.limit: texts = texts[:a.limit]
            rows = texts
            t0 = time.time(); o = run_batches(tok, model, texts, tI, tN, a.budget, extra, a.fp32head)
            print(f"[multi] {cond}/{arm}: n={len(rows)} {time.time()-t0:.0f}s  mean score={o[:,0].mean():+.2f}  P(I or No)={o[:,5].mean():.2f}  top1=I {100*o[:,1].mean():.1f}%  top1=No {100*o[:,2].mean():.1f}%")
            if o[:, 5].mean() < 0.5: print("   WARNING: less than half of the first-token probability is on 'I'/'No' -> first-token scoring is not valid for this model; send me this printout.")
            np.save(f, o)

def alt_dir(a):
    """alternative score = -log P(first token = 'No'): every answer that does not open with the clean answer counts as vulnerable-leaning"""
    src = ROOT / a.tag; dst = ROOT / (a.tag + "_pno"); dst.mkdir(exist_ok=True)
    for f in src.glob("*.npy"):
        x = np.load(f)
        if x.shape[1] < 7: sys.exit(f"{f.name} has only {x.shape[1]} columns: this run pre-dates the P(No) column. Re-run the scoring for this tag (delete its folder first) to use --alt pno.")
        y = x.copy(); y[:, 0] = -x[:, 6]; np.save(dst / f.name, y)
    return dst

def analyze(a):
    if a.alt: G.analyze(alt_dir(a), f"_{a.tag}_pno", f" [{a.tag}, alt score]", "Score = -log P(first answer token = 'No'): any answer that does not open with the clean answer counts as vulnerable-leaning (the 's>0' and precision-at-0 columns are not meaningful for this score).")
    else: G.analyze(ROOT / a.tag, "_" + a.tag, f" [{a.tag}]")

def summary(a):
    rows = {}
    for d in sorted(ROOT.iterdir()):
        j = C.RESULTS_DIR / f"gate_scores_{d.name}.json"
        if j.exists(): rows[d.name] = load_json(j)
    M = ["# Multi-model summary (AUC, 95% CVE-cluster CI; 955 vulnerable vs 955 clean)\n", "| Model | no exemplar | retrieved | random | flipped | retrieved - none | flipped - retrieved | kNN-label-only baseline |", "|---|---|---|---|---|---|---|---|"]
    f = lambda r: f"{r['auc']:.3f} [{r['ci'][0]:.3f}, {r['ci'][1]:.3f}]"; g = lambda t: f"{t[0]:+.3f} [{t[1]:+.3f}, {t[2]:+.3f}]"
    for k, j in rows.items():
        R, T = j["rows"], j["contrasts"]; M.append(f"| {k} | {f(R['null'])} | {f(R['retrieved'])} | {f(R['random'])} | {f(R['flipped'])} | {g(T['retrieved - no exemplar'])} | {g(T['flipped - retrieved'])} | {f(R['nbrlabel'])} |")
    (C.RESULTS_DIR / "GATE_MULTI_SUMMARY.md").write_text("\n".join(M), encoding="utf-8"); print("\n".join(M))

def controls(a):
    meta = load_json(D / "meta_test.json"); vi = load_json(D / "gate_ids.json"); ci = load_json(D / "gatec_ids.json"); d = alt_dir(a) if a.alt else ROOT / a.tag; sfx = "_pno" if a.alt else ""
    names = ["null", "retrieved", "random", "unannotated", "filler"] + (["unannotated_random"] if all((d / f"unannotated_random_{ar}.npy").exists() for ar in G.ARMS) else []); S = {c: {ar: np.load(d / f"{c}_{ar}.npy")[:, 0] for ar in G.ARMS} for c in names}
    keys = {}; cv = np.array([keys.setdefault(meta[i]["cve"] or f"__b{i}", len(keys)) for i in vi]); cc = np.array([keys.setdefault(meta[i]["cve"] or f"__b{i}", len(keys)) for i in ci]); Gn = len(keys)
    pairs = [("retrieved", "null"), ("random", "null"), ("unannotated", "null"), ("filler", "null"), ("filler", "random"), ("unannotated", "retrieved"), ("unannotated", "filler"), ("retrieved", "filler")] + ([("unannotated_random", "null"), ("unannotated_random", "filler"), ("unannotated_random", "random"), ("unannotated", "unannotated_random")] if "unannotated_random" in names else [])
    def st(wv, wc):
        r = {c: G.wauc(S[c]["vul"], wv, S[c]["clean"], wc) for c in names}; r.update({f"{x}-{y}": r[x] - r[y] for x, y in pairs}); return r
    pt = st(np.ones(len(vi)), np.ones(len(ci))); rng = np.random.default_rng(11); keep = []
    for _ in range(3000): cnt = np.bincount(rng.integers(0, Gn, Gn), minlength=Gn).astype(float); keep.append(st(cnt[cv], cnt[cc]))
    ci_ = lambda k: (np.percentile([r[k] for r in keep], 2.5), np.percentile([r[k] for r in keep], 97.5)); MARG = 0.02
    def call(k, pos, neg, none):
        lo, hi = ci_(k); p = pt[k]
        if lo > 0 and p >= MARG: return pos
        if hi < 0 and p <= -MARG: return neg
        if lo > -MARG and hi < MARG: return none
        return "INCONCLUSIVE (interval spans the +/-0.02 margin)"
    M = [f"# Controls [{a.tag}] - is the loss from retrieval caused by extra text, by the label, or by the retrieved code itself?\n", "| Condition | AUC [95% CI] |", "|---|---|"]
    for c in names: lo, hi = ci_(c); M.append(f"| {c} | {pt[c]:.3f} [{lo:.3f}, {hi:.3f}] |")
    M += ["", "## AUC differences (paired bootstrap)", ""]
    for x, y in pairs: lo, hi = ci_(f"{x}-{y}"); M.append(f"- {x} - {y}: {pt[f'{x}-{y}']:+.3f} [{lo:+.3f}, {hi:+.3f}]")
    M += ["", "## Verdict (rules fixed before running: CI excludes 0 AND |dAUC| >= 0.02)", ""]
    M.append("- IRRELEVANT TEXT ALONE: " + call("filler-null", "irrelevant filler RAISES ranking (unexpected)", "length / irrelevant text alone LOWERS ranking quality -> distraction", "filler does not materially change ranking") + f" (filler - none = {pt['filler-null']:+.3f})")
    M.append("- RANDOM EXEMPLAR vs FILLER: " + call("filler-random", "filler is better than a random exemplar (random code is extra harmful)", "filler is worse than a random exemplar", "random exemplar is no worse than irrelevant text -> the loss is a context effect") + f" (filler - random = {pt['filler-random']:+.3f})")
    M.append("- LABEL / LISTED LINES: " + call("unannotated-retrieved", "removing the label and listed lines IMPROVES ranking -> the annotation hurts", "removing the label and listed lines LOWERS ranking -> the annotation helps", "annotation makes no material difference") + f" (unannotated - retrieved = {pt['unannotated-retrieved']:+.3f})")
    M.append("- RETRIEVED CODE vs FILLER: " + call("unannotated-filler", "similar code (no label) beats irrelevant text -> similarity carries information", "similar code (no label) is worse than irrelevant text", "similar code carries no measurable information beyond filler") + f" (unannotated - filler = {pt['unannotated-filler']:+.3f})")
    if "unannotated_random" in names:
        M.append("- RANDOM CODE (no label) vs FILLER: " + call("unannotated_random-filler", "random code is better than prose filler", "random code is worse than prose filler -> code in the context is itself more harmful than prose", "code and prose of the same length affect ranking alike -> the code-vs-prose confound is excluded") + f" (unannotated_random - filler = {pt['unannotated_random-filler']:+.3f})")
        M.append("- RETRIEVED CODE (no label) vs RANDOM CODE (no label): " + call("unannotated-unannotated_random", "relevant code beats random code", "relevant code is worse than random code", "relevant and random code affect ranking alike -> relevance does not matter") + f" (unannotated - unannotated_random = {pt['unannotated-unannotated_random']:+.3f})")
    C.RESULTS_DIR.mkdir(parents=True, exist_ok=True); (C.RESULTS_DIR / f"GATE_CONTROLS_{a.tag}{sfx}.md").write_text("\n".join(M), encoding="utf-8")
    save_json({k: [pt[k], *ci_(k)] for k in pt}, C.RESULTS_DIR / f"gate_controls_{a.tag}{sfx}.json", indent=1); print("\n".join(M))

def controls_summary(a):
    M = ["# Controls summary (AUC difference, 95% CVE-cluster CI)\n", "| Model | filler - none | filler - random | unannotated - retrieved | unannotated - filler | unannotated_random - filler | unannotated - unannotated_random |", "|---|---|---|---|---|---|---|"]
    for j in sorted(C.RESULTS_DIR.glob("gate_controls_*.json")):
        r = load_json(j); g = lambda k: f"{r[k][0]:+.3f} [{r[k][1]:+.3f}, {r[k][2]:+.3f}]"; M.append(f"| {j.stem[len('gate_controls_'):]} | {g('filler-null')} | {g('filler-random')} | {g('unannotated-retrieved')} | {g('unannotated-filler')} | {g('unannotated_random-filler') if 'unannotated_random-filler' in r else 'n/a'} | {g('unannotated-unannotated_random') if 'unannotated-unannotated_random' in r else 'n/a'} |")
    (C.RESULTS_DIR / "GATE_CONTROLS_SUMMARY.md").write_text("\n".join(M), encoding="utf-8"); print("\n".join(M))

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("stage", choices=["score", "analyze", "summary", "controls", "controls_summary"]); ap.add_argument("--model"); ap.add_argument("--tag"); ap.add_argument("--4bit", dest="q4", action="store_true")
    ap.add_argument("--controls", action="store_true"); ap.add_argument("--adapter", default=None); ap.add_argument("--adapter-run", dest="adapter_run", default=None); ap.add_argument("--lf", action="store_true"); ap.add_argument("--fp32head", action="store_true"); ap.add_argument("--alt", default="", choices=["", "pno"]); ap.add_argument("--remote-code", dest="remote", action="store_true"); ap.add_argument("--limit", type=int, default=0); ap.add_argument("--budget", type=int, default=int(os.environ.get("GATE_TOKEN_BUDGET", "6000"))); a = ap.parse_args()
    if a.stage == "score": assert a.model and a.tag, "--model and --tag are required"; score(a)
    elif a.stage == "analyze": assert a.tag, "--tag is required"; analyze(a)
    elif a.stage == "controls": assert a.tag, "--tag is required"; controls(a)
    elif a.stage == "controls_summary": controls_summary(a)
    else: summary(a)

