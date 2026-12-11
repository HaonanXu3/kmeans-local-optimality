# Third-party notices

## BPS-2PLS reference implementation (MATLAB)

The two-point search kernel in `kmeans_local_optimality/two_point.py`
(upper envelopes, boundary-point screening certificate, the six connected
move configurations and their closed-form gains) is a Python port of
`matlab/+Model/private/bps2plsCore.m` from the release package
`BPS-2PLS-codex-release.zip` of:

> Lyu, Xiao & Jia (2026). *Two-Point Local Optimality in k-Means via
> Boundary-Point Screening.* Repository: <https://github.com/lwl-learning/BPS-2PLS>

The port was validated against an independent brute-force verifier
(`kmeans_local_optimality/verify.py`) that recomputes the objective directly
from the raw data.  The reference package itself is **not** redistributed
in this repository; only the ported algorithm is included, under the MIT
license of this repository, with attribution to the original authors.

## Benchmark data

The five real datasets (Yale, ORL, USPS-1000, COIL20, MNIST-2000) are
third-party benchmarks redistributed by the above release package.  They
are **not** included here; `data/README.md` explains how to obtain them.
Yale and ORL originate from the Yale Face Database and the ORL Database of
Faces; USPS from the US Postal Service handwritten-digit corpus; COIL20
from the Columbia Object Image Library; MNIST from the MNIST handwritten
digit database.

## Algorithms

* Lloyd's algorithm: Lloyd (1982); Selim & Ismail (1984), IEEE TPAMI.
* One-point (D-local) check: Li, Metel & Takeda (2025), ICML.
* Two-point local optimality and boundary-point screening: Lyu, Xiao & Jia (2026).

Implementations of the one-point check and of all metrics (ARI, NMI,
purity) in this repository are original code written from the papers'
definitions, not copies of the reference implementation.
