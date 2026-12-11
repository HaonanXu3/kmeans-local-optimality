"""Clustering agreement metrics: ARI, NMI, purity (implemented from scratch)."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple
import math
import numpy as np


def contingency(a: np.ndarray, b: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    ua, ia = np.unique(a, return_inverse=True)
    ub, ib = np.unique(b, return_inverse=True)
    M = np.zeros((ua.size, ub.size), dtype=np.int64)
    np.add.at(M, (ia, ib), 1)
    return M, np.array([ua, ub])


def adjusted_rand_index(a: np.ndarray, b: np.ndarray) -> float:
    M, _ = contingency(a, b)
    n = M.sum()
    if n < 2:
        return 1.0

    def comb2(x):
        x = np.asarray(x, dtype=float)
        return x * (x - 1.0) / 2.0

    sum_ij = comb2(M).sum()
    sum_i = comb2(M.sum(axis=1)).sum()
    sum_j = comb2(M.sum(axis=0)).sum()
    total = comb2(n)
    expected = sum_i * sum_j / total
    maxi = 0.5 * (sum_i + sum_j)
    denom = maxi - expected
    if abs(denom) < 1e-15:
        return 1.0
    return float((sum_ij - expected) / denom)


def normalized_mutual_info(a: np.ndarray, b: np.ndarray) -> float:
    M, _ = contingency(a, b)
    n = M.sum()
    if n == 0:
        return 0.0
    pij = M / n
    pi = pij.sum(axis=1)
    pj = pij.sum(axis=0)

    def h(p):
        p = p[p > 0]
        return float(-(p * np.log(p)).sum())

    mi = 0.0
    for i in range(pij.shape[0]):
        for j in range(pij.shape[1]):
            if pij[i, j] > 0:
                mi += pij[i, j] * math.log(pij[i, j] / (pi[i] * pj[j]))
    ha, hb = h(pi), h(pj)
    denom = math.sqrt(ha * hb)
    return float(mi / denom) if denom > 0 else 0.0


def purity(a: np.ndarray, b: np.ndarray) -> float:
    M, _ = contingency(a, b)
    return float(M.max(axis=0).sum() / M.sum())


def clustering_metrics(labels: np.ndarray, truth: Optional[np.ndarray]) -> Dict[str, float]:
    if truth is None:
        return {"ari": float("nan"), "nmi": float("nan"), "purity": float("nan")}
    return {
        "ari": adjusted_rand_index(labels, truth),
        "nmi": normalized_mutual_info(labels, truth),
        "purity": purity(labels, truth),
    }
