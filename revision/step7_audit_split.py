"""STEP 7 (revision) - dataset audit AFTER the final prompt transformations.   python step7_audit_split.py [--project-csv bigvul_cve_project.csv]
Reads the FINAL train/test prompt files written by step1 (train_base_null.json, test_base_null.json, test_base_retrieved.json) and checks, for each of the
four query representations used in the study (original, comments stripped, identifiers neutralised, line-numbered):
  1. exact cross-split duplicates (whitespace-insensitive; and after comment stripping + identifier neutralisation = type-1/type-2 clones),
  2. semantic near-duplicates (MiniLM cosine of the query code, top-1 train neighbour) with counts at 0.90/0.95/0.99, AND a lexical check (Jaccard of token 4-gram sets) for the pairs found,
  3. function-name overlap between test and train (a proxy for fix-related / repeated functions across CVEs),
  4. project overlap (if bigvul_cve_project.csv is given) and the share of blank-CVE functions,
  5. an auditable listing of the high-similarity retrieved exemplars (>=0.90) and of the 'leak' queries (every gold line lies in the retrieved exemplar window).
Outputs: <RESULTS_DIR>/revision/audit_split.json and CSV listings."""
import argparse, csv, hashlib, re, json
import numpy as np
from collections import Counter, defaultdict
import config as C
from common import *
from revision_defs import split_prompt
ap = argparse.ArgumentParser(); ap.add_argument("--project-csv", default=""); A = ap.parse_args()
OUT = C.RESULTS_DIR / "revision"; OUT.mkdir(parents=True, exist_ok=True)
tr = load_json(C.DATA_DIR / "train_base_null.json"); te = load_json(C.DATA_DIR / "test_base_null.json"); ter = load_json(C.DATA_DIR / "test_base_retrieved.json")
mt = load_json(C.DATA_DIR / "meta_test.json"); mtr = load_json(C.DATA_DIR / "meta_train.json")
code = lambda r: split_prompt(r["input"])[1]
TR = [code(r) for r in tr]; TE = [code(r) for r in te]
def rep(c, kind):
    if kind == "original": return c
    if kind == "comments": return "\n".join(comment_strip_lines(c))
    if kind == "neutral": return "\n".join(neutralize_lines(c))
    if kind == "linenum": return "\n".join(linenum_lines(c.split("\n")))
    if kind == "clone": return "\n".join(neutralize_lines("\n".join(comment_strip_lines(c))))
canon = lambda s: " ".join(s.split())
def toks(s): return re.findall(r"[A-Za-z_]\w*|\d+|[^\sA-Za-z_\d]", s)
def shingles(s, n=4): t = toks(s); return {tuple(t[i:i + n]) for i in range(max(1, len(t) - n + 1))}
def jacc(a, b): return len(a & b) / len(a | b) if a | b else 0.0
try:
    from sentence_transformers import SentenceTransformer
    emb = SentenceTransformer(C.ST_MODEL); enc = lambda L: emb.encode([x[:2000] for x in L], batch_size=64, normalize_embeddings=True, show_progress_bar=False); EMB = C.ST_MODEL
except Exception as e:
    from sklearn.feature_extraction.text import TfidfVectorizer
    EMB = "tfidf (sentence-transformers unavailable: %s)" % e; vec = TfidfVectorizer(token_pattern=r"[A-Za-z_]\w+").fit(TR + TE); enc = lambda L: vec.transform(L).toarray()
report = dict(embedder=EMB, n_train=len(TR), n_test=len(TE), representations={}); listing = []
for kind in ("original", "comments", "neutral", "linenum"):
    A_, B_ = [rep(c, kind) for c in TR], [rep(c, kind) for c in TE]
    h = lambda s: hashlib.sha256(canon(s).encode()).hexdigest()
    trh = defaultdict(list)
    for i, s in enumerate(A_): trh[h(s)].append(i)
    exact = [(j, trh[h(s)]) for j, s in enumerate(B_) if h(s) in trh]
    clone_tr = defaultdict(list)
    for i, c in enumerate(TR): clone_tr[h(rep(c, "clone"))].append(i)
    clones = [(j, clone_tr[h(rep(c, "clone"))]) for j, c in enumerate(TE) if h(rep(c, "clone")) in clone_tr]
    ET, EE = enc(A_), enc(B_); S = EE @ ET.T; top = S.argmax(1); sim = S.max(1)
    lex = np.array([jacc(shingles(B_[j]), shingles(A_[top[j]])) for j in range(len(B_))])
    rr = dict(exact_duplicates=len(exact), clone_type12_duplicates=len(clones),
              top1_cosine_quantiles=dict(zip(["p5", "p25", "p50", "p75", "p95"], np.percentile(sim, [5, 25, 50, 75, 95]).round(4).tolist())),
              ge_0_90=int((sim >= .90).sum()), ge_0_95=int((sim >= .95).sum()), ge_0_99=int((sim >= .99).sum()),
              pairs_ge_0_90_with_token4gram_jaccard_ge_0_8=int(((sim >= .90) & (lex >= .8)).sum()), pairs_ge_0_90_with_jaccard_lt_0_5=int(((sim >= .90) & (lex < .5)).sum()),
              vulnerable_test_with_cosine_ge_0_90=int(sum(1 for j in range(len(B_)) if sim[j] >= .9 and mt[j]["vul"])))
    report["representations"][kind] = rr
    if kind == "original":
        with open(OUT / "clone_type12_test_ids.csv", "w", newline="") as f:
            w = csv.writer(f); w.writerow(["test_row", "test_id", "vul", "n_train_clones"]); [w.writerow([j, mt[j]["id"], int(mt[j]["vul"]), len(t)]) for j, t in clones]
    for j in np.where(sim >= .90)[0]: listing.append(dict(representation=kind, test_id=mt[j]["id"], test_vul=int(mt[j]["vul"]), test_cve=mt[j]["cve"] or "(blank)", train_id=mtr[top[j]]["id"], train_vul=int(mtr[top[j]]["vul"]),
                                                          train_cve=mtr[top[j]]["cve"] or "(blank)", cosine=round(float(sim[j]), 4), token4gram_jaccard=round(float(lex[j]), 3), same_label=int(mt[j]["vul"] == mtr[top[j]]["vul"])))
    print(kind, rr)
