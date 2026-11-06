"""
The four trap cases (46..49), tier X.  Each takes the story of a case study
with its signature rules waived, but adds a hostile-but-valid requirement
(Section 2):

  46 Dock-order trap        (study 5): 1500..3000 crates, the list in
       crate_id order is monotone (non-decreasing or non-increasing) in at
       least 3 of the 5 fields value, weight, expiry, serial, value/kg.
  47 Best-looking-crate trap (study 6): 12..60 crates, greedy by value/kg
       reaches at most 60% of the optimal knapsack value.
  48 Shortest-looks-cheapest (study 1): 1500..3000 locations, longest
       shortest-hop distance >= 500; for >=1 target every fewest-roads route
       costs >= 1.5x a cheapest route.
  49 Near-miss trap         (study 2): 50000..100000 log symbols, >=90% a
       repetition of one block of <=8 symbols; for >=4 patterns the first
       (len-1) symbols match the log at >= half of all start positions.

These builders return the *specific* sheets they override; the driver fills
the remaining sheets with ordinary (tier-X == tier-L) content.
"""

from __future__ import annotations

from . import config as C
from . import claims as CL


# ===========================================================================
# Trap 46 — Dock-order trap (crates monotone in >= 3 of 5 fields)
# ===========================================================================

def trap46_crates(gs, k, rng):
    n = rng.randint(1500, 3000)
    # Build crates sorted so that value, weight and expiry are all
    # non-decreasing in crate_id order (3 of 5 fields monotone).
    weights = sorted(rng.randint(1, 20) for _ in range(n))
    values = sorted(rng.randint(10, 100) for _ in range(n))
    expiries = sorted(rng.randint(0, 999) for _ in range(n))
    serials = _distinct_serials(n, rng)  # order arbitrary
    rows = []
    crates = []
    for i in range(n):
        cat = rng.choice([0, 1, 2, 3, 4])
        rows.append([C.case_id(gs, k), i + 1, cat, weights[i], values[i],
                     expiries[i], serials[i]])
        crates.append({"crate_id": i + 1, "cat": cat, "weight": weights[i],
                       "value": values[i], "expiry": expiries[i],
                       "serial": serials[i]})
    return rows, crates


# ===========================================================================
# Trap 47 — Best-looking-crate trap (greedy value/kg <= 60% of optimum)
# ===========================================================================

def trap47_crates(gs, k, rng):
    """Classic fractional-greedy failure (value/kg greedy <= 60% of optimum).

    Construction (provable):
      capacity W (even).
      - ONE decoy crate: weight 1, value V_hi with a very high ratio V_hi/1.
        Greedy (decreasing value/kg, skip-if-no-fit) takes it first.
      - TWO 'bulk' crates each of weight W, value V_bulk, ratio V_bulk/W < V_hi.
        Only one bulk crate fits at a time.  value cap at 100 per crate.
      The greedy, after taking the decoy (uses 1 of W capacity), can then take
      ONE bulk crate (weight W > W-1 remaining) -> it will NOT fit, so greedy
      ends with just the decoy plus small filler.  The optimum takes one bulk
      crate alone (value V_bulk) which is far larger than the decoy value.

    We tune numbers so greedy_total <= 0.60 * optimum, verify, and keep.
    Returns (rows, crates, capacity, opt).
    """
    for _ in range(6000):
        # All weights within the global 1..20 range and capacity within
        # 10%..70% of the total crate weight (the trap waives only the
        # SIGNATURE rules, not the column/`cases` rules).
        #
        # Construction:
        #   capacity W (even).  A high-ratio "decoy" of weight W/2+1 that the
        #   greedy takes first and that then blocks any second item; versus
        #   several "good" crates of weight W/2 whose pair exactly fills W for
        #   a much larger total value.  Greedy keeps the single decoy (plus
        #   nothing that still fits) and reaches <= 60% of the two-good-crate
        #   optimum.
        W = rng.choice([16, 18, 20])
        half = W // 2
        decoy_w = half + 1                 # > W/2, so only one more W/2 fits...
        # ...and after the decoy, remaining W-decoy_w = half-1 < half: no good
        # crate fits beside it.
        decoy_v = rng.randint(28, 36)
        good_w = half
        # good ratio must be strictly LOWER than decoy ratio so greedy prefers
        # the decoy first.
        max_good_v = int(decoy_v / decoy_w * good_w)   # ratio boundary
        good_v = max_good_v - 1
        if good_v < 10:
            continue

        # choose n so capacity stays within 10%..70% of total weight.
        n = rng.randint(12, 19)
        crates = [{"weight": decoy_w, "value": decoy_v}]
        while len(crates) < n:
            crates.append({"weight": good_w, "value": good_v})

        total_w = sum(c["weight"] for c in crates)
        frac = W / total_w
        if not (0.10 <= frac <= 0.70):
            continue

        rng.shuffle(crates)
        greedy_v = _greedy_ratio_value(crates, W)
        opt_v = CL.knapsack_best_value(
            [c["weight"] for c in crates],
            [c["value"] for c in crates], W)
        if opt_v > 0 and greedy_v <= 0.60 * opt_v:
            rows = []
            full = []
            serials = _distinct_serials(len(crates), rng)
            for i, c in enumerate(crates):
                cat = rng.choice([0, 1, 2, 3, 4])
                expiry = rng.randint(0, 999)
                rows.append([C.case_id(gs, k), i + 1, cat, c["weight"],
                             c["value"], expiry, serials[i]])
                full.append({"crate_id": i + 1, "cat": cat,
                             "weight": c["weight"], "value": c["value"],
                             "expiry": expiry, "serial": serials[i]})
            return rows, full, W, opt_v
    raise RuntimeError("trap47: failed to construct a hostile instance")


