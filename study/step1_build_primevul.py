"""STEP 1 (PrimeVul) - build the datasets from the PrimeVul *paired* files, with audits.
Usage: python step1_build_primevul.py
Gold lines = lines of the vulnerable function that the fixing commit removed/changed (diff vs the paired fixed function).
Clean class = the fixed version of the same function. Pairs stay together through every filter."""
import os
os.environ["STUDY_SMOKE"] = "0"
os.environ.setdefault("STUDY_WORK_DIR", r"F:\phd_project\study3")
os.environ.setdefault("STUDY_CONDS", "null,retrieved,random")
os.environ.setdefault("STUDY_SEEDS", "11,22")
import os, sys
import sys, json, random, math, zlib, re
from pathlib import Path
from difflib import SequenceMatcher
import numpy as np
from collections import Counter
import config as C
from common import *

def log(*a): print("[step1]", *a, flush=True)
PV_DIR = Path(os.environ.get("STUDY_PV_DIR", r"F:\phd_project\study3\primevul"))
def valid_cve(c): return bool(c) and str(c).upper().startswith("CVE-")
def diff_gold(vul_code, fix_code):
    """indices (into vul_code.split('\\n')) of lines removed/changed by the fix; blank, comment-only and punctuation-only lines are ignored."""
    a = vul_code.split("\n"); b = fix_code.split("\n")
    sm = SequenceMatcher(None, [norm(l) for l in a], [norm(l) for l in b], autojunk=False)
    cs = comment_strip_lines(vul_code); ok_cs = len(cs) == len(a); idx = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("replace", "delete"):
            for k in range(i1, i2):
                t = a[k]
                if not t.strip() or not re.search(r"[A-Za-z0-9_]", t): continue
                if ok_cs and not cs[k].strip(): continue
                idx.append(k)
    return idx
def read_pairs(fname, split, tag):
    recs = load_jsonl(PV_DIR / fname); out = []; bad = 0
    if len(recs) % 2: log("WARNING odd number of records in", fname); recs = recs[:-1]
    for k in range(0, len(recs), 2):
        a, b = recs[k], recs[k + 1]
        if a.get("commit_id") != b.get("commit_id") or {int(a["target"]), int(b["target"])} != {0, 1}: bad += 1; continue
        v, f = (a, b) if int(a["target"]) == 1 else (b, a); out.append((v, f))
    return out, bad
def load_samples():
    S = {"train": [], "test": []}; pairstat = {}
    files = {"train": [("primevul_train_paired.jsonl", "tr")], "test": [("primevul_test_paired.jsonl", "te")]}
    if os.environ.get("STUDY_PV_VALID_IN_TEST") == "1": files["test"].append(("primevul_valid_paired.jsonl", "va"))
    for split in S:
        n = 0; bad_tot = 0; why = Counter()
        for fname, tag in files[split]:
            pairs, bad = read_pairs(fname, split, tag); bad_tot += bad
            for v, f in pairs:
                cve = v.get("cve") if valid_cve(v.get("cve")) else ""; com = v["commit_id"]
                key = cve or ("commit:" + com[:12])
                cwe = ";".join(v.get("cwe") or []) if isinstance(v.get("cwe"), list) else (v.get("cwe") or "")
                gi = diff_gold(v["func"], f["func"]); pre = ""
                if not gi: pre = "fix_adds_only_or_no_code_lines"; why[pre] += 1
                base = dict(split=split, cve=key, real_cve=cve, commit=com, cwe=cwe, project=v.get("project", ""), pair=n, pre_why=pre)
                lines = v["func"].split("\n")
                S[split].append(dict(base, id=f"{split}_p{n}", vul=1, code=v["func"], gold=[lines[k] for k in gi]))
                S[split].append(dict(base, id=f"{split}_n{n}", vul=0, code=f["func"], gold=[]))
                n += 1
        pairstat[split] = dict(pairs=n, unpaired_or_mismatched=bad_tot, vulnerable_without_gold_lines=why.get("fix_adds_only_or_no_code_lines", 0))
    # test items must not share a CVE or a fixing commit with any training item (as in the first study)
    tr_c = {x["real_cve"] for x in S["train"] if x["real_cve"]}; tr_m = {x["commit"] for x in S["train"]}
    ov = Counter()
    for x in S["test"]:
        if (x["real_cve"] and x["real_cve"] in tr_c) or x["commit"] in tr_m:
            if not x["pre_why"]: x["pre_why"] = "cve_or_commit_in_train"
            ov["x"] += 1
    pairstat["test_items_sharing_cve_or_commit_with_train"] = ov["x"]
    load_samples.pairstat = pairstat
    return S

