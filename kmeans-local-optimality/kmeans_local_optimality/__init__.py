"""Modular implementation of the k-means local-optimality comparison.

See README.md for the layout; run_paper.py reproduces every number of the report.
"""

from __future__ import annotations

from .state import TWO_PI, State, sq_dist_to_centroid, sq_dist_to_centroids, make_state, wcss, objective_from_stats, refresh_clusters, repair_empty_clusters
from .lloyd import lloyd
from .one_point import one_point_gains, apply_one_point_move, one_point_descent
from .two_point import build_upper_envelope, query_upper_envelope, screen_boundary_samples, best_move_for_pairs, two_point_search, apply_two_point_move
from .solvers import RunResult, residual_one_point_gain, residual_two_point_gain, audit_partition, solve_lloyd, solve_d_local, solve_bps_2pls
from .verify import brute_force_wcss, brute_force_two_point_move, verify_d_local, self_test
from .data import Dataset, make_hard_gmm, load_mat_from_zip, build_datasets
from .metrics import contingency, adjusted_rand_index, normalized_mutual_info, purity, clustering_metrics
from .seeding import init_centers, stable_seed
from .experiment import METHODS, run_comparison, aggregate, write_summary_md, ablation_study
from .figures import make_figures
from .cli import default_data_zip, main

__all__ = [
    "TWO_PI",
    "State",
    "sq_dist_to_centroid",
    "sq_dist_to_centroids",
    "make_state",
    "wcss",
    "objective_from_stats",
    "refresh_clusters",
    "repair_empty_clusters",
    "lloyd",
    "one_point_gains",
    "apply_one_point_move",
    "one_point_descent",
    "build_upper_envelope",
    "query_upper_envelope",
    "screen_boundary_samples",
    "best_move_for_pairs",
    "two_point_search",
    "apply_two_point_move",
    "RunResult",
    "residual_one_point_gain",
    "residual_two_point_gain",
    "audit_partition",
    "solve_lloyd",
    "solve_d_local",
    "solve_bps_2pls",
    "brute_force_wcss",
    "brute_force_two_point_move",
    "verify_d_local",
    "self_test",
    "Dataset",
    "make_hard_gmm",
    "load_mat_from_zip",
    "build_datasets",
    "contingency",
    "adjusted_rand_index",
    "normalized_mutual_info",
    "purity",
    "clustering_metrics",
    "init_centers",
    "stable_seed",
    "METHODS",
    "run_comparison",
    "aggregate",
    "write_summary_md",
    "ablation_study",
    "make_figures",
    "default_data_zip",
    "main",
]
