"""STEP 4 - collect everything that must be sent back (small files only) + record the hardware for the article.
Usage: python step4_package.py [--with-predictions]   ->  <WORK_DIR>/results_bundle.zip"""
import sys, json, zipfile, platform, os, importlib.metadata as md
import config as C
def ver(p):
    try: return md.version(p)
    except Exception: return None
def hardware():
    h = dict(platform=platform.platform(), python=sys.version.split()[0], cpu=platform.processor(), packages={p: ver(p) for p in ("torch", "transformers", "peft", "llamafactory", "sentence-transformers", "scikit-learn", "numpy", "scipy", "accelerate", "flash-attn")})
    try:
        import psutil; h["ram_gb"] = round(psutil.virtual_memory().total / 2**30, 1)
    except Exception: h["ram_gb"] = None
    try:
        import torch; h["cuda"] = torch.cuda.is_available()
        if h["cuda"]: pr = torch.cuda.get_device_properties(0); h["gpu"] = pr.name; h["gpu_vram_gb"] = round(pr.total_memory / 2**30, 1); h["cuda_version"] = torch.version.cuda
    except Exception as e: h["torch_error"] = repr(e)[:100]
    return h
def main():
    C.RESULTS_DIR.mkdir(parents=True, exist_ok=True); json.dump(hardware(), open(C.RESULTS_DIR / "hardware.json", "w"), indent=1)
    out = C.WORK_DIR / "results_bundle.zip"; n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        def add(p, arc=None):
            nonlocal n
            if p.exists(): z.write(p, arc or p.relative_to(C.WORK_DIR).as_posix()); n += 1
        for p in C.RESULTS_DIR.rglob("*"):
            if p.is_file(): add(p)
        for name in ("data_report.json", "meta_test.json", "meta_train.json", "dataset_info.json"): add(C.DATA_DIR / name)
        add(C.RUNS_DIR / "status.json"); add(C.WORK_DIR.parent / "config.py" if False else __import__("pathlib").Path(__file__).with_name("config.py"), "config_used.py")
        for p in C.CFG_DIR.glob("*.yaml"): add(p)
        for rdir in C.RUNS_DIR.glob("*"):
            if rdir.is_dir():
                for rel in ("pred/all_results.json", "adapter/trainer_log.jsonl", "adapter/train_results.json", "adapter/all_results.json"): add(rdir / rel)
                pf = rdir / "pred/generated_predictions.jsonl"
                if pf.exists():   # compact predictions (no long prompts) so the results can be re-scored independently; ~1 MB per run
                    rows = [json.loads(l) for l in open(pf, encoding="utf-8") if l.strip()]
                    z.writestr(f"runs/{rdir.name}/pred_compact.jsonl", "\n".join(json.dumps(dict(i=i, label=r.get("label"), predict=r.get("predict")), ensure_ascii=False) for i, r in enumerate(rows)))
                    n += 1
                if "--with-predictions" in sys.argv and (rdir / "pred/generated_predictions.jsonl").exists():
                    z.write(rdir / "pred/generated_predictions.jsonl", f"runs/{rdir.name}/pred/generated_predictions.jsonl")
    print(f"[step4] {n} files -> {out}  ({out.stat().st_size/2**20:.1f} MB)")
if __name__ == "__main__": main()
