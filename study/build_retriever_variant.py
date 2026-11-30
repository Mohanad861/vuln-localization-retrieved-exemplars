"""
BETTER-RETRIEVER VARIANT  (answers "relevance was only weakly tested")

The study retrieved ONE neighbour with a general sentence encoder (MiniLM).  The neighbour's label agreed with the query's true label only 59 % of the time, so "retrieved" was
barely more relevant than "random".  This builds a harder test of the claim "relevant context does not help a frozen model":
a CODE retriever and k = 3 exemplars (labels and vulnerable lines shown, exactly as before), plus matching random-k and label-flipped-k conditions.
It also prints how well the new retriever's neighbour labels agree with the truth: if they are not much better than 59 %, the retriever is not the fix and the paper can say so.

Nothing existing is modified.  New files (in the data folder):  gate_<cond>__<name>.json, gatec_<cond>__<name>.json, meta_test__<name>.json   with <cond> = retrieved, random, flipped.
The scoring scripts read them when the environment variable GATE_VARIANT=<name> is set.

RUN (venv active; same folder / environment variables as the earlier runs; needs sentence-transformers, already installed for step 1)
    python build_retriever_variant.py --name code3 --k 3 --embedder flax-sentence-embeddings/st-codesearch-distilroberta-base
        (other code encoders you can try with --embedder: microsoft/unixcoder-base  |  sentence-transformers/all-MiniLM-L6-v2 with --k 3 gives a "same retriever, k=3" control)
Then score the frozen models (inference only, ~15-45 min each); the variable must be typed in the same PowerShell window:
    $env:GATE_VARIANT="code3"
    python gate_multi.py score   --model Qwen/Qwen2.5-Coder-3B-Instruct --lf --tag q3b_lf_code3
    python gate_multi.py analyze --tag q3b_lf_code3
    (then the same for --model Qwen/Qwen2.5-Coder-7B-Instruct --4bit --tag q7b_code3 etc., WITHOUT --lf)
    Remove-Item Env:GATE_VARIANT      <- when finished, so later runs use the original prompts again
"""
import os
os.environ["STUDY_SMOKE"] = "0"
import sys, json, argparse, zlib, random
import numpy as np
import config as C
from common import load_json, save_json, context_text, user_prompt, exemplar_code
from gate_study3 import split_prompt, join_prompt, ctx_vul, ctx_clean

D = C.DATA_DIR
CODE_MARK = "#Code snippet to inspect (CPP):\n"
def code_of(r): return r["input"].split(CODE_MARK, 1)[1]

def block(exs):
    """context text for a list of exemplars; k = 1 is byte-identical to the original format"""
    if len(exs) == 1: return context_text("retrieved", exs[0])
    return "\n\n".join(f"Exemplar {j + 1}:\n" + context_text("retrieved", e) for j, e in enumerate(exs))
