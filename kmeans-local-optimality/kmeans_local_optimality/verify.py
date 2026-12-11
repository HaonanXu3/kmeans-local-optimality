"""Independent brute-force verifiers and the run-time self-test."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple
import numpy as np

from .one_point import one_point_descent, one_point_gains
from .solvers import solve_bps_2pls, solve_d_local, solve_lloyd
from .state import make_state
from .two_point import screen_boundary_samples, two_point_search


def brute_force_wcss(X: np.ndarray, labels: np.ndarray, k: int) -> float:
    """WCSS recomputed from the raw data (independent of any incremental bookkeeping)."""
    total = 0.0
    for c in range(k):
        m = labels == c
        if not np.any(m):
            continue
        Z = X[m]
        total += float(((Z - Z.mean(axis=0)) ** 2).sum())
    return total


def brute_force_two_point_move(
    X: np.ndarray, labels: np.ndarray, k: int
) -> Tuple[float, Optional[Tuple[int, int, int, int]]]:
    """Brute-force two-point check: enumerate every pair and every *connected* destination
    assignment and evaluate the objective by direct recomputation.

    This is an implementation-independent reference for the closed-form gains used by the
    fast two-point search (paper Table 1) and for the boundary-point screening.
    """
    n = X.shape[0]
    base = brute_force_wcss(X, labels, k)
    counts = np.bincount(labels, minlength=k)
    sums = np.zeros((k, X.shape[1]))
    np.add.at(sums, labels, X)

    best_gain = 0.0
    best_move = None
    for i in range(n):
        for j in range(i + 1, n):
            si = int(labels[i])
            sj = int(labels[j])
            for di in range(k):
                if di == si:
                    continue
                for dj in range(k):
                    if dj == sj:
                        continue
                    # connectedness of the transfer graph
                    edges = [(si, di), (sj, dj)]
                    nodes = {si, di, sj, dj}
                    parent = {v: v for v in nodes}

                    def find(v):
                        while parent[v] != v:
                            parent[v] = parent[parent[v]]
                            v = parent[v]
                        return v

                    for u, v in edges:
                        ru, rv = find(u), find(v)
                        if ru != rv:
                            parent[ru] = rv
                    if len({find(v) for v in nodes}) != 1:
                        continue
                    # feasibility: no cluster may become empty
                    new_counts = counts.copy()
                    new_counts[si] -= 1
                    new_counts[sj] -= 1
                    new_counts[di] += 1
                    new_counts[dj] += 1
                    if np.any(new_counts < 1):
                        continue
                    new_sums = sums.copy()
                    new_sums[si] -= X[i]
                    new_sums[sj] -= X[j]
                    new_sums[di] += X[i]
                    new_sums[dj] += X[j]
                    new_labels = labels.copy()
                    new_labels[i] = di
                    new_labels[j] = dj
                    val = brute_force_wcss(X, new_labels, k)
                    gain = base - val
                    if gain > best_gain + 1e-9:
                        best_gain = gain
                        best_move = (i, di, j, dj)
    return best_gain, best_move


def verify_d_local(X: np.ndarray, labels: np.ndarray, k: int) -> float:
    """Largest one-point gain of the given partition (should be <= 0 for a D-local optimum)."""
    state = make_state(X, labels, k)
    G = one_point_gains(state)
    return float(G.max()) if G.size else 0.0


def self_test(verbose: bool = True) -> bool:
    """Validate the fast closed-form kernels against independent brute force.

    Checks
      (a) one-point gains  vs. direct recomputation of the objective,
      (b) two-point gains   vs. brute force over *all* pairs and connected configurations,
      (c) boundary-point screening does not change the optimal two-point move,
      (d) end-to-end: the solvers terminate at states that satisfy their optimality
          certificate (D-local for D-LO / Min-D-LO, two-point local for BPS-2PLS).
    """
    rng = np.random.default_rng(0)
    ok = True

    for trial in range(6):
        n = int(rng.integers(60, 120))
        d = int(rng.integers(2, 6))
        k = int(rng.integers(3, 6))
        X = rng.normal(size=(n, d)) * rng.uniform(0.5, 2.0)
        # start from a random partition, then descend to a D-local state (the regime in which
        # the boundary-point certificate of the paper is defined)
        labels = rng.integers(0, k, size=n)
        for c in range(k):
            if not np.any(labels == c):
                labels[int(rng.integers(0, n))] = c
        state = make_state(X, labels, k)
        state, _, _, _ = one_point_descent(state, mode="best")

        base = brute_force_wcss(X, state.labels, k)
        # --- (a) one-point gains vs direct recomputation
        G = one_point_gains(state)
        for i in range(min(n, 12)):
            for a in range(k):
                if a == state.labels[i] or state.counts[state.labels[i]] <= 1:
                    continue
                new_labels = state.labels.copy()
                new_labels[i] = a
                gain = base - brute_force_wcss(X, new_labels, k)
                if abs(G[i, a] - gain) > 1e-7 * max(1.0, abs(gain)):
                    ok = False
                    print(f"[FAIL] one-point gain mismatch trial {trial}: {G[i, a]} vs {gain}")
        if float(G.max()) > 1e-8 * max(1.0, abs(base)):
            ok = False
            print(f"[FAIL] state is not D-local (trial {trial}, gain {G.max()})")

        # --- (b) two-point closed-form gains vs brute force (all pairs)
        best_formula, _, _ = two_point_search(state, np.arange(n))
        best_brute, best_brute_move = brute_force_two_point_move(X, state.labels, k)
        if abs(best_formula - best_brute) > 1e-7 * max(1.0, abs(best_brute)):
            ok = False
            print(
                f"[FAIL] two-point gain mismatch trial {trial}: formula {best_formula} vs brute {best_brute}"
            )
        # --- (c) screening safety: the screened search must find the same optimum
        boundary, _ = screen_boundary_samples(state, 0.0)
        best_screen, screen_move, _ = two_point_search(state, boundary)
        if abs(best_screen - best_brute) > 1e-7 * max(1.0, abs(best_brute)):
            ok = False
            print(
                f"[FAIL] screening changed the optimum trial {trial}: "
                f"screened {best_screen} vs brute {best_brute} (|B|={len(boundary)}/{n})"
            )
        if best_brute_move is not None:
            if best_brute_move[0] not in set(boundary.tolist()) or best_brute_move[2] not in set(
                boundary.tolist()
            ):
                ok = False
                print(f"[FAIL] screening discarded an improving pair (trial {trial})")
        if verbose:
            print(
                f"  trial {trial}: n={n} d={d} k={k}  |B|={len(boundary)}/{n} "
                f"({100 * (1 - len(boundary) / n):.1f}% pruned)  "
                f"best two-point gain = {best_brute:.6f} (brute) / {best_formula:.6f} (formula)"
            )

    # --- (d) end-to-end certificates
    for trial in range(3):
        n, d, k = 120, 4, 4
        X = rng.normal(size=(n, d))
        C0 = X[rng.choice(n, size=k, replace=False)].copy()
        res_d = solve_d_local(X, C0, mode="best")
        g_d = verify_d_local(X, res_d.labels, k)
        if g_d > 1e-8 * max(1.0, abs(res_d.objective)):
            ok = False
            print(f"[FAIL] D-LO output is not D-local (trial {trial}, gain {g_d})")
        res_b = solve_bps_2pls(X, C0, use_screening=True)
        g_d2 = verify_d_local(X, res_b.labels, k)
        if g_d2 > 1e-8 * max(1.0, abs(res_b.objective)):
            ok = False
            print(f"[FAIL] BPS-2PLS output is not D-local (trial {trial}, gain {g_d2})")
        g2, move2 = brute_force_two_point_move(X, res_b.labels, k)
        if g2 > 1e-8 * max(1.0, abs(res_b.objective)):
            ok = False
            print(f"[FAIL] BPS-2PLS output is not two-point local (trial {trial}, gain {g2})")
        if verbose:
            print(
                f"  e2e trial {trial}: Lloyd/D-LO/BPS WCSS = "
                f"{solve_lloyd(X, C0).objective:.6f} / {res_d.objective:.6f} / {res_b.objective:.6f}"
                f"   (two-point residual gain {g2:.2e})"
            )
    print("SELF-TEST:", "PASSED" if ok else "FAILED")
    return ok
