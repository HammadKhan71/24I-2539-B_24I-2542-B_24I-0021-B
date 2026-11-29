"""
engine.py — LIFELINE Phase 2 main entry point.

Usage:
    python -m src.engine --dataset cases.xlsx [--out results/results.csv]
                         [--plots] [--log prediction_log.md]
"""

from __future__ import annotations

import argparse
import csv
import os
import sys

from .campaign_coordinator import LifelineEngine


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(
        description="LIFELINE Phase 2 — Relief-Command Engine"
    )
    ap.add_argument("--dataset", default="cases.xlsx",
                    help="Path to Phase 1 cases.xlsx (default: cases.xlsx)")
    ap.add_argument("--out", default="results/results.csv",
                    help="Output CSV path (default: results/results.csv)")
    ap.add_argument("--plots", action="store_true",
                    help="Generate comparison plots in results/")
    ap.add_argument("--log", default="prediction_log.md",
                    help="Prediction log markdown path")
    ap.add_argument("--verbose", action="store_true",
                    help="Print validation details")
    ap.add_argument("--skip-invalid", action="store_true",
                    help="Skip cases that fail validation")
    args = ap.parse_args()

    if not os.path.exists(args.dataset):
        print(f"ERROR: Dataset not found: {args.dataset}", file=sys.stderr)
        sys.exit(1)

    engine = LifelineEngine(args.dataset)
    engine.run(verbose_validation=args.verbose,
               skip_invalid=args.skip_invalid)

    # Write CSV results
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    rows = [cr.flat_row() for cr in engine.case_results]
    if rows:
        with open(args.out, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)
        print(f"\nResults written to: {args.out}")

    # Write prediction log
    _write_prediction_log(engine, args.log)
    print(f"Prediction log written to: {args.log}")

    # Generate plots
    if args.plots:
        try:
            from .results_plotter import generate_plots
            generate_plots(engine.case_results, outdir=os.path.dirname(args.out) or "results")
            print("Plots generated.")
        except Exception as ex:
            print(f"Plot generation failed: {ex}")

    # Print summary table
    _print_summary(engine)


def _write_prediction_log(engine: LifelineEngine, path: str):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write("# LIFELINE Phase 2 — Prediction Log\n\n")
        f.write(f"Group seed: 20 | Cases: {len(engine.case_results)}\n\n")
        f.write("---\n\n")

        for cr in engine.case_results:
            case = next((c for c in engine.cases
                         if c.header.case_id == cr.case_id), None)
            f.write(f"## {cr.case_id}  (Tier {cr.tier}, Scenario {cr.scenario})\n\n")

            # Validation
            vp = cr.validation.passed if cr.validation else "N/A"
            f.write(f"**Validation:** {'PASS' if vp else 'FAIL'}\n\n")

            # Module results
            if cr.mod_a:
                f.write(f"**[A] Cargo Loading:** best_value = {cr.mod_a.result.get('best_value')} "
                        f"({cr.mod_a.time_ms:.2f} ms, {cr.mod_a.memory_kb:.1f} KB)\n\n")

            if cr.mod_b and cr.mod_b.result:
                routes = cr.mod_b.result.get("routes", {})
                f.write("**[B] Route Planning:**\n")
                for t, info in routes.items():
                    f.write(f"  - Target {t}: {info.get('status')} "
                            f"cost={info.get('cost')} hops={info.get('hops')}\n")
                f.write(f"\n  ({cr.mod_b.time_ms:.2f} ms)\n\n")

            if cr.mod_c:
                f.write(f"**[C] Rescue Scheduling:** max_count={cr.mod_c.result.get('max_count')} "
                        f"max_value={cr.mod_c.result.get('max_value')} "
                        f"({cr.mod_c.time_ms:.2f} ms)\n\n")

            if cr.mod_d:
                f.write(f"**[D] Emergency Queue:** max_backlog={cr.mod_d.result.get('max_backlog')} "
                        f"avg_wait={cr.mod_d.result.get('avg_wait')} "
                        f"({cr.mod_d.time_ms:.2f} ms)\n\n")

            if cr.mod_e:
                f.write(f"**[E] Radio Analysis:** edit_dist={cr.mod_e.result.get('edit_distance')} "
                        f"(stored={cr.mod_e.result.get('stored_edit_bound')}, "
                        f"match={cr.mod_e.result.get('edit_match')}) "
                        f"symbols={cr.mod_e.result.get('distinct_symbols')} "
                        f"({cr.mod_e.time_ms:.2f} ms)\n\n")

            if cr.mod_f:
                f.write(f"**[F] Network Planning:** MST_cable={cr.mod_f.result.get('mst_cable_cost')} "
                        f"connected={cr.mod_f.result.get('is_connected')} "
                        f"({cr.mod_f.time_ms:.2f} ms)\n\n")

            if cr.mod_g:
                f.write(f"**[G] Pipeline/Drum:** matrix_chain_ops={cr.mod_g.result.get('matrix_chain_cost')} "
                        f"rod_best={cr.mod_g.result.get('rod_best_value')} "
                        f"({cr.mod_g.time_ms:.2f} ms)\n\n")

            if cr.mod_h:
                f.write(f"**[H] Safety/Sensors:** safety_ok={cr.mod_h.result.get('safety_satisfied')} "
                        f"vc_size={cr.mod_h.result.get('sensor_vertex_cover_size')} "
                        f"rations_feasible={cr.mod_h.result.get('subset_sum_feasible')} "
                        f"({cr.mod_h.time_ms:.2f} ms)\n\n")

            # Claims check
            if cr.claims_check:
                f.write("**Claims vs Phase 1:**\n")
                for k, v in cr.claims_check.items():
                    f.write(f"  - {k}: {'✓' if v else '✗'}\n")
                f.write("\n")

            if cr.errors:
                f.write("**Errors:**\n")
                for e in cr.errors:
                    f.write(f"  - {e}\n")
                f.write("\n")

            f.write(f"*Total time: {cr.total_time_ms:.2f} ms*\n\n---\n\n")


def _print_summary(engine: LifelineEngine):
    results = engine.case_results
    print("\n" + "=" * 70)
    print("LIFELINE PHASE 2 — SUMMARY")
    print("=" * 70)
    print(f"{'CaseID':<10} {'Tier':<4} {'Sc':<3} {'Valid':<6} "
          f"{'A_val':<8} {'C_cnt':<7} {'C_val':<7} "
          f"{'E_edit':<7} {'H_safe':<7} {'Time(ms)':<10}")
    print("-" * 70)
    for cr in results:
        def v(m, k): return str(m.result.get(k, "?"))[:7] if m and m.result else "?"
        vp = "PASS" if (cr.validation and cr.validation.passed) else "FAIL"
        print(f"{cr.case_id:<10} {cr.tier:<4} {cr.scenario:<3} {vp:<6} "
              f"{v(cr.mod_a, 'best_value'):<8} "
              f"{v(cr.mod_c, 'max_count'):<7} "
              f"{v(cr.mod_c, 'max_value'):<7} "
              f"{v(cr.mod_e, 'edit_distance'):<7} "
              f"{str(cr.mod_h.result.get('safety_satisfied', '?') if cr.mod_h and cr.mod_h.result else '?'):<7} "
              f"{cr.total_time_ms:<10.2f}")
    print("=" * 70)
    total_ms = sum(cr.total_time_ms for cr in results)
    print(f"Total processing time: {total_ms:.2f} ms")


if __name__ == "__main__":
    main()
