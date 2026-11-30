"""STEP 2 - train + predict every run with LLaMA-Factory, resumable, with an automatic PROMPT AUDIT after each prediction.
Usage:
  python step2_run_experiments.py --dry-run          # print the plan, write YAML files, run nothing
  python step2_run_experiments.py                    # run everything (skips finished runs)
  python step2_run_experiments.py --only null_s11    # run selected run ids (comma separated)
  python step2_run_experiments.py --force            # redo even if outputs exist
"""
import argparse, subprocess, time, sys, json, os
import config as C
from common import *

def log(*a): print("[step2]", *a, flush=True)
def yaml_dump(d, path):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for k, v in d.items(): f.write(f"{k}: {str(v).lower() if isinstance(v, bool) else v}\n")
def P(p): return str(p).replace("\\", "/")

def plan():
    runs = []
    for cond, (st, cx) in C.CONDITIONS.items():
        key = f"{st}_{cx}"
        for s in C.SEEDS: runs.append(dict(id=f"{cond}_s{s}", cond=cond, seed=s, strategy=st, train=f"train_{key}", test=f"test_{key}", adapter=True))
    for cond in C.EXTRA_RUNS:
        for s in C.SEEDS: runs.append(dict(id=f"{cond}_s{s}", cond=cond, seed=s, strategy="base", train="train_base_retrieved_posonly", test="test_base_retrieved", adapter=True))
    runs.append(dict(id=C.UNTUNED, cond=C.UNTUNED, seed=C.SEEDS[0], strategy="base", train=None, test="test_base_null", adapter=False))
    return runs

def paths(r):
    base = C.RUNS_DIR / r["id"]; return dict(adapter=base / "adapter", pred=base / "pred", tcfg=C.CFG_DIR / f"{r['id']}_train.yaml", pcfg=C.CFG_DIR / f"{r['id']}_predict.yaml")

def write_cfgs(r):
    p = paths(r); common = dict(model_name_or_path=C.MODEL, template=C.TEMPLATE, dataset_dir=P(C.DATA_DIR), cutoff_len=C.CUTOFF_LEN, trust_remote_code=True,
                                 preprocessing_num_workers=8 if os.name != "nt" else 16, report_to="none", bf16=True, flash_attn="auto", seed=r["seed"], overwrite_cache=True)
    if r["adapter"]:
        yaml_dump({**common, "stage": "sft", "do_train": True, "finetuning_type": "lora", "lora_rank": C.LORA_RANK, "lora_alpha": C.LORA_ALPHA, "lora_dropout": 0, "lora_target": "all",
                   "dataset": r["train"], "max_samples": 100000, "learning_rate": C.LR, "num_train_epochs": C.EPOCHS, "lr_scheduler_type": "cosine", "warmup_steps": 0, "max_grad_norm": 1.0,
                   "optim": "adamw_torch", "per_device_train_batch_size": C.TRAIN_BS, "gradient_accumulation_steps": C.GRAD_ACC, "packing": False, "logging_steps": 5, "save_steps": 100000,
                   "plot_loss": True, "overwrite_output_dir": True, "output_dir": P(p["adapter"]), "ddp_timeout": 180000000, "include_num_input_tokens_seen": True}, p["tcfg"])
    pr = {**common, "stage": "sft", "do_predict": True, "predict_with_generate": True, "eval_dataset": r["test"], "max_samples": 100000, "per_device_eval_batch_size": C.EVAL_BS,
          "do_sample": False, "max_new_tokens": C.MAX_NEW_TOKENS, "overwrite_output_dir": True, "output_dir": P(p["pred"])}
    if r["adapter"]: pr.update(finetuning_type="lora", adapter_name_or_path=P(p["adapter"]))
    yaml_dump(pr, p["pcfg"])

def lf_env():
    env = dict(os.environ); src = C.LLAMAFACTORY_DIR / "src"
    if src.exists(): env["PYTHONPATH"] = str(src) + os.pathsep + env.get("PYTHONPATH", "")   # repo uses src/ layout
    env["PYTHONIOENCODING"] = "utf-8"; env["PYTHONUTF8"] = "1"
    return env

def preflight():
    """Fail early, with a readable message, if the interpreter cannot run LLaMA-Factory."""
    code = ("import torch, transformers, peft, trl, datasets;"
            "print('torch', torch.__version__, '| cuda', torch.cuda.is_available(), '| bf16', torch.cuda.is_available() and torch.cuda.is_bf16_supported());"
            "print('gpu', torch.cuda.get_device_name(0) if torch.cuda.is_available() else None);"
            "import llamafactory; print('llamafactory', getattr(llamafactory,'__version__','ok'), llamafactory.__file__)")
    pr = subprocess.run([C.LF_PY, "-c", code], cwd=str(C.LLAMAFACTORY_DIR), env=lf_env(), capture_output=True, text=True, encoding="utf-8", errors="replace")
    print(pr.stdout, pr.stderr[-1500:], flush=True)
    if pr.returncode != 0:
        sys.exit("\n[step2] PREFLIGHT FAILED: this Python environment cannot import torch/transformers/peft/trl/llamafactory.\n"
                 f"  Interpreter used for LLaMA-Factory: {C.LF_PY}\n"
                 "  EASIEST FIX: run find_llamafactory_python.py, then paste the python.exe it finds into LF_PYTHON in config.py.\n"
                 "  Fix: in PyCharm choose the interpreter/conda env where LLaMA-Factory already trained your model, OR install into this one:\n"
                 f"    cd /d {C.LLAMAFACTORY_DIR} && pip install -e \".[torch,metrics]\"   (and a CUDA build of torch from pytorch.org)\n")
    if "cuda True" not in pr.stdout: sys.exit("[step2] PREFLIGHT FAILED: torch cannot see the GPU (CPU-only torch installed). Install the CUDA build of torch.")
    tpl = C.LLAMAFACTORY_DIR / "src" / "llamafactory" / "data" / "template.py"
    if tpl.exists() and C.TEMPLATE not in tpl.read_text(encoding="utf-8", errors="ignore"):
        sys.exit(f"[step2] PREFLIGHT FAILED: template '{C.TEMPLATE}' is not registered in {tpl}. Use the same LLaMA-Factory copy you used for the original paper, or set TEMPLATE to 'qwen'.")

