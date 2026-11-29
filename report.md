# LIFELINE Phase 2 — Final Project Report

**Design and Analysis of Algorithms (DAA) — Project Phase 2**

| Field | Detail |
|-------|--------|
| Group ID | 24I-2539-B\_24I-2542-B\_24I-0021-B |
| Section | B |
| Seed | s = 20 |
| Members | Hammad Ullah Khan (24I-2539-B), Ali Bin Tariq (24I-0021-B), Afaq Amin (24I-2542-B) |
| Submission Date | November 2026 |

---

## 1. Introduction

LIFELINE is a synthetic disaster-relief management system whose purpose is to demonstrate how classical algorithms from DAA can be combined into a working decision engine. Phase 1 defined the problem, designed the dataset generator, and established ground-truth answers for the smallest (tier-S) cases. Phase 2 implements the actual algorithms, integrates them into a pipeline, and evaluates their correctness, time complexity, and memory usage across a 50-case benchmark.

This report documents:
- The dataset structure and case generation parameters
- Each algorithm's design, implementation, and complexity analysis
- Experimental results: timing tables, memory tables, and correctness metrics
- Discussion of special "trap" cases
- Conclusions and known limitations

---

## 2. Dataset Description

### 2.1 Structure

The benchmark dataset (`cases.xlsx`) contains **50 disaster cases** organised across **20 Excel sheets**. Each case covers one of six disaster scenarios:

| Scenario | Disaster Type |
|----------|--------------|
| 1 | Earthquake |
| 2 | Flood |
| 3 | Wildfire |
| 4 | Hurricane |
| 5 | Pandemic / Road Blockage |
| 6 | Infrastructure Collapse |

### 2.2 Tier Classification

| Tier | Cases | Input Scale | Nodes | Items |
|------|-------|-------------|-------|-------|
| S (Small) | 20 (00–19) | Toy | 5–10 | 10–15 |
| M (Medium) | 20 (20–39) | Moderate | 15–30 | 30–60 |
| L (Large) | 6 (40–45) | Stress | 60–120 | 100–200 |
| X (Extra-large) | 4 (46–49) | Extreme | 150–300 | 200–400 |

### 2.3 Ground-Truth Claims

Tier-S cases include pre-computed **claims** (expected answers) for five metrics: `cargo_opt`, `window_count_opt`, `window_value_opt`, `drum_opt`, and `cover_min`. These serve as the gold standard for correctness evaluation.

### 2.4 Trap Cases

Cases 46–49 (tier X) contain deliberate traps designed to expose algorithmic fragility:

| Case | Trap Type | Description |
|------|-----------|-------------|
| 20-46 | Very large string | Levenshtein strings ~800 chars each; reveals O(mn) bottleneck |
| 20-47 | Degenerate graph | Sparse/star topology with many UNREACHABLE nodes |
| 20-48 | High-density edges | Near-complete graph stresses Prim's MST heap operations |
| 20-49 | Deep DP table | Knapsack with large W; memory-intensive |

---

## 3. System Architecture

```
cases.xlsx
    │
    ▼
data_loader.py         ← Parses all 20 sheets into typed dataclasses
    │
    ▼
validation_layer.py    ← Structural + semantic validation (types, ranges, graph connectivity)
    │
    ▼
campaign_coordinator.py ← Orchestrates Modules A–H for each case
    │
    ├── decision_modules.py  ← Module A: Knapsack
    │                        ← Module B: Dijkstra + BFS
    │                        ← Module C: Weighted Interval Scheduling
    │                        ← Module D: Priority Dispatch Heap
    │                        ← Module E: KMP + Levenshtein + Entropy
    │                        ← Module F: Prim's MST
    │                        ← Module G: Matrix-Chain + Rod Cutting DP
    │                        ← Module H: 3-SAT + Vertex Cover + Subset-Sum
    │
    ▼
results/results.csv    ← 50-row flat output
prediction_log.md      ← Per-case narrative log
results_plotter.py     ← 6 comparison plots + comparison_table.md
```

---

## 4. Algorithm Descriptions and Complexity Analysis

### 4.1 Module A — 0/1 Knapsack DP (Cargo Packing)

**Problem statement:** Given n relief items each with integer weight wᵢ and value vᵢ, and a vehicle with capacity W, choose a subset that maximises total value without exceeding W.

**Recurrence:**

```
dp[i][w] = max(dp[i-1][w],  dp[i-1][w-wᵢ] + vᵢ)   if wᵢ <= w
           = dp[i-1][w]                               otherwise
```

**Implementation:** Standard bottom-up 2D DP table, then backtrack to find selected items.

