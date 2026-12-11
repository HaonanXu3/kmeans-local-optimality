"""Initial centres and the process-stable per-dataset seed (CRC32, not hash())."""

from __future__ import annotations

import numpy as np
import zlib

from .state import sq_dist_to_centroid


def init_centers(X: np.ndarray, k: int, method: str, rng: np.random.Generator) -> np.ndarray:
    """Initial centroids: "sample" (random distinct points) or "kmeans++"."""
    n = X.shape[0]
    if method == "sample":
        idx = rng.choice(n, size=k, replace=False)
        return X[idx].copy()
    if method == "kmeans++":
        centers = np.empty((k, X.shape[1]))
        first = rng.integers(n)
        centers[0] = X[first]
        closest = sq_dist_to_centroid(X, centers[0])
        for c in range(1, k):
            tot = closest.sum()
            if tot <= 0:
                idx = rng.choice(n, size=k - c, replace=False)
                centers[c:] = X[idx]
                break
            probs = closest / tot
            pick = rng.choice(n, p=probs)
            centers[c] = X[pick]
            closest = np.minimum(closest, sq_dist_to_centroid(X, centers[c]))
        return centers
    raise ValueError(f"unknown init method {method}")


def stable_seed(seed: int, name: str) -> int:
    """Deterministic per-dataset seed.

    ``hash()`` of a string is randomised per interpreter process, so it must not be used to
    derive seeds: otherwise re-running the experiment with the same ``--seed`` would produce
    different initialisations.  CRC32 is stable across processes and platforms.
    """
    return seed + 1000 * (zlib.crc32(name.encode("utf-8")) % 100000)
