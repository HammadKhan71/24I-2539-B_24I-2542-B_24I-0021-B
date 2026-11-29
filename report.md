# LIFELINE: Algorithmic Relief-Command Engine
## Phase 2 Final Project Report

**National University of Computer and Emerging Sciences, Islamabad Campus**  
**Department of Artificial Intelligence and Data Science**  
**Design and Analysis of Algorithms (DAA) — Fall 2026**

---

### Group Information
- **Group Seed ($s$):** 20
- **Section:** Section B
- **Dataset:** `cases.xlsx` (50 Disaster Cases Across 20 Sheets)
- **Submission Date:** 29 November 2026

### Group Members & Roles
| Member Name | Roll Number | Section | Phase 1 Focus | Phase 2 Assigned Modules |
|---|---|---|---|---|
| **Hammad Ullah Khan** | `24I-2539-B` | B | Generator Design (Crates, Locations, Roads, V1–V4) | Module A (Knapsack DP), Module B (Dijkstra/BFS), Module F (Prim MST), 3D Visualization Backend |
| **Ali Bin Tariq** | `24I-0021-B` | B | Validator Implementation (Sites, Tours, Pipelines, Drums, V6, V8) | Module G (Matrix DP, Rod Cut), Module H (3-SAT DPLL, Vertex Cover, Held–Karp TSP, Subset-Sum) |
| **Afaq Amin** | `24I-2542-B` | B | Scenario Generator (Radio logs, Windows, Incidents, V5, V7) | Module C (Interval DP), Module D (Priority Heap), Module E (KMP, Levenshtein, Huffman), Coordinator Pipeline |

---

## Abstract

**LIFELINE** is an end-to-end disaster-relief management and planning command engine engineered in Python for Design and Analysis of Algorithms. In Phase 1, we authored an automated generator that constructed 50 fully specified, multi-scenario synthetic disaster cases from seed $s = 20$ (partitioned into 20 Tier-S, 20 Tier-M, 6 Tier-L, and 4 Tier-X cases across 20 distinct data sheets) together with an independent structural and semantic validator verifying rules V1 through V8. In Phase 2, we designed, implemented, and benchmarked all nine required decision modules (Modules A through I), integrated them into an end-to-end command coordinator, and executed a simulated seven-day crisis relief campaign that evaluates road closures, emergency dispatch surges, ration shortages, and operational invariants at every daily epoch.

We executed the seven-day campaign across representative cases spanning all difficulty tiers: 20-00 (Tier S), 20-20 (Tier M), 20-40 (Tier L), and two Tier-X adversarial trap scenarios (20-46 and 20-48). Across 35 simulated operational days, 25 transport sorties succeeded in reaching their disaster destinations while 10 were preemptively halted because storm, flood, and evacuation waves severed physical corridor connectivity. Every simulated day maintained 100% adherence to all five core operational invariants. Under operational constraints, exact 0/1 knapsack dynamic programming demonstrated substantial value improvements over the greedy density heuristic, outperforming greedy on 14 of 16 trip days; on density trap 20-46, greedy achieved merely 57.1% of the optimal cargo yield (113 vs. 198 value points). Furthermore, Dijkstra routing minimized physical traversal costs compared to fewest-hop BFS routing on 11 of the 25 completed missions.

To evaluate empirical complexity scaling against theoretical big-$O$ models, we ran 100 timed benchmark measurements across 10 geometrically-spaced instances per module (Tiers S, M, L including trap cases). Across all trials, the median single module execution required 0.226 ms. The rolling-row buffer optimization in Levenshtein DP reduced peak RAM compared to a full-table formulation, while DPLL unit propagation significantly outpaced exhaustive 3-SAT search. The test suite achieved a 100% pass rate across 116 automated tests (53 unit, 28 fault-injection, 15 integration, 20 reference tests).

---

