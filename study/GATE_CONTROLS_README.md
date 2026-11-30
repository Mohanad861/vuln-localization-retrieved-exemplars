# Controls + replacement model

## What the two controls separate
Finding so far: any exemplar, even a random one, lowers AUC by ~0.04-0.06; a retrieved one is not better than a random one. Why?
- filler     : the exemplar block is replaced by unrelated English prose with the SAME token length as the retrieved block (no code, no label).
- unannotated: the retrieved neighbour's code only, no label and no listed vulnerable lines (as in article 1's "unannotated" condition).
Reading (rules fixed before running: CI excludes 0 AND |dAUC| >= 0.02):
- filler - none <= -0.02          => extra irrelevant text alone lowers ranking (distraction / length).
- filler vs random within +/-0.02 => a random exemplar is no worse than irrelevant text: the loss is a context effect, not retrieval.
- unannotated - retrieved         => whether the label + listed lines help or hurt.
- unannotated - filler >= +0.02   => similar code carries information beyond filler.

## Step 1 - replace gate_multi.py (the other files stay as they are)

## Step 2 - controls for the valid models (the main scores already exist; --controls scores ONLY the 2 new conditions)
python gate_multi.py score --model Qwen/Qwen2.5-Coder-1.5B-Instruct --tag q15b --controls        (~5 min)
python gate_multi.py controls --tag q15b
python gate_multi.py score --model Qwen/Qwen2.5-Coder-3B-Instruct --tag q3b_chat --controls     (~10 min)
python gate_multi.py controls --tag q3b_chat
python gate_multi.py score --model Qwen/Qwen2.5-Coder-7B-Instruct --tag q7b --4bit --controls   (~30 min incl. model load)
python gate_multi.py controls --tag q7b
(Do NOT run the controls for dsc67: that model failed the validity check.)

## Step 3 - replacement for DeepSeek (main run, then controls). Try in this order; stop at the first that passes the check.
A) CodeLlama (code model, different family, open):
   python gate_multi.py score --model codellama/CodeLlama-7b-Instruct-hf --tag cl7b --4bit
B) Phi-3.5-mini (3.8B, bf16, no 4-bit needed):
   python gate_multi.py score --model microsoft/Phi-3.5-mini-instruct --tag phi35
C) Qwen2.5-7B-Instruct (general model, same family as the coder one - weakest as an independent replication):
   python gate_multi.py score --model Qwen/Qwen2.5-7B-Instruct --tag q7gen --4bit
Validity check, read the printout BEFORE analysing: the line "top first tokens" should show 'I' / 'No' variants (also with a leading space or underline) near the top,
probe answers should begin 'I found...' or 'No vulnerabilities...', and P(I or No) must be above 0.5 in every row. If not, send me the printout (do not analyse that model).
When a model passes:  python gate_multi.py analyze --tag <tag>   then   python gate_multi.py score --model <same> --tag <tag> [--4bit] --controls   then   python gate_multi.py controls --tag <tag>

## Step 4 - summaries
python gate_multi.py summary            (main AUC table, all tags)
python gate_multi.py controls_summary   (controls table, all tags)
Send me: GATE_CONTROLS_SUMMARY.md, GATE_MULTI_SUMMARY.md, each GATE_CONTROLS_<tag>.md, and the printouts of the replacement model.
Some models (Mistral, Llama 3) need you to accept a licence on huggingface.co and run `huggingface-cli login` first; CodeLlama and Phi-3.5 normally do not.
