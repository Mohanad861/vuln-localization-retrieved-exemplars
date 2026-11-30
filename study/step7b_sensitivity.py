"""STEP 7b (revision) - stricter-filter / stratified sensitivity of the retrieval contrasts from the results bundle only (no GPU needed).
   python step7b_sensitivity.py --bundle <results_bundle folder> [--project-csv bigvul_cve_project.csv]
Needs <bundle>/data/meta_test.json, meta_train.json and <bundle>/results/per_sample.csv.  Writes <bundle>/results/sensitivity.json and sensitivity.md.
Every row is the seed-averaged, function-paired difference in exact match (percentage points) with a 95% CVE-cluster bootstrap interval (B=10000, seed 20261004).
Rows are EXPLORATORY and not corrected for multiplicity."""
import argparse, csv, json
import numpy as np
from collections import defaultdict, Counter
ap = argparse.ArgumentParser(); ap.add_argument("--bundle", required=True); ap.add_argument("--project-csv", default=""); A = ap.parse_args()
from pathlib import Path
B = Path(A.bundle); M = json.load(open(B / "data/meta_test.json")); MT = json.load(open(B / "data/meta_train.json")); trid = {m["id"]: m for m in MT}
pos = [i for i, m in enumerate(M) if m["vul"]]; Mp = [M[i] for i in pos]
EX = defaultdict(dict)
for r in csv.DictReader(open(B / "results/per_sample.csv")): EX[r["run"]][int(r["test_row"])] = float(r["exact"]) if r["exact"] != "" else 0.0
conds = defaultdict(list)
for r in EX: conds[r.rsplit("_s", 1)[0]].append(r)
E = {c: np.mean([[EX[r][i] for i in pos] for r in sorted(rs)], axis=0) for c, rs in conds.items()}
cl = {}; cpos = np.array([cl.setdefault(m["cve"] or f"__b{k}", len(cl)) for k, m in enumerate(Mp)]); N = len(cl)
rng = np.random.default_rng(20261004); SW = rng.multinomial(N, np.ones(N) / N, size=10000).astype(np.float32)[:, cpos]
def diff(a, b, mk=None):
    x = E[a] - E[b]; m = np.ones(len(x), bool) if mk is None else mk; w = SW * m[None, :]; den = w.sum(1); ok = den > 0; bt = (w @ x)[ok] / den[ok]
    return dict(n=int(m.sum()), est=float(x[m].mean() * 100), lo=float(np.percentile(bt, 2.5) * 100), hi=float(np.percentile(bt, 97.5) * 100))
sim = np.array([m["ex_sim"] for m in Mp]); evul = np.array([m["ex_vul"] for m in Mp], bool); blank = np.array([not m["cve"] for m in Mp])
UNK = dict(cve="?", cwe="", vul=False, gold_text=[])
cwe_same = np.array([bool(m["cwe"]) and bool(trid.get(m["ex_id"], UNK)["cwe"]) and m["cwe"] == trid[m["ex_id"]]["cwe"] for m in Mp])
share = np.array([len(set(" ".join(g.split()) for g in m["gold_text"]) & set(" ".join(g.split()) for g in trid.get(m["ex_id"], UNK)["gold_text"])) > 0 for m in Mp])
strata = {"all vulnerable": np.ones(len(Mp), bool)}
for t in (0.95, 0.90, 0.85, 0.80, 0.75, 0.70): strata[f"exemplar similarity < {t}"] = sim < t
strata.update({"blank CVE only": blank, "CVE-bearing only": ~blank, "exemplar vulnerable": evul, "exemplar clean": ~evul, "exemplar of the same CWE": cwe_same, "exemplar shares >=1 gold line": share})
cf = B / "results/revision/clone_type12_test_ids.csv"
if cf.exists():   # written by step7; test_row indexes meta_test.json
    cl_rows = {int(r["test_row"]) for r in csv.DictReader(open(cf))}; isclone = np.array([i in cl_rows for i in pos]); strata["excluding type-1/2 clones of training"] = ~isclone; strata["type-1/2 clones only"] = isclone
yr = np.array([int(m["cve"].split("-")[1]) if m["cve"] else -1 for m in Mp])
strata.update({"CVE year <= 2014": (yr > 0) & (yr <= 2014), "CVE year 2015-2016": (yr >= 2015) & (yr <= 2016), "CVE year >= 2017": yr >= 2017})
if A.project_csv:
    proj = {r["CVE ID"]: r["project"] for r in csv.DictReader(open(A.project_csv, encoding="utf-8"))}; tp = [proj.get(m["cve"]) for m in Mp]; trp = {proj.get(m["cve"]) for m in MT if m["cve"]}
    strata.update({"project Chrome": np.array([p == "Chrome" for p in tp]), "all other projects": np.array([p != "Chrome" for p in tp]), "project absent from training": np.array([p is not None and p not in trp for p in tp])})
out = {}; L = ["| Subset | n | retrieved - null | retrieved - random | unannotated - null |", "|---|---|---|---|---|"]
for name, mk in strata.items():
    if mk.sum() < 20: continue
    r = {k: diff(*k.split("-"), mk) for k in ("retrieved-null", "retrieved-random", "unannotated-null")}; out[name] = r
    f = lambda d: f"{d['est']:+.2f} [{d['lo']:+.2f}, {d['hi']:+.2f}]"
    L.append(f"| {name} | {int(mk.sum())} | {f(r['retrieved-null'])} | {f(r['retrieved-random'])} | {f(r['unannotated-null'])} |")
json.dump(out, open(B / "results/sensitivity.json", "w"), indent=1); open(B / "results/sensitivity.md", "w").write("\n".join(L) + "\n"); print("\n".join(L))
