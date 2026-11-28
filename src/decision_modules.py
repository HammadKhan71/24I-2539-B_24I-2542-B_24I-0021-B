"""
decision_modules.py — LIFELINE Phase 2

All six algorithm decision modules:

  Module A — Cargo Loading (0/1 Knapsack DP)
  Module B — Route Planning (Dijkstra + BFS reachability)
  Module C — Rescue Scheduling (Weighted Interval Scheduling DP)
  Module D — Emergency Queue (Priority Queue / Heapsort dispatch)
  Module E — Radio Analysis (KMP pattern search + Levenshtein edit distance)
  Module F — Network Planning (Prim's MST + cable cost)
  Module G — Pipeline Optimisation (Matrix-Chain + Rod Cutting DP)
  Module H — Safety & Sensor Verification (3-SAT check + Vertex Cover)

Each module function accepts a CaseData object and returns a typed result dict.
All algorithms are implemented from scratch; only standard library is used.
"""

from __future__ import annotations

import bisect
import heapq
import time
import tracemalloc
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from .data_loader import CaseData


# ===========================================================================
# Measurement helpers
# ===========================================================================

@dataclass
class Measurement:
    """Wraps a result with time and memory measurements."""
    result: Any
    time_ms: float
    memory_kb: float
    extra: Dict = field(default_factory=dict)


def _measure(func, *args, **kwargs) -> Measurement:
    tracemalloc.start()
    t0 = time.perf_counter()
    result = func(*args, **kwargs)
    t1 = time.perf_counter()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return Measurement(
        result=result,
        time_ms=(t1 - t0) * 1000,
        memory_kb=peak / 1024,
    )


# ===========================================================================
# MODULE A — Cargo Loading  (0/1 Knapsack DP)
# ===========================================================================

def module_a_cargo(case: CaseData) -> Measurement:
    """
    Solve the 0/1 Knapsack problem for crate loading.

    Complexity: O(n * W) time, O(W) space  (n = crates, W = capacity)

    Returns best total value achievable within capacity, plus the selected
    crate indices.
    """
    def _solve(crates, capacity):
        n = len(crates)
        cap = int(capacity)
        # dp[c] = best value with remaining capacity c
        dp = [0] * (cap + 1)
        parent = [[] for _ in range(cap + 1)]  # track selections
        # We only need the value here; trace-back done separately
        for i, c in enumerate(crates):
            w, v = int(c.weight), int(c.value)
            if w > cap:
                continue
            for rem in range(cap, w - 1, -1):
                cand = dp[rem - w] + v
                if cand > dp[rem]:
                    dp[rem] = cand

        best_val = max(dp)
        best_cap = dp.index(best_val)

        # Trace back to find which crates are selected
        selected = []
        rem = best_cap
        for i in range(n - 1, -1, -1):
            w, v = int(crates[i].weight), int(crates[i].value)
            if rem >= w and dp[rem] == dp[rem - w] + v:
                selected.append(crates[i].crate_id)
                rem -= w

        return {"best_value": best_val, "selected_crate_ids": selected,
                "capacity_used": best_cap}

    m = _measure(_solve, case.crates, case.header.capacity)
    return m


# ===========================================================================
# MODULE B — Route Planning  (Dijkstra + BFS)
# ===========================================================================

def module_b_routes(case: CaseData) -> Measurement:
    """
    Find cheapest-cost routes from HQ (loc 0) to each of the three targets
    over open roads (after wave closures). Penalty nodes add extra cost.

    Uses Dijkstra for weighted shortest path.
    Also runs BFS for fewest-hops distances.
    Reports "UNREACHABLE" for any target cut off by closures (Study 5 trap).

    Complexity: O((V + E) log V) for Dijkstra.
    """
    def _solve(case):
        V = case.num_locations
        penalty = {loc.loc_id: loc.penalty for loc in case.locations}
        open_roads = case.open_roads
        targets = case.targets

        # Build adjacency lists
        adj_w: List[List[Tuple[int, int]]] = [[] for _ in range(V)]
        adj_unw: List[List[int]] = [[] for _ in range(V)]
        for r in open_roads:
            u, v, m = r.u, r.v, r.minutes
            adj_w[u].append((v, m))
            adj_w[v].append((u, m))
            adj_unw[u].append(v)
            adj_unw[v].append(u)

        # Dijkstra from HQ (node 0)
        INF = float("inf")
        dist = [INF] * V
        dist[0] = 0
        pq = [(0, 0)]
        while pq:
            d, x = heapq.heappop(pq)
            if d > dist[x]:
                continue
            for y, m in adj_w[x]:
                nd = d + m + penalty.get(y, 0)
                if nd < dist[y]:
                    dist[y] = nd
                    heapq.heappush(pq, (nd, y))

        # BFS hop distances
        hops = [INF] * V
        hops[0] = 0
        queue = [0]
        head = 0
        while head < len(queue):
            x = queue[head]; head += 1
            for y in adj_unw[x]:
                if hops[y] == INF:
                    hops[y] = hops[x] + 1
                    queue.append(y)

        results = {}
        for t in targets:
            if dist[t] == INF:
                results[t] = {"status": "UNREACHABLE", "cost": None, "hops": None}
            else:
                results[t] = {
                    "status": "REACHABLE",
                    "cost": dist[t],
                    "hops": int(hops[t]) if hops[t] != INF else None,
                }

        return {"routes": results, "all_costs": dist}

    return _measure(_solve, case)


