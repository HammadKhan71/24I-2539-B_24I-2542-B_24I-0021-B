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

def module_b_routes(
    case: CaseData,
    blocked_roads: Optional[set] = None,
    minutes_mult: float = 1.0,
    double_penalty_ge2: bool = False,
) -> Measurement:
    """
    Find cheapest-cost routes from HQ (loc 0) to each of the three targets
    over open roads (after optional wave closures). Penalty nodes add extra cost.

    Uses Dijkstra for weighted shortest path.
    Also runs BFS for fewest-hops distances (visiting neighbours in ascending id).
    Reports "UNREACHABLE" for any target cut off by closures.

    Complexity: O((V + E) log V) for Dijkstra.
    """
    def _solve(case):
        import math
        V = case.num_locations
        penalty = {}
        for loc in case.locations:
            p = loc.penalty
            if double_penalty_ge2 and p >= 2:
                p = p * 2
            penalty[loc.loc_id] = p

        if blocked_roads is None:
            open_roads = case.roads
        else:
            open_roads = [r for r in case.roads if r.road_no not in blocked_roads]
        targets = case.targets

        # Build adjacency lists
        adj_w: List[List[Tuple[int, int]]] = [[] for _ in range(V)]
        adj_unw: List[List[int]] = [[] for _ in range(V)]
        for r in open_roads:
            u, v = r.u, r.v
            m = math.ceil(r.minutes * minutes_mult) if minutes_mult != 1.0 else r.minutes
            adj_w[u].append((v, m))
            adj_w[v].append((u, m))
            adj_unw[u].append(v)
            adj_unw[v].append(u)

        for adj in adj_unw:
            adj.sort()

        # Dijkstra from HQ (node 0)
        INF = float("inf")
        dist = [INF] * V
        parent_w = [-1] * V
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
                    parent_w[y] = x
                    heapq.heappush(pq, (nd, y))

        # BFS hop distances (ascending neighbour id)
        hops = [INF] * V
        parent_bfs = [-1] * V
        hops[0] = 0
        queue = [0]
        head = 0
        while head < len(queue):
            x = queue[head]; head += 1
            for y in adj_unw[x]:
                if hops[y] == INF:
                    hops[y] = hops[x] + 1
                    parent_bfs[y] = x
                    queue.append(y)

        def _reconstruct(parent_arr, target):
            if target < 0 or target >= V or (parent_arr[target] == -1 and target != 0):
                return []
            path = []
            cur = target
            while cur != -1:
                path.append(cur)
                if cur == 0:
                    break
                cur = parent_arr[cur]
            path.reverse()
            return path

        results = {}
        for t in targets:
            if dist[t] == INF:
                results[t] = {"status": "UNREACHABLE", "cost": None, "hops": None, "path": [], "bfs_path": []}
            else:
                results[t] = {
                    "status": "REACHABLE",
                    "cost": dist[t],
                    "hops": int(hops[t]) if hops[t] != INF else None,
                    "path": _reconstruct(parent_w, t),
                    "bfs_path": _reconstruct(parent_bfs, t),
                }

        reachable = [i for i in range(V) if dist[i] != INF]
        return {"routes": results, "all_costs": dist, "reachable": reachable}

    return _measure(_solve, case)


# ===========================================================================
# MODULE C — Rescue Scheduling  (Weighted Interval Scheduling DP)
# ===========================================================================

