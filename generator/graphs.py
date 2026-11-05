"""
Graph helpers used by the generator (and mirrored by the validator).

The relief network is an undirected connected graph on locations 0..V-1.
Location 0 is always the HQ.  Edges carry ``minutes`` and ``cable`` weights;
the *cost* of stepping u->v is ``minutes + penalty(v)`` (Section 3, roads).
"""

from __future__ import annotations

import heapq
from collections import deque


def is_connected(v_count: int, edges: list[tuple[int, int]]) -> bool:
    """True if the undirected graph on ``v_count`` nodes is connected."""
    if v_count <= 1:
        return True
    adj = [[] for _ in range(v_count)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    seen = [False] * v_count
    seen[0] = True
    stack = [0]
    count = 1
    while stack:
        x = stack.pop()
        for y in adj[x]:
            if not seen[y]:
                seen[y] = True
                count += 1
                stack.append(y)
    return count == v_count


def reachable_from(v_count: int, edges: list[tuple[int, int]], src: int = 0):
    """Return the set of nodes reachable from ``src`` using ``edges``."""
    adj = [[] for _ in range(v_count)]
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


def bfs_hops(v_count: int, edges: list[tuple[int, int]], src: int = 0):
    """Return a list of fewest-roads (hop) distances from ``src``.

    Unreachable nodes get ``float('inf')``.
    """
    adj = [[] for _ in range(v_count)]
    for u, v in edges:
        adj[u].append(v)
        adj[v].append(u)
    dist = [float("inf")] * v_count
    dist[src] = 0
    q = deque([src])
    while q:
        x = q.popleft()
        for y in adj[x]:
            if dist[y] == float("inf"):
                dist[y] = dist[x] + 1
                q.append(y)
    return dist


def dijkstra_cost(v_count, edges_with_w, penalty, src=0):
    """Shortest *cost* from ``src`` to every node.

    ``edges_with_w`` is a list of (u, v, minutes).  The cost of traversing an
    edge into node ``w`` is ``minutes + penalty[w]``.  Returns a distance list.
    """
    adj = [[] for _ in range(v_count)]
    for u, v, minutes in edges_with_w:
        adj[u].append((v, minutes))
        adj[v].append((u, minutes))
    dist = [float("inf")] * v_count
    dist[src] = 0
    pq = [(0, src)]
    while pq:
        d, x = heapq.heappop(pq)
        if d > dist[x]:
            continue
        for y, minutes in adj[x]:
            nd = d + minutes + penalty[y]
            if nd < dist[y]:
                dist[y] = nd
                heapq.heappush(pq, (nd, y))
    return dist


def random_spanning_tree(v_count, rng):
    """Return V-1 tree edges (u<v) connecting all nodes, as a random tree."""
    nodes = list(range(v_count))
    rng.shuffle(nodes)
    edges = []
    connected = [nodes[0]]
    for i in range(1, v_count):
        a = nodes[i]
        b = connected[rng.randrange(len(connected))]
        edges.append((min(a, b), max(a, b)))
        connected.append(a)
    return edges
