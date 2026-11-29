"""
results_plotter.py — LIFELINE Phase 2

Generates comparison plots and tables from CaseResult objects.
Saves PNG files and a comparison Markdown table.
"""

from __future__ import annotations

import os
from typing import List

try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.patches as mpatches
    HAS_MPL = True
except ImportError:
    HAS_MPL = False

from .campaign_coordinator import CaseResult


TIER_COLORS = {"S": "#4CAF50", "M": "#2196F3", "L": "#FF9800", "X": "#9C27B0"}
SCENARIO_LABELS = {
    1: "Delta Flood",
    2: "Mountain EQ",
    3: "Coastal Cyclone",
    4: "Urban Flash",
    5: "Landslide",
    6: "Outbreak Camp",
}


def generate_plots(results: List[CaseResult], outdir: str = "results"):
    os.makedirs(outdir, exist_ok=True)

    if not HAS_MPL:
        print("matplotlib not available; skipping plots.")
        _write_comparison_table(results, outdir)
        return

    _plot_time_by_tier(results, outdir)
    _plot_memory_by_tier(results, outdir)
    _plot_time_per_module(results, outdir)
    _plot_cargo_vs_capacity(results, outdir)
    _plot_edit_distance(results, outdir)
    _plot_claims_accuracy(results, outdir)
    _write_comparison_table(results, outdir)
    print(f"  Generated plots in {outdir}/")


def _plot_time_by_tier(results, outdir):
    fig, ax = plt.subplots(figsize=(10, 5))
    tiers = ["S", "M", "L", "X"]
    for tier in tiers:
        sub = [cr for cr in results if cr.tier == tier]
        if not sub:
            continue
        x = [cr.case_no for cr in sub]
        y = [cr.total_time_ms for cr in sub]
        ax.bar(x, y, color=TIER_COLORS.get(tier, "grey"), label=f"Tier {tier}", width=0.8)
    ax.set_xlabel("Case Number")
    ax.set_ylabel("Total Processing Time (ms)")
    ax.set_title("Processing Time per Case by Tier")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "time_by_tier.png"), dpi=120)
    plt.close(fig)


def _plot_memory_by_tier(results, outdir):
    fig, ax = plt.subplots(figsize=(10, 5))
    for tier in ["S", "M", "L", "X"]:
        sub = [cr for cr in results if cr.tier == tier]
        if not sub:
            continue
        vals = []
        for cr in sub:
            mods = [cr.mod_a, cr.mod_b, cr.mod_c, cr.mod_d,
                    cr.mod_e, cr.mod_f, cr.mod_g, cr.mod_h]
            total_kb = sum(m.memory_kb for m in mods if m is not None)
            vals.append(total_kb)
        x = [cr.case_no for cr in sub]
        ax.scatter(x, vals, color=TIER_COLORS.get(tier, "grey"),
                   label=f"Tier {tier}", alpha=0.8, s=40)
    ax.set_xlabel("Case Number")
    ax.set_ylabel("Peak Memory (KB)")
    ax.set_title("Peak Memory Usage per Case")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "memory_by_tier.png"), dpi=120)
    plt.close(fig)


def _plot_time_per_module(results, outdir):
    module_names = ["A: Cargo", "B: Routes", "C: Sched.", "D: Queue",
                    "E: Radio", "F: Network", "G: Pipeline", "H: Safety"]
    attrs = ["mod_a", "mod_b", "mod_c", "mod_d",
             "mod_e", "mod_f", "mod_g", "mod_h"]

    # Average time per module per tier
    tiers = ["S", "M", "L", "X"]
    tier_avgs = {}
    for tier in tiers:
        sub = [cr for cr in results if cr.tier == tier]
        if not sub:
            continue
        avgs = []
        for attr in attrs:
            times = [getattr(cr, attr).time_ms for cr in sub
                     if getattr(cr, attr) is not None]
            avgs.append(sum(times) / len(times) if times else 0)
        tier_avgs[tier] = avgs

    fig, ax = plt.subplots(figsize=(12, 6))
    x = range(len(module_names))
    width = 0.2
    for i, (tier, avgs) in enumerate(tier_avgs.items()):
        offsets = [xi + (i - len(tier_avgs) / 2) * width for xi in x]
        ax.bar(offsets, avgs, width=width, label=f"Tier {tier}",
               color=TIER_COLORS.get(tier, "grey"), alpha=0.85)
    ax.set_xticks(list(x))
    ax.set_xticklabels(module_names, rotation=20, ha="right")
    ax.set_ylabel("Average Time (ms)")
    ax.set_title("Average Module Runtime by Tier")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "module_time_comparison.png"), dpi=120)
    plt.close(fig)


