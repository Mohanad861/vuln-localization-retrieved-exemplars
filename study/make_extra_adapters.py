"""
EXEMPLAR-DROPOUT / FILLER-TRAINED ADAPTERS  (answers the "exposure confound")

Problem: the no-exemplar adapter was never shown a knowledge-base block with code in it.  Its collapse at test time (AUC 0.992 -> 0.88, false alarms 1.9 % -> ~40 %)
could therefore mean "the prompt looks unfamiliar", not "retrieved content corrupts".  The retrieved-trained adapter stays at 0.987-0.992 but it was trained ONLY with correct, relevant exemplars.
These adapters separate the two explanations.  Same model, template, LoRA rank, learning rate, epochs and number of training samples (7,806) as every other run; only the context block differs.

VARIANTS (each training row is assigned ONE context type by a seeded hash of its id, so the data size and the targets are identical to the other runs):
    dropout      1/3 no exemplar ('No similar code found'), 1/3 correct retrieved exemplar, 1/3 RANDOM exemplar   <- recommended first
    fillertrain  1/2 no exemplar, 1/2 length-matched irrelevant prose block ('Additional notes from the knowledge base: ...')
Reading the result (score each adapter on the gate test with null / retrieved / random / flipped / unannotated / filler):
    dropout adapter is stable on random + flipped  -> the original collapse was an exposure effect; what remains is the true cost of a lying label
    dropout adapter still collapses on flipped     -> labels in the context genuinely steer the model, even after it has seen exemplars of both kinds
    fillertrain stable on retrieved/random/flipped -> any prior exposure to a context block (even prose) is enough to protect

RUN (venv active, same folder and environment variables as the earlier runs; training takes hours, see the time estimate printed by `plan`)
    python make_extra_adapters.py plan                                   (prints the data mix and the time estimate, writes nothing)
    python make_extra_adapters.py build --variant dropout                (writes data\\train_base_dropout.json + dataset_info entry; CPU, seconds)
    python make_extra_adapters.py train --variant dropout --seed 11      (LLaMA-Factory training; resumable: skipped if the adapter already exists)
    python make_extra_adapters.py train --variant dropout --seed 11 --epochs 3     (OPTIONAL cheaper run, 3 epochs: label it as such in the paper)
Then score (inference only):
    python gate_multi.py score --model Qwen/Qwen2.5-Coder-3B-Instruct --adapter-run dropout_s11 --lf --tag ft_dropout_s11
    python gate_multi.py score --model Qwen/Qwen2.5-Coder-3B-Instruct --adapter-run dropout_s11 --lf --controls --tag ft_dropout_s11
    python gate_multi.py analyze --tag ft_dropout_s11
    python gate_multi.py controls --tag ft_dropout_s11
"""
import os
os.environ["STUDY_SMOKE"] = "0"
import sys, json, argparse, zlib
from pathlib import Path
import config as C
from common import load_json, save_json
from gate_study3 import split_prompt, join_prompt

D = C.DATA_DIR
HDR = "Additional notes from the knowledge base:\n"
FILLER = ("The regional transport committee met on Tuesday to review the timetable for the coming season. Several members raised concerns about the cost of "
          "winter maintenance, while others pointed out that ridership had recovered faster than expected. A short presentation described how the new ticketing "
          "scheme would be introduced in stages, beginning with the busiest routes. The chair thanked the volunteers who had helped with the survey, and the "
          "minutes of the previous meeting were approved without amendment. Refreshments were provided by the local bakery, which has supplied the committee for many years. ")
VARIANTS = {"dropout": ["null", "retrieved", "random"], "fillertrain": ["null", "filler"]}

def filler_chars(n):
    return (FILLER * (n // len(FILLER) + 1))[:max(1, n)]

def build(variant, seed_tag="extra-adapters"):
    kinds = VARIANTS[variant]; src = {k: load_json(D / f"train_base_{k}.json") for k in ("null", "retrieved", "random")}
    n = len(src["null"]); assert len(src["retrieved"]) == len(src["random"]) == n, "train files differ in length"
    for i in range(n):
        ids = {src[k][i].get("id") for k in src}; assert len(ids) == 1, f"row {i}: ids differ across train files {ids}"
        assert src["null"][i]["output"] == src["retrieved"][i]["output"] == src["random"][i]["output"], f"row {i}: targets differ"
    rows, counts = [], {k: 0 for k in kinds}
    for i in range(n):
        rid = src["null"][i].get("id", str(i)); k = kinds[zlib.crc32(f"{seed_tag}-{variant}-{rid}".encode()) % len(kinds)]
        if k == "filler":
            head, ctx, code = split_prompt(src["retrieved"][i]["input"]); row = dict(src["retrieved"][i])
            row["input"] = join_prompt(head, HDR + filler_chars(len(ctx) - len(HDR)), code)
        else: row = dict(src[k][i])
        rows.append(row); counts[k] += 1
    name = f"train_base_{variant}"; save_json(rows, D / f"{name}.json")
    info = load_json(D / "dataset_info.json"); info[name] = dict(file_name=f"{name}.json", columns=dict(prompt="input", response="output", system="instruction")); save_json(info, D / "dataset_info.json", indent=1)
    print(f"[extra] {name}: {n} rows, mix = {counts}  -> {D / (name + '.json')}")
    return rows, counts

def est_hours(variant, epochs):
    # measured on this machine: null 6.5 h, random 10.2 h, retrieved 27.0 h (5 epochs, seed 11); filler blocks are about as long as retrieved ones
    t = {"null": 6.5, "random": 10.2, "retrieved": 27.0, "filler": 27.0}; kinds = VARIANTS[variant]
    return sum(t[k] for k in kinds) / len(kinds) * epochs / 5.0

def train(variant, seed, epochs):
    import step2_run_experiments as S2
    if epochs: C.EPOCHS = float(epochs)
    rid = f"{variant}_s{seed}"; r = dict(id=rid, cond=variant, seed=seed, strategy="base", train=f"train_base_{variant}", test="test_base_null", adapter=True)
    for d in (C.CFG_DIR, C.LOG_DIR, C.RUNS_DIR): d.mkdir(parents=True, exist_ok=True)
    if not (D / f"train_base_{variant}.json").exists(): build(variant)
    S2.write_cfgs(r); p = S2.paths(r)
    if (p["adapter"] / "adapter_model.safetensors").exists(): print(f"[extra] {rid}: adapter already exists -> {p['adapter']}  (nothing to do)"); return
    S2.preflight(); print(f"[extra] training {rid}: {C.EPOCHS:g} epochs, expected about {est_hours(variant, C.EPOCHS):.0f} h; log: {C.LOG_DIR / (rid + '_train.log')}")
    S2.run_lf(p["tcfg"], C.LOG_DIR / f"{rid}_train.log"); print(f"[extra] done. Now score it:\n  python gate_multi.py score --model {C.MODEL} --adapter-run {rid} --lf --tag ft_{rid}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("stage", choices=["plan", "build", "train"]); ap.add_argument("--variant", default="dropout", choices=list(VARIANTS)); ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--epochs", type=float, default=0, help="override the 5 epochs of the main study (cheaper, but state it in the paper)"); a = ap.parse_args()
    if a.stage == "plan":
        for v, k in VARIANTS.items(): print(f"{v:12s} mix = {k} (equal shares), about {est_hours(v, 5):.0f} h at 5 epochs, {est_hours(v, 3):.0f} h at 3 epochs")
    elif a.stage == "build": build(a.variant)
    else: train(a.variant, a.seed, a.epochs)
