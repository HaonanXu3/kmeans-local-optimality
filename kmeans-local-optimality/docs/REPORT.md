# Comparison report: Lloyd vs. D-local (one-point check) vs. two-point check (BPS-2PLS)

**Script:** `kmeans_local_optimality_comparison.py` · **Results:** `results/` · **Docs:** `README.md`
**Code:** <https://github.com/X3Jake/kmeans-local-optimality>
**Setup:** 9 datasets (4 synthetic "hard" mixtures + 5 real image benchmarks) × **10 shared random
initialisations** (the *same* initial centroids are given to all methods), `--seed 2026`.
The experiment is reproducible: the per-dataset seed is derived from a CRC32 of the dataset name
(`stable_seed`), not from Python's per-process randomised `hash()`.

The question of this report is **not** "which algorithm wins", but *"how serious are the two
shortcomings we identified in the theory part on real data?"*:
(i) Lloyd's algorithm converges to a fixed point that is **not** D-local, and
(ii) a D-local partition is **not** necessarily two-point local.

---

## 1. Executive summary

| question | answer |
|---|---|
| Is Lloyd's fixed point D-local? | **Never.** On all 9 datasets a single reassignment of Lloyd's own output still improves the objective (0.0007 % – 0.33 % of the WCSS). The phenomenon is not a corner case. |
| Is a D-local partition two-point local? | **Usually not.** Only 5 of our 18 D-local solutions are two-point local; in 13 of them a pair exchange still buys something (≤ 0.11 % of the objective). |
| Does the two-point check close the gap? | **Yes.** All 9 BPS-2PLS outputs are certified two-point local (exhaustive search over all pairs) and they give the lowest mean WCSS on 8 of the 9 datasets. |
| Where does it matter? | The size of the leftover gap scales with the number of points per cluster: 0.16 %–0.33 % at Lloyd's output and up to 0.11 % after the one-point check on Yale/ORL (≈ 10 points per cluster), but ≤ 0.01 % on USPS-1000/COIL20/MNIST-2000 (72–200 points per cluster). |
| What does it cost? | 1.3–2.9× the time of Min-D-LO on the real data, and 5×–56× Lloyd (Lloyd is a very cheap baseline: 0.10 s on ORL). The pair search itself is cheap thanks to the boundary screen (53.9 %–99.0 % of the samples are discarded; 3 200 pairs on MNIST-2000 instead of 2·10⁶). |

---

## 2. How bad is it to stop at Lloyd's fixed point?

