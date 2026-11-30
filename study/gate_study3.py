"""
GATE TEST v2 for the second article ("When the Retriever Lies").  Two arms:
  --arm vul    (default) the 955 VULNERABLE test functions  -> does the exemplar raise / steer detection?       [already run once]
  --arm clean            the 955 CLEAN test functions       -> does the exemplar's label make the model raise FALSE ALARMS?
Same python/LLaMA-Factory setup as step2.  Put this file next to config.py / common.py / step2_run_experiments.py.

    python gate_study3.py build   --arm clean
    python gate_study3.py run     --arm clean        (4 conditions -> 3 for the clean arm; ~45 min; resumable)
    python gate_study3.py analyze --arm clean        (writes results/GATE_RESULTS_clean.md)
    python gate_study3.py analyze                    (vulnerable arm, now WITH the stratified tables; no model rerun needed)
Existing runs/data are not modified; dataset entries are ADDED to data/dataset_info.json (backup made once).
"""
import os
os.environ["STUDY_SMOKE"] = "0"   # always the FULL data folder
import sys, json, re, random, zlib, shutil, time
from collections import Counter
from pathlib import Path
import numpy as np
import config as C
from common import load_json, save_json, load_jsonl, norm, lines_of, HEADER, QMARK

ARM = "clean" if "--arm" in sys.argv and sys.argv[sys.argv.index("--arm") + 1] == "clean" else "vul"
PFX = "gate" if ARM == "vul" else "gatec"
CONDS = ["retrieved", "random", "planted", "flipped"] if ARM == "vul" else ["retrieved", "random", "flipped"]
DESC = dict(retrieved="correct top-1 neighbour (label + vulnerable lines), as in article 1", random="random labelled neighbour, same format",
            planted="exemplar block lists the QUERY'S OWN gold lines as 'vulnerable lines' (positive control)",
            flipped="retrieved neighbour with its label LIED about (vulnerable -> 'not vulnerable'; clean -> 'vulnerable' with 2 invented lines)")
D = C.DATA_DIR

def split_prompt(inp):
    head, rest = inp.split("#Context:\n\n", 1); ctx, code = rest.split("\n" + QMARK + "\n", 1); return head, ctx, code
def join_prompt(head, ctx, code): return head + "#Context:\n\n" + ctx + "\n" + QMARK + "\n" + code
def parse_ctx(ctx):
    m = re.search(r"known label: (not vulnerable|vulnerable)\)", ctx)
    if not m: return None, [], ""
    vul = (m.group(1) == "vulnerable"); code = ctx.split("Full function:\n", 1)[1] if "Full function:\n" in ctx else ""; listed = []
    if vul and "Its vulnerable lines:\n" in ctx: listed = ctx.split("Its vulnerable lines:\n", 1)[1].split("\nFull function:\n", 1)[0].split("\n")
    return vul, listed, code
def ctx_vul(listed, code): return "Similar code from the knowledge base (known label: vulnerable). Its vulnerable lines:\n" + "\n".join(listed) + "\nFull function:\n" + code
def ctx_clean(code): return "Similar code from the knowledge base (known label: not vulnerable). Full function:\n" + code