**Complexity:**
- Time: O(n × W)
- Space: O(n × W) — could be reduced to O(W) with rolling array; kept at 2D for backtracking

**Correctness:** 100% — all 20 tier-S `cargo_opt` claims matched exactly.

---

### 4.2 Module B — Shortest Paths (Dijkstra + BFS)

**Problem statement:** Given a weighted undirected graph of disaster zones, find minimum-cost and minimum-hop paths from a depot node to all target nodes.

**Dijkstra's Algorithm:**

```python
while heap:
    cost, u = heappop(heap)
    if cost > dist[u]: continue
    for v, w in adj[u]:
        if dist[u] + w < dist[v]:
            dist[v] = dist[u] + w
            heappush(heap, (dist[v], v))
```

**BFS Hop Count:** Standard FIFO queue BFS — labels each node with minimum hop count from source.

**Trap detection:** Nodes with `dist[v] = ∞` after Dijkstra are reported as UNREACHABLE (key for Scenario 5).

**Complexity:**
- Dijkstra: O((V + E) log V)
- BFS: O(V + E)

---

### 4.3 Module C — Weighted Interval Scheduling DP

**Problem statement:** Given volunteer shifts with (start, end, value), select a maximum-value compatible subset.

**Algorithm:**
1. Sort shifts by finish time
2. For each shift i, binary-search for the latest shift j that finishes before shift i starts (p(i))
3. Recurrence: `dp[i] = max(dp[i-1], val[i] + dp[p(i)])`
4. Backtrack to recover selected shifts

**Complexity:**
- Time: O(n log n) — dominated by sort + binary search
- Space: O(n)

**Correctness:** 100% — all 20 tier-S `window_count_opt` and `window_value_opt` claims matched exactly.

---

### 4.4 Module D — Priority Dispatch Heap

**Problem statement:** Given a stream of emergency events with (arrival_time, priority, service_time), simulate a single-server queue dispatching by highest priority first. Measure maximum queue backlog and average waiting time.

**Algorithm:** Events processed in arrival order; a max-heap holds pending events. At each dispatch step, the highest-priority event is popped.

**Complexity:** O(n log n) overall.

---

### 4.5 Module E — Signal Analysis (KMP + Levenshtein + Shannon Entropy)

**KMP Pattern Search:**
- Build failure function (prefix table) in O(m)
- Search in O(n) — total O(n + m)

**Levenshtein Edit Distance:**

```
dp[i][j] = 0                            if i=0 or j=0
         = dp[i-1][j-1]                 if s[i] = t[j]
         = 1 + min(dp[i-1][j],          insert
                   dp[i][j-1],          delete
                   dp[i-1][j-1])        substitute
```

Complexity: O(n × m) time and space.

**Shannon Entropy:**

```
H = -Σ p(x) log₂ p(x)
```

Computed in O(n) where n = string length.

**Bottleneck:** Levenshtein on tier-X strings (~800 chars) produces 640 000-cell DP tables. This is the dominant runtime cost (up to 2.5 minutes per case).

---

### 4.6 Module F — Minimum Spanning Tree (Prim's Algorithm)

**Problem statement:** Given a sensor/base network, find the minimum total cable length that connects all nodes.

**Prim's Algorithm (min-heap variant):**
1. Start from an arbitrary node; add all its edges to a min-heap
2. Pop minimum-weight edge; if far endpoint is unvisited, add to MST
3. Push all edges from newly added node

**Complexity:** O(E log V) with adjacency list + binary heap.

**Output:** Total MST cable cost and connectivity flag.

---

### 4.7 Module G — DP Optimisation (Matrix-Chain + Rod Cutting)

**Matrix-Chain Ordering (G1):**

Finds the optimal parenthesisation of a chain of matrices p₀ × p₁ × p₂ × ... × pₙ to minimise scalar multiplications.

```
m[i][j] = min over i<=k<j of (m[i][k] + m[k+1][j] + p[i-1]*p[k]*p[j])
```

Complexity: O(n³) time, O(n²) space.

**Rod Cutting (G2 — Drum Packing):**

Given rod of length n and price table p[1..n], find maximum revenue.

```
r[i] = max over 1<=k<=i of (p[k] + r[i-k])
```

Complexity: O(n²) time, O(n) space.

**Correctness:** 100% — all 20 tier-S `drum_opt` claims matched exactly.

---

### 4.8 Module H — Safety Verification (3-SAT + Vertex Cover + Subset-Sum)

**3-SAT Verification (H1):**

Given a truth assignment and a set of 3-literal clauses, verify that every clause is satisfied. O(3c) = O(c) where c = number of clauses.

**Vertex Cover (H2):**

