"""Two-point check of Lyu, Xiao & Jia (2026): upper envelopes, boundary-point screening,
the six connected move configurations and the exact pair search.  Port of bps2plsCore.m."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple
import numpy as np

from .state import State, refresh_clusters, sq_dist_to_centroids


def build_upper_envelope(slopes: np.ndarray, intercepts: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Upper envelope of a family of affine functions (paper Appendix D).

    Returns (slopes, intercepts, starts): on [starts[i], starts[i+1]) the i-th line is maximal.
    """
    ok = np.isfinite(slopes) & np.isfinite(intercepts)
    slopes = np.asarray(slopes, dtype=float)[ok]
    intercepts = np.asarray(intercepts, dtype=float)[ok]
    if slopes.size == 0:
        return np.zeros(0), np.zeros(0), np.zeros(0)
    order = np.argsort(slopes, kind="stable")
    slopes = slopes[order]
    intercepts = intercepts[order]
    # identical slopes -> keep the largest intercept
    uniq_s, idx = np.unique(slopes, return_index=True)
    uniq_i = np.maximum.reduceat(intercepts, idx)
    slopes, intercepts = uniq_s, uniq_i

    m = slopes.size
    ss = np.empty(m)
    si = np.empty(m)
    st = np.empty(m)
    sz = 0
    for t in range(m):
        sl = slopes[t]
        it = intercepts[t]
        if sz == 0:
            sz = 1
            ss[0], si[0], st[0] = sl, it, -np.inf
            continue
        x = (si[sz - 1] - it) / (sl - ss[sz - 1])
        while sz > 1 and x <= st[sz - 1]:
            sz -= 1
            x = (si[sz - 1] - it) / (sl - ss[sz - 1])
        sz += 1
        ss[sz - 1], si[sz - 1], st[sz - 1] = sl, it, x
    return ss[:sz], si[:sz], st[:sz]


def query_upper_envelope(
    hull: Tuple[np.ndarray, np.ndarray, np.ndarray], r: np.ndarray
) -> np.ndarray:
    """Query the upper envelope at the scalar radii r (vectorised, order preserving)."""
    slopes, intercepts, starts = hull
    r = np.asarray(r, dtype=float)
    if slopes.size == 0:
        return np.full(r.shape, -np.inf)
    if slopes.size == 1:
        return slopes[0] * r + intercepts[0]
    radii = np.sort(r, kind="stable")
    pos = np.searchsorted(starts[1:], radii, side="right")
    values = slopes[pos] * radii + intercepts[pos]
    out = np.empty_like(values)
    out[np.argsort(r, kind="stable")] = values
    return out


