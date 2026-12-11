# Data

## Synthetic hard mixtures (committed, generated)

`synth-2d-hard.npz`, `synth-10d-hard.npz`, `synth-aniso-hard.npz`,
`synth-unbalanced.npz` are Gaussian mixtures whose components overlap so
strongly that the clusters are not separable (`separation` = mean centre
distance in units of the within-cluster standard deviation, all < 2).
They are produced by `prepare_data.py` with fixed seeds (11-14), so the
committed files and a fresh generation are bit-identical.  Each `.npz`
holds `X` (n x d float64) and `y` (n, int ground truth).

The experiment regenerates these mixtures in memory
(`kmeans_local_optimality.data.build_datasets`); the `.npz` files are here
so the instances can be inspected and reused without running the code.

## Real benchmarks (third-party, not redistributed)

Yale, ORL, USPS-1000, COIL20 and MNIST-2000 are the five benchmarks shipped
with Lyu, Xiao & Jia (2026), *Two-Point Local Optimality in k-Means via
Boundary-Point Screening*.  They live as `.mat` files inside the authors'
release package `BPS-2PLS-codex-release.zip`.

To enable them, download that zip from the authors' repository
(<https://github.com/lwl-learning/BPS-2PLS>) and place it here as
`data/BPS-2PLS-codex-release.zip` (or next to the repository root).
The loader reads the `.mat` members directly from the zip; nothing is
extracted or copied.  Without the zip the experiment runs on the four
synthetic instances only and says so.

See `THIRD_PARTY_NOTICES.md` for attribution.