def embedder(texts_by_split):
    mode = C.EMBEDDER; allt = [t for s in ("train", "test") for t in texts_by_split[s]]
    if mode in ("auto", "st"):
        try:
            from sentence_transformers import SentenceTransformer
            m = SentenceTransformer(C.ST_MODEL); E = m.encode(allt, batch_size=64, normalize_embeddings=True, show_progress_bar=True)
            nt = len(texts_by_split["train"]); return E[:nt].astype("float32"), E[nt:].astype("float32"), f"sentence-transformers:{C.ST_MODEL}"
        except Exception as e:
            if mode == "st" or os.environ.get("STUDY_ALLOW_FALLBACK") != "1":
                sys.exit("\n[step1] STOP: 'sentence-transformers' is not installed in THIS interpreter (" + sys.executable + ").\n"
                         "  Install it:  \"" + sys.executable + "\" -m pip install sentence-transformers scikit-learn transformers\n"
                         "  (Using a different embedder would silently change the retrieved examples and make runs incomparable.)\n  Error: " + repr(e)[:150])
            log("WARNING sentence-transformers unavailable -> TF-IDF fallback:", repr(e)[:120])
    from sklearn.feature_extraction.text import TfidfVectorizer
    v = TfidfVectorizer(token_pattern=r"[A-Za-z_][A-Za-z0-9_]*", sublinear_tf=True, max_features=50000); X = v.fit_transform(allt)
    nt = len(texts_by_split["train"]); return X[:nt], X[nt:], "tfidf-fallback"

def get_counter():
    try:
        from transformers import AutoTokenizer
        tok = AutoTokenizer.from_pretrained(C.MODEL, trust_remote_code=True)
        return (lambda s: len(tok(s)["input_ids"])), f"tokenizer:{C.MODEL}"
    except Exception as e:
        if os.environ.get("STUDY_ALLOW_FALLBACK") != "1":
            sys.exit("\n[step1] STOP: 'transformers' / the Qwen tokenizer is not available in THIS interpreter (" + sys.executable + ").\n"
                     "  Install it:  \"" + sys.executable + "\" -m pip install transformers\n  (The length filter would otherwise differ from the first build.)\n  Error: " + repr(e)[:150])
        log("WARNING tokenizer unavailable -> chars/3 estimate:", repr(e)[:100]); return (lambda s: int(len(s) / 3.0) + 1), "chars/3 approximation"

