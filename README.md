# LIFELINE Phase 2 — Relief-Command Engine

**Group:** 24I-2539-B\_24I-2542-B\_24I-0021-B &nbsp;|&nbsp; **Section B** &nbsp;|&nbsp; **Seed:** s = 20

| Member | Roll Number |
|--------|-------------|
| Hammad Ullah Khan | 24I-2539-B |
| Ali Bin Tariq | 24I-0021-B |
| Afaq Amin | 24I-2542-B |

---

## Table of Contents

1. [Project Overview](#project-overview)
2. [Dependencies & Setup](#dependencies--setup)
3. [Dataset](#dataset)
4. [Run Commands](#run-commands)
5. [Problem Definitions](#problem-definitions)
6. [Directory Structure](#directory-structure)
7. [Test Suite](#test-suite)
8. [Recommendations](#recommendations)
9. [Known Limitations](#known-limitations)

---

## Project Overview

LIFELINE is a disaster-relief command engine that processes 50 synthetic disaster cases across four tiers (S/M/L/X) and six disaster scenarios. For each case the engine:

1. **Loads & validates** the input from `cases.xlsx` (20 sheets, 50 cases)
2. **Runs 8 decision modules** (A–H), each implementing a classic algorithm from scratch
3. **Logs** per-case predictions to `prediction_log.md`
4. **Exports** flat results to `results/results.csv`
5. **Generates** 6 comparison plots and a Markdown comparison table

All algorithms are implemented in pure Python (standard library only for core logic). No `scipy`, `networkx`, or external algorithm libraries are used.

---

## Dependencies & Setup

### Requirements

| Package | Version | Purpose |
|---------|---------|---------|
| Python | >= 3.10 | Runtime |
| openpyxl | >= 3.1 | Read `.xlsx` dataset |
| pandas | >= 2.0 | Results I/O |
| matplotlib | >= 3.8 | Plot generation |
| numpy | >= 1.26 | Numerical support |
| pytest | >= 8.0 | Test runner |

### Installation

```bash
pip install openpyxl matplotlib pandas numpy pytest
```

> All packages are available on PyPI and work on Windows, macOS, and Linux.

---

## Dataset

The dataset `cases.xlsx` was generated using the Phase 1 generator with seed **s = 20**:

```bash
# From the Phase 1 source directory:
python -m generator.generate --seed 20 --out cases.xlsx
```

A pre-generated copy is included in this directory (`cases.xlsx`).

**Dataset summary:**

| Tier | Cases | Nodes | Items | String len |
|------|-------|-------|-------|-----------|
| S | 20 (00–19) | 5–10 | 10–15 | ~30 chars |
| M | 20 (20–39) | 15–30 | 30–60 | ~100 chars |
| L | 6 (40–45) | 60–120 | 100–200 | ~400 chars |
| X | 4 (46–49) | 150–300 | 200–400 | ~800 chars |

---

## Run Commands

All commands are run from the **`lifeline_phase2/`** directory.

### Full Engine Run (all 50 cases)

```bash
python -m src.engine --dataset cases.xlsx --out results/results.csv --plots --log prediction_log.md
```

> **Warning:** L and X tier cases involve Levenshtein edit distance on strings up to ~800 characters. Full runtime is approximately **11 minutes** on a typical laptop. Tier S/M alone completes in under 15 seconds.

### Quick Run (subset)

```bash
# Run only tier S and M cases (fast, ~15s)
python -m src.engine --dataset cases.xlsx --out results/results.csv --log prediction_log.md --tier S M
```

### Generate Plots Only

```bash
python -m src.results_plotter
```

### Convert results to Excel

```bash
python -c "import pandas as pd; pd.read_csv('results/results.csv').to_excel('results/results.xlsx', index=False)"
```

---

## Problem Definitions

Each module maps a real disaster-relief sub-problem to a canonical algorithm:

### Module A — Cargo Packing (0/1 Knapsack DP)

**Problem:** Given a vehicle with limited weight capacity and a list of relief items (each with weight and value), select which items to load to maximise total value without exceeding capacity.

**Algorithm:** 0/1 Knapsack via bottom-up dynamic programming.

**Complexity:** Time O(n × W), Space O(n × W) where n = number of items, W = capacity.

---

### Module B — Route Planning (Dijkstra + BFS)

**Problem:** Find least-cost routes from a base depot to multiple target nodes over a weighted road network. Also compute minimum-hop distances. Detect UNREACHABLE nodes (Scenario 5 trap).

**Algorithms:**
- Dijkstra's shortest path — O((V + E) log V) with binary-heap priority queue
- BFS hop count — O(V + E)

---

### Module C — Shift Scheduling (Weighted Interval Scheduling DP)

**Problem:** Given a list of volunteer shifts (start time, end time, value), select a maximum-value non-overlapping subset.

**Algorithm:** Sort by finish time, binary-search for the latest non-conflicting job, DP recurrence.

**Complexity:** Time O(n log n), Space O(n).

---

### Module D — Dispatch Queue (Max-Priority Heap)

**Problem:** Process an emergency dispatch log in priority order, tracking maximum backlog size and average waiting time.

**Algorithm:** Max-heap (implemented as min-heap with negated priorities using Python's `heapq`).

**Complexity:** Push/pop O(log n), full processing O(n log n).

---

### Module E — Signal Analysis (KMP + Levenshtein + Shannon Entropy)

**Problem:** Search a received signal string for a known pattern (KMP), measure how corrupted the signal is vs. a reference (Levenshtein edit distance), and compute information content (Shannon entropy).

**Algorithms:**
- KMP string search — O(n + m)
- Levenshtein edit distance — O(n × m) DP
- Shannon entropy — O(n)

---

### Module F — Network Cabling (Prim's MST)

**Problem:** Given a set of sensor/base nodes and weighted potential cable links, find the minimum-cost set of cables that connects all nodes (minimum spanning tree).

**Algorithm:** Prim's MST with adjacency list and min-heap.

**Complexity:** O(E log V).

---

### Module G — Resource Optimisation (Matrix-Chain DP + Rod Cutting DP)

**Problem (G1):** Given a chain of data matrices with given dimensions, find the optimal parenthesisation to minimise total scalar multiplications.

**Problem (G2 — Drum Packing):** Given a rod of length L and a price table, find the maximum revenue obtainable by cutting the rod.

**Algorithm:** Both use tabulated bottom-up DP.

**Complexity:** Matrix-chain O(n³), Rod cutting O(n²).

---

### Module H — Safety Verification (3-SAT + Vertex Cover + Subset-Sum)

**Problem (H1 — 3-SAT):** Verify that a given truth assignment satisfies all 3-SAT clauses (NP-hard; we verify in polynomial time).

**Problem (H2 — Minimum Vertex Cover):** Find the smallest set of nodes that covers every edge in the sensor network. Exact branch-and-bound for n ≤ 15 nodes; 2-approximation (greedy matching) for larger graphs.

**Problem (H3 — Subset-Sum):** Given a supply budget and a list of supply item costs, determine if any subset exactly meets the budget (bitset DP).

**Complexity:** 3-SAT verification O(c × 3), Vertex cover exact O(2^n × E) for small n; 2-approx O(E). Subset-sum O(n × B) bitset DP.

---

## Directory Structure

```
lifeline_phase2/
├── README.md                   ← This file
├── prediction_log.md           ← Per-case prediction log (auto-generated)
├── cases.xlsx                  ← Dataset (50 cases, seed 20)
│
├── src/
│   ├── __init__.py
│   ├── data_loader.py          ← Loads all 20 sheets, typed dataclasses
│   ├── validation_layer.py     ← Structural + semantic validation
│   ├── decision_modules.py     ← Modules A–H (all algorithms)
│   ├── campaign_coordinator.py ← Orchestrates full pipeline per case
│   ├── engine.py               ← CLI entry point
│   └── results_plotter.py      ← 6 plots + comparison_table.md
│
├── tests/
│   ├── __init__.py
│   ├── test_unit.py            ← 52 unit tests (pure algorithm tests)
│   ├── test_integration.py     ← 15 integration tests (full pipeline)
│   ├── test_reference.py       ← 8 reference tests (known-answer verification)
│   └── test_fault_injection.py ← 28 fault-injection tests (bad inputs)
│
└── results/
    ├── results.csv             ← 50-row flat output (all module outputs)
    ├── results.xlsx            ← Excel version (optional)
    ├── comparison_table.md     ← Markdown comparison table
    ├── time_by_tier.png        ← Execution time grouped by tier
    ├── memory_by_tier.png      ← Memory usage grouped by tier
    ├── module_time_comparison.png
    ├── cargo_values.png
    ├── edit_distance_comparison.png
    └── claims_accuracy.png
```

---

## Test Suite

```bash
# Run all 103 tests
python -m pytest tests/ -v

# Fast smoke test only (unit + fault injection, ~2 seconds)
python -m pytest tests/test_unit.py tests/test_fault_injection.py -v

# Integration + reference tests (NOTE: takes ~6 minutes due to L/X Levenshtein)
python -m pytest tests/test_integration.py tests/test_reference.py -v
```

| Test file | Tests | Coverage |
|-----------|-------|---------|
| `test_unit.py` | 52 | Each algorithm function in isolation |
| `test_fault_injection.py` | 28 | Malformed inputs, edge cases, boundary values |
| `test_integration.py` | 15 | Full pipeline on real cases |
| `test_reference.py` | 8 | Known-answer checks (hand-verified results) |
| **Total** | **103** | — |

**All 103 tests pass** on Python 3.12.5, Windows 11.

---

## Recommendations

1. **Module A (Knapsack):** Bottom-up DP is preferred over top-down memoised recursion because it avoids Python recursion-depth limits for large inputs and has predictable memory layout.

2. **Module B (Routing):** Dijkstra with a binary heap is chosen over Bellman-Ford because all edge weights are non-negative (road distances) and Dijkstra runs in O((V+E) log V) vs. O(VE). BFS provides exact hop counts in O(V+E).

3. **Module C (Scheduling):** Weighted interval scheduling DP with binary-search predecessor lookup is O(n log n) — optimal for this problem class. The greedy earliest-deadline algorithm would only be optimal for unweighted intervals.

4. **Module D (Dispatch):** A max-priority heap guarantees O(log n) dispatch per event. FIFO would not respect emergency priority levels.

5. **Module E (Signal):** KMP is preferred over naive substring search (O(nm)) because it runs in O(n+m). Levenshtein DP is the gold-standard edit distance algorithm; no approximation is used.

6. **Module F (MST):** Prim's algorithm with a min-heap is chosen for dense graphs (which the sensor networks tend to be) where it outperforms Kruskal's union-find variant.

7. **Module G (DP):** Matrix-chain ordering and rod cutting are both classic tabulated DP problems. No greedy approach is correct for either.

8. **Module H (Safety):** Exact branch-and-bound vertex cover is exponential but tractable for n ≤ 15. The 2-approximation greedy matching is used for larger graphs and provides a 2×-optimal guarantee in O(E).

---

## Known Limitations

| Limitation | Impact | Mitigation |
|-----------|--------|-----------|
| Levenshtein is O(m×n) | L/X tier strings (~800 chars each) take 2–3 minutes per case | Acceptable for offline batch processing; a trie or Wagner-Fischer bitset optimisation would reduce constants |
| Vertex cover exact B&B: n ≤ 15 | M/L/X tier graphs use 2-approximation (VC size may be up to 2× optimal) | The 2-approx is industry-standard; exact solution on 300-node graphs would be computationally infeasible |
| Subset-sum bitset DP: budget must be integer | Float budgets are truncated to nearest integer | All budgets in the dataset are integers |
| Engine runtime ~11 min for all 50 cases | Not suitable for real-time dispatch | Phase 2 is an offline evaluation tool; real-time use would require approximation algorithms |
| Memory: L/X Knapsack DP table | O(n × W) table for W up to 100 000 | For the given dataset W ≤ 50 000 and n ≤ 400, peak ~780 MB; acceptable for modern workstations |
| Windows PowerShell encoding | cp1252 terminal cannot print Unicode symbols | Engine uses ASCII fallbacks; redirect to file for full UTF-8 output |
