"""One-point (D-local) check of Li, Metel & Takeda (ICML 2025): gains, moves, descent."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple
import numpy as np

from .state import State, refresh_clusters, wcss


def one_point_gains(state: State) -> np.ndarray:
    """Gain matrix G[i, a] = n_{z_i}/(n_{z_i}-1) * D_i,z_i  -  n_a/(n_a+1) * D_i,a.

    Positive = the one-point move  i: z_i -> a  improves the objective (paper Eq. 4).
    Infeasible moves (a == z_i or a singleton source cluster) are masked with -inf.
    """
    counts = state.counts
    z = state.labels
    removal = counts[z] / np.maximum(counts[z] - 1.0, 1.0) * state.D[np.arange(state.n), z]
    removal[counts[z] <= 1] = -np.inf  # cannot empty the source cluster
    insertion = counts / (counts + 1.0) * state.D  # (n, k)
    G = removal[:, None] - insertion
    G[np.arange(state.n), z] = -np.inf
    return G


def apply_one_point_move(state: State, i: int, a: int) -> None:
    s = int(state.labels[i])
    if s == a:
        return
    state.sums[s] -= state.X[i]
    state.counts[s] -= 1
    state.sums[a] += state.X[i]
    state.counts[a] += 1
    state.labels[i] = a
    refresh_clusters(state, [s, a])


def one_point_descent(
    state: State,
    mode: str = "best",
    tol: float = 1e-12,
    max_scans: int = 1_000_000,
) -> Tuple[State, int, int, List[float]]:
    """D-local descent.

    mode = "best"  -> Min-D-LO (best improvement,  paper Function 3)
    mode = "first" -> D-LO     (first improvement, paper Function 2)

    Returns (state, n_scans, n_accepted_moves, objective_trace).
    """
    n_scans = 0
    n_moves = 0
    trace = [wcss(state)]
    while n_scans < max_scans:
        n_scans += 1
        G = one_point_gains(state)
        if mode == "best":
            flat = int(np.argmax(G))
            i, a = divmod(flat, state.k)
            best_gain = float(G[i, a])
        else:  # first improvement in sample order (paper Function 2: scan (n, k2) and stop at the
            # first adjacent point that decreases the loss)
            best_gain = -np.inf
            i = a = -1
            for ii in range(state.n):
                row = G[ii]
                cand = np.where(row > tol)[0]
                if cand.size:
                    j = int(cand[0])  # first destination in cluster order
                    best_gain = float(row[j])
                    i, a = ii, j
                    break
        if not np.isfinite(best_gain) or best_gain <= tol:
            break
        apply_one_point_move(state, i, a)
        n_moves += 1
        trace.append(wcss(state))
    return state, n_scans, n_moves, trace