def main():
    import argparse, hashlib
    ap = argparse.ArgumentParser(); ap.add_argument("--rebuild", action="store_true"); a, _ = ap.parse_known_args()
    lock = C.DATA_DIR / "DATA_LOCK.json"
    if lock.exists() and not a.rebuild:
        log("data already built and LOCKED (", lock, ") - not rebuilding. Use --rebuild only if you intend to restart ALL runs."); return
    C.DATA_DIR.mkdir(parents=True, exist_ok=True); rng = np.random.default_rng(C.DATA_SEED)
    S = load_samples(); rep = dict(smoke=C.SMOKE, raw={s: Counter(x["vul"] for x in S[s]) for s in S}, pairs=load_samples.pairstat)
    log("loaded", {s: len(S[s]) for s in S})
    # CVE/duplicate audit (source split)
    tr_cve = {x["cve"] for x in S["train"] if x["cve"]}; te_cve = {x["cve"] for x in S["test"] if x["cve"]}
    code_key = lambda x: "".join(x["code"].split())
    tr_codes = {code_key(x) for x in S["train"]}
    rep["audit_source"] = dict(cve_overlap=len(tr_cve & te_cve), blank_cve_test=sum(1 for x in S["test"] if not x["cve"]),
                               exact_duplicates_test_in_train=sum(1 for x in S["test"] if code_key(x) in tr_codes))
    # transformations + validity
    for split in S:
        for x in S[split]:
            lines = x["code"].split("\n"); x["lines"] = lines; x["ok"] = True; x["why"] = ""
            if x.get("pre_why"): x["ok"], x["why"], x["gi"] = False, x["pre_why"], []; continue
            gi = map_gold(lines, x["gold"]) if x["vul"] else []
            if x["vul"] and gi is None: x["ok"], x["why"] = False, "gold_not_in_code"; gi = []
            x["gi"] = gi
            cs = comment_strip_lines(x["code"]); keep = [not (lines[i].strip() and not cs[i].strip()) for i in range(len(lines))]
            nu = neutralize_lines(x["code"])
            if len(cs) != len(lines) or len(nu) != len(lines): x["ok"], x["why"] = False, "line_count_changed"; continue
            if any(not cs[i].strip() for i in gi): x["ok"], x["why"] = False, "gold_is_comment"
            x["v"] = {
                "base": ("\n".join(lines), [lines[i] for i in gi]),
                "comments": ("\n".join(cs[i].rstrip() for i in range(len(lines)) if keep[i]), [cs[i].rstrip() for i in gi]),
                "neutral": ("\n".join(nu), [nu[i] for i in gi]),
                "linenum": ("\n".join(linenum_lines(lines)), [f"{i+1}: {lines[i]}" for i in gi]),
            }
    # retrieval
    texts = {s: [x["code"] for x in S[s]] for s in S}; Etr, Ete, emb_name = embedder(texts); rep["embedder"] = emb_name; log("embedder:", emb_name)
    def dense(M): return M.toarray() if hasattr(M, "toarray") else M
    sim_te = dense(Ete @ Etr.T); sim_tr = dense(Etr @ Etr.T)
    trok = np.array([x["ok"] for x in S["train"]], bool)    # exemplars must be valid (e.g. a vulnerable exemplar must have gold lines)
    trv = np.array([x["vul"] for x in S["train"]], bool); trcve = np.array([x["cve"] for x in S["train"]])
    def allowed(x, idx_self=None):
        m = trok.copy()
        if C.INDEX_SCOPE == "vulnerable": m &= trv
        if x["cve"]: m &= (trcve != x["cve"])
        if idx_self is not None: m[idx_self] = False
        return m
    for split, sim in (("train", sim_tr), ("test", sim_te)):
        for i, x in enumerate(S[split]):
            m = allowed(x, i if split == "train" else None); s = np.where(m, sim[i], -9); j = int(np.argmax(s))
            r = np.random.default_rng(zlib.crc32(f"{C.DATA_SEED}-{x['id']}".encode())); cand = np.flatnonzero(m); jr = int(r.choice(cand))
            x["ex"], x["ex_sim"], x["rnd"] = j, float(s[j]), jr
    ex_info = lambda j: dict(code=S["train"][j]["code"], vul=S["train"][j]["vul"], gold_text=[S["train"][j]["lines"][k] for k in S["train"][j]["gi"]])
    # near-duplicate audit between test and train
    top = sim_te.max(1); rep["test_vs_train_top1_similarity"] = dict(q=np.percentile(top, [5, 25, 50, 75, 95]).tolist(), ge_090=int((top >= .90).sum()), ge_095=int((top >= .95).sum()), ge_099=int((top >= .99).sum()))
    # build prompts for every dataset key and apply length filter
    keys = sorted({f"{st}_{cx}" for st, cx in C.CONDITIONS.values()}); count, cname = get_counter(); rep["length_counter"] = cname
    for split in S:
        for x in S[split]:
            if not x["ok"]: continue
            x["prompts"] = {}
            for k in keys:
                st, cx = k.split("_", 1); code, gold = x["v"][st]
                if cx == "null": ctx = context_text("null")
                elif cx == "retrieved": ctx = context_text("retrieved", ex_info(x["ex"]))
                elif cx == "random": ctx = context_text("retrieved", ex_info(x["rnd"]))
                elif cx == "unannotated": ctx = context_text("unannotated", ex_info(x["ex"]))
                tgt = (HEADER + "\n" + "\n".join(gold)) if x["vul"] else HEALTHY
                x["prompts"][k] = (user_prompt(ctx, code), tgt)
            tot = max(count(SYSTEM) + count(u) + count(t) for u, t in x["prompts"].values())
            if tot > C.MAX_TOKENS: x["ok"], x["why"] = False, "too_long"
    byp = {}
    for split in S:
        for x in S[split]: byp.setdefault((split, x["pair"]), []).append(x)
    for g in byp.values():
        if not all(x["ok"] for x in g):
            for x in g:
                if x["ok"]: x["ok"], x["why"] = False, "pair_partner_excluded"
    rep["excluded"] = {s: dict(Counter(x["why"] for x in S[s] if not x["ok"])) for s in S}
    # balance & finalize
    final = {}
    for split in S:
        P = [x for x in S[split] if x["ok"] and x["vul"]]; N = [x for x in S[split] if x["ok"] and not x["vul"]]
        assert len(P) == len(N), "pairs were split by a filter"
        if C.SMOKE: n = C.SMOKE_N[split]; P, N = P[:n], N[:n]
        allx = P + N; order = rng.permutation(len(allx)); final[split] = [allx[i] for i in order]
    rep["final"] = {s: dict(n=len(final[s]), pos=sum(x["vul"] for x in final[s])) for s in final}; log(rep["final"], rep["excluded"])
    # write data
    info = {}
    for split in final:
        for k in keys:
            rows = [dict(instruction=SYSTEM, input=x["prompts"][k][0], output=x["prompts"][k][1], vul=x["vul"], **{"CVE ID": x["cve"], "CWE ID": x["cwe"]}, id=x["id"]) for x in final[split]]
            save_json(rows, C.DATA_DIR / f"{split}_{k}.json")
            info[f"{split}_{k}"] = dict(file_name=f"{split}_{k}.json", columns=dict(prompt="input", response="output", system="instruction"))
        if split == "train":
            rows = [dict(instruction=SYSTEM, input=x["prompts"]["base_retrieved"][0], output=x["prompts"]["base_retrieved"][1], vul=1, id=x["id"]) for x in final[split] if x["vul"]] if "base_retrieved" in keys else []
            if rows: save_json(rows, C.DATA_DIR / "train_base_retrieved_posonly.json"); info["train_base_retrieved_posonly"] = dict(file_name="train_base_retrieved_posonly.json", columns=dict(prompt="input", response="output", system="instruction"))
    save_json(info, C.DATA_DIR / "dataset_info.json", indent=1)
    meta = {}
    for split in final:
        L = []
        for x in final[split]:
            e = S["train"][x["ex"]]
            L.append(dict(id=x["id"], vul=x["vul"], cve=x["cve"], cwe=x["cwe"], n_lines=len(x["lines"]), n_gold=len(x["gi"]), gold_idx=x["gi"], gold_text=[x["lines"][k] for k in x["gi"]],
                          ex_id=e["id"], ex_sim=x["ex_sim"], ex_vul=e["vul"], ex_lines=[norm(l) for l in e["lines"][:C.MAX_EXEMPLAR_LINES]], rnd_id=S["train"][x["rnd"]]["id"], pair=x["pair"], project=x["project"], commit=x["commit"]))
        save_json(L, C.DATA_DIR / f"meta_{split}.json")
    cb = lambda s: Counter((x["vul"], x["ex_sim"] >= 0) for x in final[s]); rep["exemplar_label_agreement_test"] = float(np.mean([S["train"][x["ex"]]["vul"] == x["vul"] for x in final["test"]]))
    save_json(rep, C.DATA_DIR / "data_report.json", indent=1, ); log("DONE. Report:", C.DATA_DIR / "data_report.json")
    h = hashlib.sha256()
    for f in sorted(C.DATA_DIR.glob("*.json")):
        if f.name not in ("DATA_LOCK.json", "data_report.json"): h.update(f.name.encode()); h.update(f.read_bytes())
    save_json(dict(sha256=h.hexdigest(), embedder=rep.get("embedder"), n={k: len(v) for k, v in final.items()}), lock, indent=1); log("data locked:", h.hexdigest()[:16])
if __name__ == "__main__": main()