At the partition Lloyd returns we measured the gain of the best single reassignment still
available (mean over the 10 shared starts, as a percentage of Lloyd's objective).

| dataset | points per cluster | still improvable by one point | std. of Lloyd's WCSS over 10 starts |
|---|---|---|---|
| Yale | ≈ 11 | **0.329 %** | 32.6 |
| ORL | ≈ 10 | **0.156 %** | 70.7 |
| COIL20 | 72 | 0.0083 % | 1306.6 |
| USPS-1000 | 100 | 0.0043 % | 134.3 |
| MNIST-2000 | 200 | 0.0007 % | 216.7 |
| synth-2d-hard | 80 | 0.0084 % | 8.9 |
| synth-10d-hard | 75 | 0.0063 % | 24.4 |
| synth-aniso-hard | 100 | 0.0054 % | 36.4 |
| synth-unbalanced | 200 | 0.0017 % | 25.2 |

**Reading.** The hand-made four-point example of Section 2.2 of the report is *real*, but the
magnitude depends entirely on how many points share a cluster. The gain of removing one point from
a cluster of size `n_s` carries the factor `n_s/(n_s−1)`, so with 10–11 points per cluster a single
point still carries weight (0.16 %–0.33 % of the objective), while with 200 points per cluster it is
noise (0.0007 %). Note that on every dataset the leftover gain is *smaller than the run-to-run
spread* of Lloyd's objective, which is why averaging over 10 shared starts is mandatory.

---

## 3. How bad is it to stop at a D-local partition?

At the D-local solution (Min-D-LO) we measured the gain of the best pair exchange still available.
Because the solution is D-local, the boundary-point certificate is valid and the screened search is
exact.

| dataset | still improvable by a pair | one-point check gained | two-point check gained |
|---|---|---|---|
| ORL | **0.106 %** | 5.779 % | 1.576 % |
| Yale | **0.045 %** | 3.894 % | 0.412 % |
| synth-2d-hard | 0.0042 % | 0.389 % | 0.829 % |
| synth-aniso-hard | 0.0018 % | 0.489 % | 0.117 % |
| COIL20 | 0.0020 % | 0.700 % | 0.574 % |
| synth-10d-hard | 0.0009 % | 0.511 % | 0.116 % |
| USPS-1000 | 0.0007 % | 0.471 % | 0.048 % |
| synth-unbalanced | 0.0003 % | 0.260 % | −0.002 % |
| MNIST-2000 | 0.0001 % | 0.027 % | 0.097 % |

(the "gained" columns are relative to Lloyd's objective, resp. to the D-local objective)

**Reading.** Two things stand out.

1. **The phenomenon is universal, the damage is small.** An improving pair exchange exists in 13 of
   the 18 D-local solutions, so D-locality is genuinely a weaker guarantee than two-point local
   optimality — the five-point counterexample is not an exception. But what it buys is at most
   0.11 % of the objective (ORL); on the datasets with large clusters it is 0.0001 %–0.002 %.
2. **The two-point check earns more than its own neighbourhood suggests.** On ORL a single pair
   exchange is worth 0.106 %, yet the two-point phase improves the objective by 1.576 % — an order
   of magnitude more. The reason is visible in `figures/trajectories.pdf`: BPS-2PLS re-runs the
   one-point descent after every accepted pair, so one pair move opens the door for further
   one-point moves and the gains compound. On MNIST-2000 the effect is even more striking: the
   two-point check (0.097 %) gains more than the one-point check (0.027 %).

---

## 4. Final clustering results (mean WCSS over 10 shared initialisations)

| dataset | Lloyd | D-LO | Min-D-LO | **BPS-2PLS** | BPS gain | std./gain |
|---|---|---|---|---|---|---|
| synth-2d-hard | 307.432 | 306.226 | 306.236 | **303.699** | 1.21 % | 2.4 |
| synth-10d-hard | 4694.81 | 4667.25 | 4670.81 | **4665.37** | 0.63 % | 0.8 |
| synth-aniso-hard | 5624.43 | 5596.88 | 5596.94 | **5590.40** | 0.61 % | 1.1 |
| synth-unbalanced | 3165.55 | **3157.30** | 3157.33 | 3157.38 | 0.26 % | 3.1 |
| Yale | 3333.75 | 3207.82 | 3203.93 | **3190.74** | 4.29 % | 0.2 |
| ORL | 2911.45 | 2754.78 | 2743.20 | **2699.96** | 7.26 % | 0.3 |
| USPS-1000 | 22316.3 | 22228.0 | 22211.2 | **22200.7** | 0.52 % | 1.2 |
| COIL20 | 33196.7 | 32957.6 | 32964.3 | **32775.1** | 1.27 % | 3.1 |
| MNIST-2000 | 76607.1 | 76584.9 | 76586.3 | **76511.9** | 0.12 % | 2.3 |

**Reading.** The last column is the ratio between the run-to-run standard deviation of Lloyd's
objective and the improvement we achieve. Only on **Yale and ORL** is the improvement clearly
larger than the noise (ratios 0.2 and 0.3, i.e. roughly three to four and a half times the
spread). On COIL20, MNIST-2000 and the synthetic instances the ratio is 2–3, so the improvement is
of the same order as the variation between random starts, and one should not claim much. On
`synth-unbalanced` D-LO is even 0.003 % better than BPS-2PLS — a reminder that neighbourhood
inclusion does not order local optima that are reached independently.

The magnitudes agree well with the BPS-2PLS paper (Table 3): it reports −4.30 % on Yale and
−7.28 % on ORL, we measure −4.29 % and −7.26 %.

### Cluster quality against the ground truth (real data, ARI)

| dataset | Lloyd | D-LO | Min-D-LO | BPS-2PLS |
|---|---|---|---|---|
| Yale | 0.1816 | **0.2187** | 0.2146 | 0.2126 |
| ORL | 0.3667 | 0.4203 | 0.4183 | **0.4255** |
| USPS-1000 | 0.2852 | **0.2984** | 0.2921 | 0.2946 |
| COIL20 | 0.5434 | 0.5520 | 0.5509 | **0.5625** |
| MNIST-2000 | 0.3343 | 0.3373 | 0.3376 | **0.3391** |

The lower WCSS of the two-point check gives the better partition on ORL, COIL20 and MNIST-2000, but
not on Yale and USPS-1000. A lower objective is not the same as a higher accuracy — k-means
optimises within-cluster scatter, not the class structure.

---

## 5. What the extra precision costs (supporting information)

| dataset | Lloyd | Min-D-LO | BPS-2PLS | pairs evaluated by BPS-2PLS |
|---|---|---|---|---|
| Yale | 0.026 s | 31.3 rounds / 0.331 s | 47.0 rounds / 0.528 s | 6 241 |
| ORL | 0.102 s | 67.8 rounds / 1.981 s | 137.7 rounds / 5.671 s | 46 856 |
| USPS-1000 | 0.109 s | 61.4 rounds / 0.940 s | 167.5 rounds / 1.184 s | 4 767 |
| COIL20 | 0.597 s | 21.4 rounds / 2.274 s | 116.2 rounds / 4.020 s | 1 245 |
| MNIST-2000 | 0.711 s | 30.6 rounds / 2.221 s | 116.5 rounds / 3.697 s | 3 200 |

(runtimes are means over the ten starts on one machine and therefore carry a ±20 % spread;
the number of local-search rounds and the number of evaluated pairs are deterministic)

**Reading.** The extra work of BPS-2PLS is mostly *one-point* scans that are triggered by the
accepted pairs, not the pair search itself; and the pair search is cheap only because of the
boundary screen. Without the screen the exact pair search would have to examine all
`n(n−1)/2` pairs (2·10⁶ for MNIST-2000, ≈ 22 s per round instead of 0.02 s).

### Screening efficiency (`results/ablation.csv`, first two-point round)

| dataset | \|B\| / n | pruned | pairs screened | pairs unscreened | reduction | same optimum |
|---|---|---|---|---|---|---|
| synth-2d-hard | 4 / 400 | 99.0 % | 6 | 79 800 | 13 300× | ✔ |
| synth-10d-hard | 28 / 600 | 95.3 % | 378 | 179 700 | 475× | ✔ |
| synth-aniso-hard | 17 / 600 | 97.2 % | 136 | 179 700 | 1 321× | ✔ |
| synth-unbalanced | 11 / 800 | 98.6 % | 55 | 319 600 | 5 811× | ✔ |
| Yale | 76 / 165 | 53.9 % | 2 850 | 13 530 | 4.7× | ✔ |
| ORL | 92 / 400 | 77.0 % | 4 186 | 79 800 | 19× | ✔ |
| USPS-1000 | 55 / 1000 | 94.5 % | 1 485 | 499 500 | 336× | ✔ |
| COIL20 | 28 / 1440 | 98.1 % | 378 | 1 036 080 | 2 741× | ✔ |
| MNIST-2000 | 60 / 2000 | 97.0 % | 1 770 | 1 999 000 | 1 129× | ✔ |

Yale and ORL retain the most candidates (23 %–46 %) because they have many small clusters (k = 15
and 40 for 165 and 400 samples) — the regime in which the paper's Appendix E.2 warns that the
candidate set can become large.

---

## 6. Optimality certificates (`results/verification.csv`)

Exhaustive re-check of the final partition (first initialisation of each dataset):

| method | D-local | two-point local |
|---|---|---|
| Lloyd | **0/9** | 0/9 |
| D-LO | 9/9 | 3/9 |
| Min-D-LO | 9/9 | 2/9 |
| BPS-2PLS | 9/9 | **9/9** |

Lloyd's output is *never* D-local — the single-point check of Section 2.2 of the report is
confirmed on every dataset. The one-point methods are always D-local but in 13 of 18 cases not
two-point local. Only BPS-2PLS is always certified two-point local.

---

## 7. Implementation correctness

`python kmeans_local_optimality_comparison.py --self-test` verifies the implementation against
brute force (the objective is recomputed directly from the raw data, no closed-form gain formulas
are used):

1. one-point gains vs. direct recomputation of the WCSS — ✔;
2. two-point gains vs. brute force over **all** sample pairs and **all** connected destination
   assignments — ✔ (agreement to 1e-7 relative);
3. the boundary-point screen never changes the optimal two-point move — ✔;
4. end-to-end: D-LO / Min-D-LO outputs have no improving one-point move, BPS-2PLS outputs have
   neither an improving one-point nor an improving two-point move — ✔.

At the same time the screen prunes 92.8 %–98.7 % of the samples in these random tests, i.e. the
certificate is both *safe* and *selective*.

---

## 8. Conclusions

1. **Lloyd's algorithm converges to something that is not locally optimal, and that is not a rare
   accident.** On all nine datasets a single reassignment still improves its output. The practical
   damage, however, depends on the cluster size: 0.16 %–0.33 % of the objective for datasets with
   ~10 points per cluster, ≤ 0.01 % for datasets with ≥ 72 points per cluster.
2. **D-locality is a strictly weaker guarantee than two-point local optimality.** An improving
   pair exchange exists in 13 of our 18 D-local solutions, so the five-point counterexample of the
   report describes the normal case rather than an exception.
3. **But in terms of the objective, the one-point check does most of the work** (0.03 %–5.78 % of
   Lloyd's objective) while the two-point check adds 0.05 %–1.58 % on the real data (−0.002 % on
   the unbalanced synthetic instance, where D-LO stays marginally ahead). The value of the two-point
   check is therefore less about the objective and more about the guarantee — and about the fact
   that it unlocks further one-point improvements (on ORL it contributes 1.58 % although a single
   pair exchange is worth only 0.106 %).
4. **Only on Yale and ORL is the improvement clearly beyond the noise** (roughly three to four and
   a half times the run-to-run standard deviation). Elsewhere the differences between the methods
   are of the same order as the variation between random starts, which is an argument for reporting
   the standard deviation next to the mean.
5. **The screening is what makes the two-point check affordable**: it discards 53.9 %–99.0 % of the
   samples, reduces the pair search by a factor of 4.7–13 300, and returns exactly the same
   optimal pair in all nine datasets.
