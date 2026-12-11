#!/usr/bin/env python
"""Quick demo: the four synthetic hard mixtures, 3 shared starts, all figures.

    python run_demo.py

Writes results_demo/ (CSV tables + figures).  Runs in well under a minute and
needs no external data.
"""
import sys

from kmeans_local_optimality.cli import main

if __name__ == "__main__":
    sys.exit(main(["--quick", "--n-init", "3", "--seed", "2026", "--out", "results_demo"]))