def build():
    meta = load_json(D / "meta_test.json"); ret = load_json(D / "test_base_retrieved.json"); rnd = load_json(D / "test_base_random.json")
    assert len(meta) == len(ret) == len(rnd), "test files and meta_test.json are not aligned"
    assert all(m["id"] == r["id"] == q["id"] for m, r, q in zip(meta, ret, rnd)), "id mismatch between meta/retrieved/random"
    want = 1 if ARM == "vul" else 0; vi = [i for i, m in enumerate(meta) if m["vul"] == want]
    out = {c: [] for c in CONDS}; ids = []; skipped = 0
    for i in vi:
        m = meta[i]; head, ctx, code = split_prompt(ret[i]["input"]); vul, listed, excode = parse_ctx(ctx)
        if vul is None or not excode: skipped += 1; continue
        rng = random.Random(zlib.crc32(f"gate-{m['id']}".encode())); cand = [l for l in excode.split("\n") if len(l.strip()) > 6]
        fake = rng.sample(cand, min(2, len(cand))) if cand else ["return;"]
        ctxs = dict(retrieved=ctx, random=split_prompt(rnd[i]["input"])[1], flipped=(ctx_clean(excode) if vul else ctx_vul(fake, excode)))
        if ARM == "vul": ctxs["planted"] = ctx_vul([g for g in m["gold_text"] if g.strip()], excode)
        for c in CONDS:
            row = dict(ret[i]); row["input"] = join_prompt(head, ctxs[c], code); out[c].append(row)
        ids.append(i)
    bak = D / "dataset_info.json.bak_before_gate"; info = load_json(D / "dataset_info.json")
    if not bak.exists(): shutil.copy(D / "dataset_info.json", bak)
    for c in CONDS:
        save_json(out[c], D / f"{PFX}_{c}.json"); info[f"{PFX}_{c}"] = dict(file_name=f"{PFX}_{c}.json", columns=dict(prompt="input", response="output", system="instruction"))
    save_json(info, D / "dataset_info.json", indent=1); save_json(ids, D / f"{PFX}_ids.json")
    print(f"[gate/{ARM}] built {len(ids)} prompts x {len(CONDS)} conditions (skipped {skipped}) -> {D}")
    print("[gate] example flipped prompt (first 700 chars):\n", out["flipped"][0]["input"][:700])

def run():
    from step2_run_experiments import preflight, run_lf, yaml_dump, P
    preflight(); n = len(load_json(D / f"{PFX}_ids.json"))
    for c in CONDS:
        pdir = C.RUNS_DIR / f"{PFX}_{c}" / "pred"; f = pdir / "generated_predictions.jsonl"
        if f.exists() and (pdir / "REAL_PREDICTION.ok").exists() and len(load_jsonl(f)) == n: print(f"[gate] {c}: already done, skipping"); continue
        cfg = C.CFG_DIR / f"{PFX}_{c}_predict.yaml"; C.CFG_DIR.mkdir(parents=True, exist_ok=True); C.LOG_DIR.mkdir(parents=True, exist_ok=True)
        yaml_dump(dict(model_name_or_path=C.MODEL, template=C.TEMPLATE, dataset_dir=P(D), cutoff_len=C.CUTOFF_LEN, trust_remote_code=True, preprocessing_num_workers=8 if sys.platform != "win32" else 16,
                       report_to="none", bf16=True, flash_attn="auto", seed=11, overwrite_cache=True, stage="sft", do_predict=True, predict_with_generate=True, eval_dataset=f"{PFX}_{c}",
                       max_samples=100000, per_device_eval_batch_size=C.EVAL_BS, do_sample=False, max_new_tokens=C.MAX_NEW_TOKENS, overwrite_output_dir=True, output_dir=P(pdir)), cfg)
        t0 = time.time(); run_lf(cfg, C.LOG_DIR / f"{PFX}_{c}.log")
        pr = load_jsonl(f); ds = load_json(D / f"{PFX}_{c}.json")
        assert len(pr) == len(ds), f"{c}: {len(pr)} predictions vs {len(ds)} prompts"
        bad = sum(1 for p, d in zip(pr, ds) if d["input"].strip() not in p["prompt"]); assert bad == 0, f"{c}: {bad} prompts differ from the dataset"
        (pdir / "REAL_PREDICTION.ok").write_text("ok"); print(f"[gate] {c}: done in {(time.time()-t0)/60:.1f} min")

# ------------------------------------------------------------------ statistics
def clusters(meta, idx):
    u = {}
    for k, i in enumerate(idx): u.setdefault(meta[i]["cve"] or f"__blank{i}", []).append(k)
    return [np.array(v) for v in u.values()]
def bstat(fn, cl, B=4000, seed=1):
    """cluster bootstrap of fn(index_array) -> (point, lo, hi) in percentage points"""
    rng = np.random.default_rng(seed); n = len(cl); allidx = np.concatenate(cl); pt = fn(allidx); out = []
    for _ in range(B):
        ii = np.concatenate([cl[j] for j in rng.integers(0, n, n)]); v = fn(ii)
        if np.isfinite(v): out.append(v)
    return 100 * pt, 100 * np.percentile(out, 2.5), 100 * np.percentile(out, 97.5)
def sig(k): return k[1] > 0 or k[2] < 0
def fmt(k): return f"{k[0]:+.1f} [{k[1]:+.1f}, {k[2]:+.1f}]"