def screen_boundary_samples(state: State, pair_tol: float) -> Tuple[np.ndarray, np.ndarray]:
    """Boundary-point certificate (paper Eq. 18).

    Returns (boundary_indices, sample_upper_bound) where sample_upper_bound[i] upper-bounds the
    gain of every feasible connected two-point move that involves sample i.  A sample is retained
    iff its bound is > -pair_tol; every improving pair is retained (safety of the screen).
    """
    X, D, labels, counts = state.X, state.D, state.labels, state.counts
    n, k = state.n, state.k
    C = state.centroids
    ub = np.full(n, -np.inf)

    own = D[np.arange(n), labels]
    source_size = counts[labels]
    removal_gain = np.where(source_size > 1, source_size / np.maximum(source_size - 1.0, 1.0) * own, np.inf)
    insertion_cost = counts / (counts + 1.0) * D  # A_b(i)

    # top-3 insertion costs per sample (paper Sec. 5)
    num_top = min(3, k)
    top_idx = np.argsort(insertion_cost, axis=1, kind="stable")[:, :num_top]
    top_costs = np.take_along_axis(insertion_cost, top_idx, axis=1)

    members_by_cluster = [np.where(labels == c)[0] for c in range(k)]
    center_dist = sq_dist_to_centroids(C, C)  # ||mu_a - mu_b||^2
    max_distance = D.max(axis=0)

    movable = counts > 1
    n_movable = int(movable.sum())
    # hasThird[a, b] = exists a third movable cluster besides a and b
    has_third = (n_movable - movable.astype(int)[:, None] - movable.astype(int)[None, :]) > 0
    np.fill_diagonal(has_third, False)

    def best_insertion_excluding(samples: np.ndarray, a: int, b: int) -> np.ndarray:
        """min_b A_b(j) over b not in {a, b}, computed from the top-3 list."""
        if samples.size == 0:
            return np.zeros(0)
        c = top_costs[samples].copy()
        t = top_idx[samples]
        c[(t == a) | (t == b)] = np.inf
        return c.min(axis=1)

    # ---------- (1) different sources, same destination (pivot mu_a, key (tau, a)) ----------
    for b in range(k):
        cand = np.where((labels != b) & (source_size > 1))[0]
        if cand.size == 0:
            continue
        eta = -1.0 / (counts[b] + 2.0)
        q = removal_gain[cand] - counts[b] / (counts[b] + 2.0) * D[cand, b]
        hull = build_upper_envelope(2 * abs(eta) * np.sqrt(D[cand, b]), q + eta * D[cand, b])
        samples = cand[has_third[labels[cand], b]]
        if samples.size == 0:
            continue
        ri2 = D[samples, b]
        Ct = removal_gain[samples] - counts[b] / (counts[b] + 2.0) * ri2
        val = Ct + eta * ri2 + query_upper_envelope(hull, np.sqrt(ri2))
        ub[samples] = np.maximum(ub[samples], val)

    # ---------- (2) backward chain (pivot mu_s, key (tau, s)) ----------
    for a in range(k):
        cand = np.where((labels != a) & (source_size > 1))[0]
        if cand.size == 0:
            continue
        eta = 1.0 / counts[a]
        q = removal_gain[cand] - D[cand, a]
        hull = build_upper_envelope(2 * abs(eta) * np.sqrt(D[cand, a]), q + eta * D[cand, a])
        members = members_by_cluster[a]
        if members.size == 0:
            continue
        ri2 = D[members, a]
        env = query_upper_envelope(hull, np.sqrt(ri2))
        targets = np.where(has_third[a, :])[0]
        if targets.size == 0:
            continue
        Ct = D[members, a][:, None] - insertion_cost[np.ix_(members, targets)]
        val = Ct + eta * ri2[:, None] + env[:, None]
        ub[members] = np.maximum(ub[members], val.max(axis=1))

    # ---------- (3)(4) same source, same / different destinations (pivot mu_s) ----------
    for a in range(k):
        if counts[a] <= 2:
            continue
        members = members_by_cluster[a]
        if members.size == 0:
            continue
        ri2 = D[members, a]
        ri = np.sqrt(ri2)
        for b in range(k):
            if b == a:
                continue
            # same source, same destination
            eta_same = -1.0 / (counts[a] - 2.0) - 1.0 / (counts[b] + 2.0)
            q_same = counts[a] / (counts[a] - 2.0) * D[members, a] - counts[b] / (counts[b] + 2.0) * D[members, b]
            hull_same = build_upper_envelope(
                2 * abs(eta_same) * np.sqrt(D[members, a]), q_same + eta_same * D[members, a]
            )
            val = q_same + eta_same * ri2 + query_upper_envelope(hull_same, ri)
            ub[members] = np.maximum(ub[members], val)
            # same source, different destinations
            if k >= 3:
                eta_diff = -1.0 / (counts[a] - 2.0)
                best_cost = best_insertion_excluding(members, a, b)
                q_diff = counts[a] / (counts[a] - 2.0) * D[members, a] - best_cost
                hull_diff = build_upper_envelope(
                    2 * abs(eta_diff) * np.sqrt(D[members, a]), q_diff + eta_diff * D[members, a]
                )
                Ct = counts[a] / (counts[a] - 2.0) * D[members, a] - insertion_cost[members, b]
                val = Ct + eta_diff * ri2 + query_upper_envelope(hull_diff, ri)
                ub[members] = np.maximum(ub[members], val)

    # ---------- (5)(6) swap and forward chain (pivot (mu_s + mu_a)/2) ----------
    for a in range(k):
        source_members = members_by_cluster[a]
        if source_members.size == 0:
            continue
        for b in range(k):
            if b == a:
                continue
            target_members = members_by_cluster[b]
            if target_members.size == 0:
                continue
            source_radius2 = 0.5 * (D[source_members, a] + D[source_members, b]) - 0.25 * center_dist[a, b]
            target_radius2 = 0.5 * (D[target_members, a] + D[target_members, b]) - 0.25 * center_dist[a, b]
            tol = 64 * np.finfo(float).eps * max(
                1.0, max_distance[a], max_distance[b], center_dist[a, b]
            )
            if np.any(source_radius2 < -tol) or np.any(target_radius2 < -tol):
                ub[source_members] = np.inf
                continue
            source_radius2 = np.maximum(source_radius2, 0.0)
            rj2 = np.maximum(target_radius2, 0.0)
            # swap
            eta_swap = 1.0 / counts[a] + 1.0 / counts[b]
            q_swap = D[target_members, b] - D[target_members, a]
            hull_swap = build_upper_envelope(2 * abs(eta_swap) * np.sqrt(rj2), q_swap + eta_swap * rj2)
            ri = np.sqrt(source_radius2)
            Ct = D[source_members, a] - D[source_members, b]
            val = Ct + eta_swap * source_radius2 + query_upper_envelope(hull_swap, ri)
            ub[source_members] = np.maximum(ub[source_members], val)
            # forward chain
            if counts[a] > 1 and k >= 3:
                eta_f = 1.0 / counts[b]
                best_cost = best_insertion_excluding(target_members, a, b)
                q_f = D[target_members, b] - best_cost
                hull_f = build_upper_envelope(2 * abs(eta_f) * np.sqrt(rj2), q_f + eta_f * rj2)
                Ct = removal_gain[source_members] - D[source_members, b]
                val = Ct + eta_f * source_radius2 + query_upper_envelope(hull_f, ri)
                ub[source_members] = np.maximum(ub[source_members], val)

    ub[np.isnan(ub)] = np.inf
    keep = (ub == np.inf) | (ub > -pair_tol)
    boundary = np.where(keep)[0]
    return boundary, ub


