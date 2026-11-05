"""
Independent recomputation routines for the validator.

These deliberately do NOT import the generator.  The validator must recompute
everything from the cell values and compare against the stored fields
(Section 4: "Your validator must recompute everything and not trust the
fields").
"""

from __future__ import annotations

import bisect
import heapq
from collections import deque


# ---------------------------------------------------------------------------
# Graph utilities
# ---------------------------------------------------------------------------

def connected(V, edges):
    if V <= 1:
        return True
    adj = [[] for _ in range(V)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    seen = [False] * V
    seen[0] = True
    stack = [0]
    cnt = 1
    while stack:
        x = stack.pop()
        for y in adj[x]:
            if not seen[y]:
                seen[y] = True
                cnt += 1
                stack.append(y)
    return cnt == V


def reachable(V, edges, src=0):
    adj = [[] for _ in range(V)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    seen = {src}
    stack = [src]
    while stack:
        x = stack.pop()
        for y in adj[x]:
            if y not in seen:
                seen.add(y)
                stack.append(y)
    return seen


def bfs_hops(V, edges, src=0):
    adj = [[] for _ in range(V)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    dist = [float("inf")] * V
    dist[src] = 0
    q = deque([src])
    while q:
        x = q.popleft()
        for y in adj[x]:
            if dist[y] == float("inf"):
                dist[y] = dist[x] + 1
                q.append(y)
    return dist


def dijkstra_cost(V, edges_w, penalty, src=0):
    adj = [[] for _ in range(V)]
    for u, v, m in edges_w:
        adj[u].append((v, m))
        adj[v].append((u, m))
    dist = [float("inf")] * V
    dist[src] = 0
    pq = [(0, src)]
    while pq:
        d, x = heapq.heappop(pq)
        if d > dist[x]:
            continue
        for y, m in adj[x]:
            nd = d + m + penalty[y]
            if nd < dist[y]:
                dist[y] = nd
                heapq.heappush(pq, (nd, y))
    return dist


def max_finite_hop(dist):
    fin = [d for d in dist if d != float("inf")]
    return max(fin) if fin else 0


def min_cost_with_hops(V, edges_w, penalty, src, dst, target_hops):
    adj = [[] for _ in range(V)]
    for u, v, m in edges_w:
        adj[u].append((v, m))
        adj[v].append((u, m))
    INF = float("inf")
    dp = [[INF] * V for _ in range(target_hops + 1)]
    dp[0][src] = 0
    for h in range(target_hops):
        row = dp[h]
        nxt = dp[h + 1]
        for x in range(V):
            if row[x] == INF:
                continue
            base = row[x]
            for (y, m) in adj[x]:
                c = base + m + penalty[y]
                if c < nxt[y]:
                    nxt[y] = c
    best = dp[target_hops][dst]
    return None if best == INF else best


# ---------------------------------------------------------------------------
# Strings
# ---------------------------------------------------------------------------

def count_overlap(text, pat):
    if not pat:
        return 0
    cnt = 0
    start = 0
    while True:
        idx = text.find(pat, start)
        if idx == -1:
            break
        cnt += 1
        start = idx + 1
    return cnt


def edit_distance(a, b):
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


# ---------------------------------------------------------------------------
# Exhaustive optima (claims) — tier S only, small instances
# ---------------------------------------------------------------------------

def knapsack_best(weights, values, capacity):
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


def windows_opt(windows):
    """Return (best_count, best_value). touching allowed."""
    if not windows:
        return 0, 0
    ws = sorted(windows, key=lambda w: w["finish"])
    n = len(ws)
    finishes = [w["finish"] for w in ws]
    p = []
    for i in range(n):
        s = ws[i]["start"]
        j = bisect.bisect_right(finishes, s, 0, i) - 1
        p.append(j)
    cnt = [0] * (n + 1)
    val = [0] * (n + 1)
    for i in range(1, n + 1):
        incl_c = 1 + (cnt[p[i - 1] + 1] if p[i - 1] >= 0 else 0)
        incl_v = ws[i - 1]["value"] + (val[p[i - 1] + 1] if p[i - 1] >= 0 else 0)
        cnt[i] = max(cnt[i - 1], incl_c)
        val[i] = max(val[i - 1], incl_v)
    return cnt[n], val[n]


def rod_cut_best(prices, L):
    dp = [0] * (L + 1)
    for length in range(1, L + 1):
        best = 0
        for j in range(1, length + 1):
            best = max(best, prices[j - 1] + dp[length - j])
        dp[length] = best
    return dp[L]


def tsp_manhattan(points):
    n = len(points)
    if n <= 1:
        return 0

    def manh(a, b):
        return abs(points[a][0] - points[b][0]) + abs(points[a][1] - points[b][1])

    if n == 2:
        return 2 * manh(0, 1)
    FULL = 1 << n
    INF = float("inf")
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
                cand = dp[mask][j] + manh(j, nxt)
                if cand < dp[nmask][nxt]:
                    dp[nmask][nxt] = cand
    best = INF
    full = FULL - 1
    for j in range(1, n):
        if dp[full][j] < INF:
            best = min(best, dp[full][j] + manh(j, 0))
    return int(best)


def min_vertex_cover(edges):
    edges = list(edges)
    if not edges:
        return 0
    best = [len({x for e in edges for x in e}) + 1]

    def bb(cover, rem):
        if len(cover) >= best[0]:
            return
        if not rem:
            best[0] = len(cover)
            return
        u, v = rem[0]
        for pick in (u, v):
            nc = cover | {pick}
            nr = [e for e in rem if e[0] not in nc and e[1] not in nc]
            bb(nc, nr)

    bb(set(), edges)
    return best[0]


# ---------------------------------------------------------------------------
# Greedy helpers for the variety rules
# ---------------------------------------------------------------------------

def greedy_ratio_value(crates, cap):
    order = sorted(crates, key=lambda c: c["value"] / c["weight"], reverse=True)
    rem, total = cap, 0
    for c in order:
        if c["weight"] <= rem:
            rem -= c["weight"]
            total += c["value"]
    return total


def nn_tour_length(points):
    """Closed Manhattan length of the nearest-neighbour tour from site 0."""
    n = len(points)
    if n <= 1:
        return 0

    def manh(a, b):
        return abs(points[a][0] - points[b][0]) + abs(points[a][1] - points[b][1])

    unvisited = set(range(1, n))
    cur = 0
    order = [0]
    while unvisited:
        nxt = min(unvisited, key=lambda j: manh(cur, j))
        order.append(nxt)
        unvisited.discard(nxt)
        cur = nxt
    total = 0
    for i in range(n):
        total += manh(order[i], order[(i + 1) % n])
    return total
