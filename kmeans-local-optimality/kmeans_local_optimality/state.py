"""Clustering state and elementary primitives (cached sums / counts / distances)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple
import math
import numpy as np


TWO_PI = 2.0 * math.pi


@dataclass
class State:
    """Mutable k-means state: partition, centroids, cached squared distances D."""

    X: np.ndarray  # (n, d) samples
    labels: np.ndarray  # (n,)   int cluster index in [0, k)
    centroids: np.ndarray  # (k, d)
    sums: np.ndarray  # (k, d) cluster sums  s_l = sum_{i in I_l} x_i
    counts: np.ndarray  # (k,)   cluster sizes n_l
    D: np.ndarray  # (n, k)  squared distances D_i,l = ||x_i - mu_l||^2

    @property
    def n(self) -> int:
        return self.X.shape[0]

    @property
    def k(self) -> int:
        return self.centroids.shape[0]


def sq_dist_to_centroid(X: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Squared euclidean distance of every row of X to a single centroid c."""
    d = X - c
    return np.einsum("ij,ij->i", d, d)


def sq_dist_to_centroids(X: np.ndarray, C: np.ndarray) -> np.ndarray:
    """Squared euclidean distances, shape (n, k).  Uses the ||x||^2 + ||c||^2 - 2 x.c expansion."""
    xn = np.einsum("ij,ij->i", X, X)[:, None]
    cn = np.einsum("ij,ij->i", C, C)[None, :]
    D = xn + cn - 2.0 * (X @ C.T)
    np.maximum(D, 0.0, out=D)
    return D


def make_state(X: np.ndarray, labels: np.ndarray, k: int) -> State:
    """Build a State from a partition (centroids = cluster means)."""
    n = X.shape[0]
    counts = np.bincount(labels, minlength=k).astype(float)
    sums = np.zeros((k, X.shape[1]))
    np.add.at(sums, labels, X)
    centroids = np.zeros_like(sums)
    nz = counts > 0
    centroids[nz] = sums[nz] / counts[nz][:, None]
    D = sq_dist_to_centroids(X, centroids)
    return State(X=X, labels=labels.copy(), centroids=centroids, sums=sums, counts=counts, D=D)


def wcss(state: State) -> float:
    """Within-cluster sum of squares, computed from residuals (cancellation-free)."""
    resid = state.X - state.centroids[state.labels]
    return float(np.einsum("ij,ij->", resid, resid))


def objective_from_stats(sums: np.ndarray, counts: np.ndarray, ssq: np.ndarray) -> float:
    """WCSS = sum_l ( ssq_l - ||s_l||^2 / n_l )   (algebraically identical, used by the verifier)."""
    with np.errstate(invalid="ignore", divide="ignore"):
        contrib = ssq - np.einsum("ij,ij->i", sums, sums) / np.where(counts > 0, counts, 1.0)
    contrib = np.where(counts > 0, contrib, 0.0)
    return float(contrib.sum())


def refresh_clusters(state: State, clusters: Sequence[int]) -> None:
    """Recompute centroids and the corresponding columns of D for the given clusters."""
    for c in clusters:
        if state.counts[c] > 0:
            state.centroids[c] = state.sums[c] / state.counts[c]
        state.D[:, c] = sq_dist_to_centroid(state.X, state.centroids[c])


def repair_empty_clusters(state: State) -> int:
    """Move samples into empty clusters (port of the MATLAB repairEmptyClusters).

    The sample with the largest removal gain is moved; its old cluster must stay non-empty.
    """
    n_moved = 0
    k = state.k
    empty = np.where(state.counts == 0)[0]
    for target in empty:
        own = state.D[np.arange(state.n), state.labels]
        gain = own * state.counts[state.labels] / np.maximum(state.counts[state.labels] - 1.0, 1.0)
        gain[state.counts[state.labels] <= 1] = -np.inf
        s = int(np.argmax(gain))
        if not np.isfinite(gain[s]):
            break
        source = state.labels[s]
        state.sums[source] -= state.X[s]
        state.counts[source] -= 1
        state.sums[target] += state.X[s]
        state.counts[target] = 1
        state.labels[s] = target
        refresh_clusters(state, [source, target])
        n_moved += 1
    return n_moved
