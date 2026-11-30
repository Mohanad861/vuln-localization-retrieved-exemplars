"""
GATE SCORES - continuous first-token score for the frozen model, so we can draw ROC curves instead of only counting hard yes/no answers.

For every prompt the model sees (the SAME prompts as the gate test; they are read back from your saved generated_predictions.jsonl 'prompt' field),
we run ONE forward pass (no generation) and read the logits of the first answer token:
    score s = logit("I" as in "I found security vulnerability ...")  -  logit("No" as in "No vulnerabilities in the code!")
    s > 0 roughly corresponds to the model answering "vulnerable".
Validation built in: the argmax first token must agree with the saved hard answer (reported; should be ~100%).

    python gate_scores.py score      (GPU, 7,640 forward passes, ~20-40 min, resumable; run with the same venv as step2)
    python gate_scores.py analyze    (seconds -> results/GATE_SCORES.md, gate_scores.json, gate_roc.png)

Put it next to config.py / common.py / gate_study3.py. Needs: runs/untuned_null, runs/gate_{retrieved,random,flipped}, runs/gatec_{retrieved,random,flipped}.
"""
import os
os.environ["STUDY_SMOKE"] = "0"
import sys, json, time
from pathlib import Path
import numpy as np
import config as C
from common import load_json, save_json, load_jsonl, HEADER, HEALTHY

D = C.DATA_DIR; SC = C.RESULTS_DIR / "scores"
VS = ("__" + os.environ["GATE_VARIANT"]) if os.environ.get("GATE_VARIANT") else ""   # e.g. GATE_VARIANT=ucode3 -> reads gate_<cond>__ucode3.json and meta_test__ucode3.json (see build_retriever_variant.py)
CONDS = ["null", "retrieved", "random", "flipped"]
ARMS = {"vul": ("gate", "gate_ids.json"), "clean": ("gatec", "gatec_ids.json")}
TOKEN_BUDGET = int(os.environ.get("GATE_TOKEN_BUDGET", "6000"))   # padded tokens per batch; lower it if you get an out-of-memory error

def _lf_prompt(system, inp):
    """exact text LLaMA-Factory's 'vuln_detector' template feeds the model (checked against real saved prompts below)"""
    return "<|system|>\n" + system + "<|im_end|><|user|>\n" + inp + "<|im_end|><|assistant|>\n"
_CHECKED = set()
def _check_against_real(cond, arm, built, ids):
    """if a real LLaMA-Factory prediction file for the same dataset exists (null_s* / retrieved_s* adapters), the built prompts must match it exactly"""
    key = {"null": "null", "retrieved": "retrieved", "random": "random"}.get(cond)
    if VS and cond != "null": return
    if key is None or (cond, arm) in _CHECKED: return
    for ref in sorted(C.RUNS_DIR.glob(f"{key}_s*/pred/generated_predictions.jsonl")):
        rows = load_jsonl(ref)
        if len(rows) <= max(ids): continue
        bad = [k for k, i in enumerate(ids) if rows[i]["prompt"] != built[k]]
        if bad: raise RuntimeError(f"PROMPT CHECK FAILED for {cond}/{arm}: {len(bad)} of {len(ids)} built prompts differ from the real prompts in {ref}. Do not use these scores; send me this message.")
        print(f"[prompts] {cond}/{arm}: {len(ids)} built prompts are IDENTICAL to the real LLaMA-Factory prompts in {ref.parent.parent.name}"); _CHECKED.add((cond, arm)); return
    print(f"[prompts] {cond}/{arm}: built from the dataset file (no real prediction file of the same dataset to compare with)")

def prompts_for(cond, arm):
    pfx, idsf = ARMS[arm]; ids = load_json(D / idsf)
    pf = C.RUNS_DIR / ("untuned_null" if cond == "null" else f"{pfx}_{cond}") / "pred" / "generated_predictions.jsonl"
    if pf.exists() and not (VS and cond != "null"):
        rows = load_jsonl(pf); sel = [rows[i] for i in ids] if cond == "null" else rows
        assert len(sel) == len(ids), f"{cond}/{arm}: {len(sel)} rows vs {len(ids)} ids"
        return [r["prompt"] for r in sel], [r["predict"] for r in sel]
    # no frozen-model prediction file (e.g. the PrimeVul study): build the prompts from the dataset files
    if cond == "null": base = load_json(D / "test_base_null.json"); rows = [base[i] for i in ids]
    else: rows = load_json(D / f"{pfx}_{cond}{VS}.json")
    assert len(rows) == len(ids), f"{cond}/{arm}: {len(rows)} rows vs {len(ids)} ids"
    built = [_lf_prompt(r["instruction"], r["input"]) for r in rows]; _check_against_real(cond, arm, built, ids)
    return built, [""] * len(built)