def run_lf(cfg, logfile):
    cmd = C.LF_COMMAND + ["train", P(cfg)]; log("RUN", " ".join(cmd))
    with open(logfile, "w", encoding="utf-8") as lf:
        pr = subprocess.run(cmd, cwd=str(C.LLAMAFACTORY_DIR), env=lf_env(), stdout=lf, stderr=subprocess.STDOUT)
    if pr.returncode != 0:
        tail = "".join(open(logfile, encoding="utf-8", errors="replace").readlines()[-40:])
        raise RuntimeError(f"LLaMA-Factory failed (exit {pr.returncode}). Last lines of {logfile}:\n{'-'*60}\n{tail}\n{'-'*60}")

def prompt_audit(r):
    """The evaluation prompts must be exactly the intended test dataset (this catches wrong dataset mapping / format mismatch)."""
    pred = load_jsonl(paths(r)["pred"] / "generated_predictions.jsonl"); ds = load_json(C.DATA_DIR / f"{r['test']}.json")
    if len(pred) != len(ds): raise RuntimeError(f"AUDIT FAIL {r['id']}: {len(pred)} predictions vs {len(ds)} dataset rows")
    bad_in = sum(1 for p, d in zip(pred, ds) if d["input"].strip() not in p["prompt"])
    bad_lab = sum(1 for p, d in zip(pred, ds) if norm(p["label"].replace("<|im_end|>", "")) != norm(d["output"]))
    bad_sys = sum(1 for p in pred if SYSTEM[:60] not in p["prompt"])
    info = dict(n=len(ds), prompt_mismatch=bad_in, label_mismatch=bad_lab, system_instruction_missing=bad_sys)
    if bad_sys > 0: raise RuntimeError(f"AUDIT FAIL {r['id']}: the system instruction is not in the prompts -> check dataset_info.json column mapping / template ({info})")
    if bad_in > 0 or bad_lab > 0.01 * len(ds): raise RuntimeError(f"AUDIT FAIL {r['id']}: {info}")
    return info

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry-run", action="store_true"); ap.add_argument("--only", default=""); ap.add_argument("--force", action="store_true"); a = ap.parse_args()
    for d in (C.CFG_DIR, C.LOG_DIR, C.RUNS_DIR): d.mkdir(parents=True, exist_ok=True)
    if not (C.DATA_DIR / "dataset_info.json").exists(): sys.exit("Run step1_build_data.py first.")
    if not a.dry_run: preflight()
    lockf = C.DATA_DIR / "DATA_LOCK.json"; data_hash = load_json(lockf)["sha256"] if lockf.exists() else "nolock"
    runs = plan(); sel = set(a.only.split(",")) if a.only else None
    status_f = C.RUNS_DIR / "status.json"; status = json.load(open(status_f)) if status_f.exists() else {}
    log(f"{len(runs)} runs planned:", [r["id"] for r in runs])
    for r in runs:
        write_cfgs(r)
        if sel and r["id"] not in sel: continue
        p = paths(r)
        if a.dry_run: log("would run", r["id"], "| train:", r["train"], "| test:", r["test"]); continue
        t0 = time.time(); st = status.get(r["id"], {})
        if st.get("done") and st.get("data_hash", data_hash) != data_hash and not a.force:
            sys.exit(f"[step2] STOP: run {r['id']} was produced with different data (data_hash mismatch). Restore the original data folder or rerun with --force.")
        if r["adapter"] and (a.force or not (p["adapter"] / "adapter_model.safetensors").exists()):
            run_lf(p["tcfg"], C.LOG_DIR / f"{r['id']}_train.log"); st["train_sec"] = round(time.time() - t0)
        if a.force or not (p["pred"] / "generated_predictions.jsonl").exists():
            t1 = time.time(); run_lf(p["pcfg"], C.LOG_DIR / f"{r['id']}_predict.log"); st["predict_sec"] = round(time.time() - t1)
        st["audit"] = prompt_audit(r); st["done"] = True; st["data_hash"] = data_hash; status[r["id"]] = st
        json.dump(status, open(status_f, "w"), indent=1); log("FINISHED", r["id"], st)
    log("all requested runs finished")
if __name__ == "__main__": main()
