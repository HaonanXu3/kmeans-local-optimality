"""Command-line entry point (also used by run_demo.py / run_paper.py)."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple
import argparse
import csv
import numpy as np
import os

from .data import build_datasets
from .experiment import METHODS, ablation_study, aggregate, run_comparison, write_summary_md
from .figures import make_figures
from .seeding import init_centers, stable_seed
from .verify import self_test


def default_data_zip() -> str:
    """Locate the released code package (used for the five real benchmark datasets).

    Looks in ``data/`` of the repository, next to the repository, and one level above it,
    so the same code works from a clone and from the author's project folder.  The zip is
    third-party material and is not redistributed; see data/README.md.
    """
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    for candidate in (
        os.path.join(root, "data", "BPS-2PLS-codex-release.zip"),
        os.path.join(root, "BPS-2PLS-codex-release.zip"),
        os.path.join(os.path.dirname(root), "BPS-2PLS-codex-release.zip"),
        os.path.join(here, "BPS-2PLS-codex-release.zip"),
    ):
        if os.path.exists(candidate):
            return candidate
    return os.path.join(root, "data", "BPS-2PLS-codex-release.zip")


def main(argv: Optional[Sequence[str]] = None) -> int:
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=os.path.join(root, "results"), help="output directory")
    ap.add_argument("--n-init", type=int, default=10, help="shared random initialisations per dataset")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--init", default="sample", choices=["sample", "kmeans++"])
    ap.add_argument(
        "--methods",
        default="Lloyd,D-LO,Min-D-LO,BPS-2PLS",
        help="comma separated subset of methods to run",
    )
    ap.add_argument("--datasets", default="all", help="'all' or comma separated dataset names")
    ap.add_argument("--data-zip", default=default_data_zip())
    ap.add_argument("--quick", action="store_true", help="synthetic datasets only (fast)")
    ap.add_argument("--self-test", action="store_true", help="run the correctness checks only")
    ap.add_argument("--no-verify", action="store_true")
    ap.add_argument("--no-ablation", action="store_true", help="skip the BPS on/off study")
    ap.add_argument(
        "--figures-only",
        action="store_true",
        help="regenerate the figures from an existing --out directory (re-runs the first "
        "initialisation only to rebuild the descent trajectories)",
    )
    args = ap.parse_args(argv)

    if args.self_test:
        return 0 if self_test() else 1

    methods = [m.strip() for m in args.methods.split(",") if m.strip()]
    datasets = build_datasets(args.data_zip, quick=args.quick)
    if args.datasets != "all":
        wanted = [d.strip() for d in args.datasets.split(",")]
        datasets = [d for d in datasets if d.name in wanted]
    if not datasets:
        print("no datasets selected")
        return 1

    print(f"datasets: {[d.name for d in datasets]}")
    print(f"methods : {methods}")

    os.makedirs(args.out, exist_ok=True)

    if args.figures_only:
        run_path = os.path.join(args.out, "runs.csv")
        if not os.path.exists(run_path):
            print(f"no {run_path} found; run the experiment first")
            return 1
        with open(run_path, newline="", encoding="utf-8") as fh:
            run_rows = [
                {k: (float(v) if k not in ("dataset", "method", "init") else v) for k, v in row.items()}
                for row in csv.DictReader(fh)
            ]
        agg = aggregate(run_rows)
        step_traces: Dict[Tuple[str, str], List[Tuple[int, str, float]]] = {}
        for ds in datasets:
            for mname in methods:
                rng = np.random.default_rng(stable_seed(args.seed, f"{ds.name}#0"))
                C0 = init_centers(ds.X, ds.k, args.init, rng)
                step_traces[(ds.name, mname)] = dict(METHODS)[mname](ds.X, C0).step_trace
        make_figures(run_rows, agg, args.out, step_traces)
        print(f"figures regenerated in {os.path.abspath(args.out)}")
        return 0

    run_rows, verify_rows, step_traces, agree_rows = run_comparison(
        datasets,
        n_init=args.n_init,
        seed=args.seed,
        out_dir=args.out,
        methods=methods,
        init_method=args.init,
        verify=not args.no_verify,
    )
    agg = aggregate(run_rows)
    with open(os.path.join(args.out, "summary.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(agg[0].keys()))
        w.writeheader()
        for row in agg:
            w.writerow(row)
    write_summary_md(agg, os.path.join(args.out, "summary.md"), agree_rows)
    make_figures(run_rows, agg, args.out, step_traces)

    if not args.no_ablation:
        print("\n=== boundary-point screening ablation (first two-point round, D-local state) ===")
        ablation_study(datasets, args.seed, args.out, init_method=args.init)

    print("\n=== summary (mean WCSS per dataset and method) ===")
    for ds in dict.fromkeys(a["dataset"] for a in agg):
        print(f"\n{ds}")
        for a in agg:
            if a["dataset"] != ds:
                continue
            print(
                f"  {a['method']:10s} WCSS {a['wcss_mean']:14.4f}  "
                f"gain {a['improvement_over_lloyd_pct']:7.3f}%  "
                f"rounds {a['total_local_rounds_mean']:7.1f}  "
                f"pairs {a['pairs_evaluated_mean']:10.0f}  "
                f"time {a['seconds_mean']:7.3f}s  ARI {a['ari_mean']:.4f}"
            )
    if agree_rows:
        print("\n=== agreement between the final partitions (first initialisation) ===")
        for r in agree_rows:
            print(
                f"  {r['dataset']:18s} {r['method_a']:9s} vs {r['method_b']:9s} "
                f"ARI {r['ari']:.4f}  NMI {r['nmi']:.4f}  labels changed {r['n_differing_labels']}"
            )
    if verify_rows:
        bad_d = [v for v in verify_rows if not v["d_local_ok"]]
        bad_2 = [v for v in verify_rows if not v["two_point_local_ok"]]
        print(
            f"\nOptimality certificates (first initialisation of each dataset):\n"
            f"  D-local (no improving one-point move): {len(verify_rows) - len(bad_d)}/{len(verify_rows)} ok"
        )
        for v in bad_d:
            print("    FAILED (D-local):", v)
        print(
            f"  two-point local (no improving two-point move): "
            f"{len(verify_rows) - len(bad_2)}/{len(verify_rows)} ok"
        )
        for v in bad_2:
            print(f"    not two-point local: {v['dataset']:14s} {v['method']:10s} "
                  f"residual gain = {v['max_two_point_gain']:.6g}")
        print("  (the two-point residual of the D-local methods is exactly the gap that the "
              "two-point check closes)")
    print(f"\nresults written to {os.path.abspath(args.out)}")
    return 0
