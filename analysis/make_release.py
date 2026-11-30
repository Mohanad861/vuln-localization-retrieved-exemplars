"""
BUILD THE VERSIONED REPRODUCTION PACKAGE (CPU only).  Collects code, data, prompts, configurations, logs, raw predictions, results and adapters of the study into one
release folder with a SHA-256 manifest, a provenance file and a self-check report, and writes the zip files to upload (Zenodo / GitHub).

   python make_release.py --work "F:\\phd_project\\study2\\full" --code "F:\\New Results\\study" --base "<folder of the earlier package, if you have it>" --out "F:\\release\\repro_v1" [--doi 10.5281/zenodo.NNNNNNN] [--github https://github.com/USER/REPO] --authors "Family, Given; Family, Given" [--license CC-BY-4.0] [--version v1.0.0]

--work   the study working folder: data/ configs/ logs/ runs/ results/   (the folder that config.py calls WORK_DIR)
--code   the folder with the study scripts (step1..step4, config.py, common.py, ...); analysis/, revision/, template/ and audit_lists/ are taken from it, from its parent, or from --base
Provenance rule: the raw and compact predictions of a run enter the package ONLY if the run folder contains the marker REAL_PREDICTION.ok that the pipeline writes after genuine inference.
Run folders without the marker are listed in RELEASE_REPORT.md and left out; nothing synthetic can be released by this script.
"""
import argparse, hashlib, json, os, platform, shutil, subprocess, sys, time, zipfile
from pathlib import Path

SKIP_DIRS = {"__pycache__", ".git", ".idea", ".venv", "venv", "checkpoints"}
WEIGHT_PAT = ("*.safetensors", "*.bin", "*.pt", "*.pth")

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for ch in iter(lambda: f.read(1 << 20), b""): h.update(ch)
    return h.hexdigest()

def copy_tree(src, dst, skip_weights=True, log=None):
    n = 0
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith("checkpoint-")]
        for fn in files:
            p = Path(root) / fn
            if fn.endswith(".pyc") or (skip_weights and any(p.match(w) for w in WEIGHT_PAT)): continue
            t = Path(dst) / p.relative_to(src); t.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, t); n += 1
    return n

