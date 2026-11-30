r"""ROC curves from saved first-token scores. Run in the venv, from F:\New Results\study:
   python make_roc.py            (reads results\scores_multi\<tag>\{cond}_{vul|clean}.npy, column 0 = score)
Writes fig7_roc_frozen.png/pdf and fig8_roc_finetuned.png/pdf next to the script."""
import numpy as np, sys, pathlib
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(r"F:\phd_project\study2\full\results\scores_multi")
def folder(tag):
    return ROOT.parent / "scores" if tag == "3b_lf" else ROOT / tag   # primary 3B model (LLaMA-Factory template) is in results\scores
C = {'null':'#4D4D4D','retrieved':'#0072B2','random':'#E69F00','flipped':'#D55E00'}
L = {'null':'No exemplar','retrieved':'Retrieved','random':'Random','flipped':'Flipped label'}
def roc(pos, neg):
    s = np.concatenate([pos, neg]); y = np.r_[np.ones(len(pos)), np.zeros(len(neg))]
    o = np.argsort(-s, kind="mergesort"); s, y = s[o], y[o]
    tp = np.cumsum(y); fp = np.cumsum(1 - y)
    keep = np.r_[np.diff(s) != 0, True]            # one point per distinct score (ties handled)
    return np.r_[0, fp[keep] / len(neg)], np.r_[0, tp[keep] / len(pos)]
def auc(f, t): return (np.trapezoid if hasattr(np,'trapezoid') else np.trapz)(t, f)
def panel(ax, tag, title):
    for c in C:
        try:
            p = np.load(folder(tag)/f"{c}_vul.npy")[:, 0]; n = np.load(folder(tag)/f"{c}_clean.npy")[:, 0]
        except FileNotFoundError:
            print('missing', tag, c); continue
        f, t = roc(p, n); ax.plot(f, t, color=C[c], lw=1.6, label=f"{L[c]} (AUC {auc(f,t):.3f})")
    ax.plot([0,1],[0,1],color="#999",lw=.8,ls="--"); ax.set_xlabel("False-positive rate"); ax.set_title(title, fontsize=9, loc="left"); ax.legend(frameon=False, fontsize=7.5, loc="lower right")
def sheet(items, name, ncols):
    fig, axs = plt.subplots(1, ncols, figsize=(3.6*ncols, 3.4), sharey=True); axs = np.atleast_1d(axs)
    for ax, (tag, title) in zip(axs, items): panel(ax, tag, title)
    axs[0].set_ylabel("True-positive rate"); fig.tight_layout(); fig.savefig(name+".png", dpi=300); fig.savefig(name+".pdf")
sheet([("3b_lf","Qwen2.5-Coder-3B (LLaMA-Factory)"),("q15b","Qwen2.5-Coder-1.5B"),("q7b","Qwen2.5-Coder-7B (4-bit)")], "fig7_roc_frozen", 3)
sheet([("ft_null_s11","Trained without exemplars (seed 11)"),("ft_retrieved_s11","Trained with exemplars (seed 11)")], "fig8_roc_finetuned", 2)
print("done")