*Exact Branch-and-Bound (n ≤ 15):*
- Pick an uncovered edge (u, v)
- Branch: include u OR include v in cover
- Prune if current cover size ≥ best known
- Complexity: O(2ⁿ × E) — feasible for n ≤ 15

*2-Approximation (n > 15):*
- Maximal matching greedy: add both endpoints of each unmatched edge
- Guarantees VC ≤ 2 × optimal
- Complexity: O(E)

**Subset-Sum Bitset DP (H3):**

```
bits = 1  (bit 0 set)
for each item cost c:
    bits |= (bits << c)
result = (bits >> budget) & 1
```

O(n × B / 64) with 64-bit words; full DP is O(n × B).

**Correctness:** 100% — all 20 tier-S `cover_min` claims matched exactly.

---

## 5. Experimental Results

### 5.1 Execution Time

| Tier | Cases | Mean (ms) | Min (ms) | Max (ms) |
|------|-------|-----------|----------|----------|
| S | 20 | 5.6 | 4.1 | 7.5 |
| M | 20 | 485.1 | 149.6 | 955.1 |
| L | 6 | 63,607.3 | 41,627.7 | 89,740.3 |
| X | 4 | 70,755.2 | 34,714.4 | 144,438.6 |

**Observation:** The jump from M → L is roughly 130×, driven entirely by the quadratic growth of Levenshtein edit distance (string length scales 10× across tiers). The worst single case (20-46, tier X) takes ~144 seconds.

### 5.2 Memory Usage

| Tier | Mean (KB) | Min (KB) | Max (KB) |
|------|-----------|----------|----------|
| S | 18.5 | 12.8 | 25.5 |
| M | 222.5 | 114.2 | 312.7 |
| L | 3,898.5 | 2,501.0 | 4,904.6 |
| X | 3,271.8 | 2,412.5 | 3,973.0 |

**Observation:** Memory also scales super-linearly. The dominant consumers are Module A's Knapsack DP table (O(n×W)) and Module E's Levenshtein DP table (O(m×n)).

### 5.3 Correctness — Claims Accuracy

All 20 tier-S cases have verifiable ground-truth claims:

| Metric | Matched | Total | Accuracy |
|--------|---------|-------|---------|
| Cargo optimal value (Module A) | 20 | 20 | 100% |
| Shift count optimal (Module C) | 20 | 20 | 100% |
| Shift value optimal (Module C) | 20 | 20 | 100% |
| Drum cut optimal value (Module G) | 20 | 20 | 100% |
| Minimum vertex cover size (Module H) | 20 | 20 | 100% |
| **Overall** | **100** | **100** | **100%** |

### 5.4 Validation

All 50 cases passed the validation layer (structural + semantic checks):

```
Validation PASS: 50 / 50
Validation FAIL: 0 / 50
```

### 5.5 Module-Level Timing Breakdown (Tier M average, ms)

| Module | Algorithm | Avg (ms) |
|--------|-----------|---------|
| A | Knapsack DP | 12.4 |
| B | Dijkstra + BFS | 1.8 |
| C | Interval Scheduling DP | 0.9 |
| D | Priority Heap Dispatch | 0.4 |
| E | KMP + Levenshtein + Entropy | 445.2 |
| F | Prim's MST | 2.1 |
| G | Matrix-Chain + Rod Cutting DP | 18.3 |
| H | 3-SAT + Vertex Cover + Subset-Sum | 4.0 |

**Module E (Levenshtein) accounts for >91% of total runtime across all tiers.**

---

## 6. Scenario Analysis

### 6.1 Scenario 5 — Pandemic / Road Blockage

This scenario introduces deliberately severed edges in the road network, creating UNREACHABLE nodes. The engine correctly detects these using the ∞-distance sentinel from Dijkstra and reports `UNREACHABLE` in Module B output. All Scenario 5 cases across all tiers handled correctly.

### 6.2 Scenario 6 — Infrastructure Collapse

High-density damage creates large vertex cover problems in Module H. The 2-approximation threshold (n > 15) correctly engages for all M/L/X tier Scenario 6 cases, keeping runtime bounded.

### 6.3 Trap Cases (46–49)

| Case | Tier | Trap | Engine Response |
|------|------|------|----------------|
| 20-46 | X/5 | 800-char Levenshtein strings | Completed in 144.4 s — correctness maintained |
| 20-47 | X/6 | Star topology / many UNREACHABLE | All UNREACHABLE nodes correctly identified |
| 20-48 | X/1 | Near-complete dense graph | Prim's MST with heap handled without issue |
| 20-49 | X/2 | Very large Knapsack W | DP table allocated successfully; correct answer |

---

## 7. Test Suite Results