# function-name overlap
def fname(c):
    m = re.search(r"([A-Za-z_~][\w:~]*)\s*\(", " ".join(c.split("\n")[:6])); return m.group(1) if m else None
trn = defaultdict(set)
for i, c in enumerate(TR):
    n = fname(c)
    if n: trn[n].add(mtr[i]["cve"] or f"blank{i}")
over = [(j, fname(c)) for j, c in enumerate(TE) if fname(c) in trn and fname(c) not in ("main", "if", "while", "for", "switch")]
report["function_name_overlap"] = dict(test_functions_whose_name_occurs_in_train=len(over), of=len(TE), vulnerable=int(sum(mt[j]["vul"] for j, _ in over)))
with open(OUT / "function_name_overlap.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["test_id", "vul", "function_name", "n_train_cves_with_same_name"]); [w.writerow([mt[j]["id"], int(mt[j]["vul"]), n, len(trn[n])]) for j, n in over]
# blank CVE and project
trid_ = {x["id"]: x for x in mtr}
report["blank_cve"] = dict(train=int(sum(not m["cve"] for m in mtr)), train_n=len(mtr), test=int(sum(not m["cve"] for m in mt)), test_vulnerable=int(sum(not m["cve"] and m["vul"] for m in mt)),
                           test_blank_retrieving_blank_train_exemplar=int(sum(1 for m in mt if not m["cve"] and not trid_.get(m["ex_id"], {"cve": "?"})["cve"])))
if A.project_csv:
    proj = {r["CVE ID"]: r["project"] for r in csv.DictReader(open(A.project_csv, encoding="utf-8"))}
    trp = Counter(proj.get(m["cve"]) for m in mtr if m["cve"]); tep = Counter(proj.get(m["cve"]) for m in mt if m["cve"] and m["vul"])
    report["projects"] = dict(test_vulnerable_by_project=tep.most_common(10), train_by_project=trp.most_common(10), test_vulnerable_projects_absent_from_train=int(sum(n for p, n in tep.items() if p not in trp)))
# retrieved exemplars >= 0.90 and leak queries (final retrieved prompts)
hi = [dict(test_id=m["id"], vul=int(m["vul"]), exemplar_id=m["ex_id"], similarity=round(m["ex_sim"], 4), exemplar_vul=int(m["ex_vul"]), test_cve=m["cve"] or "(blank)") for m in mt if m["ex_sim"] >= .90]
leak = []
for r, m in zip(ter, mt):
    if not m["vul"]: continue
    ctx = {norm(l) for l in split_prompt(r["input"])[0].split("\n") if l.strip()}; G = [norm(l) for l in r["output"][len(HEADER):].lstrip("\n").split("\n") if l.strip()]
    if G and all(g in ctx for g in G): leak.append(dict(test_id=m["id"], exemplar_id=m["ex_id"], similarity=round(m["ex_sim"], 4), n_gold=len(G), exemplar_vul=int(m["ex_vul"])))
report["retrieved_exemplar_ge_0_90"] = len(hi); report["leak_queries"] = len(leak)
for name, rows in (("cross_split_pairs_ge_0_90", listing), ("retrieved_exemplars_ge_0_90", hi), ("leak_queries", leak)):
    if rows:
        with open(OUT / f"{name}.csv", "w", newline="") as f: w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
json.dump(report, open(OUT / "audit_split.json", "w"), indent=1); print(json.dumps(report, indent=1)[:2500])
