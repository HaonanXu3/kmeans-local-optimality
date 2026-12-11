# Local optimality of k-means: Lloyd vs. one-point (D-local) vs. two-point (BPS-2PLS)

A reproducible Python study of **how far the output of Lloyd's algorithm is from a locally optimal
clustering**, and of what the two stronger notions of local optimality buy on real data.

| | |
|---|---|
| ![CI](https://github.com/X3Jake/kmeans-local-optimality/actions/workflows/ci.yml/badge.svg)](https://github.com/X3Jake/kmeans-local-optimality/actions/workflows/ci.yml) | CI runs the correctness self-test on every push |
| **Python** | 3.9+ · **License** MIT · **Dependencies** numpy, scipy, matplotlib |

---

## 1. Why this repository exists

For decades the story about k-means was: *Lloyd's algorithm converges, therefore the clustering is
locally optimal*. That story is wrong, and this repository measures **how wrong it is**.

Three levels of local optimality are compared, all on the same data with the same initialisations:

| level | definition | source |
|---|---|---|
| **Lloyd fixed point** | the alternating assignment / centroid update has stopped changing | Selim & Ismail (1984) |
| **D-local** (one-point) | no *single* reassignment improves the objective once the affected centroids are recomputed, $g_i(a)=\frac{n_s}{n_s-1}D_{i,s}-\frac{n_a}{n_a+1}D_{i,a}\leq 0$ | Li, Metel & Takeda (ICML 2025) |
| **two-point local** | no *pair* of simultaneous reassignments improves the objective | Lyu, Xiao & Jia (2026) |

The interesting question is not which algorithm wins, but **how much is still on the table** when
we stop at each level, and **what it costs** to remove it. The code answers this by *auditing*
every partition it produces: at Lloyd's output it measures the gain of the best remaining
one-point move, and at a D-local output the gain of the best remaining pair exchange.

## 2. What is implemented

* **Lloyd** — batch assignment and centroid update until the partition is stable.
* **D-LO / Min-D-LO** — Algorithm 1 of Li et al. (2025): when the partition stops changing, one
  improving one-point reassignment is applied (first improvement for D-LO, best improvement for
  Min-D-LO) and Lloyd resumes. The output is certified D-local.
* **BPS-2PLS** — Algorithm 2 of Lyu et al. (2026): Min-D-LO descent, boundary-point screening,
  then an exact two-point search over the retained candidates. The screening kernel (the
  certificate of Eq. 18 and the six connected configurations of Table 1) is a faithful port of the
  reference MATLAB implementation released with that paper.
* **Audit instrumentation** — the residual one-point and two-point gains at every returned
  partition, which is what turns "there exists a counterexample" into "this happens on N of 9
  datasets, and here is how much it is worth".
* **Independent verifiers** — a brute-force enumeration of *all* sample pairs and *all* connected
  destination assignments, recomputing the objective from the raw data, used to check the
  closed-form gains and to certify the final partitions.

## 3. Installation

```bash
git clone https://github.com/X3Jake/kmeans-local-optimality.git
cd kmeans-local-optimality
pip install -r requirements.txt      # or: pip install -e .
```

## 4. Usage

```bash
# correctness self-test: closed-form gains vs. brute force, certificate checks
python run_tests.py

# quick demo on the four synthetic hard mixtures (no external data needed)
python run_demo.py

# the full experiment (9 datasets x 10 shared initialisations x 4 algorithms)
# -> results/ (tables) and plots/ (figures); needs the benchmark zip, see data/README.md
python run_paper.py

# materialise the synthetic mixtures as data/*.npz
python prepare_data.py

# any subset / flag of the experiment, via the package CLI
python -m kmeans_local_optimality.cli --datasets Yale,ORL --methods Lloyd,BPS-2PLS --out results_sub
python -m kmeans_local_optimality.cli --figures-only --out results

# check that every number quoted in docs/REPORT.md / paper/main.tex still matches results/*.csv
python verify_report_numbers.py --results results
```

| flag | meaning |
|---|---|
| `--self-test` | run the correctness checks only |
| `--n-init N` | number of shared random initialisations per dataset (default 10) |
| `--seed S` | master seed (per-dataset seeds are derived with CRC32, never Python's randomised `hash()`) |
| `--datasets` / `--methods` | restrict the run |
| `--init {sample,kmeans++}` | initialisation scheme |
| `--figures-only` | regenerate the figures from an existing `results/` directory |
| `--no-verify` / `--no-ablation` | skip the certificate audit / the screening on-off study |

## 5. Results snapshot

Mean WCSS over ten shared random initialisations (lower is better):

| dataset | Lloyd | D-LO | Min-D-LO | **BPS-2PLS** |
|---|---|---|---|---|
| Yale (165×1024, k=15) | 3333.8 | 3207.8 | 3203.9 | **3190.7** |
| ORL (400×1024, k=40) | 2911.5 | 2754.8 | 2743.2 | **2700.0** |
| USPS-1000 (1000×256, k=10) | 22316 | 22228 | 22211 | **22201** |
| COIL20 (1440×1024, k=20) | 33197 | 32958 | 32964 | **32775** |
| MNIST-2000 (2000×784, k=10) | 76607 | 76585 | 76586 | **76512** |

Optimality certificates of the final partitions (exhaustive re-check):

| algorithm | D-local | two-point local |
|---|---|---|
| Lloyd | **0/9** | 0/9 |
| D-LO | 9/9 | 3/9 |
| Min-D-LO | 9/9 | 2/9 |
| BPS-2PLS | 9/9 | **9/9** |

The three findings, in one paragraph: Lloyd's output is **never** D-local on real data; a D-local
partition is **usually not** two-point local (13 of our 18 D-local solutions still admit an
improving pair exchange); and the two-point check earns more than its own neighbourhood suggests,
because accepting a pair re-opens the one-point descent and the gains compound. The full
discussion, with a per-dataset interpretation, is in [`docs/REPORT.md`](docs/REPORT.md).

![overview](plots/wcss_main.png)

## 6. Reproducibility

* the per-dataset seed is `--seed` combined with a **CRC32** of the dataset name, so a rerun
  reproduces `results/*.csv` byte for byte;
* `--figures-only` regenerates the figures from `results/runs.csv`; the regenerated PNGs are
  byte-identical to the committed ones, so the pictures cannot drift away from the tables;
* `verify_report_numbers.py` re-reads `results/*.csv` and checks every number quoted in
  `REPORT.md` and in `paper/main.tex` against the values the experiment actually produced
  (260 values at the time of writing).

## 7. Repository layout

```
run_demo.py / run_paper.py / run_tests.py / prepare_data.py   entry points
kmeans_local_optimality/        the code, one module per part:
    state.py                    clustering state + cached distances
    lloyd.py                    Lloyd's algorithm
    one_point.py                D-local / one-point check (Li et al. 2025)
    two_point.py                screening + exact pair search (port of bps2plsCore.m)
    solvers.py                  the four solvers + residual-gap audit
    verify.py                   brute-force verifiers + self-test
    data.py                     synthetic mixtures + benchmark loader
    metrics.py                  ARI / NMI / purity
    seeding.py                  initial centres + stable seeds
    experiment.py               driver, tables, aggregation, ablation
    figures.py                  all figures
    cli.py                      command line
data/                           synthetic .npz + where to put the benchmark zip
docs/                           REPORT.md (analysis) + GITHUB_UPLOAD.md (publishing guide)
plots/                          generated figures (png + pdf)
results/                        generated CSV tables, summary.md, run logs
paper/                          the LaTeX report and the figures it uses
verify_report_numbers.py        cross-checks the report against the generated data
```

## 8. Citation

If you use this code or the results, please cite the underlying papers:

* S. Z. Selim and M. A. Ismail, *K-means-type algorithms: A generalized convergence theorem and
  characterization of local optimality*, IEEE TPAMI 6(1):81-87, 1984.
* M. Li, M. R. Metel and A. Takeda, *Modified K-means Algorithm with Local Optimality
  Guarantees*, ICML 2025, PMLR 267:35656-35684.
* W. Lyu, X. Xiao and Y. Jia, *Two-Point Local Optimality in K-Means via Boundary-Point
  Screening*, arXiv:2610.06182, 2026.
* A. Banerjee, S. Merugu, I. S. Dhillon and J. Ghosh, *Clustering with Bregman Divergences*,
  JMLR 6:1705-1749, 2005.

## 9. License

MIT — see [LICENSE](LICENSE).
