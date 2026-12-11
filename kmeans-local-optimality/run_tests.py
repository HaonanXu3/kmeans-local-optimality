#!/usr/bin/env python
"""Correctness checks: closed-form gains vs. independent brute-force enumeration.

    python run_tests.py

Exits non-zero if any check fails.  This is what CI runs first.
"""
import sys

from kmeans_local_optimality.verify import self_test

if __name__ == "__main__":
    sys.exit(0 if self_test() else 1)