def module_c_scheduling(case: CaseData) -> Measurement:
    """
    Weighted interval scheduling on rescue windows.
    Returns:
      - max_count : most windows that fit (touching allowed)
      - max_value : best total value of a compatible set
      - selected_by_value: list of window_ids in the max-value solution

    Complexity: O(n log n) time, O(n) space.
    """
    def _solve(windows):
        if not windows:
            return {"max_count": 0, "max_value": 0, "selected_by_value": []}

        ws = sorted(windows, key=lambda w: w.finish)
        n = len(ws)
        finishes = [w.finish for w in ws]

        # p[i] = last index j < i with finish[j] <= start[i]  (touching ok)
        p = []
        for i in range(n):
            j = bisect.bisect_right(finishes, ws[i].start, 0, i) - 1
            p.append(j)

        # DP for count
        cnt = [0] * (n + 1)
        for i in range(1, n + 1):
            incl = 1 + (cnt[p[i-1] + 1] if p[i-1] >= 0 else 0)
            cnt[i] = max(cnt[i-1], incl)

        # DP for value + traceback
        val = [0] * (n + 1)
        for i in range(1, n + 1):
            incl_v = ws[i-1].value + (val[p[i-1] + 1] if p[i-1] >= 0 else 0)
            val[i] = max(val[i-1], incl_v)

        # Traceback for value solution
        selected = []
        i = n
        while i > 0:
            incl_v = ws[i-1].value + (val[p[i-1] + 1] if p[i-1] >= 0 else 0)
            if val[i] == incl_v:
                selected.append(ws[i-1].window_id)
                i = p[i-1] + 1 if p[i-1] >= 0 else 0
            else:
                i -= 1
        selected.reverse()

        return {"max_count": cnt[n], "max_value": val[n],
                "selected_by_value": selected}

    return _measure(_solve, case.windows)


# ===========================================================================
# MODULE D — Emergency Queue  (Priority Heap Dispatch)
# ===========================================================================

def module_d_dispatch(case: CaseData) -> Measurement:
    """
    Simulate emergency dispatch using a max-priority queue.

    At each tick, all arriving alarms enter a max-heap keyed by priority.
    One alarm is dispatched per tick (highest priority first; ties broken
    by alarm_id). Reports:
      - dispatch_order: list of alarm_ids dispatched in order
      - max_backlog  : peak queue length during simulation
      - avg_wait     : mean wait time (dispatch_tick - arrival_tick)

    Complexity: O(n log n) time.
    """
    def _solve(incidents):
        if not incidents:
            return {"dispatch_order": [], "max_backlog": 0, "avg_wait": 0.0}

        # Group by tick
        by_tick: Dict[int, List] = {}
        for inc in incidents:
            by_tick.setdefault(inc.tick, []).append(inc)

        all_ticks = sorted(by_tick)
        # max-heap via negation
        heap = []   # (-priority, alarm_id, tick)
        dispatch_order = []
        wait_times = []
        max_backlog = 0
        arrival_tick_map = {inc.alarm_id: inc.tick for inc in incidents}

        tick_ptr = 0
        sim_tick = all_ticks[0] if all_ticks else 0
        last_tick = all_ticks[-1] if all_ticks else 0

        while tick_ptr < len(all_ticks) or heap:
            # Enqueue all alarms arriving at current sim_tick
            while tick_ptr < len(all_ticks) and all_ticks[tick_ptr] <= sim_tick:
                for inc in by_tick[all_ticks[tick_ptr]]:
                    heapq.heappush(heap, (-inc.priority, inc.alarm_id, inc.tick))
                tick_ptr += 1

            max_backlog = max(max_backlog, len(heap))

            if heap:
                neg_p, aid, arr = heapq.heappop(heap)
                dispatch_order.append(aid)
                wait_times.append(sim_tick - arr)

            sim_tick += 1

        avg_wait = sum(wait_times) / len(wait_times) if wait_times else 0.0
        return {"dispatch_order": dispatch_order,
                "max_backlog": max_backlog,
                "avg_wait": round(avg_wait, 2)}

    return _measure(_solve, case.incidents)


# ===========================================================================
# MODULE E — Radio Analysis  (KMP + Levenshtein)
# ===========================================================================

def _kmp_count(text: str, pattern: str) -> int:
    """Count overlapping occurrences of pattern in text using KMP."""
    if not pattern or len(pattern) > len(text):
        return 0
    n, m = len(text), len(pattern)
    # Build failure function
    fail = [0] * m
    j = 0
    for i in range(1, m):
        while j > 0 and pattern[i] != pattern[j]:
            j = fail[j - 1]
        if pattern[i] == pattern[j]:
            j += 1
        fail[i] = j

    count = 0
    j = 0
    for i in range(n):
        while j > 0 and text[i] != pattern[j]:
            j = fail[j - 1]
        if text[i] == pattern[j]:
            j += 1
        if j == m:
            count += 1
            j = fail[j - 1]  # allow overlaps
    return count


