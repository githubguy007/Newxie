"""Isolate each hardware simulation and its fake CircuitPython modules."""
from pathlib import Path
import subprocess
import sys

for script in sorted(Path(__file__).resolve().parent.glob("test_*.py")):
    print(script.name, flush=True)
    subprocess.run([sys.executable, "-B", str(script)], check=True)
