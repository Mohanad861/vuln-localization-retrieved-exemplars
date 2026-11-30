# Study 2: matched retrieval ablation, data-preparation strategies, multi-seed training

## What this code does
1. **step1_build_data.py** rebuilds every dataset from your 4 source JSON files, with audits (CVE overlap, duplicates, near-duplicates, exclusions).
   Conditions: `null` (matched no-retrieval), `retrieved`, `random`, `unannotated`, `comments`, `neutral`, `linenum`; plus `vulonly_retrieved` and an untuned zero-shot reference.
   All conditions use the SAME samples, the SAME prompt template and the SAME hyper-parameters. Retrieval = top-1 labeled neighbour, leave-same-CVE-out for training queries.
2. **step2_run_experiments.py** trains (LoRA via LLaMA-Factory, your `vuln_detector` template) and predicts every run for every seed. After each prediction an **automatic prompt audit**
   verifies that the evaluation prompts are exactly the intended test dataset (this would have caught the mismatch found in study 1). Resumable.
3. **step3_analyze.py** scores everything with the released scorer, cluster bootstrap by CVE, seed variance, Holm-corrected pre-specified contrasts, retrieval audit, strata, error taxonomy, prevalence-adjusted precision.
4. **step4_package.py** writes `results_bundle.zip` (small) and `hardware.json` (GPU model etc. for the article).

## Rules that keep the results defensible (please follow)
* Do NOT edit the test data, the seeds, `CONDITIONS` or `PRIMARY_CONTRASTS` after you have seen any result. Decide before the first full run.
* Report ALL runs, including bad ones. Never delete a run because it is "worse".
* If a run crashes, re-run it with `--only <run_id>`; do not change its settings.

## One-time setup (PyCharm)
1. Open this folder as a PyCharm project; set the interpreter to the SAME environment where LLaMA-Factory already works.
2. `pip install -r requirements.txt` in that environment (sentence-transformers is important; without it TF-IDF retrieval is used and reported).
3. Edit the USER SETTINGS block of `config.py` (3 paths, model, seeds).
4. Confirm that `python -m llamafactory.cli --help` works from the LLaMA-Factory folder. If not, set `LF_COMMAND = ["llamafactory-cli"]` in config.py.

## Step A - smoke test (about 30-60 minutes, do this first)
PyCharm: Run > Edit Configurations > add environment variable `STUDY_SMOKE=1` to each script, or in a terminal `set STUDY_SMOKE=1` (Windows).
Run in order: `step1_build_data.py`, `step2_run_experiments.py`, `step3_analyze.py`, `step4_package.py`.
Success = no "AUDIT FAIL", a `results/RESULTS_SUMMARY.md` appears. Smoke results are NOT usable in the article.
If the audit says "system instruction is not in the prompts", the `columns` mapping in dataset_info.json does not match your LLaMA-Factory version; send me the error text.

## Step B - full run (remove STUDY_SMOKE; expect days, not hours)
`python step1_build_data.py` -> check `full/data/data_report.json` (embedder must be sentence-transformers) ->
`python step2_run_experiments.py --dry-run` (shows the 25 planned runs) -> `python step2_run_experiments.py` (leave running; safe to stop and restart) ->
`python step3_analyze.py` -> `python step4_package.py`.
If you get out-of-memory: in config.py set TRAIN_BS=1 and GRAD_ACC=16 (same effective batch) BEFORE the first full run.

## Step C - send me
`<WORK_ROOT>/full/results_bundle.zip` (a few MB). Optional: `python step4_package.py --with-predictions` if the file is < 100 MB.
Also tell me: GPU model (it is in hardware.json), and anything that failed or was re-run.