def _levenshtein(a: str, b: str) -> int:
    """Standard Levenshtein distance (insert/delete/replace)."""
    m, n = len(a), len(b)
    prev = list(range(n + 1))
    for i in range(1, m + 1):
        cur = [i] + [0] * n
        ai = a[i - 1]
        for j in range(1, n + 1):
            cost = 0 if ai == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[n]


def module_e_radio(case: CaseData) -> Measurement:
    """
    Radio log analysis:
      - Recount each pattern using KMP (overlapping)
      - Compute edit distance between report_a and report_b
      - Huffman-style prefix-free code length estimate (entropy × length)
      - Symbol frequency distribution

    Complexity: O(L * sum_of_pattern_lengths) for KMP over log.
    Levenshtein: O(|a| * |b|).
    """
    def _solve(case):
        text = case.radio_text
        L = len(text)

        # Pattern search with KMP
        pattern_results = []
        for pat in sorted(case.radio_patterns, key=lambda p: p.pattern_no):
            cnt = _kmp_count(text, pat.pattern)
            pattern_results.append({
                "pattern_no": pat.pattern_no,
                "pattern": pat.pattern,
                "stored_count": pat.count,
                "computed_count": cnt,
                "match": cnt == pat.count,
            })

        # Edit distance
        ra, rb = case.radio_reports
        edit_dist = _levenshtein(ra, rb)

        # Symbol frequency
        freq: Dict[str, int] = {}
        for ch in text:
            freq[ch] = freq.get(ch, 0) + 1
        distinct_symbols = len(freq)

        # Approximate Huffman code length (entropy lower bound)
        import math
        entropy_bits = 0.0
        for f in freq.values():
            p = f / L if L > 0 else 0
            if p > 0:
                entropy_bits -= p * math.log2(p)
        estimated_bits = int(entropy_bits * L)

        return {
            "log_length": L,
            "pattern_search": pattern_results,
            "edit_distance": edit_dist,
            "stored_edit_bound": case.header.edit_bound,
            "edit_match": edit_dist == case.header.edit_bound,
            "distinct_symbols": distinct_symbols,
            "entropy_bits_per_symbol": round(entropy_bits, 4),
            "estimated_encoded_bits": estimated_bits,
        }

    return _measure(_solve, case)


# ===========================================================================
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
# MODULE H — Safety & Sensor Verification
# ===========================================================================

def module_h_safety_sensors(case: CaseData) -> Measurement:
    """
    H1 — 3-SAT Verification:
      Check whether the planted assignment satisfies all safety rules.

    H2 — Vertex Cover:
      Find a minimum vertex cover of the sensor graph using a
      branch-and-bound algorithm (exact for small instances, greedy
      approximation for large).

    H3 — Subset-Sum / Rations:
      Verify that rations with planted=1 sum to rations_target.
      Then find any subset summing to target using DP (meet-in-middle
      for large n, standard DP for small).

    Complexity: VC branch-and-bound O(2^k * E); Subset-sum O(n * T).
    """
    def _solve(case):
        # H1: SAT verification
        assign = {sa.switch: sa.value for sa in case.safety_planted}
        unsat_rules = []
        for rule in case.safety_rules:
            sat = False
            for lit in (rule.lit_1, rule.lit_2, rule.lit_3):
                sw = abs(lit)
                val = assign.get(sw, 0)
                if (lit > 0 and val == 1) or (lit < 0 and val == 0):
                    sat = True
                    break
            if not sat:
                unsat_rules.append(rule.rule_no)

        # H2: vertex cover
        edges = list(case.sensor_edges)
        n_nodes = case.header.sensor_nodes
        if n_nodes <= 15 or case.header.tier == "S":
            vc_size = _branch_and_bound_vc(edges, n_nodes)
        else:
            # 2-approximation for larger graphs (tiers M, L, X)
            vc_size = _approx_vc(edges)

        # H3: ration subset sum DP
        values = [r.value for r in case.rations]
        target = case.header.rations_target
        found = _subset_sum_dp(values, target)

        # planted sum check
        planted_sum = sum(r.value for r in case.rations if r.planted == 1)

        # H4: TSP on sites (Held-Karp DP for n <= 12, Nearest-Neighbor for larger)
        sites = sorted(case.sites, key=lambda s: s.site_no)
        pts = [(s.x, s.y) for s in sites]
        if len(pts) <= 12:
            tsp_len = _tsp_held_karp(pts)
            tsp_method = "Held-Karp DP"
        else:
            tsp_len = _tsp_nearest_neighbor(pts)
            tsp_method = "Nearest-Neighbor"

        return {
            "safety_satisfied": len(unsat_rules) == 0,
            "unsat_rule_count": len(unsat_rules),
            "sensor_vertex_cover_size": vc_size,
            "planted_cover_size": len(case.sensor_cover),
            "rations_target": target,
            "planted_sum": planted_sum,
            "planted_matches_target": planted_sum == target,
            "subset_sum_feasible": found,
            "tsp_tour_length": tsp_len,
            "tsp_method": tsp_method,
        }

    return _measure(_solve, case)


