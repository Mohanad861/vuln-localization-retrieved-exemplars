"""STEP 8 (revision) - build a stratified sample sheet for a small MANUAL AUDIT of the gold labels and of the model outputs.
   python step8_manual_audit.py [--n 60] [--seed 20261105] [--run null_s11]
The sheet (CSV, open in Excel) lists, for each sampled test function, the code, the gold (fix-commit) lines and the model's output. Two raters fill the blank columns
INDEPENDENTLY (see the codebook in the header of the written README), then run:   python step8_manual_audit.py --kappa rater1.csv rater2.csv
Stratification: vulnerable x {exact match, detected but not exact, not detected} and clean x {correctly clear, false positive}, equal allocation where possible."""
import argparse, csv, json, random
from collections import Counter
import config as C
from common import *
from revision_defs import split_prompt
ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=60); ap.add_argument("--seed", type=int, default=20261105); ap.add_argument("--run", default="null_s11"); ap.add_argument("--kappa", nargs=2); A = ap.parse_args()
OUT = C.RESULTS_DIR / "revision"; OUT.mkdir(parents=True, exist_ok=True)
CODEBOOK = """Columns to fill (one value per row):
 gold_is_vulnerable_statement : Y = at least one gold line is itself a defective/unsafe statement; P = gold lines are only part of the fix (surrounding, declarations, braces, renamed variables); N = gold lines are unrelated to the weakness; U = cannot tell
 fix_only_context            : Y/N  - are some gold lines only the 'scaffolding' of the patch (e.g. a new variable declaration, a changed signature) rather than the flaw
 other_vulnerable_lines_missing : Y/N  - does the function contain other plausible vulnerable statements that are NOT in the gold lines
 prediction_acceptable       : Y = the model's lines are an acceptable localisation of the weakness even if not identical to gold; N = not acceptable; U
 comments_hint_label         : Y/N  - does a comment in the code reveal the weakness or the fix
Rate each row from the code and lines alone, without looking at the model's category (stratum) column."""
if A.kappa:
    def rd(p): return {r["id"]: r for r in csv.DictReader(open(p, encoding="utf-8-sig"))}
    a, b = rd(A.kappa[0]), rd(A.kappa[1]); out = {}
    for col in ("gold_is_vulnerable_statement", "fix_only_context", "other_vulnerable_lines_missing", "prediction_acceptable", "comments_hint_label"):
        ids = [i for i in a if i in b and a[i][col].strip() and b[i][col].strip()]; n = len(ids)
        if not n: continue
        po = sum(a[i][col].strip().upper() == b[i][col].strip().upper() for i in ids) / n
        ca, cb = Counter(a[i][col].strip().upper() for i in ids), Counter(b[i][col].strip().upper() for i in ids); pe = sum(ca[k] * cb[k] for k in ca) / n ** 2
        out[col] = dict(n=n, agreement=round(po, 3), cohen_kappa=round((po - pe) / (1 - pe), 3) if pe < 1 else 1.0)
    print(json.dumps(out, indent=1)); json.dump(out, open(OUT / "manual_audit_kappa.json", "w"), indent=1); raise SystemExit
M = load_json(C.DATA_DIR / "meta_test.json"); te = load_json(C.DATA_DIR / "test_base_null.json")
pred = load_jsonl(C.RUNS_DIR / A.run / "pred" / "generated_predictions.jsonl")
strata = {}
for i, (m, p) in enumerate(zip(M, pred)):
    pp = is_vuln(p["predict"])
    if m["vul"]:
        G, P = lines_of(p["label"]), (lines_of(p["predict"]) if pp else []); k = "V_exact" if pp and Counter(G) == Counter(P) else ("V_detected_not_exact" if pp else "V_not_detected")
    else: k = "C_false_positive" if pp else "C_correct_clear"
    strata.setdefault(k, []).append(i)
rnd = random.Random(A.seed); per = A.n // len(strata); chosen = []
for k, v in strata.items(): chosen += [(k, i) for i in rnd.sample(v, min(per, len(v)))]
rnd.shuffle(chosen)
with open(OUT / "manual_audit_sheet.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["id", "stratum", "label", "code", "gold_lines", "model_output", "gold_is_vulnerable_statement", "fix_only_context", "other_vulnerable_lines_missing", "prediction_acceptable", "comments_hint_label", "notes"])
    for k, i in chosen:
        m, p = M[i], pred[i]; w.writerow([m["id"], k, "vulnerable" if m["vul"] else "clean", split_prompt(te[i]["input"])[1], "\n".join(lines_of(p["label"])) if m["vul"] else "", p["predict"], "", "", "", "", "", ""])
open(OUT / "manual_audit_CODEBOOK.txt", "w").write(CODEBOOK + "\n"); print({k: len(v) for k, v in strata.items()}, "sampled", len(chosen), "->", OUT / "manual_audit_sheet.csv")
