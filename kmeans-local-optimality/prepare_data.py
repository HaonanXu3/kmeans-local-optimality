#!/usr/bin/env python
"""Materialise the four synthetic hard mixtures into data/ as .npz files.

    python prepare_data.py

The mixtures are generated with fixed seeds, so the committed .npz files and a
fresh generation are identical; the experiment itself regenerates them in
memory (kmeans_local_optimality.data.build_datasets) and never reads the .npz.
The five real benchmarks are third-party .mat files inside
BPS-2PLS-codex-release.zip and are NOT redistributed here: place that zip in
data/ (or next to the repository) to enable them.  See data/README.md.
"""
import os

import numpy as np

from kmeans_local_optimality.data import make_hard_gmm

HERE = os.path.dirname(os.path.abspath(__file__))

SPECS = [
    dict(n=400, k=5, d=2, separation=1.0, seed=11, name="synth-2d-hard"),
    dict(n=600, k=8, d=10, separation=1.6, seed=12, name="synth-10d-hard"),
    dict(n=600, k=6, d=8, separation=1.4, seed=13, aniso=True, name="synth-aniso-hard"),
    dict(n=800, k=4, d=5, separation=1.8, seed=14, weights=[0.6, 0.2, 0.1, 0.1],
         name="synth-unbalanced"),
]

if __name__ == "__main__":
    out = os.path.join(HERE, "data")
    os.makedirs(out, exist_ok=True)
    for spec in SPECS:
        ds = make_hard_gmm(**spec)
        path = os.path.join(out, ds.name + ".npz")
        np.savez_compressed(path, X=ds.X, y=ds.y)
        print(f"wrote {path}  (n={ds.X.shape[0]}, d={ds.X.shape[1]}, k={ds.k})")
    zip_path = os.path.join(out, "BPS-2PLS-codex-release.zip")
    print("real benchmarks:", "present" if os.path.exists(zip_path)
          else "missing - put BPS-2PLS-codex-release.zip in data/ to enable them")
