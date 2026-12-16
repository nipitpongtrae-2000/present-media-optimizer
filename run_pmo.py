"""Entry used by bin/pmo: runs the pmo package that sits next to this file (no install needed)."""
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
runpy.run_module("pmo", run_name="__main__", alter_sys=True)