def load_model():
    import torch
    from transformers import AutoTokenizer, AutoModelForCausalLM
    path = os.environ.get("GATE_MODEL", C.MODEL)
    tok = AutoTokenizer.from_pretrained(path, trust_remote_code=True); tok.padding_side = "left"
    if tok.pad_token is None: tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(path, torch_dtype=torch.bfloat16 if torch.cuda.is_available() else torch.float32, trust_remote_code=True)
    model.eval().to("cuda" if torch.cuda.is_available() else "cpu"); return tok, model

def score_prompts(tok, model, prompts, tid_I, tid_No):
    import torch
    with torch.no_grad(): return _score_prompts(tok, model, prompts, tid_I, tid_No)
def _score_prompts(tok, model, prompts, tid_I, tid_No):
    import torch
    dev = next(model.parameters()).device; enc = [tok(p, add_special_tokens=False)["input_ids"] for p in prompts]
    order = np.argsort([len(e) for e in enc]); out = np.zeros((len(prompts), 5), dtype=np.float64); i = 0
    while i < len(order):
        j = i; mx = 0
        while j < len(order):
            mx2 = max(mx, len(enc[order[j]]))
            if (j - i + 1) * mx2 > TOKEN_BUDGET and j > i: break
            mx = mx2; j += 1
        idx = order[i:j]; L = max(len(enc[k]) for k in idx)
        ids = torch.full((len(idx), L), tok.pad_token_id, dtype=torch.long); att = torch.zeros((len(idx), L), dtype=torch.long)
        for r, k in enumerate(idx): e = enc[k]; ids[r, L - len(e):] = torch.tensor(e); att[r, L - len(e):] = 1
        h = model.model(input_ids=ids.to(dev), attention_mask=att.to(dev)).last_hidden_state[:, -1]
        lg = model.lm_head(h).float().cpu(); top = lg.argmax(-1)   # move to CPU once (numpy cannot hold CUDA tensors)
        for r, k in enumerate(idx): out[k] = [float(lg[r, tid_I] - lg[r, tid_No]), float(top[r] == tid_I), float(top[r] == tid_No), float(lg[r, tid_I]), float(lg[r, tid_No])]
        i = j
    return out

def score():
    tok, model = load_model(); SC.mkdir(parents=True, exist_ok=True)
    tid_I = tok.encode(HEADER, add_special_tokens=False)[0]; tid_No = tok.encode(HEALTHY, add_special_tokens=False)[0]
    print(f"[scores] first-token ids: vulnerable-answer token={tid_I} ({tok.decode([tid_I])!r}), clean-answer token={tid_No} ({tok.decode([tid_No])!r})"); assert tid_I != tid_No
    for arm in ARMS:
        for cond in CONDS:
            f = SC / f"{cond}_{arm}.npy"
            if f.exists(): print(f"[scores] {cond}/{arm}: exists, skipping"); continue
            pr, hard = prompts_for(cond, arm); t0 = time.time(); a = score_prompts(tok, model, pr, tid_I, tid_No)
            hv = np.array([h.strip().startswith(HEADER) for h in hard], float)
            agree = float(np.mean((a[:, 1] == 1) == (hv == 1)))
            print(f"[scores] {cond}/{arm}: n={len(pr)} {time.time()-t0:.0f}s  agreement(argmax token vs saved hard answer)={100*agree:.2f}%  mean score={a[:,0].mean():+.2f}")
            if agree < 0.99: print("   WARNING: agreement < 99% -> the token ids or the prompt tokenisation differ from the original run; do not trust these scores until fixed.")
            np.save(f, a)

# ------------------------------------------------------------------ analysis
def wauc(sp, wp, sn, wn):
    """weighted AUC = P(score_pos > score_neg) + 0.5 P(tie)"""
    o = np.argsort(sn); s = sn[o]; w = wn[o]; cw = np.concatenate([[0.0], np.cumsum(w)])
    lo = np.searchsorted(s, sp, "left"); hi = np.searchsorted(s, sp, "right")
    less = cw[lo]; eq = cw[hi] - cw[lo]
    return float(np.sum(wp * (less + 0.5 * eq)) / (wp.sum() * wn.sum()))
def roc_pts(sp, sn, fprs=(0.01, 0.05, 0.10)):
    r = {}
    for f in fprs:
        th = np.quantile(sn, 1 - f); r[f] = float(np.mean(sp > th))
    return r
PI = 0.032   # real test prevalence in article 1 (3.2%)
def prec(tpr, fpr): return PI * tpr / (PI * tpr + (1 - PI) * fpr) if (tpr + fpr) > 0 else float("nan")