def _plot_cargo_vs_capacity(results, outdir):
    fig, ax = plt.subplots(figsize=(9, 5))
    for cr in results:
        if cr.mod_a and cr.mod_a.result:
            case_obj = None  # capacity is in header; we stored it via claims_check
            # We need capacity; it's not stored in CaseResult directly.
            # Use the flat row
            row = cr.flat_row()
            val = row.get("A_best_value")
            if val is not None:
                ax.scatter(cr.case_no, val,
                           color=TIER_COLORS.get(cr.tier, "grey"),
                           s=30, alpha=0.8)
    patches = [mpatches.Patch(color=TIER_COLORS[t], label=f"Tier {t}")
               for t in ["S", "M", "L", "X"] if any(cr.tier == t for cr in results)]
    ax.legend(handles=patches)
    ax.set_xlabel("Case Number")
    ax.set_ylabel("Best Cargo Value (Knapsack)")
    ax.set_title("Module A: Optimal Cargo Value per Case")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "cargo_values.png"), dpi=120)
    plt.close(fig)


def _plot_edit_distance(results, outdir):
    fig, ax = plt.subplots(figsize=(9, 5))
    computed = []
    stored = []
    case_nos = []
    for cr in results:
        if cr.mod_e and cr.mod_e.result:
            ed = cr.mod_e.result.get("edit_distance")
            se = cr.mod_e.result.get("stored_edit_bound")
            if ed is not None and se is not None:
                computed.append(ed)
                stored.append(se)
                case_nos.append(cr.case_no)

    ax.plot(case_nos, stored, "o--", color="steelblue", label="Stored (Phase 1)", markersize=4)
    ax.plot(case_nos, computed, "s-", color="tomato", label="Computed (KMP/Levenshtein)", markersize=4)
    ax.set_xlabel("Case Number")
    ax.set_ylabel("Edit Distance")
    ax.set_title("Module E: Edit Distance — Stored vs Computed")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "edit_distance_comparison.png"), dpi=120)
    plt.close(fig)


def _plot_claims_accuracy(results, outdir):
    """Bar chart of how many tier-S claims match."""
    s_results = [cr for cr in results if cr.tier == "S" and cr.claims_check]
    if not s_results:
        return

    keys = ["cargo_match", "window_count_match", "window_value_match",
            "drum_match", "cover_match"]
    labels = ["Cargo", "Win Count", "Win Value", "Drum", "VC Cover"]
    match_counts = [sum(1 for cr in s_results if cr.claims_check.get(k) is True)
                    for k in keys]
    total = len(s_results)

    fig, ax = plt.subplots(figsize=(9, 5))
    bars = ax.bar(labels, match_counts, color="#4CAF50", alpha=0.85)
    ax.axhline(total, color="red", linestyle="--", label=f"Total cases ({total})")
    for bar, cnt in zip(bars, match_counts):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
                f"{cnt}/{total}", ha="center", va="bottom", fontsize=10)
    ax.set_ylim(0, total + 2)
    ax.set_ylabel("Cases Matching Phase 1 Claims")
    ax.set_title("Phase 2 vs Phase 1 Claims Accuracy (Tier S)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(os.path.join(outdir, "claims_accuracy.png"), dpi=120)
    plt.close(fig)


def _write_comparison_table(results, outdir):
    path = os.path.join(outdir, "comparison_table.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write("# LIFELINE Phase 2 — Algorithm Comparison Table\n\n")
        f.write("| Case ID | Tier | Sc | Valid | A Best Val | C Count | C Value | "
                "E Edit | H Safe | VC Size | Total ms |\n")
        f.write("|---------|------|----|-------|------------|---------|---------|"
                "--------|--------|---------|----------|\n")
        for cr in results:
            def v(m, k, default="?"): return str(m.result.get(k, default)) if m and m.result else "?"
            vp = "PASS" if (cr.validation and cr.validation.passed) else "FAIL"
            f.write(f"| {cr.case_id} | {cr.tier} | {cr.scenario} | {vp} | "
                    f"{v(cr.mod_a, 'best_value')} | "
                    f"{v(cr.mod_c, 'max_count')} | "
                    f"{v(cr.mod_c, 'max_value')} | "
                    f"{v(cr.mod_e, 'edit_distance')} | "
                    f"{v(cr.mod_h, 'safety_satisfied')} | "
                    f"{v(cr.mod_h, 'sensor_vertex_cover_size')} | "
                    f"{cr.total_time_ms:.2f} |\n")

    print(f"  Comparison table: {path}")
