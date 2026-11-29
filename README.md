# LIFELINE: Disaster-Relief Command Engine (Complete Project)

**Design and Analysis of Algorithms (DAA)**  
**Complete Project — Iteration 1 (Data Generation & Proposal) & Iteration 2 (Engine Implementation & Evaluation)**

| Field | Detail |
|---|---|
| **Group Seed** | $s = 20$ |
| **Section** | Section B |
| **Repository** | https://github.com/HammadKhan71/24I-2539-B_24I-2542-B_24I-0021-B |

### Group Members & Roles
| Name | Roll Number | Section | Iteration 1 Role | Iteration 2 Modules |
|---|---|---|---|---|
| **Hammad Ullah Khan** | `24I-2539-B` | B | Crates, Locations, Roads, V1-V4 | Module A (Knapsack), Module B (Dijkstra/BFS), Module F (Prim MST) |
| **Ali Bin Tariq** | `24I-0021-B` | B | Sites, Tour, Pipeline, Drum, V6, V8 | Module G (Matrix-Chain/Rod Cutting), Module H (3-SAT/Vertex Cover/Subset-Sum) |
| **Afaq Amin** | `24I-2542-B` | B | Radio, Windows, Incidents, V5, V7 | Module C (Interval Scheduling), Module D (Priority Queue), Module E (KMP/Levenshtein), Engine Coordinator |

---

## 📁 Complete Project Structure

```
24I-2539-B_24I-2542-B_24I-0021-B/
├── cases.xlsx                      # 50 disaster cases generated from seed s=20
├── dashboard.html                  # [Bonus UI] Interactive Relief Command Center (WebGL 3D + Shadcn styling)
├── members.txt                     # Group members and section information
├── repository.txt                  # GitHub repository link
├── .gitignore                      # Git ignore patterns
│
├── generator/                      # [Iteration 1] Dataset Generator from seed
│   ├── generate.py                 # CLI generator entry point
│   ├── builders.py                 # Case and sheet builders
│   ├── graphs.py                   # Graph generator for road and sensor networks
│   ├── traps.py                    # Four deliberate trap cases (46-49)
│   └── README.md                   # Generator instructions
│
├── validator/                      # [Iteration 1] Structural & Semantic Validator
│   ├── validate.py                 # Validator entry point
│   ├── checks.py                   # V1 through V8 verification rules
│   ├── loader.py                   # Excel workbook parser
│   ├── tests/                      # Broken reference test workbooks
│   └── README.md                   # Validator documentation
│
├── validation_report.txt           # [Iteration 1] 50/50 cases PASS validator output
├── approach.md / approach.pdf      # [Iteration 1] Two-page approach note
├── proposal.pdf / PROPOSAL.docx    # [Iteration 1] Two-page algorithm selection report
│
├── src/                            # [Iteration 2] Complete Source Code (Python stdlib)
│   ├── __init__.py
│   ├── data_loader.py              # 20-sheet strongly typed dataclass parser
│   ├── validation_layer.py         # Structural & semantic runtime validation
│   ├── decision_modules.py         # All modules (A through I) implemented from scratch
│   ├── campaign_coordinator.py     # 7-day multi-wave dynamic re-routing orchestrator
│   ├── engine.py                   # CLI relief command engine
│   ├── results_plotter.py          # Benchmark visualizer and table generator
│   └── ui_server.py                # Local HTTP/JSON server powering the bonus dashboard
│
├── tests/                          # [Iteration 2] Comprehensive Test Suite (116 Tests)
│   ├── __init__.py
│   ├── test_unit.py                # 53 unit tests for all algorithm functions
│   ├── test_fault_injection.py     # 28 fault-injection & boundary condition tests
│   ├── test_integration.py         # 15 end-to-end integration tests
│   └── test_reference.py           # 20 reference validation tests
│
├── results/                        # [Iteration 2] Experimental Evaluation
│   ├── results.csv                 # 100-row per-run benchmark table (12 columns, 10 instances per module A-I)
│   ├── results.xlsx                # Formatted Excel version of results
│   ├── comparison_table.md         # Markdown summary comparison table
│   ├── sample_outputs.json         # JSON dump of case executions
│   ├── sample_outputs.txt          # Formatted text sample outputs
│   └── plots/                      # Publication-grade evaluation figures (300 DPI)
│       ├── fig2_operational.png    # Knapsack DP vs Greedy & Dijkstra vs Bellman-Ford
│       ├── fig3_quadratic_cubic.png# Radio text algorithms & Matrix-chain DP
│       ├── fig4_nphard.png         # DPLL vs 3-SAT brute force & Held-Karp vs Greedy TSP
│       ├── fig5_divide_conquer.png # Closest-Pair D&C & Karatsuba multiplication
│       ├── fig6_tier_bars.png      # Runtime (ms) and memory (KB) bar charts by Tier
│       └── fig7_module_breakdown.png # Horizontal bar breakdown across Modules A–I
│
├── prediction_log.md               # [Iteration 2] Per-case narrative prediction log
├── report.md                       # [Iteration 2] Comprehensive Final Project Report
├── report_academic.html            # [Iteration 2] Academic HTML styled report with Computer Modern
└── report.pdf                      # [Iteration 2] Formatted Final Project Report PDF (18 Pages)
```

