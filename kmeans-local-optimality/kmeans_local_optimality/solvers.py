"""The four solvers (Lloyd, D-LO, Min-D-LO, BPS-2PLS) and the residual-gap audit."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple
import numpy as np
import time

from .lloyd import lloyd
from .one_point import apply_one_point_move, one_point_descent, one_point_gains
from .state import State, make_state, repair_empty_clusters, sq_dist_to_centroids, wcss
from .two_point import apply_two_point_move, screen_boundary_samples, two_point_search


@dataclass
class RunResult:
    labels: np.ndarray
    centroids: np.ndarray
    objective: float
    n_loyd_iters: int
    n_one_point_scans: int
    n_one_point_moves: int
    n_two_point_rounds: int
    n_pairs_evaluated: int
    boundary_sizes: List[int] = field(default_factory=list)
    seconds: float = 0.0
    trace: List[Tuple[str, float]] = field(default_factory=list)
    step_trace: List[Tuple[int, str, float]] = field(default_factory=list)
    # --- audit of what is still improvable at the returned partition -------------
    residual_one_point_gain: float = 0.0  # gain of the best single reassignment (>=0 if improvable)
    residual_two_point_gain: float = float("nan")  # gain of the best pair exchange
    residual_two_point_exact: bool = True  # False: the value comes from the safe screen

    @property
    def total_local_rounds(self) -> int:
        return self.n_one_point_scans + self.n_two_point_rounds


def residual_one_point_gain(state: State) -> float:
    """Gain of the best single-point reassignment still available at the current partition.

    This is the quantity that separates Lloyd's fixed point from a D-local optimum.
    """
    G = one_point_gains(state)
    return float(G.max()) if G.size else 0.0


def residual_two_point_gain(state: State) -> Tuple[float, int, int]:
    """Gain of the best pair exchange still available at the current partition.

    The boundary-point certificate of Lyu et al. is derived at D-local states, so the screened
    search is exact there.  At a partition that is not yet D-local the certificate may discard
    relevant samples, and the caller must fall back to the exhaustive search.
    """
    boundary, _ub = screen_boundary_samples(state, 0.0)
    gain, move, npairs = two_point_search(state, boundary)
    return gain, int(boundary.size), npairs


def audit_partition(state: State) -> Tuple[float, float]:
    """(residual one-point gain, residual two-point gain) of the given partition."""
    g1 = residual_one_point_gain(state)
    if g1 <= 1e-9:  # D-local: the certificate is valid, the screened search is exact
        g2, _, _ = residual_two_point_gain(state)
    else:
        g2 = float("nan")  # not D-local: an exhaustive search would be required
    return g1, g2


def solve_lloyd(X: np.ndarray, C0: np.ndarray) -> RunResult:
    """Method 1: Lloyd's algorithm."""
    t0 = time.perf_counter()
    state, iters, trace = lloyd(X, C0)
    steps = [(i, "lloyd", v) for i, v in enumerate(trace)]
    g1, g2 = audit_partition(state)
    return RunResult(
        labels=state.labels.copy(),
        centroids=state.centroids.copy(),
        objective=wcss(state),
        n_loyd_iters=iters,
        n_one_point_scans=0,
        n_one_point_moves=0,
        n_two_point_rounds=0,
        n_pairs_evaluated=0,
        seconds=time.perf_counter() - t0,
        trace=[("lloyd", v) for v in trace],
        step_trace=steps,
        residual_one_point_gain=g1,
        residual_two_point_gain=g2,
    )