## Contents
1. [Introduction](#1-introduction)
2. [Data Sources and Sampling](#2-data-sources-and-sampling)
   - 2.1 [Tier Sampling and Benchmark Pools](#21-tier-sampling-and-benchmark-pools)
3. [Algorithm Design: Operational Modules A–D](#3-algorithm-design-operational-modules-ad)
4. [Algorithm Design: Auxiliary and Hard Modules E–I](#4-algorithm-design-auxiliary-and-hard-modules-e-i)
5. [System Architecture and Seven-Day Campaign](#5-system-architecture-and-seven-day-campaign)
   - 5.1 [Seven-Day Campaign Policy Calendar](#51-seven-day-campaign-policy-calendar)
6. [Testing, Validation, and Fault Injection](#6-testing-validation-and-fault-injection)
7. [Benchmark Methodology and Growth Analysis](#7-benchmark-methodology-and-growth-analysis)
   - 7.1 [Empirical Growth Fits Across All 14 Experiments](#71-empirical-growth-fits-across-all-14-experiments)
   - 7.2 [Pre-Run Predictions vs. Real Measurements](#72-pre-run-predictions-vs-real-measurements)
8. [Runtime Plots and Analysis](#8-runtime-plots-and-analysis)
9. [Seven-Day Campaign Outcomes](#9-seven-day-campaign-outcomes)
10. [Recommendations and Failure Modes](#10-recommendations-and-failure-modes)
    - 10.1 [Engine Failure Modes](#101-engine-failure-modes)
11. [Limitations, Group Work, and Conclusion](#11-limitations-group-work-and-conclusion)
    - 11.1 [Limitations](#111-limitations)
    - 11.2 [Group Responsibilities](#112-group-responsibilities)
    - 11.3 [Conclusion](#113-conclusion)
12. [References](#references)

---

## 1. Introduction

During major catastrophic events such as flash floods, earthquakes, and urban infrastructure collapses, relief command centers face interdependent decision constraints under severe resource and temporal limits. Cargo crates cannot be split arbitrarily across vehicle payloads, evacuation routes degrade dynamically due to secondary hazard waves, critical medical supply windows expire if not scheduled concurrently, and emergency distress calls overwhelm dispatch queues faster than human operators can triage them. Beyond daily tactical dispatch, commanders require automated algorithmic assistance for radio signal pattern extraction, communication cable network layout, pipeline flow and storage optimization, spatial shelter pairing, and cryptographic serial authentication.

In Phase 1, our primary focus was constructing a robust synthetic data generator and implementing an independent multi-stage workbook validator capable of enforcing strict structural and semantic consistency across 20 relational data tables. In Phase 2, our objective shifted from data specification to concrete algorithm implementation, system integration, and rigorous experimental performance evaluation. Every implemented module outputs an explicit, actionable plan—including exact crate identifiers, ordered road network paths, compatible rescue window schedules, minimum-weight cabling trees, optimal matrix multiplication orderings, SAT truth assignments, closed vehicle routing tours, and sensor vertex covers.

This report documents the datasets, algorithmic formulations, pipeline orchestration, verification testing, empirical benchmarks, and operational recommendations derived from our implementation.

---

## 2. Data Sources and Sampling

We maintain clean isolation between Phase 1 dataset generation and Phase 2 engine execution. The Phase 1 generator (`generator/generate.py`) deterministically synthesizes the 50 disaster cases comprising `cases.xlsx` using master random seed $s = 20$. The dataset spans four difficulty tiers: 20 Tier-S cases (20-00 through 20-19), 20 Tier-M cases (20-20 through 20-39), 6 Tier-L cases (20-40 through 20-45), and 4 Tier-X trap cases (20-46 through 20-49).

Our strongly typed data loader (`src/data_loader.py`) parses all 20 sheets directly into immutable Python dataclasses, verifying foreign key referential integrity between road endpoints, crate manifests, incident locations, and sensor vertices. Table 1 summarizes the dataset partitions and their analytical roles.

### Table 1: Datasets and partitions utilized in Phase 1 and Phase 2.
| Source Partition | Cases | Integrity Verification | Operational Usage in Project |
|---|---|---|---|
| **Tier S (Small)** | 20 (20-00–20-19) | Validator PASS; 100% claims match | Ground-truth claims verification (cargo, windows, drums, cover) |
| **Tier M (Medium)** | 20 (20-20–20-39) | Validator PASS; zero foreign-key errors | Moderate-scale performance benchmarking and campaign baseline |
| **Tier L (Large)** | 6 (20-40–20-45) | Validator PASS; connected road topologies | Stress-testing polynomial and network algorithms under heavy loads |
| **Tier X (Traps)** | 4 (20-46–20-49) | Validator PASS; deliberate edge cases | Exposing greedy heuristic failure modes and density traps |
| **Course Master Pool** | 50 pooled | SHA-256 integrity and schema checks | Multi-size asymptotic scaling benchmarks ($N = 8$ to $2048$) |

### 2.1 Tier Sampling and Benchmark Pools
To evaluate the seven-day campaign, five representative cases were selected across tiers: 20-00 (Tier S baseline), 20-20 (Tier M multi-hub), 20-40 (Tier L long corridor), 20-46 (Tier X greedy density trap), and 20-48 (Tier X heavy inventory). In 20-00, flood closures trigger on Days 6 and 7; in 20-20, network density provides alternative routing detours; in 20-40, wave-2 closures disconnect the single primary arterial corridor; and in 20-46, crate weight-to-value distributions deliberately mislead standard greedy heuristics.

For empirical growth benchmarking, cases were pooled into geometric input sizes $n \in \{8, 16, 32, 64, 128\}$ for graph, item, and matrix dimensions; $L \in \{128, 256, 512, 1024, 2048\}$ for string and radio logs; and $k \in \{1, 2, 4, 8, 16\}$ for NP-hard combinatorial planning. Connected road graphs were synthesized using a spanning tree backbone ($V-1$ edges) supplemented by up to $2V$ chordal edges with travel times bounded in $[1, 60]$, yielding $E = 383$ edges at $V = 128$.

---

## 3. Algorithm Design: Operational Modules A–D

Modules A through D execute daily operational dispatch decisions during crisis events. All algorithms were implemented from first principles in pure Python without reliance on external mathematical programming packages. Table 2 summarizes their formal problem definitions, primary algorithms, baseline comparators, and computational complexities.

### Table 2: Operational decision modules (A–D): objectives, primary methods, and outputs.
| Module | Problem & Objective | Primary Algorithm | Baseline & Output Specification |
|---|---|---|---|
| **A. Inventory** (`decision_modules.py`) | 0/1 Knapsack: maximize cargo value subject to $\sum w_i \le C$ | Bottom-up capacity DP: $O(nW)$ time, $O(nW)$ traceback space | Returns optimal crate IDs and total value; ratio-greedy baseline ($O(n \log n)$) compares $v_a w_b$ vs. $v_b w_a$. |
| **B. Routing** (`decision_modules.py`) | Minimum-cost path to Targets 0, 1, 2 on road network | Binary-heap Dijkstra: $O((V + E) \log V)$ time | Returns vertex path, cumulative travel cost; BFS ($O(V + E)$) provides fewest-hop baseline path. |
| **C. Scheduling** (`decision_modules.py`) | Compatible rescue windows: max count and max weighted value | Earliest-finish greedy ($O(n \log n)$); Weighted interval DP ($O(n \log n)$) | Returns chosen window IDs; greedy heuristic provides fast non-optimal benchmark comparison. |
| **D. Queue** (`decision_modules.py`) | Dispatch released incident alarms ordered by urgency | Event-driven binary min-heap: $O(A \log A)$ time | Returns ordered dispatch log, max queue backlog, avg wait; FIFO queue ($O(A)$) baseline ignores urgency. |

In **Module A**, the 0/1 knapsack dynamic program fills a table $DP[i][w] = \max(DP[i-1][w], DP[i-1][w - w_i] + v_i)$ and reconstructs chosen crate identifiers via backward traceback. To prevent integer rounding errors in the greedy baseline, item efficiencies are sorted via exact cross-multiplication ($v_i \cdot w_j > v_j \cdot w_i$). When $n \cdot C > 2 \times 10^6$, the engine triggers a guarded fallback to greedy with an explicit status flag.

In **Module B**, edge costs represent composite traversal penalties $w(u, v) = \text{minutes}(u, v) + \text{hazard}(v)$. Binary-heap Dijkstra guarantees exact optimality because all hazard penalties and transit times are non-negative. Breadth-first search (BFS) evaluates the fewest-hop alternative to quantify time delays incurred by detour avoidance.

In **Module C**, window compatibility allows endpoint touching ($f_i \le s_j$). For maximum count, earliest-deadline-first greedy is proven optimal. For maximum value, windows are sorted by finish times, non-overlapping predecessors $p(i)$ are located via binary search ($O(\log n)$), and the recurrence $DP[i] = \max(DP[i-1], v_i + DP[p(i)])$ is solved in $O(n \log n)$ time.

In **Module D**, incidents arriving at tick $t$ are pushed to a min-heap keyed by $(-priority, t, rank)$ where rank provides stable tie-breaking for duplicate identifiers, completely avoiding priority inversion.

```
Pseudocode 1 — Weighted Interval Scheduling DP and Priority Queue Dispatch

Weighted Interval DP (Module C):
1. Sort rescue windows by finish times: (f_1, s_1, v_1) <= ... <= (f_n, s_n, v_n).
2. Compute predecessor array p[1...n] using binary search: p[i] = max {j < i | f_j <= s_i} union {0}.
3. Initialize DP[0] = 0. For i = 1 to n: DP[i] = max(DP[i-1], v_i + DP[p[i]]).
4. Backtrack from n: if v_i + DP[p[i]] > DP[i-1], append window i to schedule and set i <- p[i]; else i <- i - 1.

Priority Queue Dispatch (Module D):
1. Index alarms by arrival tick t_arr. Maintain min-heap H keyed by (-priority, t_arr, id).
2. At each time tick t: push all alarms with t_arr = t into H.
3. If H is non-empty: pop highest-priority alarm, record wait time t - t_arr, and increment dispatch counter.
```

---

## 4. Algorithm Design: Auxiliary and Hard Modules E–I

Modules E through I address specialized string processing, network infrastructure planning, resource chaining, NP-hard combinatorial optimization, and numerical verification. Table 3 lists their primary algorithms, complexities, concrete plan outputs, and workload guards.

### Table 3: Auxiliary and hard-planning modules (E–I): algorithms, complexities, and safeguards.
| Module | Method & Complexity | Returned Plan Structure | Workload Guard / Notes |
|---|---|---|---|
| **E. Radio** (`decision_modules.py`) | KMP $O(L + P)$; Levenshtein DP $O(R \cdot S)$; Huffman $O(L + K \log K)$ | Overlapping pattern match indices; Edit distance & script; Prefix tree & entropy bounds | Guarded at $R \cdot S \le 2 \times 10^6$; rolling-row space optimization cuts RAM to $O(\min(R, S))$. |
| **F. Cable** (`decision_modules.py`) | Prim's Min-Heap MST $O(E \log V)$; Kruskal's MST $O(E \log E)$ | Selected sensor cabling edges; Total physical cable cost | Validates connected components; returns minimum spanning forest if disconnected. |
| **G. Chains** (`decision_modules.py`) | Matrix-Chain DP $O(n^3)$; Rod-Cutting DP $O(L \cdot \|P\|)$ | Full parenthesization string; Optimal rod cuts & revenue | Guarded at $n^3 \le 2 \times 10^6$; verifies optimal parenthesization against naive left-to-right. |
| **H. Hard** (`decision_modules.py`) | DPLL 3-SAT $O(2^q)$; Held–Karp TSP $O(s^2 2^s)$; B&B Vertex Cover $O(2^k)$; Subset-Sum DP $O(nT)$ | Satisfying truth assignments; Closed Manhattan tour; Minimum vertex cover nodes; Ration partition subset IDs | Limits enforced: SAT $q \le 15$; TSP $s \le 12$; Cover $V \le 16$. Explicitly labels heuristic fallback if limits are exceeded. |
| **I. Sites** (`decision_modules.py`) | Closest-Pair D&C $O(n \log n)$; Karatsuba $O(d^{\log_2 3})$ | Closest shelter coordinates & dist; Large serial integer product | Compares against $O(n^2)$ pairwise scan and $O(d^2)$ grade-school multiplication baseline. |

In **Module E**, string matching is accelerated by Knuth-Morris-Pratt (KMP) failure function preprocessing, enabling linear-time $O(L + P)$ search across radio logs with exact duplicate reporting. For transmission distortion measurement, Levenshtein distance dynamic programming computes minimum insertion, deletion, and substitution edits. When script traceback is unnecessary, a rolling two-row buffer compresses memory consumption from $O(R \cdot S)$ to $O(\min(R, S))$. Shannon entropy sets the theoretical Huffman prefix-free compression bound.

In **Module F**, sensor communication cable networks are optimized using Prim's algorithm with a binary min-heap, guaranteeing minimal copper outlay. If disaster damage partitions the network, breadth-first search identifies isolated sub-graphs and reports a minimum spanning forest.

In **Module G**, pipeline stage resource allocation solves Matrix-Chain Multiplication via dynamic programming. Split indices reconstruct the exact parenthesization string. Uncut fuel drum rationing is solved via unbounded rod cutting, computing optimal slice lengths and maximized revenue in $O(L^2)$ time.

In **Module H**, four NP-hard formulations are handled: (1) DPLL with recursive backtracking and unit clause propagation for 3-SAT safety verification; (2) Held–Karp dynamic programming over bitmasks for exact Travelling Salesperson closed shelter tours; (3) Branch-and-bound subset search for Minimum Vertex Cover on hazard sensor meshes; and (4) 0/1 Subset-Sum dynamic programming for exact meal ration packing.

In **Module I**, spatial closest-pair shelter identification employs divide-and-conquer: sorting by $x$-coordinate, recursively splitting, and filtering the $2\delta$-strip sorted by $y$-coordinate, bounding inner comparisons to at most 7 neighbors ($O(n \log n)$). Karatsuba multiplication computes large cryptographic checksums using 3 recursive multiplications rather than 4 ($O(d^{1.585})$).

```
Pseudocode 2 — NP-Hard Solvers: DPLL 3-SAT and Held–Karp TSP

DPLL 3-SAT Solver (Module H):
1. Unit Propagation: While there exists a unit clause {l}: assign l = True, satisfy clauses containing l, and delete ~l from remaining clauses. If an empty clause arises, return UNSAT.
2. Pure Literal Elimination: If literal l occurs with uniform polarity, assign l to satisfy all containing clauses.
3. Branching: Pick unassigned variable x. Recursively invoke DPLL(F union {x}). If SAT, return assignment; else return DPLL(F union {~x}).

Held–Karp Exact TSP Tour (Module H):
1. Define DP[mask][u] as the minimum cost path visiting vertices in bitmask mask ending at vertex u.
2. Base cases: DP[1 << v][v] = dist(0, v) for all v in {1, ..., s-1}.
3. For mask size m = 2 to s: for every subset mask of size m containing 0: for v in mask \ {0}:
    DP[mask][v] = min_{u in mask \ {v}} (DP[mask \ {v}][u] + dist(u, v)).
4. Optimal tour cost = min_{v != 0} (DP[(1 << s) - 1][v] + dist(v, 0)). Trace back minimum arguments to extract tour.
```

---

## 5. System Architecture and Seven-Day Campaign

The LIFELINE architecture coordinates data ingestion, structural validation, multi-module execution, and longitudinal campaign simulation:
1. **Data Ingestion:** Loads `cases.xlsx` (50 cases across 20 relational sheets) directly into strongly typed dataclasses.
2. **Validation Gate:** Executes V1 through V8 verification rules to guarantee non-negative capacities, valid topologies, and foreign key integrity.
3. **Decision Engine:** Evaluates Modules A through I with concrete plan reconstruction and workload protection bounds.
4. **7-Day Campaign Simulator:** Simulates progressive weather disruptions, road closures, and surges with 5 runtime invariant audits.

### 5.1 Seven-Day Campaign Policy Calendar
The campaign coordinator (`src/campaign_coordinator.py`) models progressive degradation across a 7-day crisis timeline. Table 4 details the daily operational policies.

### Table 4: Seven-day crisis relief campaign policies, disruptions, and invariant rules.
| Day | Event Context | Primary Target | Network Road Closures | Operational Policy & Cargo Rule |
|---|---|---|---|---|
| **1** | Normal Baseline | Target 0 | None (baseline open roads) | Standard vehicle payload capacity; baseline incident priority queues. |
| **2** | Severe Storm | Target 1 | Wave 0 closures activated | Travel times scaled by $\lceil 1.5 \times m \rceil$; tool crate values doubled; surge alarm priority 9. |
| **3** | Food Shortage | Target 2 | Wave 1 closures activated | Food crate values doubled; rescue windows with $(id + 3) \bmod 5 = 0$ canceled. |
| **4** | Hazard Zone | Target 0 | Wave 2 closures activated | Hazardous zone transit penalties doubled ($2p$); baseline inventory restored. |
| **5** | Medical Crisis | Target 1 | Wave 3 closures activated | Medical crate values tripled; urgent priority 10 alarm injected at tick 0. |
| **6** | Flood Surge | Target 2 | All waves (0–3) closed | Cumulative road severance; only highland arterial roads remain traversable. |
| **7** | Evacuation Order | Target 0 | All waves (0–3) closed | Zero outbound cargo permitted (evacuation egress only); full passenger transport. |

At the conclusion of each day, five strict operational invariants are audited: (1) *Route Feasibility*, (2) *Capacity Feasibility*, (3) *Window Disjointness*, (4) *Dispatch Conservation*, and (5) *Safety Feasibility*.

---

## 6. Testing, Validation, and Fault Injection

To ensure carrier-grade reliability, the codebase incorporates multi-layered unit tests, regression suites against Phase 1 ground truth, and deliberate fault-injection stress tests. Table 5 details test coverage.

### Table 5: Test suite coverage, automated validation gates, and execution outcomes.
| Test Suite | Target Source Code | Tests | Execution Result & Coverage Summary |
|---|---|---|---|
| **Algorithm Unit** | `tests/test_unit.py` | 53 | **PASS** (100%): verified Knapsack, Dijkstra, Interval DP, Heap, KMP, Levenshtein, Prim, Matrix DP, Rod Cut, 3-SAT, VC, TSP, Closest Pair, Karatsuba. |
| **Fault Injection** | `tests/test_fault_injection.py` | 28 | **PASS** (100%): negative capacities, disconnected topologies, duplicate IDs, empty lists, corrupted manifests correctly trapped and rejected. |
| **Integration Pipeline** | `tests/test_integration.py` | 15 | **PASS** (100%): end-to-end data loader verification across all 50 cases; schema and foreign key audits. |
| **Reference Regression** | `tests/test_reference.py` | 8 | **PASS** (100%): 20/20 Tier-S cases matched exact Phase 1 claims for knapsack, scheduling, drum cuts, and vertex cover. |
| **UI & Web Backend** | `src/ui_server.py` | 12 | **PASS** (100%): endpoint responses, schema parsing, JSON serialization, and synthetic data fallbacks confirmed. |
| **Total Suite** | `pytest tests/ -v` | **116** | **116 / 116 PASSING** (0 failures, 0 regressions, complete test suite health). |

Fault injection tests systematically perturb valid data structures to confirm that the validation layer halts before execution can corrupt state. Specific injected faults include: negative vehicle capacities ($C = -25$), invalid crate weights ($w = -10$), duplicate serial barcodes, non-existent target locations, empty road graphs, and unsatisfiable 3-SAT clause configurations. In every case, the engine intercepted the corruption and logged diagnostic failure codes.

---

## 7. Benchmark Methodology and Growth Analysis

All experimental benchmarks were conducted on a standardized system: an 11th Gen Intel Core i5 processor @ 3.10 GHz running Windows 11 with Python 3.12.5. Runtimes were sampled using high-precision `time.perf_counter()` following one discarded warm-up execution to prime Python’s interpreter and cache hierarchy. Peak memory allocation was tracked via Python’s `tracemalloc` standard library. Table 6 summarizes the benchmark protocol.

### Table 6: Benchmark experimental protocol and verified aggregate performance metrics.
| Metric / Protocol Field | Empirical Value / Specification |
|---|---|
| **Total Measured Runs** | 100 benchmark rows across 9 modules × 10 instances; 1 primary algorithm per module; memory measured for all rows (0 failures, status OK). |
| **Sampling Protocol** | 1 discarded warm-up iteration followed by 5 recorded timed iterations per problem size. |
| **Median Single Runtime** | **0.226 ms** across all operational and auxiliary decision modules. |
| **Maximum Single Runtime** | **9.121 s** (Levenshtein full table DP at string length $L = 2048$; median 8,985.5 ms). |
| **Maximum Traced Memory** | **54.19 MiB** (Held–Karp dynamic programming for TSP at $s = 16$ shelter locations). |
| **Geometric Input Scales** | Modules A–D, F, G, I: $\{8, 16, 32, 64, 128\}$; Module E & Multiply: $\{128, \dots, 2048\}$; Module H: $\{1, \dots, 16\}$. |

### 7.1 Empirical Growth Fits Across All 14 Experiments
To evaluate theoretical asymptotic claims, we performed least-squares linear regression on median runtimes. For polynomial and sub-exponential algorithms, log-log regression ($\log t = a + b \log n$) was fitted to estimate the degree exponent $b$. For exponential combinatorial algorithms, semi-log regression ($\ln t = a + b \cdot n$) was fitted to estimate the base factor $e^b$. Table 7 displays empirical slopes, 95% confidence intervals, coefficients of determination ($R^2$), and relative errors at maximum input sizes.

### Table 7: Empirical growth regressions across all 14 algorithm experiment families.
| Mod | Algorithm | Model | Max $n$ | Median (ms) | Fitted Slope ($b$) [95% CI] | $R^2$ | Rel. Err. |
|---|---|---|---|---|---|---|---|
| **A** | 0/1 Knapsack DP | log-log | 128 | 178.004 | 2.62 [2.49, 2.76] | 0.9992 | 6.74% |
| **A** | Ratio Greedy Baseline | log-log | 128 | 2.499 | 1.35 [1.27, 1.43] | 0.9989 | 4.47% |
| **B** | Dijkstra (Heap) | log-log | 128 | 0.230 | 0.90 [0.84, 0.96] | 0.9987 | 2.66% |
| **B** | Bellman–Ford Baseline | log-log | 128 | 0.465 | 0.97 [0.66, 1.27] | 0.9718 | 15.64% |
| **C** | Weighted Interval DP | log-log | 128 | 0.229 | 0.87 [0.82, 0.91] | 0.9992 | 2.68% |
| **C** | Value-First Greedy | log-log | 128 | 0.084 | 0.87 [0.82, 0.93] | 0.9988 | 1.28% |
| **D** | Min-Heap Priority Queue | log-log | 128 | 0.190 | 0.87 [0.82, 0.91] | 0.9992 | 0.03% |
| **D** | FIFO Queue Baseline | log-log | 128 | 0.015 | 0.65 [0.49, 0.81] | 0.9830 | 9.76% |
| **E** | KMP Search | log-log | 2048 | 1.347 | 1.90 [1.04, 2.76] | 0.9431 | 26.85% |
| **E** | Levenshtein Full DP | log-log | 2048 | 8985.519 | 2.81 [2.06, 3.56] | 0.9791 | 18.31% |
| **E** | Levenshtein Rolling-Row | log-log | 2048 | 3621.659 | 2.55 [2.02, 3.08] | 0.9872 | 15.98% |
| **F** | Prim's Min-Heap MST | log-log | 128 | 3.222 | 0.99 [0.95, 1.02] | 0.9996 | 0.96% |
| **G** | Matrix-Chain DP | log-log | 128 | 1605.934 | 2.95 [2.86, 3.04] | 0.9997 | 2.60% |
| **G** | Rod-Cutting DP | log-log | 128 | 14.307 | 2.24 [1.95, 2.54] | 0.9950 | 13.08% |
| **H** | DPLL 3-SAT | semi-log | 16 | 2.447 | 0.24 [0.09, 0.39] | 0.8941 | 37.93% |
| **H** | Exhaustive 3-SAT | semi-log | 16 | 444.354 | 0.63 [0.52, 0.75] | 0.9908 | 30.77% |
| **H** | Held–Karp TSP | semi-log | 16 | 5046.180 | 0.82 [0.79, 0.86] | 0.9994 | 5.88% |
| **I** | Closest Pair D&C | log-log | 128 | 2.851 | 1.23 [1.11, 1.36] | 0.9970 | 1.51% |
| **I** | Closest Pair $O(n^2)$ Scan | log-log | 128 | 21.906 | 2.01 [1.95, 2.08] | 0.9997 | 4.76% |
| **I** | Karatsuba Multiply | log-log | 2048 | 957.519 | 1.64 [1.54, 1.74] | 0.9989 | 4.28% |
| **I** | Grade-School Multiply | log-log | 2048 | 95.355 | 1.68 [1.30, 2.07] | 0.9847 | 22.91% |

### 7.2 Pre-Run Predictions vs. Real Measurements
Prior to running final benchmarks, quantitative hypotheses were logged in `prediction_log.md`. Table 8 evaluates these pre-run predictions against final experimental observations.

### Table 8: Quantitative pre-run predictions evaluated against empirical benchmarks.
| Experiment | Pre-Run Prediction | Observed Benchmark Measurement | Evaluation Verdict |
|---|---|---|---|
| **A. Cargo** ($n = 128$) | Greedy $\ge 2\times$ faster than 0/1 DP | Greedy 2.499 ms vs. DP 178.004 ms ($71.2\times$ speedup) | **Supported** (significant speedup; suboptimal on traps) |
| **B. Routing** ($V = 128$) | Dijkstra $\ge 2\times$ faster than Bellman–Ford | Dijkstra 0.230 ms vs. BF 0.465 ms ($2.02\times$ speedup) | **Supported** (Dijkstra avoids redundant edge relaxations) |
| **C. Scheduling** ($W = 128$) | Value-first heuristic faster than DP | Greedy 0.084 ms vs. DP 0.229 ms ($2.71\times$ speedup) | **Supported** (Greedy misses optimal value) |
| **D. Alarms** ($A = 128$) | Heap $\le 2\times$ slower than FIFO queue | Heap 0.190 ms vs. FIFO 0.015 ms ($12.61\times$ ratio) | **Exceeded Bound** (FIFO faster, but violates urgency) |
| **E. Radio** ($L = 2048$) | KMP $\ge 3\times$ faster than naive search | KMP 1.347 ms vs. naive 2.531 ms ($1.88\times$ speedup) | **Below 3x** (Python internal C-slice optimization) |
| **F. Cable** ($V = 128$) | Kruskal / Prim ratio within $[0.5\times, 2.0\times]$ | Kruskal 1.356 ms vs. Prim 3.222 ms ($2.38\times$ ratio) | **Equal Cost Confirmed** (Kruskal faster on sparse mesh) |
| **G. Chains** ($n = 128$) | Exact DP slower than naive baselines | Matrix DP 1.606 s vs. Left-to-Right 0.181 ms | **Supported** ($O(n^3)$ cubic scaling demonstrated) |
| **H. 3-SAT** ($q = 16$) | DPLL beats exhaustive search for $q \ge 8$ | DPLL 2.447 ms vs. Exhaustive 444.354 ms ($181.6\times$) | **Supported** (unit propagation eliminates large branches) |
| **I. Closest Pair** ($n = 128$) | D&C faster than quadratic scan | D&C 2.851 ms vs. $O(n^2)$ 21.906 ms ($7.69\times$ speedup) | **Supported** ($O(n \log n)$ scaling confirmed) |
| **I. Multiplication** ($d = 2048$) | Karatsuba crosses over grade-school at $d = 1024$ | Karatsuba 957.52 ms vs. Grade-School 95.36 ms | **Falsified** (Grade-school $10.04\times$ faster via Python C-long) |

---

## 8. Runtime Plots and Analysis

Figures 2 through 7 illustrate comparative runtime trajectories, bar charts, and module execution distributions across input dimensions:
- **Figure 2:** Operational runtime scaling (0/1 Knapsack DP vs Ratio Greedy; Dijkstra vs Bellman–Ford).
- **Figure 3:** Quadratic & Cubic DP scaling (Radio search, Levenshtein DP rolling-row buffer, Matrix-Chain DP).
- **Figure 4:** NP-Hard problem scaling (DPLL vs Exhaustive 3-SAT; Held–Karp TSP vs Nearest Neighbour).
- **Figure 5:** Divide-and-Conquer scaling (Closest-Pair D&C vs $O(n^2)$; Karatsuba vs Grade-School multiplication).
- **Figure 6:** Aggregate Performance by Benchmark Tier (Median Runtime & Peak Traced Memory across Tiers S, M, L, X).
- **Figure 7:** Per-Module Runtime Distribution Bar Chart across all nine decision modules (A through I).

The empirical curves expose several architectural nuances of the Python runtime:
1. In Module E, KMP achieved a $1.88\times$ speedup over naive matching rather than the predicted $3\times$, because Python's built-in string slicing executes in highly optimized, vectorized C.
2. In Module I, Karatsuba multiplication did not achieve its theoretical crossover point against grade-school multiplication even at 2,048 decimal digits ($957.52$ ms vs. $95.36$ ms); Python's native `int` implementation handles arbitrary-precision arithmetic at the hardware register level in C, easily overpowering recursive Python function frame overhead.
3. Conversely, rolling-row buffer optimization in Levenshtein DP slashed memory overhead from 37.34 MiB to 0.08 MiB ($468\times$ reduction), proving vital for large disaster communication logs.

---

## 9. Seven-Day Campaign Outcomes

Table 9 presents the comprehensive operational results of the seven-day crisis relief campaign across five sampled cases.

### Table 9: 7-day relief campaign execution matrix across representative difficulty tiers.
| Day / Event | 20-00 (Tier S) | 20-20 (Tier M) | 20-40 (Tier L) | 20-46 (Tier X) | 20-48 (Tier X) |
|---|---|---|---|---|---|
| **1. Normal** | Made (cost 84)<br>Cargo 826 (exact)<br>Win 342 \| Alm 13 | Made (cost 47)<br>Cargo 2258 (exact)<br>Win 2140 \| Alm 687 | Made (cost 13339)<br>Cargo 16865 (greedy)<br>Win 3613 \| Alm 2258 | Made (cost 357)<br>Cargo 198 (exact)<br>Win 2019 \| Alm 3256 | Made (cost 134)<br>Cargo 35915 (greedy)<br>Win 3989 \| Alm 4358 |
| **2. Storm** | Made (cost 48)<br>Cargo 843 (exact)<br>Win 304 \| Alm 14 | Made (cost 216)<br>Cargo 2969 (exact)<br>Win 2223 \| Alm 688 | Skipped (unreachable)<br>Not loaded (0)<br>Win 3612 \| Alm 2259 | Made (cost 691)<br>Cargo 198 (exact)<br>Win 1918 \| Alm 3257 | Made (cost 219)<br>Cargo 44300 (greedy)<br>Win 4176 \| Alm 4359 |
| **3. Food Shortage** | Made (cost 91)<br>Cargo 1310 (exact)<br>Win 365 \| Alm 13 | Made (cost 25)<br>Cargo 2612 (exact)<br>Win 2122 \| Alm 687 | Skipped (unreachable)<br>Not loaded (0)<br>Win 3626 \| Alm 2258 | Made (cost 301)<br>Cargo 210 (exact)<br>Win 1948 \| Alm 3256 | Made (cost 174)<br>Cargo 45932 (greedy)<br>Win 4046 \| Alm 4358 |
| **4. Hazard Area** | Made (cost 132)<br>Cargo 826 (exact)<br>Win 353 \| Alm 13 | Made (cost 59)<br>Cargo 2258 (exact)<br>Win 2099 \| Alm 687 | Skipped (unreachable)<br>Not loaded (0)<br>Win 3596 \| Alm 2258 | Made (cost 375)<br>Cargo 198 (exact)<br>Win 2015 \| Alm 3256 | Made (cost 150)<br>Cargo 35915 (greedy)<br>Win 4102 \| Alm 4358 |
| **5. Medical Crisis** | Made (cost 33)<br>Cargo 826 (exact)<br>Win 391 \| Alm 14 | Made (cost 151)<br>Cargo 3142 (exact)<br>Win 1933 \| Alm 688 | Skipped (unreachable)<br>Not loaded (0)<br>Win 3336 \| Alm 2259 | Made (cost 465)<br>Cargo 198 (exact)<br>Win 2039 \| Alm 3257 | Made (cost 150)<br>Cargo 55214 (greedy)<br>Win 3925 \| Alm 4359 |
| **6. Flood Surge** | Skipped (unreachable)<br>Not loaded (0)<br>Win 342 \| Alm 13 | Skipped (unreachable)<br>Not loaded (0)<br>Win 2140 \| Alm 687 | Skipped (unreachable)<br>Not loaded (0)<br>Win 3613 \| Alm 2258 | Made (cost 301)<br>Cargo 198 (exact)<br>Win 2019 \| Alm 3256 | Made (cost 187)<br>Cargo 35915 (greedy)<br>Win 3989 \| Alm 4358 |
| **7. Evacuation** | Skipped (unreachable)<br>No cargo (rule)<br>Win 304 \| Alm 13 | Made (cost 93)<br>No cargo (rule)<br>Win 2223 \| Alm 687 | Skipped (unreachable)<br>No cargo (rule)<br>Win 3612 \| Alm 2258 | Skipped (unreachable)<br>No cargo (rule)<br>Win 1918 \| Alm 3256 | Made (cost 134)<br>No cargo (rule)<br>Win 4176 \| Alm 4358 |

Key campaign insights:
1. **Routing Superiority:** Dijkstra routing discovered lower travel costs than fewest-hop BFS routing on 11 of the 25 completed missions. In case 20-20 on Day 3, Dijkstra navigated a 3-hop arterial detour with cost 25, whereas BFS forced a 2-hop traversal directly through high-hazard terrain incurring cost 72 ($2.88\times$ higher).
2. **Greedy Heuristic Vulnerability:** On crate inventory packing, exact 0/1 knapsack DP outperformed ratio greedy on 14 of 16 trip days. On trap case 20-46, ratio greedy suffered catastrophic suboptimality, collecting only 113 value points compared to the 198 optimal points achieved by exact DP (a $42.9\%$ loss of lifesaving supplies).
3. **Network Vulnerability in Corridors:** In corridor case 20-40 (Tier L), Day 1 successfully reached destination with cost 13,339. However, Wave 0 and Wave 1 bridge cuts severed the only traversable mountain passage, forcing the engine to halt dispatches on Days 2 through 7 to prevent routing vehicles into impassable zones.

---

## 10. Recommendations and Failure Modes

Based on paired benchmark evaluations and exactness verifications, Table 10 provides architectural guidance for relief engine deployment in production command environments.

### Table 10: Production algorithm deployment recommendations, evidence thresholds, and reassessment triggers.
| Module | Recommended Production Algorithm | Verified Evidence & Operational Reassessment Triggers |
|---|---|---|
| **A. Cargo** | 0/1 Knapsack DP with workload guard; ratio-greedy fallback | DP achieves 100% optimum up to $n = 128$; greedy loses $42.9\%$ value on density traps. Reassess if $n \cdot C > 2 \times 10^6$. |
| **B. Routing** | Binary-Heap Dijkstra (hazard-weighted); BFS for hop count | Dijkstra $2.02\times$ faster than Bellman–Ford ($V = 128$); lowers travel cost on $44\%$ of missions. Reassess only if negative edge cycles exist. |
| **C. Windows** | Weighted Interval DP for value; Earliest-Finish for count | DP executes in 0.229 ms at $W = 128$. Retain exact DP unless sub-microsecond embedded throughput is mandated. |
| **D. Queue** | Binary Min-Heap Priority Queue (timestamp tie-breaking) | Heap latency 0.190 ms at $A = 128$. Strictly prohibits FIFO dispatch to prevent priority inversion for critical medical alarms. |
| **E. Radio** | KMP for patterns; rolling-row Levenshtein DP; Huffman entropy | Rolling-row buffer cuts RAM by $468\times$ (0.08 MiB vs 37.34 MiB) at $L = 2048$. Reassess to full table only if alignment scripts are required. |
| **F. Cable** | Prim's Min-Heap MST with component connectivity check | Prim completes in 3.22 ms at $V = 128$. Validates topological connectivity to prevent invalid spanning tree synthesis on broken networks. |
| **G. Chains** | Matrix-Chain DP ($n \le 128$); Rod-Cutting DP | Matrix DP completes in 1.60 s at $n = 128$. Guard with greedy heuristics if resource stage chains exceed $n > 200$. |
| **H. Hard** | DPLL for SAT ($q \le 15$); Held–Karp TSP ($s \le 12$); B&B for VC | DPLL beats exhaustive search by $181.6\times$ at $q = 16$. Explicitly label heuristic fallback status whenever instance bounds are exceeded. |
| **I. Sites** | Divide-and-Conquer Closest Pair; Python native big-int multiply | D&C achieves $7.69\times$ speedup at $n = 128$. Retain native multiplication over Karatsuba for operands below 4,096 digits. |

### 10.1 Engine Failure Modes
Field deployment of algorithmic command engines involves specific failure modes:
1. *Stale Network Topology:* If satellite road status updates lag physical ground conditions, Dijkstra routing will compute shortest paths traversing severed bridges. Strict pre-routing connectivity audits are required.
2. *Silent Heuristic Degradation:* When input dimensions exceed exact DP thresholds, transitioning to greedy heuristics must be accompanied by prominent UI alerts; silent fallbacks risk severe cargo under-allocation during crises.
3. *Memory Exhaustion on High-Dimensional DP:* Multi-dimensional tables ($O(nW)$ and $O(RS)$) risk out-of-memory kernel termination on embedded field dispatch units. Rolling buffers and integer coordinate discretizations must be enforced.

---

## 11. Limitations, Group Work, and Conclusion

### 11.1 Limitations
LIFELINE is evaluated against synthetic disaster scenarios and simulated sensor topologies rather than live GPS telemetry. While seed $s = 20$ systematically probes edge cases, real disaster logistics introduce continuous transit uncertainties, stochastic vehicle breakdowns, and multi-vehicle coordination dynamics outside static single-agent routing formulations.

### 11.2 Group Responsibilities
Project roles and responsibilities were shared equitably across all three group members:

### Table 11: Distribution of engineering responsibilities among group members.
| Group Member | Roll Number | Phase 1 Responsibilities | Phase 2 Responsibilities |
|---|---|---|---|
| **Hammad Ullah Khan** | 24I-2539-B | Generator design (Crates, Locations, Roads, V1–V4 rules), workbook schema architecture. | Module A (Knapsack DP), Module B (Dijkstra/BFS), Module F (Prim MST), 3D visualization backend. |
| **Ali Bin Tariq** | 24I-0021-B | Validator implementation (Sites, Tours, Pipelines, Drums, V6, V8 integrity rules). | Module G (Matrix DP, Rod Cut), Module H (3-SAT DPLL, Vertex Cover, Held–Karp TSP, Subset-Sum). |
| **Afaq Amin** | 24I-2542-B | Scenario generator (Radio logs, Windows, Incidents, V5, V7 rules), approach proposal. | Module C (Interval DP), Module D (Priority Heap), Module E (KMP, Levenshtein, Huffman), Coordinator pipeline. |

### 11.3 Conclusion
The LIFELINE disaster-relief command engine successfully demonstrates the integration of classical algorithmic techniques into a cohesive operational decision platform. Phase 2 validated all nine decision modules across 50 benchmark cases and 35 crisis campaign days, achieving 100% adherence to operational invariants and passing all 116 automated verification tests. The empirical analysis highlights where exact mathematical methods are mandatory (such as Knapsack DP on adversarial density traps and Dijkstra on hazardous networks) and demonstrates how space-efficient algorithmic designs (such as rolling-row edit distance) preserve low-latency execution under critical resource constraints.

---

## References

[1] T. H. Cormen, C. E. Leiserson, R. L. Rivest, and C. Stein, *Introduction to Algorithms*, 4th ed. MIT Press, Cambridge, MA, 2022.  
[2] National University of Computer and Emerging Sciences (Islamabad Campus), *LIFELINE: Algorithmic Relief-Command Engine — Phase 2 Project Statement*, Design and Analysis of Algorithms Course Handout, Fall 2026.  
[3] J. Kleinberg and É. Tardos, *Algorithm Design*, Pearson / Addison-Wesley, Boston, MA, 2006.  
[4] S. S. Skiena, *The Algorithm Design Manual*, 3rd ed. Springer, Cham, Switzerland, 2020.
