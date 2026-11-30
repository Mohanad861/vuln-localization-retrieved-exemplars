"""Writes PROVENANCE.json: SHA-256 of every input dataset, adapter file, prediction file, config and script, plus run status and hardware, so that every number in the paper
can be traced to a genuine inference run.  python make_manifest.py [--out PROVENANCE.json]"""
import argparse, hashlib, json, platform, time
from pathlib import Path
import config as C
ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(C.WORK_DIR / "PROVENANCE.json")); A = ap.parse_args()
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()
groups = {"data": [C.DATA_DIR / n for n in sorted(x.name for x in C.DATA_DIR.glob("*.json"))], "configs": sorted(C.CFG_DIR.glob("*.yaml")),
          "scripts": sorted(Path(__file__).parent.glob("*.py")), "results": sorted(C.RESULTS_DIR.glob("*.csv")) + sorted(C.RESULTS_DIR.glob("*.json")) + sorted(C.RESULTS_DIR.glob("*.md"))}
runs = {}
for d in sorted(C.RUNS_DIR.iterdir()) if C.RUNS_DIR.exists() else []:
    if not d.is_dir(): continue
    e = {}
    for rel in ("adapter/adapter_model.safetensors", "adapter/adapter_config.json", "adapter/trainer_log.jsonl", "pred/generated_predictions.jsonl", "pred/all_results.json", "pred_compact.jsonl"):
        if (d / rel).exists(): e[rel] = dict(sha256=sha(d / rel), bytes=(d / rel).stat().st_size)
    runs[d.name] = e
out = dict(created=time.strftime("%Y-%m-%d %H:%M:%S"), platform=platform.platform(), python=platform.python_version(), files={k: {p.name: sha(p) for p in v if p.exists()} for k, v in groups.items()},
           runs=runs, status={n: json.load(open(C.RUNS_DIR / n)) for n in ("status.json", "status_revision.json") if (C.RUNS_DIR / n).exists()})
json.dump(out, open(A.out, "w"), indent=1); print("written", A.out, "|", sum(len(v) for v in runs.values()), "run files hashed")