def solve_d_local(X: np.ndarray, C0: np.ndarray, mode: str = "best") -> RunResult:
    """Method 2: LI et al. (2025), Algorithm 1 (LO-K-means) + Function 2 / Function 3.

    The outer loop is Lloyd's algorithm; *after* the partition has stopped changing, one
    one-point move is applied (first improvement for "first" = D-LO, best improvement for
    "best" = Min-D-LO), which makes the partition change again, so Lloyd resumes.  This is the
    structure of the paper's Algorithm 1 and of the reference MATLAB code (DLO_KM.m /
    MinDLO_KM.m).
    """
    t0 = time.perf_counter()
    k = C0.shape[0]
    n = X.shape[0]
    D = sq_dist_to_centroids(X, C0)
    state = make_state(X, np.argmin(D, axis=1), k)
    repair_empty_clusters(state)

    n_lloyd = n_scans = n_moves = 0
    step = 0
    steps: List[Tuple[int, str, float]] = [(0, "lloyd", wcss(state))]
    while True:
        # ---------------- Lloyd step: assignment + centroid update
        step += 1
        n_lloyd += 1
        prev = state.labels.copy()
        new_labels = np.argmin(state.D, axis=1)  # smallest index on ties (paper, Alg. 1 line 5)
        state.labels = new_labels
        repair_empty_clusters(state)
        state.sums = np.zeros_like(state.sums)
        np.add.at(state.sums, state.labels, X)
        state.counts = np.bincount(state.labels, minlength=k).astype(float)
        nz = state.counts > 0
        state.centroids[nz] = state.sums[nz] / state.counts[nz][:, None]
        state.D = sq_dist_to_centroids(X, state.centroids)
        steps.append((step, "lloyd", wcss(state)))
        if not np.array_equal(state.labels, prev):
            continue  # partition still moving -> run Lloyd again

        # ---------------- one-point local search (only when the partition is stable)
        step += 1
        n_scans += 1
        G = one_point_gains(state)
        if mode == "best":
            flat = int(np.argmax(G))
            i, a = divmod(flat, k)
            gain = float(G[i, a])
        else:
            gain = -np.inf
            i = a = -1
            for ii in range(n):
                cand = np.where(G[ii] > 1e-12)[0]
                if cand.size:
                    j = int(cand[0])  # first destination in cluster order
                    gain = float(G[ii, j])
                    i, a = ii, j
                    break
        if not np.isfinite(gain) or gain <= 1e-12:
            steps.append((step, "one_point", wcss(state)))
            break
        apply_one_point_move(state, i, a)
        n_moves += 1
        steps.append((step, "one_point", wcss(state)))

    g1, g2 = audit_partition(state)
    return RunResult(
        labels=state.labels.copy(),
        centroids=state.centroids.copy(),
        objective=wcss(state),
        n_loyd_iters=n_lloyd,
        n_one_point_scans=n_scans,
        n_one_point_moves=n_moves,
        n_two_point_rounds=0,
        n_pairs_evaluated=0,
        seconds=time.perf_counter() - t0,
        trace=[(k_, v) for _, k_, v in steps],
        step_trace=steps,
        residual_one_point_gain=g1,
        residual_two_point_gain=g2,
    )


def solve_bps_2pls(
    X: np.ndarray,
    C0: np.ndarray,
    use_screening: bool = True,
    one_point_mode: str = "best",
    max_rounds: int = 1000,
) -> RunResult:
    """Method 3: BPS-2PLS (paper Algorithm 2).

    Lloyd -> Min-D-LO descent -> [BPS screening] -> ExactPairSearch -> repeat.
    """
    t0 = time.perf_counter()
    state, iters, ltrace = lloyd(X, C0)
    steps: List[Tuple[int, str, float]] = [(i, "lloyd", v) for i, v in enumerate(ltrace)]
    n_scans = n_moves = n_rounds = n_pairs = 0
    boundary_sizes: List[int] = []
    pair_tol = 0.0
    counter = iters
    for _ in range(max_rounds):
        state, s, m, tr = one_point_descent(state, mode=one_point_mode)
        n_scans += s
        n_moves += m
        for q, v in enumerate(tr[1:]):
            steps.append((counter + q + 1, "one_point", v))
        counter += s
        steps.append((counter, "one_point", tr[-1]))
        if use_screening:
            boundary, _ub = screen_boundary_samples(state, pair_tol)
        else:
            boundary = np.arange(state.n)
        boundary_sizes.append(int(boundary.size))
        gain, move, npairs = two_point_search(state, boundary)
        n_pairs += npairs
        n_rounds += 1
        counter += 1
        if move is None or gain <= pair_tol:
            steps.append((counter, "two_point", wcss(state)))
            break
        apply_two_point_move(state, move)
        steps.append((counter, "two_point", wcss(state)))
    g1, g2 = audit_partition(state)
    return RunResult(
        labels=state.labels.copy(),
        centroids=state.centroids.copy(),
        objective=wcss(state),
        n_loyd_iters=iters,
        n_one_point_scans=n_scans,
        n_one_point_moves=n_moves,
        n_two_point_rounds=n_rounds,
        n_pairs_evaluated=n_pairs,
        boundary_sizes=boundary_sizes,
        seconds=time.perf_counter() - t0,
        trace=[("lloyd", v) for v in ltrace],
        step_trace=steps,
        residual_one_point_gain=g1,
        residual_two_point_gain=g2,
    )
