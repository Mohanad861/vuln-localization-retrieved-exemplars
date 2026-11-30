"""Finds Python environments on this PC that can import llamafactory + CUDA torch. Run it from PyCharm or: python find_llamafactory_python.py"""
import os, shutil, subprocess, sys
from pathlib import Path
cands = set()
exe = shutil.which("llamafactory-cli")
if exe:
    sc = Path(exe).parent; cands.add(sc / "python.exe"); print("llamafactory-cli found at:", exe)
home = Path.home()
for base in [home / "anaconda3", home / "miniconda3", Path("C:/ProgramData/anaconda3"), Path("C:/ProgramData/miniconda3"), home / ".conda", home / "AppData/Local/anaconda3"]:
    if base.exists():
        cands.add(base / "python.exe")
        for e in (base / "envs").glob("*") if (base / "envs").exists() else []: cands.add(e / "python.exe")
for root in [Path("F:/"), Path("D:/"), Path("C:/Users") / home.name]:
    if not root.exists(): continue
    for depth in ("*", "*/*", "*/*/*"):
        try:
            for p in root.glob(depth + "/Scripts/python.exe"): cands.add(p)
        except Exception: pass
code = "import torch,llamafactory;print('OK', torch.__version__, torch.cuda.is_available())"
found = False
for c in sorted(cands):
    if not c.exists(): continue
    try: r = subprocess.run([str(c), "-c", code], capture_output=True, text=True, timeout=120)
    except Exception as e: continue
    ok = r.returncode == 0
    print(("[WORKS] " if ok else "[no]    ") + str(c) + ("  -> " + r.stdout.strip() if ok else ""))
    found |= ok
print()
print("Copy a [WORKS] path with 'cuda True' into LF_PYTHON in config.py." if found else
      "No environment has llamafactory. Install it:\n  cd /d F:\\phd_project\\LlamaFactory\n  pip install -e \".[torch,metrics]\"\nthen install the CUDA torch build and run this script again.")
