"""Backward-compatible entry point. Prefer apply_fix.py."""
from pathlib import Path
import runpy
runpy.run_path(str(Path(__file__).with_name("apply_fix.py")), run_name="__main__")
