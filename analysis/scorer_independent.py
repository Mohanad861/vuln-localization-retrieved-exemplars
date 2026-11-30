"""
INDEPENDENT RE-IMPLEMENTATION OF THE SCORER (standard library only; does not import any study code).
It re-scores the raw compact predictions of every run from the written definition of the metrics and compares the result with results/per_sample.csv
(written by the study's own scorer, step3_analyze.py).  Prints the number of compared items and every mismatch; exit code 0 only if there is none.

Definitions implemented here (Section 3 of the paper):
  response lines   header sentence removed, code-fence lines dropped, whitespace collapsed, empty lines dropped; for the line-number condition a leading "<n>:" / "<n>." / "<n>)" is removed first
  predicted vulnerable   the header sentence occurs in the response and at least one line remains
  exact match (EM)       predicted and gold lines are the same MULTISET, with at least one gold line
  bidirectional similarity   0.5 * [ mean over gold of max similarity to a predicted line + mean over predicted of max similarity to a gold line ], similarity = difflib ratio
  IoU                    |gold set intersect predicted set| / |union|

   python scorer_independent.py --bundle bundle            (bundle = folder with results/per_sample.csv, runs/<run>/pred_compact.jsonl and data/meta_test.json)
"""
import argparse, csv, json, re, sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

HEADER = "I found security vulnerability in the following lines:"
NUM = re.compile(r"^\s*\d+\s*[:.)]\s?")

def squash(s): return " ".join(s.split())

def response_lines(text, drop_numbers):
    body = text.strip()
    if body.startswith(HEADER): body = body[len(HEADER):]
    result = []
    for raw in body.split("\n"):
        s = raw.strip()
        if s.startswith("```"): continue
        if drop_numbers: s = NUM.sub("", s)
        s = squash(s)
        if s: result.append(s)
    return result

def sim(a, b): return SequenceMatcher(None, a, b).ratio()

def bidirectional(G, P):
    if not G or not P: return 0.0
    g2p = sum(max(sim(g, p) for p in P) for g in G) / len(G)
    p2g = sum(max(sim(p, g) for g in G) for p in P) / len(P)
    return 0.5 * (g2p + p2g)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--bundle", default="bundle"); ap.add_argument("--tol", type=float, default=1.5e-4); a = ap.parse_args()
    B = Path(a.bundle); ref = {}
    with open(B / "results" / "per_sample.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f): ref[(r["run"], int(r["test_row"]))] = r
    runs = sorted({k[0] for k in ref}); n = 0; bad = []; missing = []
    for run in runs:
        pf = B / "runs" / run / "pred_compact.jsonl"; raw = B / "runs" / run / "pred" / "generated_predictions.jsonl"
        if not pf.exists() and not raw.exists(): missing.append(run); continue
        numbers = run.startswith("linenum")
        rows = [json.loads(l) for l in open(raw, encoding="utf-8") if l.strip()] if raw.exists() else [json.loads(l) for l in open(pf, encoding="utf-8") if l.strip()]
        for k, row in enumerate(rows):
            i = k if raw.exists() else row["i"]; r = ref.get((run, i))
            if r is None: bad.append((run, i, "row not in per_sample.csv")); continue
            gold_pos = HEADER in row["label"]; G = response_lines(row["label"], numbers)
            P = response_lines(row["predict"], numbers) if (HEADER in row["predict"] and response_lines(row["predict"], numbers)) else []
            pred_pos = HEADER in row["predict"] and len(response_lines(row["predict"], numbers)) > 0
            n += 1
            if int(gold_pos) != int(r["gold_vulnerable"]): bad.append((run, i, "gold_vulnerable")); continue
            if int(pred_pos) != int(r["pred_vulnerable"]): bad.append((run, i, "pred_vulnerable"))
            if gold_pos:
                em = int(Counter(G) == Counter(P) and len(G) > 0)
                if em != int(float(r["exact"])): bad.append((run, i, f"exact {em} vs {r['exact']}"))
                if abs(bidirectional(G, P) - float(r["bidir_similarity"])) > a.tol: bad.append((run, i, "bidir_similarity"))
                sg, sp = set(G), set(P); iou = len(sg & sp) / len(sg | sp) if (sg | sp) else 0.0
                if abs(iou - float(r["iou"])) > a.tol: bad.append((run, i, "iou"))
    print(f"runs in per_sample.csv: {len(runs)}; runs without raw/compact predictions: {len(missing)} {missing[:5]}")
    print(f"items re-scored: {n}; mismatches: {len(bad)}")
    for b in bad[:20]: print("  MISMATCH", b)
    sys.exit(0 if not bad and not missing else 1)

if __name__ == "__main__": main()
