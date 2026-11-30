"""
Central configuration. EDIT ONLY THE 'USER SETTINGS' BLOCK.  Everything else is derived.
Run order:  step1_build_data.py -> step2_run_experiments.py -> step3_analyze.py -> step4_package.py
"""
import os, sys
from pathlib import Path

# ============================ USER SETTINGS ============================
# Folder where `llamafactory` is installed (the repo that contains your custom 'vuln_detector' template).
LLAMAFACTORY_DIR = Path(os.environ.get("STUDY_LF_DIR", r"F:\phd_project\LlamaFactory"))
# Folder holding the four SOURCE json files (the ones already used for the first study).
SRC_DIR = Path(os.environ.get("STUDY_SRC_DIR", r"F:\phd_project\LlamaFactory\data"))
# All new data, adapters, predictions and results are written here (needs ~60 GB free).
WORK_ROOT = Path(os.environ.get("STUDY_WORK_DIR", r"F:\phd_project\study2"))

# Python that has LLaMA-Factory + CUDA torch installed. Leave "" to use the PyCharm interpreter.
# Example: r"C:\\Users\\YOU\\anaconda3\\envs\\llama\\python.exe"   (run find_llamafactory_python.py to locate it)
LF_PYTHON = os.environ.get("STUDY_LF_PYTHON", "")

MODEL = "Qwen/Qwen2.5-Coder-3B-Instruct"     # HF id or local folder
TEMPLATE = "vuln_detector"                    # your custom LLaMA-Factory template (kept identical to study 1)
SEEDS = [11, 22, 33]                          # >=3 seeds => seed variance is measured (do not change after seeing results)
# ======================================================================

SMOKE = os.environ.get("STUDY_SMOKE", "0") == "1"      # tiny end-to-end test run (see README)
WORK_DIR = WORK_ROOT / ("smoke" if SMOKE else "full")
DATA_DIR = WORK_DIR / "data"
RUNS_DIR = WORK_DIR / "runs"           # adapters + predictions
CFG_DIR = WORK_DIR / "configs"
LOG_DIR = WORK_DIR / "logs"
RESULTS_DIR = WORK_DIR / "results"

SOURCE_FILES = dict(
    train_pos="train_base_prepared_only_vulnerable.json",
    train_bin="train_base_prepared_binary_classification.json",
    test_pos="test_base_prepared_only_vulnerable.json",
    test_bin="test_base_prepared_binary_classification.json",
)

# ----- data construction -----
DATA_SEED = 2026
MAX_TOKENS = 3072            # samples whose longest prompt+target exceeds this are removed from ALL conditions
MAX_EXEMPLAR_LINES = 50      # retrieved exemplar is truncated to its first N lines
INDEX_SCOPE = "all"          # retrieval index: 'all' training functions (labeled) or 'vulnerable' only
EMBEDDER = "auto"            # 'auto' = sentence-transformers all-MiniLM-L6-v2 if importable, else TF-IDF (reported)
ST_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
SMOKE_N = dict(train=40, test=20)

# ----- training (identical for every condition; same as study 1 defaults) -----
LORA_RANK, LORA_ALPHA, LR, EPOCHS = 4, 16, 1.0e-4, (1.0 if SMOKE else 5.0)
TRAIN_BS, GRAD_ACC, CUTOFF_LEN = 2, 8, MAX_TOKENS + 256
EVAL_BS, MAX_NEW_TOKENS = 16, (256 if SMOKE else 1024)

# ----- experiment design (PRE-SPECIFIED; do not edit after seeing results) -----
# condition -> (strategy, context). 'context' decides what the prompt's context block contains.
CONDITIONS = {
    "null":        ("base", "null"),          # matched no-retrieval baseline (same template, empty context)
    "retrieved":   ("base", "retrieved"),     # top-1 labeled neighbour (leave-CVE-out)
    "random":      ("base", "random"),        # random labeled training function (same format)
    "unannotated": ("base", "unannotated"),   # retrieved code only, no label / vulnerable lines
    "comments":    ("comments", "null"),      # comment stripping
    "neutral":     ("neutral", "null"),       # identifier neutralisation
    "linenum":     ("linenum", "null"),       # line-number formatting
}
EXTRA_RUNS = ["vulonly_retrieved"]            # trained on vulnerable samples only (same prompts as 'retrieved')
UNTUNED = "untuned_null"                      # zero-shot reference, no adapter
if SMOKE:
    CONDITIONS = {k: v for k, v in CONDITIONS.items() if k in ("null", "retrieved")}
    EXTRA_RUNS, SEEDS = [], SEEDS[:1]
PRIMARY_CONTRASTS = [  # (A, B) = exact(A) - exact(B); Holm-corrected within each family
    ("retrieval", [("retrieved", "null"), ("retrieved", "random"), ("retrieved", "unannotated")]),
    ("strategy",  [("comments", "null"), ("neutral", "null"), ("linenum", "null")]),
]
BOOT_B, BOOT_SEED, PARTIAL_TAU = 10000, 20261004, 0.75
LF_PY = LF_PYTHON or sys.executable
LF_COMMAND = [LF_PY, "-m", "llamafactory.cli"]
