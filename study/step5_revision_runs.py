"""STEP 5 (revision) - build the intervention test sets and run INFERENCE-ONLY experiments on the already trained adapters.
  python step5_revision_runs.py --build               # only write the new test sets + dataset_info entries (seconds)
  python step5_revision_runs.py --dry-run             # print the plan
  python step5_revision_runs.py                       # tier 1 (about 21 predictions, roughly 13-15 h on the RTX 3080 Ti laptop GPU)
  python step5_revision_runs.py --tier 2              # additionally random/unannotated interventions + null-adapter cells (+12 predictions, about 8 h)
  python step5_revision_runs.py --only x_iv_oracle__retrieved_s11
  python step5_revision_runs.py --heavy vulonly_null  # OPTIONAL TRAINING (3 runs, roughly 8-10 h each): vulnerable-only training WITHOUT exemplar
  python step5_revision_runs.py --heavy seeds         # OPTIONAL TRAINING (6 runs): seeds 44 and 55 for null/retrieved/random (prospective-margin replication)
Resumable. Never edits existing data, adapters or predictions. All new files are prefixed x_ / test_iv_."""
import argparse, json, os, sys, time, shutil
import config as C
from common import *
import step2_run_experiments as S2
from revision_defs import *

def log(*a): print("[step5]", *a, flush=True)
STATUS = C.RUNS_DIR / "status_revision.json"

def build_datasets():
    info_f = C.DATA_DIR / "dataset_info.json"; info = load_json(info_f)
    bak = C.DATA_DIR / "dataset_info.before_revision.json"
    if not bak.exists(): shutil.copy(info_f, bak)
    base = load_json(C.DATA_DIR / "test_base_retrieved.json"); report = {}
    for name, fn in BUILDERS.items():
        rows = []; changed = 0
        for r in base:
            new = fn(r); changed += int(new != r["input"]); rows.append({**r, "input": new})
        key = f"test_{name}"; save_json(rows, C.DATA_DIR / f"{key}.json")
        info[key] = dict(file_name=f"{key}.json", columns=dict(prompt="input", response="output", system="instruction"))
        report[name] = dict(n=len(rows), prompts_changed_vs_retrieved=changed)
    save_json(info, info_f, indent=1); save_json(report, C.DATA_DIR / "revision_datasets_report.json", indent=1); log("built", report)
    # sanity: the query code part is untouched, and the retrieved row count matches
    for name in BUILDERS:
        rows = load_json(C.DATA_DIR / f"test_{name}.json")
        assert all(split_prompt(a["input"])[1] == split_prompt(b["input"])[1] for a, b in zip(rows, base)), "query code altered"
    log("sanity checks passed")

def pred_cfg(r):
    p = C.RUNS_DIR / r["id"]; cfg = C.CFG_DIR / f"{r['id']}_predict.yaml"
    d = dict(model_name_or_path=C.MODEL, template=C.TEMPLATE, dataset_dir=S2.P(C.DATA_DIR), cutoff_len=C.CUTOFF_LEN, trust_remote_code=True, preprocessing_num_workers=8 if os.name != "nt" else 16,
             report_to="none", bf16=True, flash_attn="auto", seed=r["seed"], overwrite_cache=True, stage="sft", do_predict=True, predict_with_generate=True, eval_dataset=r["test"], max_samples=100000,
             per_device_eval_batch_size=C.EVAL_BS, do_sample=False, max_new_tokens=C.MAX_NEW_TOKENS, overwrite_output_dir=True, output_dir=S2.P(p / "pred"))
    if r["adapter_run"]: d.update(finetuning_type="lora", adapter_name_or_path=S2.P(C.RUNS_DIR / r["adapter_run"] / "adapter"))
    S2.yaml_dump(d, cfg); return cfg, p

def heavy_plan(kind):
    runs = []
    if kind == "vulonly_null":
        src = load_json(C.DATA_DIR / "train_base_null.json"); rows = [x for x in src if x.get("vul")]
        save_json(rows, C.DATA_DIR / "train_base_null_posonly.json")
        info = load_json(C.DATA_DIR / "dataset_info.json"); info["train_base_null_posonly"] = dict(file_name="train_base_null_posonly.json", columns=dict(prompt="input", response="output", system="instruction")); save_json(info, C.DATA_DIR / "dataset_info.json", indent=1)
        for s in C.SEEDS: runs.append(dict(id=f"vulonly_null_s{s}", cond="vulonly_null", seed=s, strategy="base", train="train_base_null_posonly", test="test_base_null", adapter=True))
    elif kind == "seeds":
        for s in (44, 55):
            for cond, key in (("null", "base_null"), ("retrieved", "base_retrieved"), ("random", "base_random")):
                runs.append(dict(id=f"{cond}_s{s}", cond=cond, seed=s, strategy="base", train=f"train_{key}", test=f"test_{key}", adapter=True))
    return runs

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--build", action="store_true"); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--tier", type=int, default=1)
    ap.add_argument("--only", default=""); ap.add_argument("--heavy", default=""); ap.add_argument("--force", action="store_true"); a = ap.parse_args()
    for d in (C.CFG_DIR, C.LOG_DIR, C.RUNS_DIR): d.mkdir(parents=True, exist_ok=True)
    build_datasets()
    if a.build: return
    if not a.dry_run: S2.preflight()
    status = load_json(STATUS) if STATUS.exists() else {}
    if a.heavy:
        for r in heavy_plan(a.heavy):
            S2.write_cfgs(r)
            if a.dry_run: log("would train+predict", r["id"]); continue
            p = S2.paths(r); t0 = time.time()
            if not (p["adapter"] / "adapter_model.safetensors").exists(): S2.run_lf(p["tcfg"], C.LOG_DIR / f"{r['id']}_train.log")
            tr = round(time.time() - t0); t1 = time.time()
            if not (p["pred"] / "generated_predictions.jsonl").exists(): S2.run_lf(p["pcfg"], C.LOG_DIR / f"{r['id']}_predict.log")
            status[r["id"]] = dict(done=True, train_sec=tr, predict_sec=round(time.time() - t1), audit=S2.prompt_audit(r)); save_json(status, STATUS, indent=1); log("FINISHED", r["id"])
        return
    sel = set(a.only.split(",")) if a.only else None
    plan = revision_plan(a.tier); log(len(plan), "inference runs planned (tier", a.tier, ")")
    for r in plan:
        cfg, p = pred_cfg(r)
        if sel and r["id"] not in sel: continue
        if a.dry_run: log("would run", r["id"], "| adapter:", r["adapter_run"], "| test:", r["test"]); continue
        if r["adapter_run"] and not (C.RUNS_DIR / r["adapter_run"] / "adapter" / "adapter_model.safetensors").exists(): sys.exit(f"missing adapter for {r['id']}: {r['adapter_run']}")
        if status.get(r["id"], {}).get("done") and not a.force: continue
        t0 = time.time()
        if a.force or not (p / "pred" / "generated_predictions.jsonl").exists(): S2.run_lf(cfg, C.LOG_DIR / f"{r['id']}_predict.log")
        info = S2.prompt_audit(dict(id=r["id"], test=r["test"]))
        status[r["id"]] = dict(done=True, predict_sec=round(time.time() - t0), audit=info, adapter_run=r["adapter_run"], test=r["test"]); save_json(status, STATUS, indent=1); log("FINISHED", r["id"], status[r["id"]])
    log("done")
if __name__ == "__main__": main()
