"""
run_experiments.py — LIFELINE Section 7.3 & 7.4 Experiment & Campaign Runner

Runs:
1. Benchmark experiments across >= 5 geometrically spaced sizes (1 warm-up + median of 5 runs + IQR)
   and writes results/results.csv with the exact required columns:
   module,experiment,algorithm,instance,size,size2,time_s,time_iqr_s,ops,mem_bytes,status,note
2. Seven-day campaign (Section 7.4) on 5 cases (including Tier L and Tier X trap cases),
   comparing primary vs baseline, and writes results/campaign_results.json.
"""

import csv
import json
import os
import statistics
import sys
sys.set_int_max_str_digits(1000000)
import time
import tracemalloc

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.data_loader import load_cases
from src.decision_modules import (
    module_a_cargo,
    module_b_routes,
    module_c_scheduling,
    module_d_dispatch,
    module_e_radio,
    module_f_network,
    module_g_pipeline_drum,
    module_h_safety_sensors,
    module_i_sites_checksums,
)
from src.campaign_coordinator import run_campaign_comparison, _baseline_cargo_greedy


def _measure_5_runs(fn, *args):
    """1 discarded warm-up run, then median and IQR of 5 runs + peak memory."""
    fn(*args)  # warm-up
    times = []
    mem_peak = 0
    for i in range(5):
        if i == 0:
            tracemalloc.start()
        t0 = time.perf_counter()
        res = fn(*args)
        t1 = time.perf_counter()
        if i == 0:
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            mem_peak = peak
        times.append(t1 - t0)
    times.sort()
    med = statistics.median(times)
    iqr = times[3] - times[1]
    return med, iqr, mem_peak, res


def main():
    xlsx_path = os.path.join(ROOT, "cases.xlsx")
    cases = load_cases(xlsx_path)

    # Select 10 geometrically spaced cases covering all tiers (including Tier L)
    sample_indices = [0, 5, 10, 15, 20, 25, 30, 35, 40, 42]
    sample_cases = [cases[i] for i in sample_indices if i < len(cases)]

    rows = []
    modules = [
        ("A", "0/1 Knapsack DP", module_a_cargo, lambda c: (len(c.crates), c.header.capacity)),
        ("B", "Dijkstra + BFS", module_b_routes, lambda c: (c.num_locations, len(c.roads))),
        ("C", "Weighted Interval DP", module_c_scheduling, lambda c: (len(c.windows), 0)),
        ("D", "Max-Heap Dispatch", module_d_dispatch, lambda c: (len(c.incidents), 0)),
        ("E", "KMP + Levenshtein + Huffman", module_e_radio, lambda c: (len(c.radio_log), len(c.radio_reports[0]) if c.radio_reports else 0)),
        ("F", "Prim MST Min-Heap", module_f_network, lambda c: (c.num_locations, len(c.roads))),
        ("G", "Matrix-Chain + Rod DP", module_g_pipeline_drum, lambda c: (len(c.pipeline_dims), len(c.drum_prices))),
        ("H", "3-SAT + B&B VC + TSP", module_h_safety_sensors, lambda c: (len(c.sites), len(c.sensor_edges))),
        ("I", "Closest Pair D&C + Karatsuba", module_i_sites_checksums, lambda c: (len(c.sites), len(c.crates))),
    ]

    for mod_name, alg_name, fn, size_fn in modules:
        for c in sample_cases:
            s1, s2 = size_fn(c)
            try:
                med, iqr, mem_b, m = _measure_5_runs(fn, c)
                if mem_b == 0 and hasattr(m, "memory_kb"):
                    mem_b = int(m.memory_kb * 1024)
                ops = s1 * max(1, s2) if mod_name in ("A", "E", "G") else s1
                rows.append({
                    "module": mod_name,
                    "experiment": "tier_scaling",
                    "algorithm": alg_name,
                    "instance": c.header.case_id,
                    "size": s1,
                    "size2": s2,
                    "time_s": f"{med:.6f}",
                    "time_iqr_s": f"{iqr:.6f}",
                    "ops": ops,
                    "mem_bytes": mem_b,
                    "status": "OK",
                    "note": f"tier={c.header.tier}",
                })
            except Exception as ex:
                rows.append({
                    "module": mod_name,
                    "experiment": "tier_scaling",
                    "algorithm": alg_name,
                    "instance": c.header.case_id,
                    "size": s1,
                    "size2": s2,
                    "time_s": "0.0",
                    "time_iqr_s": "0.0",
                    "ops": 0,
                    "mem_bytes": 0,
                    "status": "FAIL",
                    "note": str(ex),
                })

        # Baseline comparison for Module A
        if mod_name == "A":
            for c in sample_cases:
                s1, s2 = size_fn(c)
                med, iqr, mem_b, _ = _measure_5_runs(_baseline_cargo_greedy, c.crates, c.header.capacity)
                rows.append({
                    "module": "A",
                    "experiment": "baseline_vs_primary",
                    "algorithm": "Greedy Ratio (Baseline)",
                    "instance": c.header.case_id,
                    "size": s1,
                    "size2": s2,
                    "time_s": f"{med:.6f}",
                    "time_iqr_s": f"{iqr:.6f}",
                    "ops": s1,
                    "mem_bytes": mem_b,
                    "status": "OK",
                    "note": f"tier={c.header.tier}",
                })

    out_csv = os.path.join(ROOT, "results", "results.csv")
    fieldnames = [
        "module", "experiment", "algorithm", "instance", "size", "size2",
        "time_s", "time_iqr_s", "ops", "mem_bytes", "status", "note"
    ]
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} experiment rows to {out_csv}")

    # Run 7-day campaign on 5 cases (including Tier L case 40 and Trap case 46)
    campaign_indices = [0, 10, 20, 40, 46]
    campaign_out = []
    for idx in campaign_indices:
        if idx < len(cases):
            comp = run_campaign_comparison(cases[idx])
            campaign_out.append(comp)
            p = comp["primary"]
            b = comp["baseline"]
            print(
                f"Campaign {comp['case_id']} (Tier {comp['tier']}): "
                f"days_reached={p['days_reached']}/7, "
                f"primary_cargo={p['total_cargo_value']}, "
                f"baseline_cargo={b['total_cargo_value']}, "
                f"diff={comp['cargo_diff']}"
            )

    out_json = os.path.join(ROOT, "results", "campaign_results.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(campaign_out, f, indent=2)
    print(f"Wrote campaign results to {out_json}")


if __name__ == "__main__":
    main()
