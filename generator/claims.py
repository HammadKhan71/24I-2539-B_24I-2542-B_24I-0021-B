"""
Exhaustive-search optima for tier-S cases (the ``claims`` sheet).

These routines compute the *true* optima by brute force / exact DP so the
generator can plant them and the validator can recompute and check them.
Tier S is small by design (an exhaustive search must be possible), so the
exponential methods here are safe for S but would be used only there.

Columns of ``claims`` (Section 3):
  cargo_opt           best crate value within capacity (0/1 knapsack)
  window_count_opt    most compatible windows (touching allowed)
  window_value_opt    best compatible window value
  drum_opt            best total drum price (rod cutting)
  tour_opt            shortest closed tour
  cover_min           fewest nodes touching every sensor edge (vertex cover)
"""

from __future__ import annotations

from itertools import permutations


# --- A: 0/1 knapsack (best crate value within capacity) --------------------

def knapsack_best_value(weights, values, capacity):
    """Exact 0/1 knapsack by DP over capacity."""
    cap = int(capacity)
    dp = [0] * (cap + 1)
    for w, v in zip(weights, values):
        w = int(w)
        if w > cap:
            continue
        for c in range(cap, w - 1, -1):
            cand = dp[c - w] + v
            if cand > dp[c]:
                dp[c] = cand
    return max(dp) if dp else 0


# --- C: interval scheduling (touching compatible) --------------------------

def windows_best_count_and_value(windows):
    """Most compatible windows (count) and best compatible total value.

    Compatible = pairwise non-overlapping, touching allowed (one finishes
    exactly when the next starts).  Weighted interval scheduling by DP.
    """
    if not windows:
        return 0, 0
    ws = sorted(windows, key=lambda w: w["finish"])
    n = len(ws)
    finishes = [w["finish"] for w in ws]

    import bisect

    # p[i] = last index j<i with finish[j] <= start[i]
    p = []
    for i in range(n):
        s = ws[i]["start"]
        j = bisect.bisect_right(finishes, s, 0, i) - 1
        p.append(j)

    # best count
    cnt = [0] * (n + 1)
    val = [0] * (n + 1)
    for i in range(1, n + 1):
        incl_c = 1 + (cnt[p[i - 1] + 1] if p[i - 1] >= 0 else 0)
        incl_v = ws[i - 1]["value"] + (val[p[i - 1] + 1] if p[i - 1] >= 0 else 0)
        # choose by count for cnt array, by value for val array (independent)
        cnt[i] = max(cnt[i - 1], incl_c)
        val[i] = max(val[i - 1], incl_v)
    return cnt[n], val[n]


# --- G: rod cutting (best total drum price) --------------------------------

def rod_cut_best(prices, L):
    """prices[j-1] = price of a piece of length j; cut length L."""
    dp = [0] * (L + 1)
    for length in range(1, L + 1):
        best = 0
        for j in range(1, length + 1):
            best = max(best, prices[j - 1] + dp[length - j])
        dp[length] = best
    return dp[L]


# --- H (tour): shortest closed tour (exact, tier S only) -------------------

def tsp_shortest_manhattan(points):
    """Exact shortest closed Manhattan tour via Held-Karp DP.

    Tier S has <= 9 sites, so 2^9 * 9^2 is tiny.
    """
    n = len(points)
    if n <= 1:
        return 0
    if n == 2:
        return 2 * _manh(points[0], points[1])

    def d(a, b):
        return _manh(points[a], points[b])

    FULL = 1 << n
    INF = float("inf")
    # dp[mask][j]: min cost starting at 0, visiting mask, ending at j
    dp = [[INF] * n for _ in range(FULL)]
    dp[1][0] = 0
    for mask in range(FULL):
        if not (mask & 1):
            continue
        for j in range(n):
            if dp[mask][j] == INF:
                continue
            for nxt in range(n):
                if mask & (1 << nxt):
                    continue
                nmask = mask | (1 << nxt)
                cand = dp[mask][j] + d(j, nxt)
                if cand < dp[nmask][nxt]:
                    dp[nmask][nxt] = cand
    best = INF
    full = FULL - 1
    for j in range(1, n):
        if dp[full][j] < INF:
            best = min(best, dp[full][j] + d(j, 0))
    return int(best)


# --- H (sensors): minimum vertex cover (exact, tier S only) ----------------

def min_vertex_cover(n_nodes, edges):
    """Smallest set of nodes touching every edge (exact, small graphs).

    Uses a branch-and-bound over edges.  Tier S sensor_nodes <= 14 but the
    cover is small; we bound by trying increasing sizes with subset search
    guided by uncovered edges.
    """
    edges = list(edges)
    if not edges:
        return 0

    best = [n_nodes]  # upper bound

    def bb(cover_set, remaining_edges):
        if len(cover_set) >= best[0]:
            return
        if not remaining_edges:
            best[0] = len(cover_set)
            return
        # pick an uncovered edge; one of its endpoints must be in the cover
        u, v = remaining_edges[0]
        for pick in (u, v):
            new_cover = cover_set | {pick}
            new_rem = [e for e in remaining_edges
                       if e[0] not in new_cover and e[1] not in new_cover]
            bb(new_cover, new_rem)

    bb(set(), edges)
    return best[0]


def _manh(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])
