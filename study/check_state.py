"""Prints exactly what is real/missing and when each result file was last written. Run in PyCharm, then paste the whole output to Claude."""
import json, time, sys
import config as C
import step2_run_experiments as S2
print("WORK_DIR:", C.WORK_DIR)
print("python  :", sys.executable)
ok = bad = 0
for r in S2.plan():
    p = S2.paths(r); pf = p["pred"] / "generated_predictions.jsonl"; mk = p["pred"] / "REAL_PREDICTION.ok"
    rt = None
    try: rt = json.load(open(p["pred"] / "all_results.json")).get("predict_runtime")
    except Exception: pass
    state = "REAL" if (pf.exists() and mk.exists() and rt != 1000.0) else ("SYNTHETIC/OLD (no marker)" if pf.exists() else "missing")
    ok += state == "REAL"; bad += state != "REAL"
    print(f"  {r['id']:22s} {state:26s} runtime={rt}")
print(f"\nreal: {ok}   not real: {bad}")
for f in (C.RESULTS_DIR / "RESULTS_SUMMARY.md", C.RESULTS_DIR / "summary.json", C.WORK_DIR / "results_bundle.zip"):
    print(f"{f}: " + (time.ctime(f.stat().st_mtime) if f.exists() else "NOT FOUND"))