def _branch_and_bound_vc(edges, n_nodes):
    """Exact minimum vertex cover via branch-and-bound."""
    if not edges:
        return 0
    best = [n_nodes]

    def bb(cover, rem):
        if len(cover) >= best[0]:
            return
        if not rem:
            best[0] = len(cover)
            return
        u, v = rem[0]
        for pick in (u, v):
            nc = cover | {pick}
            nr = [(a, b) for (a, b) in rem if a not in nc and b not in nc]
            bb(nc, nr)

    bb(set(), edges)
    return best[0]


def _approx_vc(edges):
    """2-approximation vertex cover for large graphs."""
    covered = set()
    cover = set()
    for u, v in edges:
        if u not in covered and v not in covered:
            cover.add(u)
            cover.add(v)
            covered.add(u)
            covered.add(v)
    return len(cover)


def _subset_sum_dp(values, target):
    """Return True if any subset of values sums to target."""
    if target <= 0:
        return target == 0
    if not values:
        return False
    # Bitset DP
    reachable = 1  # bit 0 set => sum 0 reachable
    for v in values:
        reachable |= (reachable << v)
        if reachable & (1 << target):
            return True
    return bool(reachable & (1 << target))


def _tsp_held_karp(points: List[Tuple[int, int]]) -> int:
    """Exact shortest closed Manhattan tour from site 0 via Held-Karp DP."""
    n = len(points)
    if n <= 1:
        return 0
    if n == 2:
        return 2 * (abs(points[0][0] - points[1][0]) + abs(points[0][1] - points[1][1]))

    def manh(i: int, j: int) -> int:
        return abs(points[i][0] - points[j][0]) + abs(points[i][1] - points[j][1])

    FULL = 1 << n
    INF = 10**18
    dp = [[INF] * n for _ in range(FULL)]
    dp[1][0] = 0
    for mask in range(1, FULL):
        if not (mask & 1):
            continue
        row = dp[mask]
        for j in range(n):
            cur = row[j]
            if cur >= INF:
                continue
            for nxt in range(1, n):
                if mask & (1 << nxt):
                    continue
                nmask = mask | (1 << nxt)
                cand = cur + manh(j, nxt)
                if cand < dp[nmask][nxt]:
                    dp[nmask][nxt] = cand
    full_mask = FULL - 1
    return min(dp[full_mask][j] + manh(j, 0) for j in range(1, n))


def _tsp_nearest_neighbor(points: List[Tuple[int, int]]) -> int:
    """Nearest-neighbor closed Manhattan tour heuristic from site 0."""
    n = len(points)
    if n <= 1:
        return 0
    visited = [False] * n
    visited[0] = True
    cur = 0
    total = 0
    for _ in range(n - 1):
        cx, cy = points[cur]
        best_j = -1
        best_d = 10**18
        for j in range(n):
            if not visited[j]:
                d = abs(cx - points[j][0]) + abs(cy - points[j][1])
                if d < best_d:
                    best_d = d
                    best_j = j
        total += best_d
        visited[best_j] = True
        cur = best_j
    total += abs(points[cur][0] - points[0][0]) + abs(points[cur][1] - points[0][1])
    return total