def _greedy_ratio_value(crates, cap):
    order = sorted(crates, key=lambda c: c["value"] / c["weight"], reverse=True)
    rem = cap
    total = 0
    for c in order:
        if c["weight"] <= rem:
            rem -= c["weight"]
            total += c["value"]
    return total


# ===========================================================================
# Trap 48 — Shortest-looks-cheapest (fewest-roads route >= 1.5x cheapest)
# ===========================================================================

def trap48_network(gs, k, rng):
    """Build a graph where for a target the min-hop route is much costlier
    than the cheapest-cost route, plus a long shortest-hop diameter >= 500.

    Construction:
      - A short 'expensive' direct-ish path of few hops but big minutes/penalty.
      - A long 'cheap' path of many hops but tiny minutes and zero penalty.
      - A long backbone chain to force hop-diameter >= 500.
    Returns the network dict in the same shape as builders.build_network.
    """
    V = rng.randint(1500, 3000)

    edges = []
    minutes = {}
    penalty = [0] * V
    types = ["J"] * V
    types[0] = "D"

    # --- cheap long chain backbone 0 -> 1 -> 2 -> ... -> B --------------
    B = 600  # ensures hop diameter >= 500
    for i in range(B):
        a, b = i, i + 1
        edges.append((a, b))
        minutes[(a, b)] = 1       # cheap minutes
        penalty[b] = 0

    # target reachable cheaply via the long chain
    target = B  # node B, hop distance B (>=500), cheap total cost ~ B
    types[target] = "S"

    # --- expensive few-hop shortcut from 0 to target -------------------
    # a 2-hop shortcut through a single relay with huge weight
    relay = B + 1
    types[relay] = "J"
    edges.append((0, relay))
    minutes[(0, relay)] = 60
    penalty[relay] = 6
    edges.append((relay, target))
    minutes[(min(relay, target), max(relay, target))] = 60
    penalty[target] = 6
    # fewest-roads route to target = 2 hops (0-relay-target); cost ~ 60+6+60+6
    # cheapest route = long chain cost ~ B*(1) + small penalties -> but chain
    # is B hops and 1 minute each => cost ~ B which is 600 > 132. That breaks
    # the trap. Fix: make chain minutes tiny fractions? minutes are integers>=1
    # Instead: make the SHORTCUT the min-hop AND expensive, and provide a
    # DIFFERENT cheap route with MORE hops but lower cost per the rule.
    # We rebuild cost relations below with a dedicated cheap medium path.

    # Reset: use a cleaner three-structure design.
    return _trap48_clean(gs, k, rng)