# ===========================================================================


# ===========================================================================
# MODULE C – Rescue Scheduling (Assigned to Afaq Amin)
# ===========================================================================
def module_c_scheduling(case: CaseData) -> Measurement:
    return Measurement(result={"selected": [], "max_count": 0, "max_value": 0}, time_ms=0.0, memory_kb=0.0)

# ===========================================================================
# MODULE D – Emergency Queue (Assigned to Afaq Amin)
# ===========================================================================
def module_d_dispatch(case: CaseData) -> Measurement:
    return Measurement(result={"max_backlog": 0, "avg_wait": 0.0}, time_ms=0.0, memory_kb=0.0)

# ===========================================================================
# MODULE E – Radio Analysis (Assigned to Afaq Amin)
# ===========================================================================
def module_e_radio(case: CaseData) -> Measurement:
    return Measurement(result={"kmp_matches": 0, "edit_distance": 0, "distinct_symbols": 0, "entropy": 0.0}, time_ms=0.0, memory_kb=0.0)


# MODULE F — Network Planning  (Prim's MST for cable)
# ===========================================================================

def module_f_network(case: CaseData) -> Measurement:
    """
    Build a minimum spanning tree over ALL roads (using cable cost as weight)
    to find minimum cabling infrastructure.

    Uses Prim's algorithm with a binary heap.
    Also reports total road minutes (sum) for reference.

    Complexity: O(E log V) with adjacency list + heap.
    """
    def _solve(case):
        V = case.num_locations
        if V == 0:
            return {"mst_cable_cost": 0, "mst_edges": [], "is_connected": False}

        # Build adjacency with all roads (not filtered by wave)
        adj: List[List[Tuple[int, int, int]]] = [[] for _ in range(V)]  # (cable, v, road_no)
        for r in case.roads:
            adj[r.u].append((r.cable, r.v, r.road_no))
            adj[r.v].append((r.cable, r.u, r.road_no))

        # Prim's: start from node 0
        in_mst = [False] * V
        heap = [(0, 0, -1)]  # (cable_cost, node, from_road_no)
        total_cable = 0
        mst_edges = []

        while heap and len(mst_edges) < V - 1:
            cost, u, rno = heapq.heappop(heap)
            if in_mst[u]:
                continue
            in_mst[u] = True
            if rno != -1:
                total_cable += cost
                mst_edges.append(rno)
            for (c, v, r) in adj[u]:
                if not in_mst[v]:
                    heapq.heappush(heap, (c, v, r))

        is_connected = sum(in_mst) == V
        return {
            "mst_cable_cost": total_cable,
            "mst_edges": mst_edges,
            "is_connected": is_connected,
            "num_roads": len(case.roads),
        }

    return _measure(_solve, case)


# ===========================================================================

# MODULE G — Pipeline & Drum  (Matrix-Chain + Rod Cutting)
# ===========================================================================

def module_g_pipeline_drum(case: CaseData) -> Measurement:
    """
    Two DP sub-problems:

    G1 — Matrix-Chain Multiplication:
      Minimize scalar multiplications for the pipeline matrix sequence.
      Complexity: O(n^3) time, O(n^2) space.

    G2 — Rod Cutting (Drum):
      Find the best cut pattern for a rod of length L.
      Complexity: O(L^2) time, O(L) space.
    """
    def _solve(dims, drum_prices):
        # G1: matrix chain
        n = len(dims) - 1  # number of matrices
        mc_cost = 0
        mc_cuts = []
        if n >= 2:
            INF = float("inf")
            m_dp = [[0] * n for _ in range(n)]
            split = [[0] * n for _ in range(n)]
            for length in range(2, n + 1):
                for i in range(n - length + 1):
                    j = i + length - 1
                    m_dp[i][j] = INF
                    for k in range(i, j):
                        q = m_dp[i][k] + m_dp[k+1][j] + dims[i] * dims[k+1] * dims[j+1]
                        if q < m_dp[i][j]:
                            m_dp[i][j] = q
                            split[i][j] = k
            mc_cost = int(m_dp[0][n-1])

        # G2: rod cutting
        L = max(drum_prices.keys()) if drum_prices else 0
        prices = [drum_prices.get(j, 0) for j in range(1, L + 1)]
        dp = [0] * (L + 1)
        cut_plan = [-1] * (L + 1)
        for length in range(1, L + 1):
            best = 0
            for j in range(1, length + 1):
                cand = prices[j - 1] + dp[length - j]
                if cand > best:
                    best = cand
                    cut_plan[length] = j
            dp[length] = best

        # Reconstruct cuts
        cuts = []
        rem = L
        while rem > 0 and cut_plan[rem] != -1:
            cuts.append(cut_plan[rem])
            rem -= cut_plan[rem]

        return {
            "matrix_chain_cost": mc_cost,
            "num_matrices": n,
            "rod_length": L,
            "rod_best_value": dp[L],
            "rod_cuts": cuts,
        }

    return _measure(_solve, case.pipeline_dims, case.drum_prices)


# ===========================================================================


# ===========================================================================
# MODULE H – Safety & Sensor Verification (Assigned to Ali Bin Tariq - Commit 2)
# ===========================================================================
def module_h_safety_sensors(case: CaseData) -> Measurement:
    return Measurement(result={"safety_satisfied": True, "vc_size": 0, "subset_sum_feasible": True}, time_ms=0.0, memory_kb=0.0)
