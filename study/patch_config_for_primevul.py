"""Run ONCE in the folder that contains your config.py:  python patch_config_for_primevul.py
Adds two optional environment overrides (STUDY_SEEDS, STUDY_CONDS) to config.py. Nothing changes when they are not set.
A backup config.py.bak_before_pv is written first. Safe to run twice."""
import re, shutil, sys
from pathlib import Path
p = Path("config.py")
if not p.exists(): sys.exit("config.py not found here. Open PowerShell in the folder that contains config.py (e.g. F:\\New Results\\study) and run again.")
t = p.read_bytes().decode("utf-8")
if "STUDY_CONDS" in t and "STUDY_SEEDS" in t: sys.exit("Already patched. Nothing to do.")
nl = "\r\n" if "\r\n" in t else "\n"
shutil.copy(p, "config.py.bak_before_pv")
t2, n1 = re.subn(r"^SEEDS = \[11, 22, 33\]", 'SEEDS = [int(s) for s in os.environ["STUDY_SEEDS"].split(",")] if os.environ.get("STUDY_SEEDS") else [11, 22, 33]', t, count=1, flags=re.M)
add = ('if os.environ.get("STUDY_CONDS"):' + nl + '    CONDITIONS = {k: v for k, v in CONDITIONS.items() if k in os.environ["STUDY_CONDS"].split(",")}; EXTRA_RUNS = []' + nl)
t3, n2 = re.subn(r"^if SMOKE:\s*\r?\n\s*CONDITIONS =", lambda m: add + m.group(0), t2, count=1, flags=re.M)
if n1 != 1 or n2 != 1: sys.exit(f"Could not patch automatically (matches: seeds={n1}, conds={n2}). Send me your config.py and I will patch it.")
p.write_bytes(t3.encode("utf-8")); print("config.py patched. Backup: config.py.bak_before_pv")
