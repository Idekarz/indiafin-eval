import os, sys, glob
from pathlib import Path
print("="*60); print("1. CURRENT DIRECTORY"); print("="*60)
cwd = Path.cwd(); print(f"   cwd: {cwd}")
q = cwd/"data"/"questions"/"questions.jsonl"
if q.exists():
    n = sum(1 for l in q.read_text(encoding="utf-8").splitlines() if l.strip())
    print(f"   questions.jsonl here: YES, {n} lines")
else:
    print("   questions.jsonl here: NO")
print(); print("="*60); print("2. WHERE PYTHON IMPORTS THE PACKAGE FROM"); print("="*60)
try:
    import indiafin_eval
    pkg = Path(indiafin_eval.__file__).parent
    print(f"   package dir: {pkg}")
    repo = pkg.parent.parent
    pq = repo/"data"/"questions"/"questions.jsonl"
    if pq.exists():
        n = sum(1 for l in pq.read_text(encoding="utf-8").splitlines() if l.strip())
        print(f"   its questions.jsonl: YES, {n} lines")
    else:
        print("   its questions.jsonl: NO  <-- this is why the eval fails")
    match = pkg.parent.parent.resolve() == cwd.resolve()
    print(f"   matches current dir: {'YES' if match else 'NO  <-- MISMATCH is the bug'}")
except Exception as e:
    print(f"   import failed: {e}")
print(); print("="*60); print("3. ALL COPIES UNDER ~/Downloads"); print("="*60)
found = []
for pp in glob.glob(str(Path.home()/"Downloads"/"**"/"pyproject.toml"), recursive=True):
    root = Path(pp).parent
    if (root/"src"/"indiafin_eval").exists():
        qf = root/"data"/"questions"/"questions.jsonl"
        n = (sum(1 for l in qf.read_text(encoding="utf-8").splitlines() if l.strip()) if qf.exists() else 0)
        found.append((root, n))
for root, n in found:
    print(f"   {root}  [{n} questions]" if n else f"   {root}  [NO questions file]")
if len(found) > 1:
    print("\n   >>> Multiple copies. Keep the one with 20 questions; work only from it.")