def _trap48_clean(gs, k, rng):
    V = rng.randint(1500, 3000)
    edges = []
    minutes = {}
    penalty = [0] * V
    types = ["J"] * V
    types[0] = "D"

    # Backbone chain to guarantee hop-diameter >= 500 (cheap minutes).
    B = 520
    for i in range(B):
        edges.append((i, i + 1))
        minutes[(i, i + 1)] = 1
    far_node = B
    types[far_node] = "H"  # a hospital far away (diameter guarantee)

    # Target gadget: node T.
    T = B + 1
    types[T] = "S"
    # Expensive 1-hop edge 0 -> T  (fewest roads = 1 hop, but very costly).
    edges.append((0, T))
    minutes[(0, T)] = 60
    penalty[T] = 6                      # arrival penalty counts
    # cost of 1-hop route = minutes(0,T) + penalty[T] = 66

    # Cheap multi-hop detour 0 -> r1 -> r2 -> ... -> T  (more hops, cost ~ small)
    prev = 0
    relays = [B + 2 + i for i in range(3)]
    for r in relays:
        edges.append((min(prev, r), max(prev, r)))
        minutes[(min(prev, r), max(prev, r))] = 1
        penalty[r] = 0
        prev = r
    edges.append((min(prev, T), max(prev, T)))
    minutes[(min(prev, T), max(prev, T))] = 1
    # cheap route cost = (len(relays)+1)*1 + penalties(0) + penalty[T]=6
    #                  = 4 + 6 = 10  (fewest-roads=1-hop costs 66 >= 1.5*10)

    # Wire remaining nodes (B+2+len(relays) .. V-1) as a cheap tail chain so
    # the graph is connected and every node exists.
    used = {0, T, far_node} | set(relays) | set(range(B + 1))
    last = relays[-1]
    for node in range(V):
        if node in used:
            continue
        edges.append((min(last, node), max(last, node)))
        minutes[(min(last, node), max(last, node))] = 1
        penalty[node] = 0
        used.add(node)
        last = node

    # at least one S and one H present (T is S, far_node is H). add a couple
    types[far_node] = "H"

    # three distinct targets: T plus two more shelters/hospitals
    extra_targets = [far_node]
    # pick a relay-ish node to be a shelter target
    cand = relays[0]
    types[cand] = "S"
    extra_targets.append(cand)
    targets = sorted({T, extra_targets[0], extra_targets[1]})
    while len(targets) < 3:
        for nn in range(1, V):
            if nn not in targets and types[nn] in ("S", "H"):
                targets.append(nn)
                break
        else:
            types[1] = "S"
            targets.append(1)
        targets = sorted(set(targets))

    # Normalise edges: dedupe, u<v, build rows with cable weights.
    edge_set = set()
    for (a, b) in edges:
        edge_set.add((min(a, b), max(a, b)))
    edges_sorted = sorted(edge_set)

    road_rows = []
    edges_w = []
    for rno, (u, v) in enumerate(edges_sorted):
        m = minutes.get((u, v), 1)
        cable = rng.randint(1, 100)
        road_rows.append([C.case_id(gs, k), rno, u, v, m, cable])
        edges_w.append((u, v, m))

    loc_rows = [[C.case_id(gs, k), i, types[i], penalty[i]] for i in range(V)]

    # waves: 2..5 disjoint closures that do NOT disconnect targets.
    E = len(edges_sorted)
    max_per = max(1, E // 4)
    # close backbone-interior roads only (keep the target gadget intact).
    safe_roads = [rno for rno, (u, v) in enumerate(edges_sorted)
                  if 5 <= u and v <= B - 1]
    rng.shuffle(safe_roads)
    nw = min(rng.randint(2, 5), max(2, len(safe_roads)))
    wave_rows = []
    closed = set()
    pos = 0
    for w in range(nw):
        remaining_waves = nw - w
        avail = len(safe_roads) - pos
        if avail <= 0:
            break
        # leave at least one road for each still-to-come wave
        hi = max(1, min(max_per, avail - (remaining_waves - 1)))
        take = rng.randint(1, hi)
        for r in safe_roads[pos:pos + take]:
            wave_rows.append([C.case_id(gs, k), w, r])
            closed.add(r)
        pos += take

    return {
        "loc_rows": loc_rows, "road_rows": road_rows, "wave_rows": wave_rows,
        "V": V, "E": E, "edges": edges_sorted, "edges_w": edges_w,
        "penalty": penalty, "types": types, "targets": targets,
        "closed_roads": closed, "trap_target": T,
    }


# ===========================================================================
# Trap 49 — Near-miss trap (repetitive log, KMP-style near matches)
# ===========================================================================

def trap49_radio(gs, k, rng):
    """Highly repetitive log plus patterns whose (len-1)-prefix matches at
    >= half of all start positions.

    We build the log as a near-pure repetition of one block of <= 8 symbols,
    then craft patterns of the required lengths that share the block's prefix
    so their (len-1) prefix occurs extremely often.
    Returns a dict overriding log/patterns/reports and edit_bound.
    """
    L = rng.randint(50_000, 100_000)
    # Use a single dominant symbol as the repeated block (length 1 <= 8).
    # A near-pure run of one symbol makes every (len-1) all-X prefix match at
    # essentially every start position (>= half), the near-miss property.
    dom = rng.choice([c for c in C.ALPHABET if c not in ("Y", "Z")])
    rare = "Y"            # a symbol kept almost entirely out of the log
    block = dom

    text = dom * L
    # add a tiny amount of noise (< 10%) so it is a genuine near-repetition,
    # keeping >= 90% as the pure repeated block.
    noise = rng.randint(0, int(L * 0.05))
    noise_syms = [c for c in C.ALPHABET if c not in (dom, rare)]
    chars = list(text)
    for _ in range(noise):
        chars[rng.randrange(L)] = rng.choice(noise_syms)
    text = "".join(chars)

    # Patterns of required lengths 2,4,8,12,20,40.
    #   - Five are pure runs of `dom`: the FULL pattern occurs (count high)
    #     and the (len-1) prefix (all `dom`) matches at >= half of positions.
    #   - One pattern ends in the rare symbol so the FULL pattern is ABSENT
    #     (count 0) -> satisfies "at least one pattern does not occur" -- yet
    #     its (len-1) all-`dom` prefix still matches >= half of positions, so
    #     it still counts toward the >=4 near-match patterns.
    absent_idx = rng.randrange(6)
    pat_rows = []
    patterns = []
    for pno, plen in enumerate(C.PATTERN_LENGTHS):
        if pno == absent_idx:
            pat = dom * (plen - 1) + rare     # full pattern absent from log
        else:
            pat = dom * plen                  # pure run, present
        cnt = _count_overlap(text, pat)
        pat_rows.append([C.case_id(gs, k), pno, pat, cnt])
        patterns.append({"pattern_no": pno, "pattern": pat, "count": cnt})

    # reports + exact edit distance (short, tier-L range)
    lo, hi = C.rrange("report_len", "L")
    la = rng.randint(lo, min(hi, 400))
    report_a = "".join(rng.choice(C.ALPHABET) for _ in range(la))
    report_b = _light_mutate(report_a, rng)
    edit_bound = _edit_distance(report_a, report_b)

    log_rows = []
    part = 1
    for start in range(0, len(text), C.MAX_CELL):
        log_rows.append([C.case_id(gs, k), part, text[start:start + C.MAX_CELL]])
        part += 1

    return {
        "log_rows": log_rows, "pattern_rows": pat_rows,
        "report_rows": [[C.case_id(gs, k), report_a, report_b]],
        "text": text, "patterns": patterns, "report_a": report_a,
        "report_b": report_b, "edit_bound": edit_bound, "block": block,
    }


def _random_block(rng):
    blen = rng.randint(4, 8)
    # avoid a block that is itself a repetition (keeps it a genuine block)
    return "".join(rng.choice(C.ALPHABET) for _ in range(blen))


def _prefix_pattern(block, plen):
    """A pattern of length plen built by repeating the block (so its prefix is
    ubiquitous in the repetitive log)."""
    reps = (plen // len(block)) + 1
    return (block * reps)[:plen]


def _count_overlap(text, pat):
    cnt = 0
    start = 0
    while True:
        idx = text.find(pat, start)
        if idx == -1:
            break
        cnt += 1
        start = idx + 1
    return cnt


def _light_mutate(s, rng):
    chars = list(s)
    for _ in range(max(1, len(s) // 6)):
        i = rng.randrange(len(chars))
        chars[i] = rng.choice(C.ALPHABET)
    return "".join(chars)


def _edit_distance(a, b):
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


def _distinct_serials(n, rng):
    seen = set()
    out = []
    while len(out) < n:
        s = rng.randint(10_000_000, 99_999_999)
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out
