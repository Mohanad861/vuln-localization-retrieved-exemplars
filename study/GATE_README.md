# Gate test - does a FROZEN model use the retrieved exemplar?   (about 1 hour)

## What it answers
Article 2 ("When the Retriever Lies") only has a subject if an untuned model's output depends on the exemplar it is shown.
Four prompt variants, untuned Qwen2.5-Coder-3B-Instruct, the 955 vulnerable test functions, no training:
  retrieved - correct top-1 neighbour (as in article 1)
  random    - random neighbour, same format
  planted   - the exemplar block lists the QUERY'S OWN gold lines (positive control: can the model copy at all?)
  flipped   - neighbour's label lied about (vulnerable -> "not vulnerable"; clean -> "vulnerable" with 2 invented lines)
The no-exemplar baseline is your existing runs/untuned_null (not re-run).

## Steps (Windows, same machine and settings as the main study)
1. Copy gate_study3.py into the folder that holds config.py, common.py and step2_run_experiments.py.
2. Check prerequisites: step1 finished (data/test_base_retrieved.json, data/test_base_random.json, data/meta_test.json exist) and runs/untuned_null/pred/generated_predictions.jsonl exists.
3. Open a terminal in that folder.
 Use the SAME Python/LF settings as step2 (set STUDY_LF_PYTHON or LF_PYTHON in config.py;
 STUDY_SMOKE must not be 1).
4. python gate_study3.py build   
  (seconds; prints one example flipped prompt - read it. Backs up dataset_info.json to
 dataset_info.json.bak_before_gate.)

5. python gate_study3.py run       (4 x ~10-15 min. 
Resumable: re-run the same command if interrupted. Each run is audited: prompt count and 
text must match.)
6. python gate_study3.py analyze   (seconds. Writes results/GATE_RESULTS.md and
 results/gate_results.json, prints the verdict.)
   "python gate_study3.py all" does 4-6 in one
 go.
7. Send me results/GATE_RESULTS.md (or paste it) and the logs/gate_*.log tail if anything
 failed.

## Reading the result (rules fixed BEFORE running; do not change them afterwards)
- Positive
 control passed = planted exact >= null exact + 10 points and CI above 0. If NOT passed,
 the frozen model ignores even the answer written in the prompt; stop, the premise is dead.

- Lying exemplar changes behaviour = flipped - retrieved detection CI excludes 0.
- GO = positive
 control passed AND the lying exemplar changes detection. Then a retrieval-corruption paper has a
 real subject and article 1 is the contrast case (fine-tuning removes the dependence).
- Positive 
control passed but no steering by a lying exemplar: the model can copy but is not misled by a neighbour;
 weak subject, prefer the comment-training mechanism study.
- Retrieved vs random differ:
 content relevance matters even without corruption; report as a side finding.
- NO-GO: do not
 run the Colab study as designed.
Caveats: single seed (greedy decoding, so no seed variance),
 one model, vulnerable-only subset (detection = recall, not precision). A GO justifies the study;
 it is not itself a result.
