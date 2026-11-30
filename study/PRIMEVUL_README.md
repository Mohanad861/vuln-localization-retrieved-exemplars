# PrimeVul study - build step

Put these two .py files in your code folder (the one with config.py, e.g. F:\New Results\study).

## What the builder does
- Reads primevul_train_paired.jsonl and primevul_test_paired.jsonl (each vulnerable function is followed by its fixed version, same commit).
- Gold lines = lines of the vulnerable function that the fix removed or changed (diff against the fixed function). Blank, comment-only and punctuation-only lines are ignored.
- Clean class = the fixed version of the same function. Pairs are never split by any filter.
- Vulnerable functions whose fix only ADDS lines have no gold line and are excluded (together with their fixed twin). The count is reported.
- Test items sharing a CVE or fixing commit with any training item are excluded. Exemplars never come from the same CVE/commit.
- Same prompts, retrieval (MiniLM top-1), length filter and audits as the Big-Vul study. Output layout is identical, so gate_study3.py, step2 and gate_multi.py work unchanged.
- PrimeVul's validation split is not used (set STUDY_PV_VALID_IN_TEST=1 to add it to the test set if the test set turns out too small).

## Commands (PowerShell, in the code folder)
    python patch_config_for_primevul.py
    $env:STUDY_WORK_DIR="F:\phd_project\study3"
    $env:STUDY_PV_DIR="F:\phd_project\study3\primevul"
    $env:STUDY_CONDS="null,retrieved,random"
    $env:STUDY_SEEDS="11,22"
    python step1_build_primevul.py

The four $env: lines must be typed again in every new PowerShell window, before any later command.
Send me F:\phd_project\study3\full\data\data_report.json. Do NOT train yet.
