"""SELF-TEST (no GPU needed): writes SYNTHETIC predictions for every planned run, then you run step3_analyze.py on them to verify the
analysis code and your Python packages.  NEVER use these synthetic numbers in the article.  Usage: STUDY_WORK_DIR=<tmp> python selftest.py
(after step1).  Delete the work dir afterwards."""
import numpy as np, json
import os, sys
if not os.environ.get("STUDY_WORK_DIR"): sys.exit("STOP: selftest.py writes SYNTHETIC predictions. Set STUDY_WORK_DIR to a throw-away folder first (never your real study folder).")
import config as C
from common import *
import step2_run_experiments as S2
ACC = dict(null=.70, retrieved=.72, random=.66, unannotated=.70, comments=.69, neutral=.60, linenum=.55, vulonly_retrieved=.74, untuned_null=.10)
for r in S2.plan():
    rng = np.random.default_rng(abs(hash(r["id"])) % 2**32 if False else sum(map(ord, r["id"])))
    ds = load_json(C.DATA_DIR / f"{r['test']}.json"); p = S2.paths(r)["pred"]; p.mkdir(parents=True, exist_ok=True); rows = []
    for d in ds:
        out = d["output"]; code = d["input"].split(QMARK, 1)[1].split("\n")
        if out.startswith(HEADER):
            if rng.random() < ACC[r["cond"]]: pr = out
            else:
                k = rng.random(); gl = out.split("\n")[1:]
                pr = HEALTHY if k < .3 else (HEADER + "\n" + "\n".join(gl + [code[min(len(code) - 1, 3)]])) if k < .65 else (HEADER + "\n" + "\n".join(gl[:-1] or ["x = 1;"]))
        else: pr = out if rng.random() < .96 else HEADER + "\n" + code[min(len(code) - 1, 2)]
        rows.append(dict(prompt=SYSTEM + d["input"], label=d["output"], predict=pr))
    with open(p / "generated_predictions.jsonl", "w", encoding="utf-8") as f:
        for x in rows: f.write(json.dumps(x) + "\n")
    json.dump({"predict_runtime": 1000.0}, open(p / "all_results.json", "w"))
for r in S2.plan(): ((S2.paths(r)["pred"]) / "SYNTHETIC_DO_NOT_USE.txt").write_text("synthetic self-test output")
print("synthetic predictions written (in", C.WORK_DIR, ")")
