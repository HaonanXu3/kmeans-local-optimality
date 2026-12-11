"""Synthetic hard Gaussian mixtures and the five released real benchmarks (.mat in zip)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple
import io
import numpy as np
import os
import zipfile

from .state import TWO_PI


@dataclass
class Dataset:
    name: str
    X: np.ndarray
    y: Optional[np.ndarray]
    k: int
    source: str = "synthetic"


def make_hard_gmm(
    n: int,
    k: int,
    d: int,
    separation: float,
    seed: int,
    weights: Optional[Sequence[float]] = None,
    aniso: bool = False,
    name: str = "synthetic",
) -> Dataset:
    """Hard-clustering data: a Gaussian mixture whose components overlap strongly.

    `separation` = distance between neighbouring means divided by the within-component
    standard deviation.  Values below ~2 produce genuinely hard instances.
    """
    rng = np.random.default_rng(seed)
    if weights is None:
        weights = np.ones(k) / k
    weights = np.asarray(weights, dtype=float)
    weights = weights / weights.sum()

    # means on a regular simplex so that all pairs are (nearly) equidistant
    if d == 2:
        ang = np.linspace(0, TWO_PI, k, endpoint=False)
        means = np.stack([np.cos(ang), np.sin(ang)], axis=1)
    else:
        means = rng.normal(size=(k, d))
        means -= means.mean(axis=0)
        norms = np.linalg.norm(means, axis=1, keepdims=True)
        means /= np.maximum(norms, 1e-12)

    # place the means so that mean-distance / std == separation
    covs = []
    for c in range(k):
        if aniso:
            A = rng.normal(size=(d, d)) / np.sqrt(d)
            cov = A @ A.T + 0.5 * np.eye(d)
        else:
            cov = np.eye(d)
        covs.append(cov)
    # pairwise mean distances of the simplex layout
    dists = np.linalg.norm(means[:, None, :] - means[None, :, :], axis=2)
    dists = dists[dists > 0]
    mean_dist = dists.mean()
    scale = separation / mean_dist  # desired distance between means (std of a component is 1)
    means = means * scale

    labels = rng.choice(k, size=n, p=weights)
    X = np.empty((n, d))
    for c in range(k):
        m = labels == c
        cnt = int(m.sum())
        if cnt == 0:
            continue
        L = np.linalg.cholesky(covs[c])
        X[m] = means[c] + rng.normal(size=(cnt, d)) @ L.T
    return Dataset(name=name, X=X, y=labels, k=k, source="synthetic")


def load_mat_from_zip(zip_path: str, member: str) -> Tuple[np.ndarray, np.ndarray]:
    """Read X and gnd from a .mat file inside the release zip.

    The released files store X as *features by samples* (d-by-n, see docs/DATA.md of the
    release); the loader returns the transposed (n, d) matrix used everywhere in this script.
    """
    from scipy.io import loadmat  # local import: scipy is optional

    with zipfile.ZipFile(zip_path) as zf:
        with zf.open(member) as fh:
            buf = io.BytesIO(fh.read())
    data = loadmat(buf)
    X = np.asarray(data["X"], dtype=float)  # (d, n)
    gnd = np.asarray(data["gnd"]).ravel().astype(int)
    if gnd.size != X.shape[1]:
        raise ValueError(f"{member}: gnd has {gnd.size} entries but X has {X.shape[1]} samples")
    X = np.ascontiguousarray(X.T)  # (n, d)
    _, gnd = np.unique(gnd, return_inverse=True)  # remap to 0..k-1
    return X, gnd.astype(int)


def build_datasets(zip_path: Optional[str], quick: bool = False) -> List[Dataset]:
    out: List[Dataset] = []
    out.append(
        make_hard_gmm(
            n=400, k=5, d=2, separation=1.0, seed=11,
            name="synth-2d-hard",
        )
    )
    out.append(
        make_hard_gmm(
            n=600, k=8, d=10, separation=1.6, seed=12,
            name="synth-10d-hard",
        )
    )
    out.append(
        make_hard_gmm(
            n=600, k=6, d=8, separation=1.4, seed=13, aniso=True,
            name="synth-aniso-hard",
        )
    )
    out.append(
        make_hard_gmm(
            n=800, k=4, d=5, separation=1.8, seed=14, weights=[0.6, 0.2, 0.1, 0.1],
            name="synth-unbalanced",
        )
    )
    if quick:
        return out

    if zip_path and os.path.exists(zip_path):
        specs = [
            ("Yale", "BPS-2PLS-codex-release/data/Yale.mat"),
            ("ORL", "BPS-2PLS-codex-release/data/ORL.mat"),
            ("USPS-1000", "BPS-2PLS-codex-release/data/USPS-1000.mat"),
            ("COIL20", "BPS-2PLS-codex-release/data/COIL20.mat"),
            ("MNIST-2000", "BPS-2PLS-codex-release/data/MNIST-2000.mat"),
        ]
        for name, member in specs:
            try:
                X, gnd = load_mat_from_zip(zip_path, member)
                out.append(
                    Dataset(name=name, X=X, y=gnd, k=int(gnd.max()) + 1, source="real")
                )
            except Exception as exc:  # pragma: no cover - depends on scipy availability
                print(f"[warn] could not load {name}: {exc}")
    return out
