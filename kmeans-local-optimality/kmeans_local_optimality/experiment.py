"""Experiment driver: shared initialisations, CSV tables, aggregation, BPS ablation."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple
import csv
import numpy as np
import os
import time

from .data import Dataset
from .lloyd import lloyd
from .metrics import adjusted_rand_index, clustering_metrics, normalized_mutual_info
from .one_point import one_point_descent
from .seeding import init_centers, stable_seed
from .solvers import solve_bps_2pls, solve_d_local, solve_lloyd
from .state import make_state, wcss
from .two_point import screen_boundary_samples, two_point_search
from .verify import verify_d_local


METHODS = [
    ("Lloyd", lambda X, C0: solve_lloyd(X, C0)),
    ("D-LO", lambda X, C0: solve_d_local(X, C0, mode="first")),
    ("Min-D-LO", lambda X, C0: solve_d_local(X, C0, mode="best")),
    ("BPS-2PLS", lambda X, C0: solve_bps_2pls(X, C0, use_screening=True)),
]


def run_comparison(
    datasets: Sequence[Dataset],
    n_init: int,
    seed: int,
    out_dir: str,
    methods: Sequence[str],
    init_method: str = "sample",
    verify: bool = True,
) -> Tuple[List[dict], List[dict]]:
    os.makedirs(out_dir, exist_ok=True)
    run_rows: List[dict] = []
    verify_rows: List[dict] = []
    step_traces: Dict[Tuple[str, str], List[Tuple[int, str, float]]] = {}
    final_labels: Dict[Tuple[str, str], np.ndarray] = {}

    for ds in datasets:
        print(f"\n=== dataset {ds.name}: n={ds.X.shape[0]}, d={ds.X.shape[1]}, k={ds.k} ===")
        for r in range(n_init):
            rng = np.random.default_rng(stable_seed(seed, f"{ds.name}#{r}"))
            C0 = init_centers(ds.X, ds.k, init_method, rng)
            for mname in methods:
                fn = dict(METHODS)[mname]
                res = fn(ds.X, C0)
                m = clustering_metrics(res.labels, ds.y)
                row = {
                    "dataset": ds.name,
                    "n": ds.X.shape[0],
                    "d": ds.X.shape[1],
                    "k": ds.k,
                    "init": r,
                    "method": mname,
                    "wcss": res.objective,
                    "lloyd_iters": res.n_loyd_iters,
                    "one_point_scans": res.n_one_point_scans,
                    "one_point_moves": res.n_one_point_moves,
                    "two_point_rounds": res.n_two_point_rounds,
                    "pairs_evaluated": res.n_pairs_evaluated,
                    "total_local_rounds": res.total_local_rounds,
                    "seconds": res.seconds,
                    "ari": m["ari"],
                    "nmi": m["nmi"],
                    "purity": m["purity"],
                    "boundary_mean": (
                        float(np.mean(res.boundary_sizes)) if res.boundary_sizes else float("nan")
                    ),
                    # what is still improvable at the returned partition
                    "residual_one_point_gain": res.residual_one_point_gain,
                    "residual_one_point_pct": 100.0
                    * res.residual_one_point_gain
                    / max(abs(res.objective), 1e-12),
                    "residual_two_point_gain": res.residual_two_point_gain,
                    "residual_two_point_pct": 100.0
                    * res.residual_two_point_gain
                    / max(abs(res.objective), 1e-12),
                }
                run_rows.append(row)
                if r == 0:
                    step_traces[(ds.name, mname)] = res.step_trace
                    final_labels[(ds.name, mname)] = res.labels.copy()
                if verify and r == 0 and mname in ("Lloyd", "D-LO", "Min-D-LO", "BPS-2PLS"):
                    # --- D-local certificate: no improving one-point move may exist
                    g_d = verify_d_local(ds.X, res.labels, ds.k)
                    # --- two-point certificate: exhaustive two-point search over *all* samples
                    st = make_state(ds.X, res.labels, ds.k)
                    g2, _mv, _np = two_point_search(st, np.arange(ds.X.shape[0]))
                    scale = max(1.0, abs(res.objective))
                    verify_rows.append(
                        {
                            "dataset": ds.name,
                            "method": mname,
                            "wcss": res.objective,
                            "max_one_point_gain": g_d,
                            "d_local_ok": bool(g_d <= 1e-8 * scale),
                            "max_two_point_gain": g2,
                            "two_point_local_ok": bool(g2 <= 1e-8 * scale),
                        }
                    )
        # quick summary per dataset
        for mname in methods:
            vals = [row["wcss"] for row in run_rows if row["dataset"] == ds.name and row["method"] == mname]
            secs = [row["seconds"] for row in run_rows if row["dataset"] == ds.name and row["method"] == mname]
            print(
                f"   {mname:10s} mean WCSS = {np.mean(vals):14.6f}   "
                f"mean time = {np.mean(secs):6.3f}s"
            )

    # ---- write csv
    run_path = os.path.join(out_dir, "runs.csv")
    with open(run_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(run_rows[0].keys()))
        w.writeheader()
        for row in run_rows:
            w.writerow(row)
    if verify_rows:
        with open(os.path.join(out_dir, "verification.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(verify_rows[0].keys()))
            w.writeheader()
            for row in verify_rows:
                w.writerow(row)

    # ---- agreement between the final partitions of the different methods (first initialisation)
    agree_rows: List[dict] = []
    for ds in datasets:
        present = [m for m in methods if (ds.name, m) in final_labels]
        for a in range(len(present)):
            for b in range(a + 1, len(present)):
                ma, mb = present[a], present[b]
                la, lb = final_labels[(ds.name, ma)], final_labels[(ds.name, mb)]
                agree_rows.append(
                    {
                        "dataset": ds.name,
                        "method_a": ma,
                        "method_b": mb,
                        "ari": adjusted_rand_index(la, lb),
                        "nmi": normalized_mutual_info(la, lb),
                        "same_partition": bool(np.array_equal(la, lb)),
                        "n_differing_labels": int(np.sum(la != lb)),
                    }
                )
    if agree_rows:
        with open(os.path.join(out_dir, "agreement.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(agree_rows[0].keys()))
            w.writeheader()
            for row in agree_rows:
                w.writerow(row)
    return run_rows, verify_rows, step_traces, agree_rows


def _nanmean(values: Sequence[float]) -> float:
    """Mean of the finite entries; NaN when there is nothing to average."""
    arr = np.asarray([v for v in values], dtype=float)
    arr = arr[np.isfinite(arr)]
    return float(arr.mean()) if arr.size else float("nan")


def aggregate(run_rows: Sequence[dict]) -> List[dict]:
    out: List[dict] = []
    datasets = []
    for row in run_rows:
        if row["dataset"] not in datasets:
            datasets.append(row["dataset"])
    for ds in datasets:
        lloyd_w = np.array(
            [r["wcss"] for r in run_rows if r["dataset"] == ds and r["method"] == "Lloyd"]
        )
        for mname in dict.fromkeys(r["method"] for r in run_rows if r["dataset"] == ds):
            rows = [r for r in run_rows if r["dataset"] == ds and r["method"] == mname]
            wcss = np.array([r["wcss"] for r in rows])
            ref = lloyd_w if (mname != "Lloyd" and lloyd_w.size) else wcss
            gain = 100.0 * (ref.mean() - wcss.mean()) / max(abs(ref.mean()), 1e-12)
            out.append(
                {
                    "dataset": ds,
                    "method": mname,
                    "wcss_mean": float(wcss.mean()),
                    "wcss_std": float(wcss.std()),
                    "wcss_best": float(wcss.min()),
                    "improvement_over_lloyd_pct": float(gain),
                    "lloyd_iters_mean": float(np.mean([r["lloyd_iters"] for r in rows])),
                    "one_point_scans_mean": float(np.mean([r["one_point_scans"] for r in rows])),
                    "one_point_moves_mean": float(np.mean([r["one_point_moves"] for r in rows])),
                    "two_point_rounds_mean": float(np.mean([r["two_point_rounds"] for r in rows])),
                    "pairs_evaluated_mean": float(np.mean([r["pairs_evaluated"] for r in rows])),
                    "total_local_rounds_mean": float(np.mean([r["total_local_rounds"] for r in rows])),
                    "seconds_mean": float(np.mean([r["seconds"] for r in rows])),
                    "ari_mean": float(np.nanmean([r["ari"] for r in rows])),
                    "nmi_mean": float(np.nanmean([r["nmi"] for r in rows])),
                    "purity_mean": float(np.nanmean([r["purity"] for r in rows])),
                    "residual_one_point_pct_mean": _nanmean(
                        [r["residual_one_point_pct"] for r in rows]
                    ),
                    "residual_two_point_pct_mean": _nanmean(
                        [r["residual_two_point_pct"] for r in rows]
                    ),
                    "n_runs": len(rows),
                }
            )
    return out


def write_summary_md(
    agg: Sequence[dict], path: str, agree_rows: Optional[Sequence[dict]] = None
) -> None:
    lines = []
    lines.append("# Results of the three k-means local-optimality schemes\n")
    lines.append(
        "All numbers are means over the shared random initialisations of one dataset.  "
        "`WCSS` is the within-cluster sum of squares (lower is better); "
        "`gain` is the mean improvement over Lloyd's algorithm in percent.\n"
    )
    for ds in dict.fromkeys(a["dataset"] for a in agg):
        lines.append(f"\n## {ds}\n")
        lines.append(
            "| method | WCSS | std | gain vs Lloyd [%] | Lloyd iters | 1-pt scans | 1-pt moves | "
            "2-pt rounds | pairs eval. | local rounds | time [s] | ARI | NMI | purity | "
            "residual 1-pt [%] | residual 2-pt [%] |"
        )
        lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for a in agg:
            if a["dataset"] != ds:
                continue
            lines.append(
                "| {method} | {wcss_mean:.4f} | {wcss_std:.4f} | {improvement_over_lloyd_pct:.3f} | "
                "{lloyd_iters_mean:.1f} | {one_point_scans_mean:.1f} | {one_point_moves_mean:.1f} | "
                "{two_point_rounds_mean:.1f} | {pairs_evaluated_mean:.0f} | {total_local_rounds_mean:.1f} | "
                "{seconds_mean:.4f} | {ari_mean:.4f} | {nmi_mean:.4f} | {purity_mean:.4f} | "
                "{residual_one_point_pct_mean:.4f} | {residual_two_point_pct_mean:.4f} |".format(**a)
            )
    if agree_rows:
        lines.append("\n## Agreement between the final partitions (first initialisation)\n")
        lines.append("| dataset | method A | method B | ARI | NMI | #labels changed |")
        lines.append("|---|---|---|---|---|---|")
        for r in agree_rows:
            lines.append(
                f"| {r['dataset']} | {r['method_a']} | {r['method_b']} | {r['ari']:.4f} | "
                f"{r['nmi']:.4f} | {r['n_differing_labels']} |"
            )
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def ablation_study(
    datasets: Sequence[Dataset], seed: int, out_dir: str, init_method: str = "sample"
) -> List[dict]:
    """Paired BPS-on / BPS-off comparison of the first two-point round (paper Sec. 8.1).

    For every dataset we descend to a D-local state and then measure
      * the screened search  (candidates = boundary set B), and
      * the unscreened search (candidates = all samples),
    which by the safety property of the certificate must return the same best move.
    """
    rows: List[dict] = []
    for ds in datasets:
        rng = np.random.default_rng(stable_seed(seed, ds.name))
        C0 = init_centers(ds.X, ds.k, init_method, rng)
        state, _, _ = lloyd(ds.X, C0)
        state, _, _, _ = one_point_descent(state, mode="best")

        t0 = time.perf_counter()
        boundary, _ub = screen_boundary_samples(state, 0.0)
        t_screen = time.perf_counter() - t0
        t0 = time.perf_counter()
        g_screened, move_screened, pairs_screened = two_point_search(state, boundary)
        t_screened = time.perf_counter() - t0

        t0 = time.perf_counter()
        g_full, move_full, pairs_full = two_point_search(state, np.arange(ds.X.shape[0]))
        t_full = time.perf_counter() - t0

        rows.append(
            {
                "dataset": ds.name,
                "n": ds.X.shape[0],
                "k": ds.k,
                "boundary_size": int(boundary.size),
                "pruning_rate_pct": 100.0 * (1.0 - boundary.size / ds.X.shape[0]),
                "screening_time_s": t_screen,
                "search_time_screened_s": t_screened,
                "search_time_unscreened_s": t_full,
                "speedup": (t_full / t_screened) if t_screened > 0 else float("nan"),
                "pairs_screened": pairs_screened,
                "pairs_unscreened": pairs_full,
                "pair_reduction_factor": (pairs_full / pairs_screened) if pairs_screened else float("nan"),
                "gain_screened": g_screened,
                "gain_unscreened": g_full,
                "same_optimum": bool(abs(g_screened - g_full) <= 1e-9 * max(1.0, abs(g_full))),
            }
        )
        print(
            f"  ablation {ds.name:16s} |B|={boundary.size:5d}/{ds.X.shape[0]:5d} "
            f"({rows[-1]['pruning_rate_pct']:5.1f}% pruned)  "
            f"pairs {pairs_screened:8d} vs {pairs_full:10d}  "
            f"time {t_screened:7.3f}s vs {t_full:7.3f}s  "
            f"same optimum: {rows[-1]['same_optimum']}"
        )
    if rows:
        with open(os.path.join(out_dir, "ablation.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            w.writeheader()
            for row in rows:
                w.writerow(row)
    return rows