def _top2_excluding(values: np.ndarray, exclude: int) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Two smallest values of `values` over positions != exclude (order by value).

    `values` may be a 1-d vector (single sample) or a 2-d array (one row per sample).
    Returns (best, second, best_idx, second_idx).
    """
    v = np.atleast_2d(np.asarray(values, dtype=float))
    v = v.copy()
    v[:, exclude] = np.inf
    order = np.argsort(v, axis=1, kind="stable")
    best_idx = order[:, 0]
    second_idx = order[:, 1]
    best = np.take_along_axis(v, best_idx[:, None], axis=1)[:, 0]
    second = np.take_along_axis(v, second_idx[:, None], axis=1)[:, 0]
    if np.ndim(values) == 1:
        return best[0], second[0], int(best_idx[0]), int(second_idx[0])
    return best, second, best_idx, second_idx


def best_move_for_pairs(
    state: State,
    i: int,
    partners: np.ndarray,
    p_row: np.ndarray,
) -> Tuple[np.ndarray, List[Optional[Tuple[int, int, int, int]]]]:
    """Best connected two-point move for every pair (i, j), j in `partners`.

    Implements the six configurations of Table 1 (both role assignments are covered, so the
    result does not depend on which sample of the pair is used as the anchor).

    Returns (gains, moves) where moves[t] = (i, dest_i, j, dest_j) or None.
    """
    X, D, labels, counts = state.X, state.D, state.labels, state.counts
    k = state.k
    gains = np.full(partners.shape, -np.inf)
    moves: List[Optional[Tuple[int, int, int, int]]] = [None] * partners.size

    s = int(labels[i])
    A_i = counts / (counts + 1.0) * D[i]  # A_a(i)
    R_s_i = counts[s] / (counts[s] - 1.0) * D[i, s] if counts[s] > 1 else -np.inf

    same_mask = labels[partners] == s
    diff_idx = np.where(~same_mask)[0]
    same_idx = np.where(same_mask)[0]

    # ---------------------------------------------------------------- same source (s = z_i = z_j)
    if same_idx.size:
        js = partners[same_idx]
        if counts[s] >= 3:
            p = p_row[same_idx]
            Djs = D[js]
            Rs_ij = (counts[s] * (D[i, s] + Djs[:, s]) - p) / (counts[s] - 2.0)
            # ---- config 1: same source, same destination (destination != s)
            Ak_ij = (counts[None, :] * (D[i][None, :] + Djs) + p[:, None]) / (counts + 2.0)[None, :]
            valid = np.ones(Ak_ij.shape, dtype=bool)
            valid[:, s] = False
            g1 = np.where(valid, Rs_ij[:, None] - Ak_ij, -np.inf)
            best_g1 = g1.max(axis=1)
            best_k1 = g1.argmax(axis=1)
            # ---- config 2: same source, different destinations a != b, both != s
            bi1, bi2, bi1_idx, bi2_idx = _top2_excluding(A_i, s)
            A_j = counts / (counts + 1.0) * Djs
            bj1, bj2, bj1_idx, bj2_idx = _top2_excluding(A_j, s)
            coincide = bi1_idx == bj1_idx
            cost_1 = bi1 + bj2  # destinations (bi1_idx, bj2_idx)
            cost_2 = bi2 + bj1  # destinations (bi2_idx, bj1_idx)
            take_1 = cost_1 <= cost_2
            a_sel = np.where(coincide, np.where(take_1, bi1_idx, bi2_idx), bi1_idx)
            b_sel = np.where(coincide, np.where(take_1, bj2_idx, bj1_idx), bj1_idx)
            sum_sel = np.where(coincide, np.minimum(cost_1, cost_2), bi1 + bj1)
            g2 = Rs_ij - sum_sel
            # combine
            use1 = best_g1 >= g2
            g = np.where(use1, best_g1, g2)
            gains[same_idx] = g
            for t, pos in enumerate(same_idx):
                j = int(partners[pos])
                if use1[t]:
                    moves[pos] = (i, int(best_k1[t]), j, int(best_k1[t]))
                else:
                    moves[pos] = (i, int(a_sel[t]), j, int(b_sel[t]))

    # ---------------------------------------------------------------- different sources
    if diff_idx.size:
        js = partners[diff_idx]
        p = p_row[diff_idx]
        t_of = labels[js]  # source cluster of the partner
        Djs = D[js]
        # ---- swap: i -> t, j -> s
        g_swap = D[i, s] + Djs[np.arange(js.size), t_of] - D[i, t_of] - Djs[:, s] + p * (
            1.0 / counts[s] + 1.0 / counts[t_of]
        )
        g_best = g_swap.copy()
        m_best: List[Tuple[int, int, int, int]] = [
            (i, int(t_of[q]), int(js[q]), s) for q in range(js.size)
        ]
        # ---- different sources, same destination (k not in {s, t})
        ns_ok = counts[s] > 1
        nt_ok = counts[t_of] > 1
        feasible = ns_ok & nt_ok
        # removal gain of the partner from its own cluster (only defined if that cluster stays
        # non-empty, i.e. n_t >= 2)
        Rt = np.where(
            nt_ok,
            counts[t_of] / np.maximum(counts[t_of] - 1.0, 1.0) * Djs[np.arange(js.size), t_of],
            -np.inf,
        )
        if feasible.any():
            A_kij = (counts[None, :] * (D[i][None, :] + Djs) + p[:, None]) / (counts + 2.0)[None, :]
            mask = np.zeros_like(A_kij, dtype=bool)
            mask[:, s] = True
            mask[np.arange(js.size), t_of] = True
            A_kij = np.where(mask, np.inf, A_kij)
            best_A = A_kij.min(axis=1)
            best_k = A_kij.argmin(axis=1)
            g_same = np.where(feasible, R_s_i + Rt - best_A, -np.inf)
            better = g_same > g_best
            if better.any():
                for q in np.where(better)[0]:
                    g_best[q] = g_same[q]
                    m_best[q] = (i, int(best_k[q]), int(js[q]), int(best_k[q]))
        # ---- forward chain: i -> t, j -> k (k not in {s, t})
        #     gain = R_s(i) + T_t(j,i) - A_k(j)
        # forward chain requires the anchor's source cluster to stay non-empty
        base_fc = R_s_i + (Djs[np.arange(js.size), t_of] - D[i, t_of] + p / counts[t_of])
        A_j = counts / (counts + 1.0) * Djs  # (m, k)
        # smallest A_k(j) with k not in {s, t_of} -> use the 3 smallest entries per row
        order3 = np.argsort(A_j, axis=1, kind="stable")[:, :3]
        vals3 = np.take_along_axis(A_j, order3, axis=1)
        ok3 = (order3 != s) & (order3 != t_of[:, None])
        masked = np.where(ok3, vals3, np.inf)
        pos = masked.argmin(axis=1)
        best_Aj = np.take_along_axis(masked, pos[:, None], axis=1)[:, 0]
        best_kj = np.take_along_axis(order3, pos[:, None], axis=1)[:, 0]
        g_fc = np.where(counts[s] > 1, base_fc - best_Aj, -np.inf)
        better = g_fc > g_best
        for q in np.where(better)[0]:
            g_best[q] = g_fc[q]
            m_best[q] = (i, int(t_of[q]), int(js[q]), int(best_kj[q]))
        # ---- backward chain: j -> s, i -> k (k not in {s, t})
        #     gain = R_t(j) + T_s(i,j) - A_k(i)
        base_bc = Rt + (D[i, s] - Djs[:, s] + p / counts[s])
        A_i_all = counts / (counts + 1.0) * D[i]
        order3i = np.argsort(A_i_all, kind="stable")[:3]
        vals3i = A_i_all[order3i]
        for q in range(js.size):
            ok = (order3i != s) & (order3i != t_of[q])
            if not ok.any():
                continue
            masked_i = np.where(ok, vals3i, np.inf)
            p_ = int(np.argmin(masked_i))
            k_star = int(order3i[p_])
            g_bc = base_bc[q] - masked_i[p_]
            if g_bc > g_best[q]:
                g_best[q] = g_bc
                m_best[q] = (i, k_star, int(js[q]), s)
        gains[diff_idx] = g_best
        for q, pos in enumerate(diff_idx):
            moves[pos] = m_best[q]

    return gains, moves


def two_point_search(
    state: State, candidates: Optional[np.ndarray] = None
) -> Tuple[float, Optional[Tuple[int, int, int, int]], int]:
    """Exact two-point search restricted to `candidates` (default: all samples).

    Returns (best_gain, best_move, n_pairs_evaluated).
    """
    if candidates is None:
        candidates = np.arange(state.n)
    candidates = np.asarray(candidates, dtype=int)
    if candidates.size < 2:
        return 0.0, None, 0
    best_gain = 0.0
    best_move = None
    n_pairs = 0
    X = state.X
    for pos in range(candidates.size - 1):
        i = int(candidates[pos])
        js = candidates[pos + 1:]
        diff = X[js] - X[i]
        p_row = np.einsum("ij,ij->i", diff, diff)
        gains, moves = best_move_for_pairs(state, i, js, p_row)
        n_pairs += js.size
        jbest = int(np.argmax(gains))
        g = float(gains[jbest])
        if g > best_gain:
            best_gain = g
            best_move = moves[jbest]
    return best_gain, best_move, n_pairs


def apply_two_point_move(state: State, move: Tuple[int, int, int, int]) -> None:
    i, a, j, b = move
    s = int(state.labels[i])
    t = int(state.labels[j])
    state.sums[s] -= state.X[i]
    state.counts[s] -= 1
    state.sums[t] -= state.X[j]
    state.counts[t] -= 1
    state.sums[a] += state.X[i]
    state.counts[a] += 1
    state.sums[b] += state.X[j]
    state.counts[b] += 1
    state.labels[i] = a
    state.labels[j] = b
    refresh_clusters(state, sorted(set([s, t, a, b])))
