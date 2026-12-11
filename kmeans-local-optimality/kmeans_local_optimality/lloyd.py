"""Lloyd's algorithm: batch assignment + centroid update (Selim & Ismail 1984)."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple
import numpy as np

from .state import State, make_state, repair_empty_clusters, sq_dist_to_centroids, wcss


def lloyd(X: np.ndarray, C0: np.ndarray, max_iter: int = 1000) -> Tuple[State, int, List[float]]:
    """Batch Lloyd (Selim & Ismail 1984).

    Ties in the assignment are resolved by keeping the current label when it is tied with the
    best one (matches the reference implementation and avoids empty-cluster cycling).

    Returns the final state, the number of Lloyd iterations and the objective trace.
    """
    k = C0.shape[0]
    D = sq_dist_to_centroids(X, C0)
    labels = np.argmin(D, axis=1)
    state = make_state(X, labels, k)
    repair_empty_clusters(state)

    trace = [wcss(state)]
    n_iter = 0
    for _ in range(max_iter):
        n_iter += 1
        # centroid update
        state.sums = np.zeros_like(state.sums)
        np.add.at(state.sums, state.labels, X)
        state.counts = np.bincount(state.labels, minlength=k).astype(float)
        nz = state.counts > 0
        state.centroids[nz] = state.sums[nz] / state.counts[nz][:, None]
        state.D = sq_dist_to_centroids(X, state.centroids)

        # assignment update (stable ties)
        new_labels = np.argmin(state.D, axis=1)
        own = state.D[np.arange(X.shape[0]), state.labels]
        best = state.D[np.arange(X.shape[0]), new_labels]
        keep = own <= best
        new_labels[keep] = state.labels[keep]
        state.labels = new_labels
        repair_empty_clusters(state)

        trace.append(wcss(state))
        if np.array_equal(state.labels, labels):
            break
        labels = state.labels.copy()
    return state, n_iter, trace
