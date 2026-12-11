"""All figures: WCSS bars, gap/cost panels, zoomed descent trajectories, pruning."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence, Tuple
import math
import numpy as np
import os

from .lloyd import lloyd

# keep matplotlib's font cache inside the writable temporary directory
if "MPLCONFIGDIR" not in os.environ:
    import tempfile

    os.environ["MPLCONFIGDIR"] = os.path.join(tempfile.gettempdir(), "mplcache")


def make_figures(
    run_rows: Sequence[dict],
    agg: Sequence[dict],
    out_dir: str,
    step_traces: Optional[Dict[Tuple[str, str], List[Tuple[int, str, float]]]] = None,
) -> None:
    """Generate all figures.

    The objective (WCSS) is the subject of the figures; the cost of the extra precision is
    only a supporting panel.  Lloyd is always drawn explicitly, since it is the reference
    against which the local-search methods are compared.
    """
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as exc:  # pragma: no cover
        print(f"[warn] matplotlib unavailable ({exc}); skipping figures")
        return
    fig_dir = os.path.join(out_dir, "figures")
    os.makedirs(fig_dir, exist_ok=True)

    datasets = list(dict.fromkeys(r["dataset"] for r in run_rows))
    methods = list(dict.fromkeys(r["method"] for r in run_rows))
    colors = {
        "Lloyd": "#8C8C8C",
        "D-LO": "#F58518",
        "Min-D-LO": "#54A24B",
        "BPS-2PLS": "#4C78A8",
    }

    def _save(fig, stem: str) -> None:
        """Save as PNG (raster preview) and PDF (vector, for LaTeX)."""
        fig.savefig(os.path.join(fig_dir, f"{stem}.png"), dpi=150, bbox_inches="tight")
        fig.savefig(os.path.join(fig_dir, f"{stem}.pdf"), bbox_inches="tight")

    def _a(ds: str, m: str) -> dict:
        return [x for x in agg if x["dataset"] == ds and x["method"] == m][0]

    # ------------------------------------------------------------------
    # Figure 1 (main): the final objective per dataset, one panel each.
    # Lloyd is drawn explicitly and carries the reference value.
    # ------------------------------------------------------------------
    ncol = min(3, len(datasets))
    nrow = int(math.ceil(len(datasets) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(4.5 * ncol, 2.3 * nrow), squeeze=False)
    for idx, ds in enumerate(datasets):
        ax = axes[idx // ncol][idx % ncol]
        names = list(methods)
        values = [_a(ds, m)["wcss_mean"] for m in names]
        ypos = np.arange(len(names))[::-1]
        bars = ax.barh(
            ypos,
            values,
            height=0.6,
            color=[colors.get(m, "#4C78A8") for m in names],
        )
        lo, hi = min(values), max(values)
        span = max(hi - lo, 1e-12)
        ax.set_xlim(lo - 0.62 * span, hi + 0.55 * span)
        base = values[0]
        for b, v, m in zip(bars, values, names):
            txt = f"{v:,.1f}" if m == "Lloyd" else f"{v:,.1f}   ({100.0 * (base - v) / base:.2f}%)"
            ax.text(
                v + 0.10 * span,
                b.get_y() + b.get_height() / 2,
                txt,
                va="center",
                fontsize=6.8,
            )
        ax.set_yticks(ypos)
        ax.set_yticklabels(names, fontsize=8)
        ax.set_title(ds, fontsize=9)
        ax.set_xlabel("mean WCSS over 10 shared starts (axis zoomed)", fontsize=7.5)
        ax.xaxis.set_major_locator(plt.MaxNLocator(4))
        ax.grid(axis="x", alpha=0.3)
    for j in range(len(datasets), nrow * ncol):
        axes[j // ncol][j % ncol].axis("off")
    fig.tight_layout()
    _save(fig, "wcss_main")
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 2: how the improvable gap is structured (left and middle,
    # the subject) and what the extra precision costs (right, supporting).
    # The residual two-point gap is an order of magnitude smaller than
    # the rest, so it gets its own panel and its own scale.
    # ------------------------------------------------------------------
    fig, axes = plt.subplots(1, 3, figsize=(max(12, 3.2 * len(datasets)), 3.4))
    width = 0.8 / 2
    x = np.arange(len(datasets))
    one_point, still_open, two_point = [], [], []
    for ds in datasets:
        lloyd = _a(ds, "Lloyd")["wcss_mean"]
        dloc = _a(ds, "Min-D-LO")["wcss_mean"]
        bps = _a(ds, "BPS-2PLS")["wcss_mean"]
        one_point.append(100.0 * (lloyd - dloc) / lloyd)
        still_open.append(_a(ds, "Min-D-LO")["residual_two_point_pct_mean"])
        two_point.append(100.0 * (dloc - bps) / dloc)
    axes[0].bar(x - width / 2, one_point, width, label="closed by the one-point check", color="#54A24B")
    axes[0].bar(x + width / 2, two_point, width, label="closed by the two-point check", color="#4C78A8")
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(datasets, rotation=25, ha="right", fontsize=7)
    axes[0].set_ylabel("share of the Lloyd objective [%]")
    axes[0].set_title("How much of the gap is closed", fontsize=10)
    axes[0].legend(fontsize=7)
    axes[0].grid(axis="y", alpha=0.3)

    axes[1].bar(x, still_open, 0.55, color="#E45756")
    for xi, v in zip(x, still_open):
        if np.isfinite(v):
            axes[1].text(xi, v, f"{v:.3f}", ha="center", va="bottom", fontsize=6.5)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(datasets, rotation=25, ha="right", fontsize=7)
    axes[1].set_ylabel("share of the D-local objective [%]")
    axes[1].set_title("Still open after the one-point check", fontsize=10)
    axes[1].grid(axis="y", alpha=0.3)

    for mi, m in enumerate(methods):
        vals = [_a(ds, m)["total_local_rounds_mean"] for ds in datasets]
        axes[2].bar(x + mi * (0.8 / len(methods)), vals, 0.8 / len(methods), label=m,
                    color=colors.get(m, "#4C78A8"))
    axes[2].set_xticks(x + 0.4 - 0.8 / len(methods))
    axes[2].set_xticklabels(datasets, rotation=25, ha="right", fontsize=7)
    axes[2].set_ylabel("local-search rounds per run")
    axes[2].set_title("What the extra precision costs", fontsize=10)
    axes[2].legend(fontsize=7, loc="upper right")
    top = max([_a(ds, m)["total_local_rounds_mean"] for ds in datasets for m in methods] + [1.0])
    axes[2].set_ylim(0, top * 1.22)
    axes[2].text(0.02, 0.97, "Lloyd performs no local search", transform=axes[2].transAxes,
                 fontsize=6.5, va="top", color=colors.get("Lloyd", "#8C8C8C"))
    axes[2].grid(axis="y", alpha=0.3)
    fig.tight_layout()
    _save(fig, "gap_and_cost")
    plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 3: descent trajectories.  Lloyd is drawn as a horizontal
    # reference line so that its plateau stays visible next to the others.
    # ------------------------------------------------------------------
    if step_traces:
        ncol = min(3, len(datasets))
        nrow = int(math.ceil(len(datasets) / ncol))
        fig, axes = plt.subplots(nrow, ncol, figsize=(4.6 * ncol, 3.4 * nrow), squeeze=False)
        for idx, ds in enumerate(datasets):
            ax = axes[idx // ncol][idx % ncol]
            base = None
            lloyd_final = None
            for m in methods:
                pts = step_traces.get((ds, m))
                if not pts:
                    continue
                xs = [p[0] for p in pts]
                ys = [p[2] for p in pts]
                if base is None:
                    base = ys[0] if ys else 1.0
                ax.plot(xs, [100.0 * y / base for y in ys], marker="o", ms=2.5, lw=1.2,
                        color=colors.get(m, "#4C78A8"), label=m)
                if m == "Lloyd":
                    lloyd_final = 100.0 * ys[-1] / base
            if lloyd_final is not None:
                ax.axhline(lloyd_final, ls="--", lw=1.2, zorder=5,
                           color=colors.get("Lloyd", "#8C8C8C"))
                ax.text(0.98, lloyd_final, " Lloyd stops here", transform=ax.get_yaxis_transform(),
                        ha="right", va="bottom", fontsize=6.5, zorder=6,
                        color=colors.get("Lloyd", "#8C8C8C"))
            ax.set_title(ds, fontsize=9)
            ax.set_xlabel("cumulative steps (Lloyd + local searches)")
            ax.set_ylabel("WCSS / initial WCSS [%]")
            ax.grid(alpha=0.3)
            ax.legend(fontsize=7)
        for j in range(len(datasets), nrow * ncol):
            axes[j // ncol][j % ncol].axis("off")
        fig.tight_layout()
        _save(fig, "convergence")
        plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 4 (supporting): pruning efficiency of the boundary screen.
    # ------------------------------------------------------------------
    rows_bps = [r for r in run_rows if r["method"] == "BPS-2PLS"]
    if rows_bps:
        fig, ax = plt.subplots(figsize=(max(6, 1.6 * len(datasets)), 3.6))
        vals = []
        for ds in datasets:
            sub = [r for r in rows_bps if r["dataset"] == ds]
            vals.append(100.0 * (1.0 - np.nanmean([r["boundary_mean"] for r in sub]) / sub[0]["n"]))
        ax.bar(np.arange(len(datasets)), vals, color="#4C78A8")
        ax.set_xticks(np.arange(len(datasets)))
        ax.set_xticklabels(datasets, rotation=20, ha="right", fontsize=8)
        ax.set_ylabel("BPS pruning rate [%]")
        ax.set_title("Boundary-point screening: fraction of samples discarded")
        ax.grid(axis="y", alpha=0.3)
        fig.tight_layout()
        _save(fig, "pruning")
        plt.close(fig)

    # ------------------------------------------------------------------
    # Figure 5: descent trajectories of ALL datasets (synthetic + real).
    # The y-axis of every panel is zoomed to the band where the methods
    # separate (from just below the best final value to just above the
    # Lloyd plateau); the common initial drop from 100% is clipped on
    # purpose, because it is identical for all methods and carries no
    # information about their differences.
    # ------------------------------------------------------------------
    if step_traces:
        ncol = min(3, len(datasets))
        nrow = int(math.ceil(len(datasets) / ncol))
        fig, axes = plt.subplots(nrow, ncol, figsize=(2.3 * ncol, 1.5 * nrow), squeeze=False)
        for idx, ds in enumerate(datasets):
            ax = axes[idx // ncol][idx % ncol]
            base = None
            lloyd_final = None
            lloyd_stop_x = 0
            finals = []
            local_finals = []
            xmax = 1
            for m in methods:
                pts = step_traces.get((ds, m))
                if not pts:
                    continue
                xs = [p[0] for p in pts]
                ys = [p[2] for p in pts]
                if base is None:
                    base = ys[0] if ys else 1.0
                ax.plot(xs, [100.0 * y / base for y in ys], marker="o", ms=1.6, lw=0.9,
                        color=colors.get(m, "#4C78A8"), label=m)
                finals.append(100.0 * ys[-1] / base)
                xmax = max(xmax, xs[-1] if xs else 1)
                if m == "Lloyd":
                    lloyd_final = 100.0 * ys[-1] / base
                    lloyd_stop_x = xs[-1] if xs else 0
                else:
                    local_finals.append(100.0 * ys[-1] / base)
            if lloyd_final is not None and finals:
                lo_f, hi_f = min(finals), lloyd_final
                span = max(hi_f - lo_f, 1e-4 * max(abs(hi_f), 1.0))
                ax.set_ylim(lo_f - 0.30 * span, hi_f + 0.55 * span)
                ax.axhline(lloyd_final, ls="--", lw=0.9, zorder=5,
                           color=colors.get("Lloyd", "#8C8C8C"))
                ax.text(0.98, lloyd_final, " Lloyd stops here", transform=ax.get_yaxis_transform(),
                        ha="right", va="bottom", fontsize=5.0, zorder=6,
                        color=colors.get("Lloyd", "#8C8C8C"))
            ax.set_title(ds, fontsize=7.5)
            ax.set_xlabel("cumulative steps", fontsize=6.5)
            ax.set_ylabel("WCSS / initial [%]", fontsize=6.5)
            ax.tick_params(labelsize=6.0)
            ax.xaxis.set_major_locator(plt.MaxNLocator(4))
            ax.yaxis.set_major_locator(plt.MaxNLocator(4))
            ax.grid(alpha=0.3)
            if idx == 0:
                ax.legend(fontsize=5.5, loc="upper right", framealpha=0.6)
            # inset: magnify the end-game (after Lloyd stops), where the
            # local-search methods actually separate from each other
            if local_finals:
                spread = max(local_finals) - min(local_finals)
                pad = max(0.25 * spread, 1e-3)
                axi = ax.inset_axes([0.58, 0.40, 0.40, 0.52])
                for m in methods:
                    if m == "Lloyd":
                        continue
                    pts = step_traces.get((ds, m))
                    if not pts:
                        continue
                    xs = [p[0] for p in pts]
                    ys = [100.0 * p[2] / base for p in pts]
                    axi.plot(xs, ys, lw=0.8, color=colors.get(m, "#4C78A8"))
                axi.set_xlim(max(0, lloyd_stop_x - 0.05 * xmax), xmax * 1.03)
                axi.set_ylim(min(local_finals) - pad, max(local_finals) + pad)
                axi.set_xticks([])
                axi.set_yticks([])
                for s in axi.spines.values():
                    s.set_linewidth(0.5)
                axi.text(0.03, 0.97, "tail zoom", transform=axi.transAxes,
                         fontsize=4.5, va="top", color="#444444")
        for j in range(len(datasets), nrow * ncol):
            axes[j // ncol][j % ncol].axis("off")
        fig.tight_layout(pad=0.4, h_pad=0.5, w_pad=0.5)
        _save(fig, "trajectories")
        plt.close(fig)