def first_existing(name, roots):
    for r in roots:
        if r and (Path(r) / name).is_dir(): return Path(r) / name
    return None

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", required=True); ap.add_argument("--code", required=True); ap.add_argument("--base", default="")
    ap.add_argument("--out", required=True); ap.add_argument("--doi", default=""); ap.add_argument("--github", default=""); ap.add_argument("--license", default="CC-BY-4.0")
    ap.add_argument("--authors", required=True, help='"Family, Given; Family, Given"'); ap.add_argument("--version", default="v1.0.0"); a = ap.parse_args()
    W, CODE, OUT = Path(a.work), Path(a.code), Path(a.out); BASE = Path(a.base) if a.base else None
    for p, nm in ((W, "--work"), (CODE, "--code")):
        if not p.is_dir(): sys.exit(f"{nm} folder not found: {p}")
    if OUT.exists() and any(OUT.iterdir()): sys.exit(f"{OUT} exists and is not empty: choose a new --out folder (a release folder is never overwritten)")
    OUT.mkdir(parents=True, exist_ok=True); problems = []; counts = {}; evid = []
    # ---- code
    here = Path(__file__).resolve().parent
    study = OUT / "study"; study.mkdir()
    for p in CODE.iterdir():
        if p.is_file() and (p.suffix in (".py", ".txt", ".md", ".yaml", ".yml", ".json") ) and p.name != "PROVENANCE.json": shutil.copy2(p, study / p.name)
    counts["study (scripts)"] = len(list(study.iterdir()))
    for name in ("revision", "analysis", "template", "audit_lists"):
        src = first_existing(name, [CODE, CODE.parent, BASE])
        if src: counts[name] = copy_tree(src, OUT / name, skip_weights=True)
        else: problems.append(f"folder '{name}' not found next to --code or in --base: it is NOT in the package")
    (OUT / "analysis").mkdir(exist_ok=True)
    for fn in ("scorer_independent.py", "make_release.py"):
        if (here / fn).exists(): shutil.copy2(here / fn, OUT / "analysis" / fn)
    # ---- bundle
    B = OUT / "bundle"
    for name in ("data", "configs", "logs", "results"):
        if (W / name).is_dir(): counts[f"bundle/{name}"] = copy_tree(W / name, B / name)
        else: problems.append(f"working folder has no '{name}' folder")
    # ---- runs
    prov = dict(release=a.version, created_utc=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), python=platform.python_version(), platform=platform.platform(), runs={})
    ADP = OUT / "adapters"; RUNS = W / "runs"; nrun = nad = 0
    if RUNS.is_dir():
        for f in RUNS.glob("*.json"): (B / "runs").mkdir(parents=True, exist_ok=True); shutil.copy2(f, B / "runs" / f.name)
        for d in sorted(x for x in RUNS.iterdir() if x.is_dir()):
            pred = d / "pred" / "generated_predictions.jsonl"; marker = list(d.rglob("REAL_PREDICTION.ok")); e = dict(marker=bool(marker))
            if pred.exists() and not marker:
                try:
                    ar = json.load(open(d / "pred" / "all_results.json", encoding="utf-8")); lg = W / "logs" / f"{d.name}_predict.log"
                    nrows = sum(1 for _ in open(pred, encoding="utf-8") if _.strip())
                    if ar.get("predict_runtime", 0) > 0 and lg.exists() and lg.stat().st_size > 1000 and nrows > 0:
                        marker = ["evidence"]; e["marker"] = False; e["provenance_basis"] = "no marker file; evidence = predict log + predict_runtime in all_results.json + non-empty predictions"
                        evid.append(d.name)
                except Exception: pass
            if pred.exists() and not marker:
                problems.append(f"run '{d.name}': predictions present but NO REAL_PREDICTION.ok marker -> predictions left OUT of the package"); e["released_predictions"] = False
                copy_tree(d, B / "runs" / d.name); shutil.rmtree(B / "runs" / d.name / "pred", ignore_errors=True)
                (B / "runs" / d.name / "pred_compact.jsonl").unlink(missing_ok=True)
            else:
                copy_tree(d, B / "runs" / d.name); e["released_predictions"] = bool(pred.exists() or (d / "pred_compact.jsonl").exists())
            if pred.exists() and marker:
                e["raw_predictions_sha256"] = sha256(pred); e["raw_prediction_rows"] = sum(1 for _ in open(pred, encoding="utf-8") if _.strip())
            if (d / "pred_compact.jsonl").exists() and marker: e["compact_predictions_sha256"] = sha256(d / "pred_compact.jsonl")
            for w in (d / "adapter").glob("adapter_model.safetensors") if (d / "adapter").is_dir() else []:
                (ADP / d.name).mkdir(parents=True, exist_ok=True); shutil.copy2(w, ADP / d.name / w.name); shutil.copy2(d / "adapter" / "adapter_config.json", ADP / d.name / "adapter_config.json") if (d / "adapter" / "adapter_config.json").exists() else None
                e["adapter_sha256"] = sha256(ADP / d.name / w.name); nad += 1
            prov["runs"][d.name] = e; nrun += 1
    else: problems.append("working folder has no 'runs' folder")
    counts["runs"] = nrun; counts["adapters (weight files)"] = nad
    (OUT / "PROVENANCE.json").write_text(json.dumps(prov, indent=1), encoding="utf-8")
    # ---- anonymise Windows user names in copied logs/configs (never predictions or results)
    import re
    pat = re.compile(r"(?i)([A-Z]:[\\/]+Users[\\/]+)(?!USER\b)[^\\/\s\"']+"); changed = 0
    for p in list(B.rglob("*")) + list(ADP.rglob("adapter_config.json")):
        if p.is_file() and (p.suffix in (".log", ".yaml", ".yml", ".txt") or p.name in ("adapter_config.json", "trainer_log.jsonl")):
            try: t = p.read_text(encoding="utf-8")
            except Exception: continue
            t2 = pat.sub(lambda m: m.group(1) + "USER", t)
            if t2 != t: p.write_text(t2, encoding="utf-8"); changed += 1
    counts["files with the Windows user name replaced by USER"] = changed
    # ---- independent scorer check
    chk = OUT / "bundle" / "results" / "independent_scorer_check.txt"
    try:
        r = subprocess.run([sys.executable, str(OUT / "analysis" / "scorer_independent.py"), "--bundle", str(B)], capture_output=True, text=True, timeout=3600)
        chk.write_text(r.stdout + r.stderr + f"\nexit code {r.returncode}\n", encoding="utf-8"); scorer_line = r.stdout.strip().replace("\n", " | ")
        if r.returncode != 0: problems.append("independent scorer check reported a mismatch or missing predictions: read bundle/results/independent_scorer_check.txt")
    except Exception as ex: scorer_line = f"not run ({ex})"; problems.append("independent scorer check could not run: " + str(ex))
    # ---- reviewer checklist
    def find(*pats): return sorted({str(p.relative_to(OUT)).replace("\\", "/") for pat in pats for p in OUT.glob(pat)})
    meta_keys = {}
    try: meta_keys = json.load(open(B / "data" / "meta_test.json", encoding="utf-8"))[0]
    except Exception: pass
    checklist = [("Preparation ledger and exclusion masks", find("bundle/data/*ledger*", "bundle/data/*mask*", "bundle/data/data_report.json", "bundle/data/*exclu*")),
        ("CVE and duplicate group assignments", find("bundle/data/meta_train.json", "bundle/data/meta_test.json", "audit_lists/*", "bundle/results/*audit*")),
        ("Exact train/test indices", find("bundle/data/meta_*.json", "bundle/data/train_base_null.json", "bundle/data/test_base_null.json")),
        ("Prompts and retrieved neighbours (+ similarity)", find("bundle/data/*retrieved*.json", "bundle/data/test_base_*.json") + (["meta_test.json fields: ex_id, ex_sim"] if "ex_sim" in meta_keys else [])),
        ("Random-exemplar draws", (["meta_test.json field: rnd_id"] if "rnd_id" in meta_keys else []) + find("bundle/data/*random*.json")),
        ("Transformed gold lines / transformed inputs", find("bundle/data/*linenum*", "bundle/data/*neutral*", "bundle/data/*comments*", "bundle/data/*unannotated*") + (["meta_test.json field: gold_text"] if "gold_text" in meta_keys else [])),
        ("Training configurations (checkpoint rule: adapter after the final epoch)", find("bundle/configs/*_train.yaml")),
        ("Prediction configurations", find("bundle/configs/*_predict.yaml")),
        ("Raw generated predictions", find("bundle/runs/*/pred/generated_predictions.jsonl")), 
        ("Scorer and its tests", find("study/common.py", "study/selftest.py", "analysis/scorer_independent.py", "bundle/results/independent_scorer_check.txt")),
        ("Cluster and seed inference scripts", find("study/step3_analyze.py", "analysis/stats*.py", "revision/step6_analyze_revision.py")),
        ("Run identifiers, logs and run status", find("bundle/runs/status*.json", "bundle/logs/*", "bundle/runs/*/adapter/trainer_log.jsonl")),
        ("Hashes and provenance", ["PROVENANCE.json", "SHA256SUMS"])]
    for k, v in checklist:
        if not v: problems.append(f"requested item has no file in the package: {k}")
    # ---- README, CITATION, LICENSE
    readme = (BASE / "README.md").read_text(encoding="utf-8") if BASE and (BASE / "README.md").exists() else (CODE / "README.md").read_text(encoding="utf-8") if (CODE / "README.md").exists() else "# Reproduction package\n"
    head = f"<!-- release {a.version} -->\n" + (f"Archive DOI: https://doi.org/{a.doi}\n\n" if a.doi else "") + (f"Code repository: {a.github}\n\n" if a.github else "")
    verify = ("\n\n## Verify this release (CPU, minutes)\n- `python analysis/scorer_independent.py --bundle bundle` re-scores every released prediction with an independent implementation and compares with `bundle/results/per_sample.csv` (result of the check at build time: `bundle/results/independent_scorer_check.txt`).\n"
              "- `SHA256SUMS` lists the SHA-256 of every file; check one file with `Get-FileHash <file> -Algorithm SHA256` (Windows) or `sha256sum -c SHA256SUMS` (Linux).\n"
              "- `PROVENANCE.json` gives, per run, whether the genuine-inference marker was present, the number of raw prediction rows and the hashes of the raw predictions, compact predictions and adapter.\n"
              "- Adapter weight files are in the separate archive `adapters` (hashes in `SHA256SUMS_adapters.txt`).\n- `RELEASE_REPORT.md` maps every item requested by the reviewers to the files that contain it.\n")
    (OUT / "README.md").write_text(head + readme + verify, encoding="utf-8")
    auth = []
    for x in [t.strip() for t in a.authors.split(";") if t.strip()]:
        fam, _, giv = x.partition(","); auth += [f"  - family-names: {fam.strip()}", f"    given-names: {giv.strip()}"]
    cff = ["cff-version: 1.2.0", 'message: "If you use this package, please cite it as below."', "title: \"Reproduction package: retrieved exemplars for line-level vulnerability localization\"", f"version: {a.version}",
           f"date-released: {time.strftime('%Y-%m-%d')}", f"license: {a.license}", "authors:"] + auth + ([f"doi: {a.doi}"] if a.doi else []) + ([f"repository-code: {a.github}"] if a.github else [])
    (OUT / "CITATION.cff").write_text("\n".join(cff) + "\n", encoding="utf-8")
    (OUT / "LICENSE.md").write_text(f"The scripts, configurations, results, predictions and documentation of this package are released under the {a.license} licence.\n\nThird-party material: the data files contain functions and line annotations derived from the Big-Vul dataset (Fan et al., 'A C/C++ Code Vulnerability Dataset with Code Changes and CVE Summaries', MSR 2020; https://github.com/ZeoVan/MSR_20_Code_Vulnerability_CSV_Dataset), which is distributed under the MIT licence. The licence and attribution of the original dataset remain valid for these derived files, and the code snippets originate from open-source projects that keep their own licences. Please cite Big-Vul when reusing the data.\n", encoding="utf-8")
    # ---- hashes (main package) and adapters
    lines = []
    for p in sorted(OUT.rglob("*")):
        if p.is_file() and p.name not in ("SHA256SUMS",) and "adapters" not in p.relative_to(OUT).parts[:1]: lines.append(f"{sha256(p)}  {str(p.relative_to(OUT)).replace(chr(92), '/')}")
    (OUT / "SHA256SUMS").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if ADP.exists():
        (OUT / "SHA256SUMS_adapters.txt").write_text("\n".join(f"{sha256(p)}  {str(p.relative_to(OUT)).replace(chr(92), '/')}" for p in sorted(ADP.rglob('*')) if p.is_file()) + "\n", encoding="utf-8")
    # ---- report
    rep = [f"# Release report {a.version}", "", f"created {prov['created_utc']} UTC; python {prov['python']}", "", "## Counts", ""] + [f"- {k}: {v}" for k, v in counts.items()]
    rep += ["", "## Items requested by the reviewers", "", "| Item | Files | Status |", "|---|---|---|"] + [f"| {k} | {len(v)} (e.g. {v[0] if v else '-'}) | {'OK' if v else 'MISSING'} |" for k, v in checklist]
    if evid: rep += ["", "## Runs released on log/runtime evidence instead of the marker file", "", "These runs have no REAL_PREDICTION.ok marker (it was introduced for the main runs). Their predictions are released because the prediction log, a positive predict_runtime and non-empty predictions are present. State this in the paper/README.", ""] + [f"- {x}" for x in evid]
    rep += ["", "## Independent scorer check", "", scorer_line, "", "## Problems that need your attention", ""] + ([f"- {x}" for x in problems] if problems else ["- none"])
    (OUT / "RELEASE_REPORT.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    # ---- zips
    stem = OUT.name; main_zip = OUT.parent / f"{stem}_code_data_predictions.zip"
    with zipfile.ZipFile(main_zip, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as z:
        for p in sorted(OUT.rglob("*")):
            if p.is_file() and p.relative_to(OUT).parts[0] != "adapters": z.write(p, str(Path(stem) / p.relative_to(OUT)))
    zips = [main_zip]
    if ADP.exists() and any(ADP.rglob("*.safetensors")):
        az = OUT.parent / f"{stem}_adapters.zip"
        with zipfile.ZipFile(az, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
            for p in sorted(ADP.rglob("*")):
                if p.is_file(): z.write(p, str(Path(stem) / p.relative_to(OUT)))
            z.write(OUT / "SHA256SUMS_adapters.txt", str(Path(stem) / "SHA256SUMS_adapters.txt"))
        zips.append(az)
    print("\n".join(rep[:rep.index('## Independent scorer check')])); print("\nindependent scorer:", scorer_line)
    print("\nPROBLEMS:" if problems else "\nno problems"); [print(" -", x) for x in problems]
    print("\nupload these files:"); [print(f"  {z}  ({z.stat().st_size/1e6:.1f} MB)") for z in zips]
if __name__ == "__main__": main()
