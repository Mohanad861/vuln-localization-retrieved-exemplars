# Gate multi - replicate the ROC finding on other frozen models

Goal: is "a retrieved exemplar raises the alarm rate but does not improve (and may degrade) ranking quality" specific to Qwen2.5-Coder-3B, or general?
The 3B result stays the primary evidence; these runs are replication. Rules are the same as gate_scores.py (CI excludes 0 AND |dAUC| >= 0.02).

## Install / replace
- Copy gate_multi.py AND the updated gate_scores.py (it now takes a score folder) into F:\New Results\study (overwrite the old gate_scores.py).
- For 4-bit models:  pip install bitsandbytes   (venv active). If it fails on your machine, skip the 7B models; the 1.5B + 3B runs still work.

## Run order (each model: smoke test first, then the full run)
1. Smoke test, ~2 min:     python gate_multi.py score --model Qwen/Qwen2.5-Coder-1.5B-Instruct --tag q15b --limit 40
   Read the printout: "probe answer" lines must start with 'I found...' or 'No vulnerabilities...' and P(I or No) must be > 0.5. Then delete results\scores_multi\q15b_smoke.
2. Full run, ~10 min:       python gate_multi.py score --model Qwen/Qwen2.5-Coder-1.5B-Instruct --tag q15b
3. Bridge (same 3B, standard chat template instead of the LLaMA-Factory template): --model Qwen/Qwen2.5-Coder-3B-Instruct --tag q3b_chat   (~15 min)
4. Larger models in 4-bit (16 GB GPU):  --model Qwen/Qwen2.5-Coder-7B-Instruct --tag q7b --4bit    and   --model deepseek-ai/deepseek-coder-6.7b-instruct --tag dsc67 --4bit   (each ~30-45 min; first run downloads ~15 GB)
   Out of memory? set $env:GATE_TOKEN_BUDGET="3000" first.
5. For each tag:  python gate_multi.py analyze --tag q15b      then, at the end:  python gate_multi.py summary
6. Send me results\GATE_MULTI_SUMMARY.md, each GATE_SCORES_<tag>.md and the printouts (probe answers and P(I or No) lines).

## If a model fails the check
Some models start with 'Looking at...' or code fences instead of 'I'/'No'. The script then warns; first-token scoring is invalid for that model and I will change the scoring rule (e.g. sequence log-probability). Do not report such a model.