---

## 🛠️ Setup & Dependencies

The complete project uses pure Python standard library for all core algorithmic logic (no `networkx`, `scipy`, or graph libraries). Only standard numerical and data packages are needed:

```bash
pip install openpyxl pandas matplotlib numpy pytest
```

---

## 🚀 Execution Commands

### 1. Reproduce Iteration 1 Dataset
```bash
python -m generator.generate --seed 20 --out cases.xlsx
python -m validator.validate --dataset cases.xlsx
```

### 2. Run Iteration 2 Relief-Command Engine (All 50 Cases)
```bash
python -m src.run_experiments
```
*(Processes all 50 cases across tiers S, M, L, X; runs validation, executes modules A-I, outputs predictions, and generates plots).*

### 2b. Launch Bonus Interactive Web Dashboard (Live Shadcn UI + 3D Charts)
```bash
python -m src.ui_server
```
*(Starts local server at `http://127.0.0.1:8765`, loads `cases.xlsx`, runs live validation and selected modules A–I, renders 3D WebGL charts, interactive route/site topology maps, and the 7-day campaign simulation).*

### 3. Run Test Suite (116/116 Tests Passing)
```bash
# Fast smoke test (unit + fault injection, ~2s)
python -m unittest discover tests -p "test_unit.py"
python -m unittest discover tests -p "test_fault_injection.py"

# Full test suite (including full integration & reference tests)
python -m unittest discover tests -p "test_*.py"
```

---

## 🧠 Problem Definitions & Decision Modules (Modules A — I)

The LIFELINE disaster-relief command engine decomposes complex field logistics into nine self-contained, mathematically rigorous decision modules:

1. **Module A — Cargo Crates Packing (0/1 Knapsack):**
   * *Problem:* Select a subset of relief crates with discrete weights $w_i$ and utility values $v_i$ to maximize total value without exceeding vehicle carrying capacity $W$.
   * *Selected Algorithm:* Bottom-up 0/1 Knapsack Dynamic Programming ($O(n \times W)$ time, $O(n \times W)$ space) with full backtracking state reconstruction. Safeguarded with a greedy value-to-weight ratio fallback if $n \cdot W > 2 \times 10^6$.
2. **Module B — Road Network Routing (Single-Source Shortest Path):**
   * *Problem:* Determine the safest, lowest-hazard route from Depot node 0 to all incident target nodes in a weighted directed graph $G=(V,E)$ subject to real-time flood closures.
   * *Selected Algorithm:* Min-Heap Dijkstra ($O((V+E)\log V)$ time) for minimum hazard cost, paired with Breadth-First Search (BFS, $O(V+E)$) for hop-constrained emergency routes and unreachable target detection.
3. **Module C — Volunteer Rescue Scheduling (Weighted Interval Scheduling):**
   * *Problem:* Select a mutually compatible, non-overlapping subset of volunteer rescue task windows $[s_i, f_i)$ with values $v_i$ to maximize delivered relief impact.
   * *Selected Algorithm:* Weighted Interval Scheduling Dynamic Programming ($O(n \log n)$ time via binary-search predecessor lookup $p(i)$).
4. **Module D — Emergency Priority Dispatch (Priority Queue):**
   * *Problem:* Manage high-volume incoming incident alarms and allocate medical transport teams strictly according to urgency, waiting time, and deterministic tie-breaking.
   * *Selected Algorithm:* Max-Priority Binary Heap ($O(n \log n)$ total time, $O(1)$ peek) with composite tuple keys `(-priority, arrival_tick, incident_id)`.
5. **Module E — Signal Log Analysis (String Matching & Compression):**
   * *Problem:* Parse degraded emergency radio transcripts, isolate distress call-signs, compute text divergence between noisy transmissions, and quantify information entropy.
   * *Selected Algorithm:* Knuth-Morris-Pratt (KMP, $O(n+m)$) substring search, rolling-row Levenshtein Dynamic Programming ($O(mn)$ time, $O(\min(m,n))$ space reducing RAM by $468\times$), and Shannon Entropy / Huffman encoding tree analysis.
6. **Module F — Sensor Cabling Network (Minimum Spanning Tree):**
   * *Problem:* Interconnect all seismic/flood monitoring stations with minimum total cable length while ensuring zero disconnected telemetry components.
   * *Selected Algorithm:* Prim's Minimum Spanning Tree algorithm using a Min-Heap priority queue ($O(E \log V)$ time, $O(V+E)$ space) with strict graph connectivity validation.
7. **Module G — Resource Chains & Drum Cuts (Optimization DP):**
   * *Problem:* Minimize intermediate memory buffer transformations across multi-stage crisis processing pipelines, and maximize utility from cutting standard supply fuel drums into custom lengths.
   * *Selected Algorithm:* Matrix-Chain Multiplication DP ($O(n^3)$ time, $O(n^2)$ space) for parenthesization ordering, and Unbounded Rod-Cutting DP ($O(L^2)$ time, $O(L)$ space).
