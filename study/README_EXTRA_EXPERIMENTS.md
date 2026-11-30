# Extra experiments for "Does Retrieved Context Help or Corrupt..." (answers to the pre-submission review)

Open PowerShell in `F:\New Results\study`, activate the venv, and set the same environment variables you used for the earlier runs
(`$env:STUDY_WORK_DIR="F:\phd_project\study2"` for Big-Vul; they must be typed again in every new window).

## 0. Install (once)
Back up your current `gate_multi.py` and `gate_scores.py`, then copy ALL five .py files from this zip into the folder (overwrite those two).
The two updated files only ADD options (`--controls` now works with `--lf`; a new control `unannotated_random`; `GATE_VARIANT`). Old commands behave as before.
`pip install scikit-learn` if it is missing.

## Order of work (value for time)
| # | Experiment | Machine | Time | Answers the reviewer's point |
|---|---|---|---|---|
| 1 | Shortcut baselines on Big-Vul | CPU | ~10-20 min | Is AUC 0.99 / 80 % exact match a dataset shortcut? |
| 2 | Filler + unannotated-code controls for the adapters | GPU, inference | ~1 h per adapter | Is the adapter collapse caused by extra text, by code, or by relevance? |
| 3 | Exemplar-dropout adapter (+ filler-trained, optional) | GPU, training | ~15 h (9 h at 3 epochs) | Is the collapse only an exposure effect (never saw a context block)? |
| 4 | Code retriever, k = 3 | GPU, inference | ~1 h | Was relevance tested weakly? |
| 5 | Larger frozen model (14B, 4-bit) | GPU, inference | ~1-2 h + download | Does the frozen result hold at scale? |
| 6 | Second PrimeVul seed | GPU, training | hours | Is the PrimeVul null stable across seeds? |
Times for 3 are extrapolated from your own logs (null 6.5 h, random 10.2 h, retrieved 27 h for 5 epochs). Run 1 and 2 first; 3 can run overnight.

## 1. Shortcut baselines
    python shortcut_baselines.py --data F:\phd_project\study2\full\data --out F:\phd_project\study2\full\results
Send `SHORTCUT_BASELINES.md`. (Add `--quick` first for a 1-minute smoke test.)

## 2. Controls for the fine-tuned adapters (no retraining)
For each adapter tag you already scored (`ft_null_s11`, `ft_retrieved_s11`, and s22 / s33 if you can):
    python gate_multi.py score --model Qwen/Qwen2.5-Coder-3B-Instruct --adapter-run null_s11 --lf --controls --tag ft_null_s11
    python gate_multi.py controls --tag ft_null_s11
    python gate_multi.py score --model Qwen/Qwen2.5-Coder-3B-Instruct --adapter-run retrieved_s11 --lf --controls --tag ft_retrieved_s11
    python gate_multi.py controls --tag ft_retrieved_s11
    python gate_multi.py controls_summary
The score step adds three new conditions to the existing tag folder (filler, unannotated, unannotated_random = random code with no label); it does not overwrite anything.
Send `GATE_CONTROLS_<tag>.md` for each tag and `GATE_CONTROLS_SUMMARY.md`.

## 3. Exemplar-dropout adapter
    python make_extra_adapters.py plan
    python make_extra_adapters.py train --variant dropout --seed 11              (add --epochs 3 for the cheaper version; state it in the paper)
    python gate_multi.py score --model Qwen/Qwen2.5-Coder-3B-Instruct --adapter-run dropout_s11 --lf --tag ft_dropout_s11
    python gate_multi.py score --model Qwen/Qwen2.5-Coder-3B-Instruct --adapter-run dropout_s11 --lf --controls --tag ft_dropout_s11
    python gate_multi.py analyze --tag ft_dropout_s11
    python gate_multi.py controls --tag ft_dropout_s11
Optional second variant: `--variant fillertrain` (same commands, tag `ft_fillertrain_s11`).
Send `GATE_SCORES_ft_dropout_s11.md` and `GATE_CONTROLS_ft_dropout_s11.md`. Training is resumable: if it stops, run the same train command again.

## 4. Better retriever, k = 3
    python build_retriever_variant.py --name code3 --k 3 --embedder flax-sentence-embeddings/st-codesearch-distilroberta-base
(If that model cannot be downloaded, try `--embedder microsoft/unixcoder-base`.)  Send the printed line about neighbour-label agreement.
    $env:GATE_VARIANT="code3"
    python gate_multi.py score   --model Qwen/Qwen2.5-Coder-3B-Instruct --lf --tag q3b_lf_code3
    python gate_multi.py analyze --tag q3b_lf_code3
    Remove-Item Env:GATE_VARIANT
Send `GATE_SCORES_q3b_lf_code3.md`. Repeat with `--model Qwen/Qwen2.5-Coder-7B-Instruct --4bit --tag q7b_code3` (no --lf) if time allows.

## 5. Larger frozen model
    python gate_multi.py score --model Qwen/Qwen2.5-Coder-14B-Instruct --4bit --tag q14b
    python gate_multi.py analyze --tag q14b
Check the printout: the "probe answer" lines must begin with `I found` or `No vulnerabilities`, and `P(I or No)` must be above 0.5. Out of memory: `$env:GATE_TOKEN_BUDGET="3000"`.

## 6. Second PrimeVul seed
    $env:STUDY_WORK_DIR="F:\phd_project\study3"; $env:STUDY_PV_DIR="F:\phd_project\study3\primevul"; $env:STUDY_CONDS="null,retrieved,random"; $env:STUDY_SEEDS="11,22"
    python step2_run_experiments.py --only null_s22,retrieved_s22
    python gate_multi.py score --model Qwen/Qwen2.5-Coder-3B-Instruct --adapter-run null_s22 --lf --tag pv_ft_null_s22
    python gate_multi.py score --model Qwen/Qwen2.5-Coder-3B-Instruct --adapter-run retrieved_s22 --lf --tag pv_ft_retrieved_s22
    python gate_multi.py analyze --tag pv_ft_null_s22 ; python gate_multi.py analyze --tag pv_ft_retrieved_s22
Use the same flags as the seed-11 scoring so the two seeds are comparable.

## What I will do with the results
Every outcome goes into the paper as it comes out. A shortcut baseline close to the LLM, a dropout adapter that still collapses on flipped labels, or a better retriever that helps would each change the claims, and the text will follow the numbers.
