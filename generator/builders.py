"""
Per-module builders for one LIFELINE case.

Each public ``build_*`` function returns the rows for one or more sheets plus
any derived quantities (planted optima, targets, ...) that later sheets or the
``cases``/``claims`` rows need.  Everything is deterministic given the case's
RNG streams.

The guiding principle (Section 4): planted objects are *correct by
construction*.  We never "hope" a signature rule holds; we build the data so
that it must.
"""

from __future__ import annotations

from . import config as C
from . import graphs as G
from .rng import make_rng


# ===========================================================================
# CRATES  (Module A input; cat mix drives several signature rules)
# ===========================================================================

def build_crates(gs, k, tier, scenario, rng):
    """Return (crate_rows, crates) where crates is a list of dicts.

    cat: 0 Food, 1 Water, 2 Medicine, 3 Tool, 4 Rare.
    weight 1..20, value 10..100, expiry 0..999, serial distinct 8-digit.

    Category mix is steered to satisfy the per-study signature rules:
      study 1: cat 0+1 >= 55%
      study 2: cat 2+3 >= 45%
      study 4: cat 4 >= 10%
      study 6: cat 2+1 >= 55% and >= half expire by hour 300
    """
    lo, hi = C.rrange("crates", tier)
    n = rng.randint(lo, hi)

    # Decide a categorical distribution per scenario.
    cats = _draw_categories(n, scenario, rng)

    # Distinct 8-digit serials.
    serials = _distinct_serials(n, rng)

    crates = []
    outbreak = (scenario == 6)
    for i in range(n):
        cat = cats[i]
        weight = rng.randint(1, 20)
        value = rng.randint(10, 100)
        if outbreak and i < (n // 2):
            # at least half expire by hour 300
            expiry = rng.randint(0, 300)
        else:
            expiry = rng.randint(0, 999)
        crates.append({
            "crate_id": i + 1,
            "cat": cat,
            "weight": weight,
            "value": value,
            "expiry": expiry,
            "serial": serials[i],
        })

    rows = [[C.case_id(gs, k), c["crate_id"], c["cat"], c["weight"],
             c["value"], c["expiry"], c["serial"]] for c in crates]
    return rows, crates


def _draw_categories(n, scenario, rng):
    """Assign each crate a category so the scenario's crate-mix rule holds."""
    cats = [0] * n

    def fill_fraction(target_cats, frac, pool):
        """Force at least ceil(frac*n) crates into ``target_cats`` using pool."""
        need = -(-int(frac * n * 100) // 100)  # ceil(frac*n) via *100 trick
        need = max(need, (int(frac * n) + (1 if frac * n % 1 else 0)))
        idx = [i for i in pool]
        rng.shuffle(idx)
        chosen = idx[:need]
        for j, i in enumerate(chosen):
            cats[i] = target_cats[j % len(target_cats)]
        return set(chosen)

    all_idx = list(range(n))
    if scenario == 1:            # food+water >= 55%
        used = fill_fraction([0, 1], 0.58, all_idx)
    elif scenario == 2:          # medicine+tool >= 45%
        used = fill_fraction([2, 3], 0.50, all_idx)
    elif scenario == 4:          # rare cat 4 >= 10%
        used = fill_fraction([4], 0.14, all_idx)
    elif scenario == 6:          # medicine+water >= 55%
        used = fill_fraction([2, 1], 0.58, all_idx)
    else:
        used = set()

    # Fill the remainder with a spread of categories.
    for i in all_idx:
        if i not in used:
            cats[i] = rng.choice([0, 1, 2, 3, 4])
    return cats


def _distinct_serials(n, rng):
    seen = set()
    out = []
    while len(out) < n:
        s = rng.randint(10_000_000, 99_999_999)
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


# ===========================================================================
# LOCATIONS + ROADS + WAVES  (Module B/F input; network signature rules)
# ===========================================================================

def build_network(gs, k, tier, scenario, rng):
    """Build locations, roads and waves honouring the per-study network rules.

    Returns a dict with keys:
      loc_rows, road_rows, wave_rows,
      V, edges (list of (u,v)), edges_w (list of (u,v,minutes)),
      penalty (list), types (list), targets (list of 3 loc_ids),
      closed_roads (set of road_no).
    """
    lo, hi = C.rrange("locations", tier)
    V = rng.randint(lo, hi)
    if V < 6:
        V = 6

    # --- target average degree per scenario ------------------------------
    # avg degree = 2E/V  ->  E = round(avg*V/2)
    if scenario == 1:
        avg = rng.uniform(2.3, 3.1)
    elif scenario == 2:
        avg = rng.uniform(2.05, 2.55)
    elif scenario == 3:
        avg = rng.uniform(2.4, 3.0)
    elif scenario == 4:
        avg = rng.uniform(3.6, 4.2)
    elif scenario == 5:
        avg = rng.uniform(2.05, 2.35)      # <= 2.4
    else:  # 6
        avg = rng.uniform(2.3, 2.9)

    E_target = max(V - 1, round(avg * V / 2))
    E_max = 3 * V
    E_target = min(E_target, E_max)

    # --- base spanning tree then add edges -------------------------------
    cap_deg = 4 if scenario == 5 else None  # study 5: no loc with >4 roads

    chain = None
    if scenario == 5:
        edges, chain = _landslide_backbone(V, rng)
    else:
        edges = G.random_spanning_tree(V, rng)

    edge_set = set(edges)
    deg = [0] * V
    for u, v in edges:
        deg[u] += 1
        deg[v] += 1

    leaf_node = None
    if scenario == 5:
        # The far endpoint of the corridor is a degree-1 LEAF; make it a
        # relief target that a single closure can cut off from the HQ.  We
        # never attach a chord to it, so closing its one road isolates it
        # regardless of any other closures.
        leaf_node = chain[-1]
        # Add extra roads ONLY as very short chords (path-order distance 2),
        # never touching the leaf.  Such chords shorten the HQ-to-far distance
        # by at most a small constant, so the farthest location stays
        # >= floor(V/4) roads away while degrees stay <= 4.
        candidates = []
        for i in range(len(chain) - 2):
            a, b = chain[i], chain[i + 2]
            if leaf_node in (a, b):
                continue
            candidates.append((min(a, b), max(a, b)))
        rng.shuffle(candidates)
        for (a, b) in candidates:
            if len(edges) >= E_target:
                break
            if (a, b) in edge_set:
                continue
            if deg[a] >= cap_deg or deg[b] >= cap_deg:
                continue
            edge_set.add((a, b))
            edges.append((a, b))
            deg[a] += 1
            deg[b] += 1
    else:
        attempts = 0
        while len(edges) < E_target and attempts < 50 * E_target + 500:
            attempts += 1
            u = rng.randrange(V)
            v = rng.randrange(V)
            if u == v:
                continue
            a, b = (u, v) if u < v else (v, u)
            if (a, b) in edge_set:
                continue
            if cap_deg is not None and (deg[a] >= cap_deg or deg[b] >= cap_deg):
                continue
            edge_set.add((a, b))
            edges.append((a, b))
            deg[a] += 1
            deg[b] += 1

    # --- penalties & types ----------------------------------------------
    penalty = _assign_penalties(V, scenario, rng)
    types = _assign_types(V, scenario, rng)
    if leaf_node is not None:
        types[leaf_node] = "S"   # the isolatable corridor target
        # ensure a hospital still exists after the override
        if "H" not in types:
            for i in range(1, V):
                if i != leaf_node and types[i] == "S":
                    types[i] = "H"
                    break
            else:
                for i in range(1, V):
                    if i != leaf_node and types[i] == "J":
                        types[i] = "H"
                        break

    # road weights
    edges_w = []
    road_rows = []
    road_no = 0
    # roads sorted by (u, v) then numbered
    edges_sorted = sorted(edges)
    for (u, v) in edges_sorted:
        minutes = rng.randint(1, 60)
        cable = rng.randint(1, 100)
        edges_w.append((u, v, minutes))
        road_rows.append([C.case_id(gs, k), road_no, u, v, minutes, cable])
        road_no += 1

    E = len(edges_sorted)

    # --- choose 3 distinct targets (shelters/hospitals, not HQ) ----------
    targets = _choose_targets(V, types, rng, force_include=leaf_node)

    # --- waves (closures) ------------------------------------------------
    wave_rows, closed_roads = _build_waves(
        gs, k, scenario, E, edges_sorted, V, targets, rng,
        leaf_node=leaf_node)

    loc_rows = [[C.case_id(gs, k), i, types[i], penalty[i]] for i in range(V)]

    return {
        "loc_rows": loc_rows,
        "road_rows": road_rows,
        "wave_rows": wave_rows,
        "V": V,
        "E": E,
        "edges": edges_sorted,
        "edges_w": edges_w,
        "penalty": penalty,
        "types": types,
        "targets": targets,
        "closed_roads": closed_roads,
    }


def _landslide_backbone(V, rng):
    """Study 5: a long corridor (path) with HQ (node 0) at one end, so the
    farthest node sits V-1 hops away and all degrees stay <= 2 on the path.

    Returns (edges, chain) where ``chain`` is the node order along the path
    (chain[0] == 0 is the HQ).
    """
    order = list(range(1, V))
    rng.shuffle(order)
    chain = [0] + order          # HQ at one end of the corridor
    edges = []
    for i in range(len(chain) - 1):
        a, b = chain[i], chain[i + 1]
        edges.append((min(a, b), max(a, b)))
    return edges, chain


def _assign_penalties(V, scenario, rng):
    choices = [0, 1, 2, 4, 6]
    pen = [rng.choice(choices) for _ in range(V)]
    pen[0] = 0  # HQ penalty 0
    if scenario == 1:
        # at least 40% of locations have penalty >= 2
        need = -(-(4 * V) // 10)  # ceil(0.4V)
        high = [i for i in range(V) if pen[i] >= 2]
        idx = [i for i in range(1, V)]
        rng.shuffle(idx)
        p = 0
        while len([i for i in range(V) if pen[i] >= 2]) < need and p < len(idx):
            pen[idx[p]] = rng.choice([2, 4, 6])
            p += 1
    return pen


def _assign_types(V, scenario, rng):
    types = ["J"] * V
    types[0] = "D"  # HQ depot
    others = list(range(1, V))
    rng.shuffle(others)

    # Guarantee at least one S and one H.
    n_shelter = max(1, V // 6)
    n_hosp = max(1, V // 8)

    if scenario == 3:
        # Coastal cyclone: at least 25% of locations are shelters.
        n_shelter = max(n_shelter, -(-(V) // 4))  # ceil(V/4)

    # Reserve room for at least one hospital even on the smallest graphs.
    n_shelter = min(n_shelter, max(1, len(others) - 1))
    n_hosp = max(1, n_hosp)
    if n_shelter + n_hosp > len(others):
        n_shelter = max(1, len(others) - n_hosp)
    for i in others[:n_shelter]:
        types[i] = "S"
    for i in others[n_shelter:n_shelter + n_hosp]:
        types[i] = "H"
    return types


def _choose_targets(V, types, rng, force_include=None):
    cand = [i for i in range(1, V) if types[i] in ("S", "H")]
    rng.shuffle(cand)
    chosen = []
    if force_include is not None and types[force_include] in ("S", "H"):
        chosen.append(force_include)
    for c in cand:
        if len(chosen) >= 3:
            break
        if c not in chosen:
            chosen.append(c)
    # fall back: promote junctions to shelters (shouldn't normally happen)
    extra = [i for i in range(1, V) if types[i] == "J"]
    rng.shuffle(extra)
    while len(chosen) < 3 and extra:
        j = extra.pop()
        types[j] = "S"
        chosen.append(j)
    return sorted(chosen[:3])


def _build_waves(gs, k, scenario, E, edges_sorted, V, targets, rng,
                 leaf_node=None):
    """Create 2..5 disjoint waves, each 1..max(1, floor(E/4)) roads.

    Study 5: the union of all waves must leave at least one target
    unreachable.  ``leaf_node`` is a degree-1 corridor target; we force-close
    its single incident road in the first wave, which isolates it from the HQ
    no matter what else is closed.
    """
    n_waves = rng.randint(3 if scenario in (1, 3, 5) else 2, 5)
    n_waves = min(n_waves, max(2, E))     # cannot have more waves than roads
    max_per = max(1, E // 4)

    road_lookup = {(u, v): i for i, (u, v) in enumerate(edges_sorted)}

    forced = []
    if scenario == 5 and leaf_node is not None:
        for (u, v) in edges_sorted:
            if u == leaf_node or v == leaf_node:
                forced.append(road_lookup[(u, v)])
                break

    all_roads = [r for r in range(E) if r not in forced]
    rng.shuffle(all_roads)
    pool = forced + all_roads

    waves = []
    pos = 0
    for w in range(n_waves):
        remaining_waves = n_waves - w
        avail = len(pool) - pos
        if avail <= 0:
            break
        hi = max(1, min(max_per, avail - (remaining_waves - 1)))
        take = rng.randint(1, hi)
        waves.append(pool[pos:pos + take])
        pos += take

    wave_rows = []
    closed = set()
    for wno, chunk in enumerate(waves):
        for r in chunk:
            wave_rows.append([C.case_id(gs, k), wno, r])
            closed.add(r)
    return wave_rows, closed


# ===========================================================================
# RADIO LOG + PATTERNS + REPORTS  (Module E)
# ===========================================================================

def build_radio(gs, k, tier, scenario, rng):
    """Build radio_log, radio_patterns and radio_reports.

    Guarantees:
      - six patterns of lengths 2,4,8,12,20,40; at least two occur, at least
        one does not; counts are exact (occurrences with overlaps).
      - study 3: log uses >= 30 of 38 symbols.
      - study 6: one symbol is >= 25% of the log.
      - edit_bound (returned) is the exact edit distance of the two reports.
    """
    alpha = C.ALPHABET
    lo, hi = C.rrange("radio_log", tier)
    L = rng.randint(lo, hi)

    # --- build the log ---------------------------------------------------
    if scenario == 6:
        text = _outbreak_log(L, alpha, rng)
    elif scenario == 3:
        text = _diverse_log(L, alpha, rng)
    else:
        text = _generic_log(L, alpha, rng)

    # --- patterns: pick 6 of the required lengths ------------------------
    pat_rows, patterns = _build_patterns(gs, k, text, alpha, rng)

    # --- reports (two strings) + exact edit distance ---------------------
    rlo, rhi = C.rrange("report_len", tier)
    la = rng.randint(rlo, rhi)
    lb = rng.randint(rlo, rhi)
    report_a = "".join(rng.choice(alpha) for _ in range(la))
    report_b = _mutate(report_a, lb, alpha, rng)
    edit_bound = _edit_distance(report_a, report_b)

    # --- split log into parts of <= MAX_CELL -----------------------------
    log_rows = []
    part = 1
    for start in range(0, len(text), C.MAX_CELL):
        chunk = text[start:start + C.MAX_CELL]
        log_rows.append([C.case_id(gs, k), part, chunk])
        part += 1

    report_rows = [[C.case_id(gs, k), report_a, report_b]]

    return {
        "log_rows": log_rows,
        "pattern_rows": pat_rows,
        "report_rows": report_rows,
        "text": text,
        "patterns": patterns,
        "report_a": report_a,
        "report_b": report_b,
        "edit_bound": edit_bound,
    }


def _generic_log(L, alpha, rng):
    return "".join(rng.choice(alpha) for _ in range(L))


def _diverse_log(L, alpha, rng):
    """Study 3: ensure at least 30 distinct symbols appear."""
    # Seed with 30 distinct symbols then fill randomly.
    pick = rng.sample(alpha, 32)
    chars = list(pick)
    while len(chars) < L:
        chars.append(rng.choice(alpha))
    rng.shuffle(chars)
    return "".join(chars[:L])


def _outbreak_log(L, alpha, rng):
    """Study 6: one symbol is at least 25% of the log."""
    dom = rng.choice(alpha)
    n_dom = max(1, int(L * 0.30))
    chars = [dom] * n_dom + [rng.choice(alpha) for _ in range(L - n_dom)]
    rng.shuffle(chars)
    return "".join(chars[:L])


def count_overlapping(text, pat):
    """Number of occurrences of ``pat`` in ``text`` with overlaps included."""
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


def _build_patterns(gs, k, text, alpha, rng):
    """Exactly six patterns of lengths 2,4,8,12,20,40.

    At least two must occur (count>=1) and at least one must not (count=0).
    We take some patterns as true substrings of the log, and craft one length
    that is forced absent.
    """
    rows = []
    patterns = []
    lengths = C.PATTERN_LENGTHS
    n = len(text)

    # Decide which indices are "present" vs "absent".
    present_idx = set(rng.sample(range(6), rng.randint(2, 4)))
    # force at least one absent
    absent_candidates = [i for i in range(6) if i not in present_idx]
    if not absent_candidates:
        present_idx.discard(5)
        absent_candidates = [5]

    for pno, plen in enumerate(lengths):
        if pno in present_idx and n >= plen:
            start = rng.randint(0, n - plen)
            pat = text[start:start + plen]
        else:
            pat = _absent_pattern(text, plen, alpha, rng)
        cnt = count_overlapping(text, pat)
        rows.append([C.case_id(gs, k), pno, pat, cnt])
        patterns.append({"pattern_no": pno, "pattern": pat, "count": cnt})
    return rows, patterns


def _absent_pattern(text, plen, alpha, rng):
    """Build a pattern of length ``plen`` guaranteed not in ``text``.

    Trick: use a 2-char alphabet not both adjacent... simpler: build a string
    and verify it is absent, retrying with a rare combination."""
    for _ in range(200):
        pat = "".join(rng.choice(alpha) for _ in range(plen))
        if text.find(pat) == -1:
            return pat
    # Fallback: a run of a symbol longer than any run in text is impossible to
    # guarantee cheaply; use a deterministic unlikely pattern.
    rare = "-" * plen
    if text.find(rare) == -1:
        return rare
    return ("_-" * plen)[:plen]


def _mutate(s, target_len, alpha, rng):
    """Produce a second report by a few edits, then pad/truncate to length."""
    chars = list(s)
    n_edits = max(1, len(s) // 5)
    for _ in range(n_edits):
        if not chars:
            chars.append(rng.choice(alpha))
            continue
        op = rng.choice(["sub", "ins", "del"])
        i = rng.randrange(len(chars))
        if op == "sub":
            chars[i] = rng.choice(alpha)
        elif op == "ins":
            chars.insert(i, rng.choice(alpha))
        else:
            chars.pop(i)
    # adjust length toward target
    while len(chars) < target_len:
        chars.append(rng.choice(alpha))
    while len(chars) > target_len and chars:
        chars.pop()
    return "".join(chars)


def _edit_distance(a, b):
    """Exact Levenshtein distance (insert/delete/replace, unit cost)."""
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


# ===========================================================================
# WINDOWS  (Module C)
# ===========================================================================

def build_windows(gs, k, tier, scenario, rng):
    """Interval set on [0,1440]; duration 5..480, value 1..100.

    With >=8 windows at least two pairs 'touch' (one finishes when another
    starts).  Study 3: every window overlaps at least 2 others on average.
    """
    lo, hi = C.rrange("windows", tier)
    n = rng.randint(lo, hi)

    windows = []
    if scenario == 3:
        # Cluster windows so overlap density is high (avg overlaps >= 2).
        for i in range(n):
            center = rng.randint(100, 1300)
            dur = rng.randint(60, 300)
            start = max(0, center - dur // 2)
            finish = min(1440, start + dur)
            if finish - start < 5:
                finish = min(1440, start + 5)
            windows.append([start, finish, rng.randint(1, 100)])
    else:
        for i in range(n):
            start = rng.randint(0, 1440 - 5)
            dur = rng.randint(5, min(480, 1440 - start))
            finish = start + dur
            windows.append([start, finish, rng.randint(1, 100)])

    # Ensure at least two touching pairs when n>=8.
    if n >= 8:
        _add_touching_pairs(windows, rng)

    windows.sort(key=lambda w: (w[0], w[1]))
    rows = []
    for i, (s, f, val) in enumerate(windows):
        rows.append([C.case_id(gs, k), i + 1, s, f, val])

    return {"window_rows": rows,
            "windows": [{"window_id": i + 1, "start": s, "finish": f,
                         "value": v} for i, (s, f, v) in enumerate(windows)]}


def _add_touching_pairs(windows, rng):
    """Guarantee at least two touching pairs (one finishes exactly when
    another starts).  We overwrite four distinct windows with two clean,
    in-range touching pairs so the property survives the later sort.
    """
    n = len(windows)
    if n < 4:
        return
    idx = list(range(n))
    rng.shuffle(idx)
    picks = idx[:4]

    def make_pair(a, b):
        # pair: window a finishes exactly where window b starts.
        s1 = rng.randint(0, 900)
        d1 = rng.randint(5, min(300, 1440 - s1 - 5))
        f1 = s1 + d1                      # a = [s1, f1]
        d2 = rng.randint(5, min(480, 1440 - f1))
        windows[a][0], windows[a][1] = s1, f1
        windows[b][0], windows[b][1] = f1, f1 + d2  # b starts at a's finish

    make_pair(picks[0], picks[1])
    make_pair(picks[2], picks[3])


# ===========================================================================
# INCIDENTS  (Module D)
# ===========================================================================

def build_incidents(gs, k, tier, scenario, rng):
    """Alarms with non-decreasing tick and priority 1..10.

    Tiers M/L: alarms per tick between 1.2 and 1.8 (study 4: at least 1.5),
    at least 6 distinct priorities including 1.
    Study 2: mean alarm priority at least 6.0.
    """
    lo, hi = C.rrange("alarms", tier)
    n = rng.randint(lo, hi)

    rt = C.rng_tier(tier)
    enforce_rate = rt in ("M", "L")

    if enforce_rate:
        rate = rng.uniform(1.55 if scenario == 4 else 1.3, 1.75)
        last_tick = max(1, int(round(n / rate)) - 1)
    else:
        last_tick = max(1, rng.randint(max(1, n // 3), n))

    # distribute ticks non-decreasing across 0..last_tick
    ticks = sorted(rng.randint(0, last_tick) for _ in range(n))
    # make sure tick 0 exists and last tick reached
    ticks[0] = 0
    ticks[-1] = last_tick

    # priorities
    if scenario == 2:
        # mean priority >= 6.0 : bias high
        prio = [rng.randint(6, 10) for _ in range(n)]
    else:
        prio = [rng.randint(1, 10) for _ in range(n)]

    if enforce_rate:
        # ensure >=6 distinct priorities including 1
        _ensure_priority_variety(prio, scenario, rng)

    # study 2 safety: re-check mean, bump if needed
    if scenario == 2 and sum(prio) / n < 6.0:
        i = 0
        while sum(prio) / n < 6.05 and i < n:
            prio[i] = 10
            i += 1

    rows = []
    for i in range(n):
        rows.append([C.case_id(gs, k), i + 1, ticks[i], prio[i]])
    return {"incident_rows": rows,
            "incidents": [{"alarm_id": i + 1, "tick": ticks[i],
                           "priority": prio[i]} for i in range(n)],
            "last_tick": last_tick, "n_alarms": n}


def _ensure_priority_variety(prio, scenario, rng):
    n = len(prio)
    # ensure priority 1 present (unless scenario 2 which needs mean>=6; still
    # include a 1 but compensate — statement requires '1' only on M/L variety)
    # We include at least 6 distinct values.
    needed = [1, 2, 3, 4, 5, 6]
    if scenario == 2:
        needed = [1, 6, 7, 8, 9, 10]  # keep mean high but include 1
    slots = rng.sample(range(n), min(len(needed), n))
    for s, val in zip(slots, needed):
        prio[s] = val


# ===========================================================================
# SITES + TOUR  (Module H / I)
# ===========================================================================

def build_sites_tour(gs, k, tier, scenario, rng):
    """Sites on a 1000x1000 grid (distinct), plus a planted closed tour.

    tour_length = closed Manhattan length of the planted permutation.
    On tiers L and X: tour_length must be no longer than the nearest-neighbour
    tour from site 0 (so we build the tour *as* a good tour there).
    """
    lo, hi = C.rrange("sites", tier)
    n = rng.randint(lo, hi)

    pts = _distinct_points(n, rng)
    site_rows = [[C.case_id(gs, k), i, pts[i][0], pts[i][1]]
                 for i in range(n)]

    rt = C.rng_tier(tier)
    if rt == "L":
        # Use nearest-neighbour tour itself (it equals the NN tour => length
        # is not longer than NN tour, trivially satisfied). Then try 2-opt to
        # shorten, which keeps it <= NN length.
        perm = _nearest_neighbour_tour(pts)
        perm = _two_opt(pts, perm)
    else:
        perm = list(range(n))
        rng.shuffle(perm)
        # ensure start at site 0
        _rotate_to_start0(perm)

    _rotate_to_start0(perm)
    tour_length = _closed_manhattan(pts, perm)

    tour_rows = [[C.case_id(gs, k), step, perm[step]]
                 for step in range(len(perm))]

    return {"site_rows": site_rows, "tour_rows": tour_rows,
            "points": pts, "perm": perm, "tour_length": tour_length,
            "n_sites": n}


def _distinct_points(n, rng):
    seen = set()
    pts = []
    while len(pts) < n:
        p = (rng.randint(0, 999), rng.randint(0, 999))
        if p not in seen:
            seen.add(p)
            pts.append(p)
    return pts


def _manh(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _closed_manhattan(pts, perm):
    total = 0
    for i in range(len(perm)):
        a = pts[perm[i]]
        b = pts[perm[(i + 1) % len(perm)]]
        total += _manh(a, b)
    return total


def _nearest_neighbour_tour(pts):
    n = len(pts)
    unvisited = set(range(n))
    cur = 0
    unvisited.discard(0)
    perm = [0]
    while unvisited:
        nxt = min(unvisited, key=lambda j: _manh(pts[cur], pts[j]))
        perm.append(nxt)
        unvisited.discard(nxt)
        cur = nxt
    return perm


def _two_opt(pts, perm, max_pass=4):
    n = len(perm)
    improved = True
    passes = 0
    while improved and passes < max_pass:
        improved = False
        passes += 1
        for i in range(1, n - 1):
            for j in range(i + 1, n):
                a, b = perm[i - 1], perm[i]
                c = perm[j]
                d = perm[(j + 1) % n]
                before = _manh(pts[a], pts[b]) + _manh(pts[c], pts[d])
                after = _manh(pts[a], pts[c]) + _manh(pts[b], pts[d])
                if after < before:
                    perm[i:j + 1] = reversed(perm[i:j + 1])
                    improved = True
    return perm


def _rotate_to_start0(perm):
    z = perm.index(0)
    perm[:] = perm[z:] + perm[:z]


# ===========================================================================
# PIPELINE DIMS  (Module G: matrix-chain)
# ===========================================================================

def build_pipeline(gs, k, tier, rng):
    lo, hi = C.rrange("pipeline", tier)
    n = rng.randint(lo, hi)  # number of matrices
    dims = [rng.randint(2, 100) for _ in range(n + 1)]
    rows = [[C.case_id(gs, k), i, dims[i]] for i in range(n + 1)]
    return {"pipeline_rows": rows, "dims": dims}


# ===========================================================================
# DRUM PRICES  (Module G: rod cutting)
# ===========================================================================

def build_drum(gs, k, tier, rng):
    """Price of a piece of length j for j=1..L (positive, <=500).

    Prices must not all be proportional to length.
    """
    lo, hi = C.rrange("drum", tier)
    L = rng.randint(lo, hi)
    prices = [rng.randint(1, 500) for _ in range(L)]  # index j-1 -> length j
    # guarantee non-proportional: ensure not all equal to c*length
    base = prices[0]  # price per unit if proportional would be base/1
    if all(prices[j] == base * (j + 1) for j in range(L)):
        prices[L // 2] += 1
        if prices[L // 2] > 500:
            prices[L // 2] = 499
    rows = [[C.case_id(gs, k), j + 1, prices[j]] for j in range(L)]
    return {"drum_rows": rows, "prices": prices, "L": L}


# ===========================================================================
# SENSOR EDGES + COVER  (Module H: vertex cover)
# ===========================================================================

def build_sensors(gs, k, tier, rng):
    """Graph on nodes 0..sensor_nodes-1 with a planted vertex cover of
    sensor_k nodes (2<=k<=n/2) touching every edge.
    """
    lo, hi = C.rrange("sensor_nodes", tier)
    n = rng.randint(lo, hi)

    # choose planted cover size ksize with 2 <= ksize <= n/2
    # (NOTE: ``k`` is the *case number* parameter — do not reuse it here.)
    kmax = n // 2
    ksize = rng.randint(2, max(2, kmax))
    cover = set(rng.sample(range(n), ksize))

    # build edges so that every edge has >=1 endpoint in cover.
    edges = set()
    cover_list = list(cover)
    non_cover = [x for x in range(n) if x not in cover]

    # make at least n-1 edges; connect using cover nodes
    # 1) connect every non-cover node to a cover node
    for x in non_cover:
        c = rng.choice(cover_list)
        e = (min(x, c), max(x, c))
        edges.add(e)
    # 2) add random edges touching the cover (so the cover stays valid)
    target_edges = max(n - 1, rng.randint(n, 2 * n))
    guard = 0
    while len(edges) < target_edges and guard < 50 * target_edges + 500:
        guard += 1
        c = rng.choice(cover_list)
        other = rng.randrange(n)
        if other == c:
            continue
        e = (min(c, other), max(c, other))
        edges.add(e)
    edges = sorted(edges)

    edge_rows = [[C.case_id(gs, k), u, v] for (u, v) in edges]
    cover_rows = [[C.case_id(gs, k), node] for node in sorted(cover)]

    return {"sensor_edge_rows": edge_rows, "sensor_cover_rows": cover_rows,
            "n_nodes": n, "k": ksize, "cover": sorted(cover), "edges": edges}


# ===========================================================================
# SAFETY RULES + PLANTED  (Module H: 3-SAT)
# ===========================================================================

def build_safety(gs, k, tier, scenario, case_no, rng):
    """3-literal clauses over ``safety_vars`` switches with a planted
    satisfying assignment.

    rules/safety_vars ratio must be between 2.0 and 6.0.  The variety rule
    (Section 3) adds a tighter 2.5..6.0 band on tiers M and L with a required
    spread; we return the ratio so the driver can balance the dataset.
    """
    lo, hi = C.rrange("safety_vars", tier)
    nvars = rng.randint(lo, hi)

    assign = [rng.randint(0, 1) for _ in range(nvars + 1)]  # 1-indexed
    assign[0] = 0

    # choose a ratio target
    rt = C.rng_tier(tier)
    if rt in ("M", "L"):
        ratio = rng.uniform(2.6, 5.9)
    else:
        ratio = rng.uniform(2.2, 5.8)
    n_rules = max(2, int(round(ratio * nvars)))

    rule_rows = []
    for rno in range(n_rules):
        lits = _make_satisfied_clause(nvars, assign, rng)
        rule_rows.append([C.case_id(gs, k), rno, lits[0], lits[1], lits[2]])

    planted_rows = [[C.case_id(gs, k), sw, assign[sw]]
                    for sw in range(1, nvars + 1)]

    return {"safety_rule_rows": rule_rows, "safety_planted_rows": planted_rows,
            "nvars": nvars, "n_rules": n_rules, "assign": assign,
            "ratio": n_rules / nvars}


def _make_satisfied_clause(nvars, assign, rng):
    """Three literals on three different switches, satisfied by ``assign``.

    A literal +j means switch j must be ON; -j means OFF.  We make at least
    one literal true under ``assign`` so the clause holds.
    """
    switches = rng.sample(range(1, nvars + 1), 3)
    lits = []
    # guarantee first literal is satisfied
    j0 = switches[0]
    lits.append(j0 if assign[j0] == 1 else -j0)
    for j in switches[1:]:
        # random polarity (may or may not be satisfied; clause already holds)
        sign = rng.choice([1, -1])
        lits.append(sign * j)
    rng.shuffle(lits)
    return lits


# ===========================================================================
# RATIONS  (Module H: subset-sum)
# ===========================================================================

def build_rations(gs, k, tier, rng):
    """Items with positive value <=1000 and a planted subset summing exactly
    to rations_target (positive)."""
    lo, hi = C.rrange("rations", tier)
    n = rng.randint(lo, hi)

    values = [rng.randint(1, 1000) for _ in range(n)]
    # plant a non-empty subset
    ksel = rng.randint(1, max(1, n // 2))
    planted_idx = set(rng.sample(range(n), ksel))
    target = sum(values[i] for i in planted_idx)
    if target == 0:
        target = values[0]
        planted_idx = {0}

    planted_flags = [1 if i in planted_idx else 0 for i in range(n)]
    rows = [[C.case_id(gs, k), i, values[i], planted_flags[i]]
            for i in range(n)]
    return {"ration_rows": rows, "values": values, "planted": planted_flags,
            "target": target}