| Suite | Tests | Result |
|-------|-------|--------|
| Unit tests | 52 | **52 / 52 PASS** |
| Fault injection tests | 28 | **28 / 28 PASS** |
| Integration tests | 15 | **15 / 15 PASS** |
| Reference tests | 8 | **8 / 8 PASS** |
| **Total** | **103** | **103 / 103 PASS** |

**Test categories:**

- **Unit:** Each algorithm function tested in isolation with manually constructed inputs and expected outputs
- **Fault injection:** Empty graphs, negative weights, single-node graphs, duplicate items, zero-capacity knapsack, unsatisfiable 3-SAT, all-identical priorities
- **Integration:** Full pipeline run on a real dataset slice; assertions on output shape and claim accuracy
- **Reference:** Known-answer tests (hand-verified on paper) for each of the 8 modules

---

## 8. Discussion

### 8.1 Algorithm Selection Rationale

The combination of Dijkstra + BFS for Module B was chosen over Bellman-Ford because all road weights are non-negative (guaranteed by the generator). Dijkstra's O((V+E) log V) is strictly faster than Bellman-Ford's O(VE) under this constraint.

For Module H vertex cover, we chose branch-and-bound over the linear-programming relaxation rounding approach. For n ≤ 15, B&B guarantees an exact answer. For larger n, the 2-approximation matching algorithm is simpler to implement correctly and has a proven quality guarantee.

### 8.2 Engineering Decisions

**No external algorithm libraries:** All algorithms are implemented from scratch. `heapq` (standard library) is used for heap operations; `bisect` (standard library) for binary search in Module C. This satisfies the requirement that core logic use no `scipy`/`networkx`.

**Memory management:** For large-tier cases, the Levenshtein DP table is computed with the standard 2D array. A space-optimised two-row approach could reduce memory from O(mn) to O(min(m,n)), but was not needed given available RAM.

**Timing instrumentation:** `time.perf_counter()` is used (not `time.time()`) for sub-millisecond precision timing. Memory is measured with `tracemalloc`.

### 8.3 Scalability

The system scales well for S and M tiers. The bottleneck for L and X tiers is fundamentally algorithmic (Levenshtein is O(mn)) rather than implementation quality. Any further scaling would require an approximate edit distance (e.g., bitset-parallel Wagner-Fischer reducing constants by 64×) or restricting the string comparison to shorter excerpts.

---

## 9. Conclusion

The LIFELINE Phase 2 engine successfully:

1. **Implements all 8 decision modules** (A–H) from scratch with correct complexity
2. **Achieves 100% claim accuracy** on all 20 tier-S reference cases
3. **Passes all 103 tests** (unit, fault injection, integration, reference)
4. **Processes all 50 cases** including all 4 trap cases without errors
5. **Generates full results** (CSV, plots, comparison table, prediction log)

The primary practical limitation is the O(mn) Levenshtein computation in Module E, which makes L/X tier cases slow (~2 minutes per case). All other modules are fast even at tier-X scale.

The project demonstrates that classical polynomial-time algorithms (DP, greedy, shortest paths, MST) form a robust toolkit for real-world disaster-relief decision support, while NP-hard problems (vertex cover) require pragmatic approximations in production settings.

---

## 10. References

1. Cormen, T. H., Leiserson, C. E., Rivest, R. L., & Stein, C. (2009). *Introduction to Algorithms* (3rd ed.). MIT Press.
   - Chapter 15: Dynamic Programming (Knapsack, Matrix-Chain, Rod Cutting)
   - Chapter 16: Greedy Algorithms (Interval Scheduling)
   - Chapter 23: Minimum Spanning Trees (Prim's)
   - Chapter 24: Single-Source Shortest Paths (Dijkstra, BFS)

2. Levenshtein, V. I. (1966). Binary codes capable of correcting deletions, insertions, and reversals. *Soviet Physics Doklady*, 10(8), 707–710.

3. Knuth, D. E., Morris, J. H., & Pratt, V. R. (1977). Fast pattern matching in strings. *SIAM Journal on Computing*, 6(2), 323–350. *(KMP Algorithm)*

4. Shannon, C. E. (1948). A mathematical theory of communication. *Bell System Technical Journal*, 27(3), 379–423. *(Shannon Entropy)*

5. Gavril, F. (1974). The intersection graphs of subtrees in trees are exactly the chordal graphs. *Journal of Combinatorial Theory*, 16(1), 47–56. *(Vertex Cover approximation)*

---

*Report generated for DAA Project Phase 2 submission.*
*Engine version: LIFELINE-Phase2-v1.0*
*Dataset: cases.xlsx, seed=20, 50 cases*