def flipped_block(exs, rng):
    parts = []
    for e in exs:
        code = exemplar_code(e["code"])
        if e["vul"]: parts.append(ctx_clean(code))
        else:
            cand = [l for l in code.split("\n") if len(l.strip()) > 6]; parts.append(ctx_vul(rng.sample(cand, min(2, len(cand))) if cand else ["return;"], code))
    return parts[0] if len(parts) == 1 else "\n\n".join(f"Exemplar {j + 1}:\n" + p for j, p in enumerate(parts))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--name", required=True); ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--embedder", default="flax-sentence-embeddings/st-codesearch-distilroberta-base"); ap.add_argument("--limit", type=int, default=0); a = ap.parse_args()
    if a.embedder == "hash512":      # offline self-test only (hashing bag-of-tokens); never use for results
        from sklearn.feature_extraction.text import HashingVectorizer
        class SentenceTransformer:
            def __init__(self, *_): self.max_seq_length = 512; self.h = HashingVectorizer(n_features=512, norm="l2", alternate_sign=False)
            def encode(self, xs, **_): return self.h.transform(xs).toarray()
    else: from sentence_transformers import SentenceTransformer
    tr, te = load_json(D / "train_base_null.json"), load_json(D / "test_base_null.json"); mtr, mte = load_json(D / "meta_train.json"), load_json(D / "meta_test.json")
    assert [r["id"] for r in tr] == [m["id"] for m in mtr] and [r["id"] for r in te] == [m["id"] for m in mte], "data and meta are not aligned"
    pool = [dict(id=m["id"], vul=m["vul"], cve=m["cve"], gold_text=m["gold_text"], code=code_of(r)) for r, m in zip(tr, mtr)]
    vi, ci = load_json(D / "gate_ids.json"), load_json(D / "gatec_ids.json")
    if a.limit: vi, ci = vi[:a.limit], ci[:a.limit]
    qi = sorted(set(vi) | set(ci)); print(f"[variant] embedding {len(pool)} training functions and {len(qi)} test functions with {a.embedder} ...")
    st = SentenceTransformer(a.embedder); st.max_seq_length = min(512, st.max_seq_length or 512)
    E = st.encode([p["code"] for p in pool], batch_size=32, normalize_embeddings=True, show_progress_bar=True).astype("float32")
    Q = st.encode([code_of(te[i]) for i in qi], batch_size=32, normalize_embeddings=True, show_progress_bar=True).astype("float32"); qpos = {i: j for j, i in enumerate(qi)}
    pcve = np.array([p["cve"] for p in pool]); meta2 = [dict(m) for m in mte]; out = {f"{pf}_{c}": [] for pf in ("gate", "gatec") for c in ("retrieved", "random", "flipped")}
    top1_agree, vote_agree, sims = [], [], []; truth = {}
    for pfx, idl in (("gate", vi), ("gatec", ci)):
        ref = load_json(D / f"{pfx}_retrieved.json"); assert len(ref) == len(idl) or a.limit, f"{pfx}_retrieved.json has {len(ref)} rows but {len(idl)} ids"
        for n, i in enumerate(idl):
            m = mte[i]; s = E @ Q[qpos[i]]
            if m["cve"]: s = np.where(pcve == m["cve"], -9, s)     # leave-same-CVE-out, as in the main study
            top = np.argsort(-s)[:a.k]; exs = [pool[t] for t in top]
            rng = random.Random(zlib.crc32(f"{a.name}-{m['id']}".encode()))
            rnd = [pool[t] for t in rng.sample([t for t in range(len(pool)) if not (m["cve"] and pool[t]["cve"] == m["cve"])], a.k)]
            head, _, code = split_prompt(ref[n]["input"]) if n < len(ref) else split_prompt(te[i]["input"].replace("No similar code found in the knowledge base.", ""))
            row0 = dict(ref[n]) if n < len(ref) else dict(te[i])
            for c, ctx in (("retrieved", block(exs)), ("random", block(rnd)), ("flipped", flipped_block(exs, rng))):
                r = dict(row0); r["input"] = join_prompt(head, ctx, code); out[f"{pfx}_{c}"].append(r)
            votes = sum(e["vul"] for e in exs); maj = int(votes * 2 > len(exs)) if len(exs) % 2 else exs[0]["vul"]
            top1_agree.append(exs[0]["vul"] == m["vul"]); vote_agree.append(maj == m["vul"]); sims.append(float(s[top[0]]))
            meta2[i]["ex_vul"] = maj; meta2[i]["ex_sim"] = float(s[top[0]]); meta2[i]["ex_id"] = exs[0]["id"]
    for key, rows in out.items(): save_json(rows, D / f"{key}__{a.name}.json")
    save_json(meta2, D / f"meta_test__{a.name}.json")
    base = np.mean([mte[i]["ex_vul"] == mte[i]["vul"] for i in vi + ci])
    print(f"\n[variant] wrote {len(out)} prompt files + meta_test__{a.name}.json to {D}")
    print(f"[variant] neighbour-label agreement with the truth on the gate set:  MiniLM top-1 (main study) {100*base:.1f} %   |   {a.name} top-1 {100*np.mean(top1_agree):.1f} %   |   {a.name} k={a.k} majority vote {100*np.mean(vote_agree):.1f} %   (50 % = chance)")
    print(f"[variant] mean top-1 cosine similarity {np.mean(sims):.3f}.  Send me these two lines.")
    print("[variant] example retrieved prompt (first 900 chars):\n", out["gate_retrieved"][0]["input"][:900])

if __name__ == "__main__": main()