# ===========================================================================
# MODULE I — Nearest Sites (Closest Pair D&C) & Checksums (Karatsuba)
# ===========================================================================

def _closest_pair_dc(sites: List[Tuple[int, int, int]]) -> Tuple[int, Optional[int], Optional[int]]:
    """
    Divide-and-conquer closest pair of points in O(n log n).
    Input: list of (site_no, x, y).
    Returns: (min_squared_dist, site_a, site_b).
    """
    n = len(sites)
    if n < 2:
        return (0, None, None)

    px = sorted(sites, key=lambda s: (s[1], s[2]))
    py = sorted(sites, key=lambda s: (s[2], s[1]))

    def dist2(a, b):
        dx = a[1] - b[1]
        dy = a[2] - b[2]
        return dx * dx + dy * dy

    def rec(ax, ay):
        m = len(ax)
        if m <= 3:
            best = (10**18, None, None)
            for i in range(m):
                for j in range(i + 1, m):
                    d2 = dist2(ax[i], ax[j])
                    if d2 < best[0]:
                        best = (d2, ax[i][0], ax[j][0])
            return best

        mid = m // 2
        mid_x = ax[mid][1]
        left_x = ax[:mid]
        right_x = ax[mid:]
        left_ids = {s[0] for s in left_x}
        left_y = [s for s in ay if s[0] in left_ids]
        right_y = [s for s in ay if s[0] not in left_ids]

        best = rec(left_x, left_y)
        right_best = rec(right_x, right_y)
        if right_best[0] < best[0]:
            best = right_best

        d2_best = best[0]
        strip = [s for s in ay if (s[1] - mid_x) ** 2 < d2_best]
        for i in range(len(strip)):
            for j in range(i + 1, min(i + 8, len(strip))):
                if (strip[j][2] - strip[i][2]) ** 2 >= d2_best:
                    break
                d2 = dist2(strip[i], strip[j])
                if d2 < best[0]:
                    best = (d2, strip[i][0], strip[j][0])
                    d2_best = d2
        return best

    return rec(px, py)


def _karatsuba(x: int, y: int) -> int:
    """Multiply two non-negative integers using Karatsuba O(n^1.585)."""
    if x < 10**9 or y < 10**9:
        return x * y
    n = max(len(str(x)), len(str(y)))
    m = n // 2
    base = 10 ** m
    high1, low1 = divmod(x, base)
    high2, low2 = divmod(y, base)
    z0 = _karatsuba(low1, low2)
    z1 = _karatsuba(low1 + high1, low2 + high2)
    z2 = _karatsuba(high1, high2)
    return (z2 * (10 ** (2 * m))) + ((z1 - z2 - z0) * base) + z0


def module_i_sites_checksums(case: CaseData) -> Measurement:
    """
    I1 — Closest pair of relief sites via Divide & Conquer O(n log n).
    I2 — Long checksum product via Karatsuba O(n^1.585) on crate serials.
    """
    def _solve(case):
        pts = [(s.site_no, s.x, s.y) for s in case.sites]
        min_d2, s1, s2 = _closest_pair_dc(pts)

        serials = [str(c.serial) for c in case.crates]
        if len(serials) >= 2:
            mid = len(serials) // 2
            num_a = int("".join(serials[:mid]))
            num_b = int("".join(serials[mid:]))
            prod = _karatsuba(num_a, num_b)
            prod_digits = len(str(prod))
            checksum_mod = prod % (10**9 + 7)
        elif len(serials) == 1:
            prod = int(serials[0])
            prod_digits = len(str(prod))
            checksum_mod = prod % (10**9 + 7)
        else:
            prod_digits = 0
            checksum_mod = 0

        return {
            "closest_sq_dist": min_d2,
            "closest_pair": (s1, s2),
            "checksum_digits": prod_digits,
            "checksum_mod_1e9_7": checksum_mod,
        }

    return _measure(_solve, case)