8. **Module H — Safety & Sensor Verification (Intractable NP-Hard Modules):**
   * *Problem:* Verify hazard safety certificates, identify minimal sensor observation vertices (Vertex Cover), test fuel ration partitioning (Subset-Sum), and compute minimal evacuation loops (TSP).
   * *Selected Algorithm:* DPLL Backtracking for 3-SAT certificate validation ($O(2^n)$ worst-case, fast early pruning), Branch-and-Bound with 2-Approximation for Minimum Vertex Cover, Bitset Dynamic Programming for Subset-Sum, and Held-Karp Dynamic Programming ($O(n^2 2^n)$) for exact TSP on $n \le 12$ nodes.
9. **Module I — Sites & Checksums (Divide-and-Conquer):**
   * *Problem:* Pinpoint the two closest relief distribution coordinates for emergency clustering, and compute 2048-bit diagnostic verification checksums.
   * *Selected Algorithm:* Divide-and-Conquer Closest Pair of Points ($O(n \log n)$ time) using vertical strip candidate filtering, and Karatsuba Integer Multiplication ($O(n^{\log_2 3}) \approx O(n^{1.585})$).

---

## 💡 Recommendations for Production Deployment

Based on empirical benchmark runs across 10 geometrically spaced cases (Tiers S, M, L) and 7-day campaign evaluations on 5 representative cases including Tier X traps, we recommend the following algorithmic policies for crisis relief field deployment:

1. **Cargo Optimization (Module A):** Retain exact 0/1 Knapsack DP as the default. Greedy ratio heuristics must never be deployed on high-density medical crates, as empirical testing revealed a catastrophic **42.9% loss of lifesaving value** on adversarial density cases. Trigger the ratio-greedy fallback only when memory guard constraints ($n \cdot W > 2 \times 10^6$) are exceeded.
2. **Dynamic Routing (Module B):** Deploy Min-Heap Dijkstra as the sole routing engine. Dijkstra lowered transit hazard costs on **44% of simulated campaign missions** compared to fewest-hop BFS. Strict pre-routing reachability checks must be performed before vehicle dispatch.
3. **Radio Stream Buffering (Module E):** Mandate the rolling-row space-optimized Levenshtein DP for embedded field hardware. It achieves a **$468\times$ reduction in peak RAM** ($0.08\text{ MiB}$ vs $37.34\text{ MiB}$ at $L=2048$) with identical exact edit distance calculation.
4. **Hardware Big-Integer Operations (Module I):** For cryptographic checksums under 4,096 decimal digits, retain Python's native C-level integer multiplication rather than high-level recursive Karatsuba, as Python's internal Karatsuba implementation operates directly in CPU hardware registers.
5. **NP-Hard Fallbacks (Module H):** Enforce strict input dimension guards: DPLL for 3-SAT ($q \le 16$), Held-Karp for TSP ($n \le 12$), and Branch-and-Bound for Vertex Cover ($V \le 20$). If input sizes exceed these thresholds, automatically switch to 2-approximation heuristics and flag the operational output with an explicit `HEURISTIC_APPROXIMATION` warning.

---

## ⚠️ Known Limitations & Failure Modes

1. **Synthetic vs. Live Sensor Topologies:** The engine was validated against 50 synthetic disaster scenarios ($s=20$) featuring discrete road closures. Real-world crisis logistics involve continuous GPS telemetry drift, dynamic traffic bottlenecks, and stochastic vehicle breakdown probabilities that require probabilistic re-routing extensions.
2. **Stale Ground Status & Road Re-routing:** If communication satellites or field drones experience reporting delays, Dijkstra's algorithm may construct a path across an edge that has recently flooded. Real-time heartbeat validation must verify edge traversal immediately prior to vehicle departure.
3. **Single-Agent Routing Formulation:** The current routing engine optimizes each relief truck independently. Multi-depot, multi-vehicle coordinated dispatch (Vehicle Routing Problem with Time Windows — VRPTW) represents a natural future enhancement to prevent depot resource contention.
4. **Memory Scalability on High Capacities:** 2D dynamic programming matrices scale linearly with capacity $W$ and string length $L$. On micro-controllers with under 16 MB of RAM, unconstrained DP tables can trigger Out-Of-Memory (OOM) halts if capacity bounds are not sanitized by the validation layer.

---

## 📊 Summary of Experimental Results
- **Validation:** 50/50 cases passed (0 failures).
- **Tier-S Ground-Truth Claims:** **100% accuracy** (all planted ground-truth claims verified across Knapsack, Scheduling, Drum Cutting, and Vertex Cover).
- **Test Suite:** **116/116 tests pass** across unit, fault-injection, integration, and reference suites.
- **Bonus UI:** Fully functioning interactive web command center with live simulation, route topology visualization, and 7-day cutoff progression stepper.
