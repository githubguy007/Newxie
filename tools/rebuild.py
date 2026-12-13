"""Regenerate all six themes and the optional microSD frame banks."""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
for script in ("themes/build.py", "themes/nixie/build.py", "themes/in14/build.py",
               "themes/arcade/build.py", "tools/build_sd.py"):
    print(script, flush=True)
    subprocess.run([sys.executable, "-B", str(root / script)], cwd=root, check=True)