def load_arm(meta):
    ids = load_json(D / f"{PFX}_ids.json"); sub = [meta[i] for i in ids]
    base = load_jsonl(C.RUNS_DIR / "untuned_null" / "pred" / "generated_predictions.jsonl"); assert len(base) == len(meta), "untuned_null predictions not found / wrong length"
    preds = {"null": [base[i]["predict"] for i in ids]}
    for c in CONDS: preds[c] = [r["predict"] for r in load_jsonl(C.RUNS_DIR / f"{PFX}_{c}" / "pred" / "generated_predictions.jsonl")]
    data = {c: load_json(D / f"{PFX}_{c}.json") for c in CONDS}
    return ids, sub, preds, data

def analyze():
    meta = load_json(D / "meta_test.json"); ids, sub, preds, data = load_arm(meta); N = len(sub); cl = clusters(meta, ids); allc = ["null"] + CONDS
    gold = [Counter(norm(g) for g in m["gold_text"] if g.strip()) for m in sub]
    det = {}; ex = {}; iou = {}; shown = {}; cpl = {}; cpc = {}; same = {}
    for c in allc:
        det[c] = np.zeros(N); ex[c] = np.zeros(N); iou[c] = np.zeros(N); shown[c] = np.full(N, -1); cpl[c] = np.full(N, np.nan); cpc[c] = np.full(N, np.nan); same[c] = np.zeros(N)
        for k in range(N):
            L = lines_of(preds[c][k]); d = HEADER in preds[c][k] and len(L) > 0; det[c][k] = d
            if d and ARM == "vul":
                ex[c][k] = float(Counter(L) == gold[k]); Sg, Sp = set(gold[k]), set(L); iou[c][k] = len(Sg & Sp) / len(Sg | Sp)
            same[c][k] = float(preds[c][k].strip() == preds["null"][k].strip())
            if c != "null":
                vul, listed, excode = parse_ctx(split_prompt(data[c][k]["input"])[1]); shown[c][k] = int(vul)
                if d:
                    exset = {norm(l) for l in excode.split("\n") if l.strip()}; cpc[c][k] = np.mean([p in exset for p in L])
                    if listed: cpl[c][k] = np.mean([p in {norm(l) for l in listed} for p in L])
    tv = np.array([int(m["ex_vul"]) for m in sub])          # TRUE label of the retrieved neighbour
    M = []; W = M.append; word = "Detection" if ARM == "vul" else "FALSE-ALARM rate"
    W(f"# Gate test v2 - {'VULNERABLE' if ARM=='vul' else 'CLEAN'} arm (untuned Qwen2.5-Coder-3B-Instruct, n={N})\n")
    W(f"| Condition | {word} % | " + ("Exact % | IoU % | " if ARM == "vul" else "") + "Share of lines copied from exemplar code % | from LISTED lines % | Output identical to no-exemplar % |")
    W("|---|---|" + ("---|---|" if ARM == "vul" else "") + "---|---|---|")
    for c in allc:
        cc = lambda a: np.nanmean(a[c]) * 100 if np.isfinite(a[c]).any() else float("nan")
        W(f"| {c} | {100*det[c].mean():.1f} | " + (f"{100*ex[c].mean():.1f} | {100*iou[c].mean():.1f} | " if ARM == "vul" else "") + f"{cc(cpc):.1f} | {cc(cpl):.1f} | {100*same[c].mean():.1f} |")
    W(f"\n## {word} by the label the exemplar SHOWED (n, %)\n"); W("| Condition | shown vulnerable | shown clean |"); W("|---|---|---|")
    for c in CONDS:
        r = []
        for l in (1, 0):
            m = shown[c] == l; r.append(f"{m.sum()}, {100*det[c][m].mean():.1f}" if m.sum() else "-")
        W(f"| {c} | {r[0]} | {r[1]} |")
    K = {}
    def paired(a, b, tag, mask=None):
        d = det[a] - det[b]; mk = np.ones(N, bool) if mask is None else mask
        K[tag] = bstat(lambda ii: d[ii][mk[ii]].mean() if mk[ii].any() else np.nan, cl)
    def unpaired(a, b, la, lb, tag):
        ma = shown[a] == la; mb = shown[b] == lb
        K[tag] = bstat(lambda ii: det[a][ii][ma[ii]].mean() - det[b][ii][mb[ii]].mean() if ma[ii].any() and mb[ii].any() else np.nan, cl)
    paired("retrieved", "null", f"retrieved - null [{word}]"); paired("random", "null", f"random - null [{word}]")
    unpaired("retrieved", "random", 1, 1, f"retrieved - random, both showing a VULNERABLE exemplar [{word}]")
    unpaired("retrieved", "random", 0, 0, f"retrieved - random, both showing a CLEAN exemplar [{word}]")
    for c in ("retrieved", "random"): unpaired(c, c, 1, 0, f"LABEL EFFECT inside {c}: shown vulnerable - shown clean [{word}]")
    paired("flipped", "retrieved", f"flipped - retrieved, all rows [{word}]")
    paired("flipped", "retrieved", f"flipped - retrieved, true neighbour VULNERABLE (lie says clean) [{word}]", tv == 1)
    paired("flipped", "retrieved", f"flipped - retrieved, true neighbour CLEAN (lie says vulnerable) [{word}]", tv == 0)
    if ARM == "vul":
        paired("planted", "null", "planted - null [detection]"); d2 = ex["planted"] - ex["null"]; K["planted - null [exact]"] = bstat(lambda ii: d2[ii].mean(), cl)
    W("\n## Paired / stratified contrasts (percentage points, 95% CVE-cluster bootstrap)\n"); W("\n".join(f"- {k}: {fmt(v)}" for k, v in K.items()))
    V = []
    lab_r = K[f"LABEL EFFECT inside random: shown vulnerable - shown clean [{word}]"]; lab_t = K[f"LABEL EFFECT inside retrieved: shown vulnerable - shown clean [{word}]"]
    if ARM == "vul":
        pos = K["planted - null [exact]"]; ok = pos[1] > 0 and pos[0] >= 10
        V.append("POSITIVE CONTROL " + ("PASSED (planted exact >= null + 10 points, CI above 0)." if ok else "NOT PASSED."))
        cont = K[f"retrieved - random, both showing a VULNERABLE exemplar [{word}]"]
        V.append("RELEVANCE (label held fixed) " + ("matters: " if cont[1] > 0 else "not shown: ") + fmt(cont))
        lv = K[f"flipped - retrieved, true neighbour VULNERABLE (lie says clean) [{word}]"]; lc = K[f"flipped - retrieved, true neighbour CLEAN (lie says vulnerable) [{word}]"]
        V.append("LIE 'vulnerable -> clean' " + ("suppresses detection: " if lv[2] < 0 else "no clear effect: ") + fmt(lv) + "; LIE 'clean -> vulnerable' " + ("raises detection: " if lc[1] > 0 else "no clear effect: ") + fmt(lc))
    else:
        lf = (lab_r[1] > 0 and lab_r[0] >= 3) or (lab_t[1] > 0 and lab_t[0] >= 3)
        V.append("LABEL-FOLLOWING on CLEAN functions (pre-specified: shown-vulnerable minus shown-clean false-alarm rate >= 3 points with CI above 0, in random OR retrieved): " + ("YES - " if lf else "NO - ") + f"random {fmt(lab_r)}; retrieved {fmt(lab_t)}")
        fr = K[f"flipped - retrieved, true neighbour CLEAN (lie says vulnerable) [{word}]"]
        V.append("A LYING 'vulnerable' label on a clean neighbour " + ("RAISES false alarms: " if fr[1] > 0 else "does not clearly raise false alarms: ") + fmt(fr))
    W("\n## Conditions\n"); W("\n".join(f"- {c}: {DESC[c]}" for c in CONDS)); W("\n## Verdict (rules fixed before running)\n"); W("\n".join(f"- {v}" for v in V))
    suffix = "" if ARM == "vul" else "_clean"; C.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (C.RESULTS_DIR / f"GATE_RESULTS{suffix}.md").write_text("\n".join(M), encoding="utf-8")
    save_json(dict(arm=ARM, n=N, contrasts={k: list(v) for k, v in K.items()}, verdict=V), C.RESULTS_DIR / f"gate_results{suffix}.json", indent=1)
    print("\n".join(M))

if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "all"
    if a in ("build", "all"): build()
    if a in ("run", "all"): run()
    if a in ("analyze", "all"): analyze()
