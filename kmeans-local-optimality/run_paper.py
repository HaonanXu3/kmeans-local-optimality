#!/usr/bin/env python
"""Reproduce every number and figure of the report.

    python run_paper.py

Runs all nine datasets (four synthetic mixtures + five released benchmarks)
from ten shared initialisations each, with the certificate audit and the
boundary-screening ablation, then copies the figures into plots/.
The five real benchmarks require BPS-2PLS-codex-release.zip; see data/README.md.
Without the zip only the synthetic part runs (the report's real-data rows are
then skipped, not silently replaced).
"""
import os
import shutil
import sys

from kmeans_local_optimality.cli import main

HERE = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    code = main(["--n-init", "10", "--seed", "2026", "--out", "results"])
    src = os.path.join(HERE, "results", "figures")
    dst = os.path.join(HERE, "plots")
    if code == 0 and os.path.isdir(src):
        os.makedirs(dst, exist_ok=True)
        for name in os.listdir(src):
            shutil.copy2(os.path.join(src, name), os.path.join(dst, name))
        print(f"figures copied to {dst}")
    sys.exit(code)
