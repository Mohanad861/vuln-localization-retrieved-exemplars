"""Shared definitions for the revision experiments (inference-time interventions, crossed comment design, untuned prompting control).
Everything here is INFERENCE ONLY: no new training is needed except the optional --heavy runs in step5.
Place this folder next to the original study code (config.py, common.py, step2_run_experiments.py)."""
import re
from common import HEADER, HEALTHY, QMARK, SYSTEM, norm
import config as C

PREFIX = "Find the vulnerable lines given this context from the knowledge base.\n\n#Context:\n\n"
CTX_END = "\n" + QMARK + "\n"
HDR_V = "Similar code from the knowledge base (known label: vulnerable). Its vulnerable lines:\n"
HDR_C = "Similar code from the knowledge base (known label: not vulnerable). Full function:\n"
MID_V = "\nFull function:\n"

def split_prompt(inp):
    """-> (context_text, query_code) of a user prompt built by common.user_prompt."""
    assert inp.startswith(PREFIX), "unexpected prompt prefix"
    ctx, code = inp[len(PREFIX):].split(CTX_END, 1)
    return ctx, code

def join_prompt(ctx, code): return PREFIX + ctx + CTX_END + code

def parse_ctx(ctx):
    """-> dict(kind='vulnerable'|'clean'|'none'|'unannotated', lines=[...], code=str)"""
    if ctx.startswith("No similar code"): return dict(kind="none", lines=[], code="")
    if ctx.startswith("Similar code found in the knowledge base:\n"): return dict(kind="unannotated", lines=[], code=ctx.split("\n", 1)[1])
    if ctx.startswith(HDR_V):
        body = ctx[len(HDR_V):]; lines, code = body.split(MID_V, 1)
        return dict(kind="vulnerable", lines=lines.split("\n"), code=code)
    if ctx.startswith(HDR_C): return dict(kind="clean", lines=[], code=ctx[len(HDR_C):])
    raise ValueError("unknown context format: " + ctx[:80])

def build_ctx(kind, lines, code):
    if kind == "vulnerable": return HDR_V + "\n".join(lines) + MID_V + code
    if kind == "clean": return HDR_C + code
    raise ValueError(kind)

def exemplar_window(code): return "\n".join(code.split("\n")[:C.MAX_EXEMPLAR_LINES])

# ---------- intervention builders: take a row of test_base_retrieved.json, return the new user prompt ----------
def iv_relabel(row):
    """A vulnerable exemplar is presented as NOT vulnerable (its vulnerable lines are removed); a clean exemplar is left as is."""
    ctx, code = split_prompt(row["input"]); e = parse_ctx(ctx)
    if e["kind"] == "vulnerable": ctx = build_ctx("clean", [], e["code"])
    return join_prompt(ctx, code)

def iv_wronglines(row):
    """A vulnerable exemplar keeps its label but lists the WRONG lines: the same number of other lines of its own code window
    (deterministic choice: the longest non-listed, non-blank lines, in source order). A clean exemplar is left as is."""
    ctx, code = split_prompt(row["input"]); e = parse_ctx(ctx)
    if e["kind"] != "vulnerable": return join_prompt(ctx, code)
    listed = {norm(l) for l in e["lines"]}; k = len(e["lines"])
    cand = [(i, l) for i, l in enumerate(e["code"].split("\n")) if norm(l) and norm(l) not in listed and len(norm(l)) >= 8]
    if len(cand) < k: cand = [(i, l) for i, l in enumerate(e["code"].split("\n")) if norm(l) and norm(l) not in listed]
    pick = sorted(sorted(cand, key=lambda t: -len(norm(t[1])))[:k])            # k longest, restored to source order
    return join_prompt(build_ctx("vulnerable", [l for _, l in pick] or e["lines"], e["code"]), code)

def iv_oracle(row):
    """POSITIVE CONTROL: the context is the query itself with its true label and true vulnerable lines (clean query: label 'not vulnerable').
    Shows whether the model can use an informative context at all when one is present."""
    ctx, code = split_prompt(row["input"]); win = exemplar_window(code)
    if row["output"].startswith(HEADER):
        gold = row["output"][len(HEADER):].lstrip("\n").split("\n")
        return join_prompt(build_ctx("vulnerable", gold, win), code)
    return join_prompt(build_ctx("clean", [], win), code)

BUILDERS = {"iv_relabel": iv_relabel, "iv_wronglines": iv_wronglines, "iv_oracle": iv_oracle}
# variants that reuse a dataset the original study already produced
EXISTING = {"iv_remove": "test_base_null", "iv_random": "test_base_random", "iv_unannot": "test_base_unannotated"}

TIER1 = ["iv_remove", "iv_relabel", "iv_wronglines", "iv_oracle"]      # essential (retrieved-trained checkpoints)
TIER2 = ["iv_random", "iv_unannot"]                                    # optional

def revision_plan(tier=1):
    """list of inference-only runs: dict(id, adapter_run (existing run id or None), test (dataset key), family)"""
    runs = []
    for s in C.SEEDS:
        for v in TIER1 + (TIER2 if tier >= 2 else []):
            runs.append(dict(id=f"x_{v}__retrieved_s{s}", adapter_run=f"retrieved_s{s}", test=f"test_{v}" if v in BUILDERS else EXISTING[v], family="intervention", variant=v, seed=s))
        # crossed comment design: off-diagonal cells (diagonals are the original null / comments runs)
        runs.append(dict(id=f"x_cross_strip_to_orig__comments_s{s}", adapter_run=f"comments_s{s}", test="test_base_null", family="crossed", variant="train_stripped_test_original", seed=s))
        runs.append(dict(id=f"x_cross_orig_to_strip__null_s{s}", adapter_run=f"null_s{s}", test="test_comments_null", family="crossed", variant="train_original_test_stripped", seed=s))
    for v in ("retrieved", "oracle"):          # untuned prompting control (no adapter, no seed)
        runs.append(dict(id=f"x_untuned__{v}", adapter_run=None, test="test_base_retrieved" if v == "retrieved" else "test_iv_oracle", family="untuned", variant=v, seed=C.SEEDS[0]))
    if tier >= 2:
        for s in C.SEEDS:                       # a model trained WITHOUT exemplars, shown one at test time
            runs.append(dict(id=f"x_nulladapter_retrieved__null_s{s}", adapter_run=f"null_s{s}", test="test_base_retrieved", family="nulladapter", variant="retrieved", seed=s))
            runs.append(dict(id=f"x_nulladapter_oracle__null_s{s}", adapter_run=f"null_s{s}", test="test_iv_oracle", family="nulladapter", variant="oracle", seed=s))
        runs.append(dict(id="x_untuned__random", adapter_run=None, test="test_base_random", family="untuned", variant="random", seed=C.SEEDS[0]))
    return runs