def analyze(sc_dir=None, suffix="", title="", score_desc=None):
    sc_dir = sc_dir or SC
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    meta = load_json(D / f"meta_test{VS}.json"); vi = load_json(D / "gate_ids.json"); ci = load_json(D / "gatec_ids.json")
    S = {c: {a: np.load(sc_dir / f"{c}_{a}.npy") for a in ARMS} for c in CONDS}
    # cluster ids over the union of both arms (CVE; blank = singleton)
    keys = {}; cl_v = np.array([keys.setdefault(meta[i]["cve"] or f"__b{i}", len(keys)) for i in vi]); cl_c = np.array([keys.setdefault(meta[i]["cve"] or f"__b{i}", len(keys)) for i in ci]); G = len(keys)
    shown = {}
    for c in CONDS[1:]:
        shown[c] = {}
        for a, (pfx, _) in ARMS.items():
            ds = load_json(D / f"{pfx}_{c}{VS}.json"); shown[c][a] = np.array([("known label: vulnerable" in d["input"].split("#Context:")[1].split("#Code snippet")[0]) for d in ds])
    ex_v = np.array([meta[i]["ex_vul"] for i in vi], float); ex_c = np.array([meta[i]["ex_vul"] for i in ci], float)
    sim_v = np.array([meta[i]["ex_sim"] for i in vi]); sim_c = np.array([meta[i]["ex_sim"] for i in ci])
    def stat_all(wv, wc):
        r = {c: wauc(S[c]["vul"][:, 0], wv, S[c]["clean"][:, 0], wc) for c in CONDS}
        r["nbrlabel"] = wauc(ex_v, wv, ex_c, wc); r["nbrsim"] = wauc(ex_v * sim_v + (1 - ex_v) * (sim_v - 1), wv, ex_c * sim_c + (1 - ex_c) * (sim_c - 1), wc)
        for c in CONDS[1:]:
            for l in (1, 0):
                mv = (shown[c]["vul"] == l); mc = (shown[c]["clean"] == l)
                r[f"{c}|shown{l}"] = wauc(S[c]["vul"][mv, 0], wv[mv], S[c]["clean"][mc, 0], wc[mc]) if mv.any() and mc.any() else np.nan
        return r
    rng = np.random.default_rng(7); B = 3000; keep = []
    point = stat_all(np.ones(len(vi)), np.ones(len(ci)))
    for _ in range(B):
        cnt = np.bincount(rng.integers(0, G, G), minlength=G).astype(float); keep.append(stat_all(cnt[cl_v], cnt[cl_c]))
    def ci_of(f):
        v = np.array([f(r) for r in keep]); v = v[np.isfinite(v)]; return np.percentile(v, 2.5), np.percentile(v, 97.5)
    M = []; W = M.append
    W(f"# Gate scores{title} - ROC analysis of the frozen model (first-token score, 955 vulnerable vs 955 clean test functions)\n")
    W((score_desc or "Score = logit('I found ...') - logit('No vulnerabilities ...') at the first answer token.") + " AUC = P(score of a vulnerable function > score of a clean one). 95% CVE-cluster bootstrap, B=3000.\n")
    W("| Condition | AUC [95% CI] | mean score vulnerable | mean score clean | TPR / FPR at s>0 | TPR at FPR 5% | precision at 3.2% prevalence (FPR 5%) |"); W("|---|---|---|---|---|---|---|")
    J = {}
    for c in CONDS:
        sp, sn = S[c]["vul"][:, 0], S[c]["clean"][:, 0]; lo, hi = ci_of(lambda r: r[c]); tp, fp = float(np.mean(sp > 0)), float(np.mean(sn > 0)); t5 = roc_pts(sp, sn)[0.05]
        W(f"| {c} | {point[c]:.3f} [{lo:.3f}, {hi:.3f}] | {sp.mean():+.2f} | {sn.mean():+.2f} | {100*tp:.1f}% / {100*fp:.1f}% | {100*t5:.1f}% | {100*prec(t5,0.05):.1f}% |"); J[c] = dict(auc=point[c], ci=[lo, hi], tpr0=tp, fpr0=fp, tpr_at_fpr5=t5)
    for k, nm in (("nbrlabel", "neighbour's own label only (kNN-label baseline, no model)"), ("nbrsim", "neighbour label, ties broken by similarity (no model)")):
        lo, hi = ci_of(lambda r: r[k]); W(f"| *{nm}* | {point[k]:.3f} [{lo:.3f}, {hi:.3f}] | | | | | |"); J[k] = dict(auc=point[k], ci=[lo, hi])
    W("\n## AUC contrasts (difference in AUC, paired bootstrap)\n"); T = {}
    def diff(a, b, lab):
        lo, hi = ci_of(lambda r: r[a] - r[b]); d = point[a] - point[b]; T[lab] = (d, lo, hi); W(f"- {lab}: {d:+.3f} [{lo:+.3f}, {hi:+.3f}]")
    diff("retrieved", "null", "retrieved - no exemplar"); diff("random", "null", "random - no exemplar"); diff("flipped", "null", "flipped - no exemplar")
    diff("retrieved", "random", "retrieved - random"); diff("flipped", "retrieved", "flipped - retrieved"); diff("retrieved", "nbrlabel", "retrieved model - kNN-label-only baseline")
    W("\n## AUC with the exemplar's shown label held fixed (removes the information carried by the neighbour's label)\n"); W("| Condition | shown 'vulnerable' | shown 'clean' |"); W("|---|---|---|")
    for c in CONDS[1:]:
        r = []
        for l in (1, 0):
            k = f"{c}|shown{l}"; lo, hi = ci_of(lambda x: x[k]); r.append(f"{point[k]:.3f} [{lo:.3f}, {hi:.3f}]"); J[k] = dict(auc=point[k], ci=[lo, hi])
        W(f"| {c} | {r[0]} | {r[1]} |")
    d_r = T["retrieved - no exemplar"]; d_f = T["flipped - retrieved"]; d_k = T["retrieved model - kNN-label-only baseline"]
    MARG = 0.02   # smallest AUC difference treated as material (fixed in advance)
    def call(d, pos, neg, none):
        if d[1] >= MARG * 0 and d[1] > 0 and d[0] >= MARG: return pos
        if d[2] < 0 and d[0] <= -MARG: return neg
        if d[1] > -MARG and d[2] < MARG: return none
        return "INCONCLUSIVE (interval spans the +/-0.02 margin)"
    V = [call(d_r, "RETRIEVAL ADDS RANKING INFORMATION", "RETRIEVAL REDUCES RANKING QUALITY", "RETRIEVAL DOES NOT MATERIALLY CHANGE RANKING QUALITY (|dAUC|<0.02): it shifts the operating point only") + f": AUC retrieved - none = {d_r[0]:+.3f} [{d_r[1]:+.3f}, {d_r[2]:+.3f}]",
         call(d_f, "FLIPPED-LABEL EXEMPLAR IMPROVES RANKING (unexpected)", "A LYING EXEMPLAR DEGRADES RANKING", "A lying exemplar does not materially change AUC (|dAUC|<0.02)") + f": flipped - retrieved = {d_f[0]:+.3f} [{d_f[1]:+.3f}, {d_f[2]:+.3f}]",
         call(d_k, "The model does MORE than copy the neighbour's label", "The model is WORSE than just copying the neighbour's label", "The model is not materially different from copying the neighbour's label") + f": retrieved model - kNN-label baseline = {d_k[0]:+.3f} [{d_k[1]:+.3f}, {d_k[2]:+.3f}]"]
    W("\n## Verdict (rules fixed before running: a difference counts only if its 95% CI excludes 0 AND |dAUC| >= 0.02)\n"); [W(f"- {v}") for v in V]
    fig, ax = plt.subplots(figsize=(5.2, 4.8))
    for c, st in zip(CONDS, ["-", "-", "--", ":"]):
        sp, sn = S[c]["vul"][:, 0], S[c]["clean"][:, 0]; th = np.unique(np.concatenate([sp, sn, [np.inf, -np.inf]]))[::-1]
        ax.plot([np.mean(sn >= t) for t in th], [np.mean(sp >= t) for t in th], st, label=f"{c} (AUC {point[c]:.3f})")
    ax.plot([0, 1], [0, 1], color="grey", lw=0.8); ax.set_xlabel("False-alarm rate (clean functions)"); ax.set_ylabel("Detection rate (vulnerable functions)"); ax.legend(fontsize=8); fig.tight_layout()
    C.RESULTS_DIR.mkdir(parents=True, exist_ok=True); fig.savefig(C.RESULTS_DIR / f"gate_roc{suffix}.png", dpi=180)
    (C.RESULTS_DIR / f"GATE_SCORES{suffix}.md").write_text("\n".join(M), encoding="utf-8"); save_json(dict(rows=J, contrasts={k: list(v) for k, v in T.items()}, verdict=V), C.RESULTS_DIR / f"gate_scores{suffix}.json", indent=1)
    print("\n".join(M)); return J, T

if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else "all"
    if a in ("score", "all"): score()
    if a in ("analyze", "all"): analyze()
