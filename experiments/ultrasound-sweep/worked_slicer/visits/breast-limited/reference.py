"""Replay the bilateral breast reference with the focused left declarations."""

from pathlib import Path
from runpy import run_path

SHARED = Path(__file__).resolve().parent.parent / "breast-supplemental-screening/reference.py"
run_gate = run_path(str(SHARED))["run_gate"]
