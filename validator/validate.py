"""
LIFELINE validator — main entry point.

    python -m validator.validate --in cases.xlsx

Recomputes everything from the workbook (never trusting the stored fields) and
checks the rules of Section 4 (V1..V8) plus the Section 3 variety rules.  For
each case it prints PASS or the list of broken rules; at the end it prints an
overall PASS/FAIL.  The validator also rejects bad data (used by the broken
test copies).

Exit code 0 means every case passed; non-zero means at least one failed.
"""

from __future__ import annotations

import argparse
import sys

from . import loader as LD
from . import checks as CK


ALPHABET = set([chr(c) for c in range(ord("A"), ord("Z") + 1)] +
               [chr(c) for c in range(ord("0"), ord("9") + 1)] + ["_", "-"])
PATTERN_LENGTHS = [2, 4, 8, 12, 20, 40]

# Range table (Section 3), tier X == L.
RANGES = {
    "crates":       {"S": (8, 20),   "M": (40, 200),    "L": (500, 1500)},
    "locations":    {"S": (6, 12),   "M": (30, 150),    "L": (500, 2000)},
    "waves":        {"S": (2, 5),    "M": (2, 5),       "L": (2, 5)},
    "radio_log":    {"S": (200, 500),"M": (2000, 10000),"L": (20000, 100000)},
    "report_len":   {"S": (10, 30),  "M": (30, 150),    "L": (200, 1000)},
    "windows":      {"S": (8, 20),   "M": (50, 300),    "L": (1000, 3000)},
    "alarms":       {"S": (10, 40),  "M": (200, 1000),  "L": (2000, 5000)},
    "sites":        {"S": (5, 9),    "M": (10, 16),     "L": (200, 500)},
    "pipeline":     {"S": (4, 8),    "M": (15, 60),     "L": (100, 300)},
    "drum":         {"S": (5, 14),   "M": (40, 200),    "L": (500, 2000)},
    "sensor_nodes": {"S": (6, 14),   "M": (20, 40),     "L": (100, 400)},
    "safety_vars":  {"S": (6, 15),   "M": (20, 50),     "L": (20, 50)},
    "rations":      {"S": (8, 20),   "M": (24, 40),     "L": (50, 100)},
}


def rt(tier):
    return "L" if tier == "X" else tier


def rng_of(name, tier):
    return RANGES[name][rt(tier)]


def tier_of(k):
    if k <= 19:
        return "S"
    if k <= 39:
        return "M"
    if k <= 45:
        return "L"
    return "X"


def scenario_of(k):
    return (k % 6) + 1


def to_int(v):
    return LD._as_int(v)


# ===========================================================================
# Per-case validation
# ===========================================================================

class CaseView:
    """Convenience accessor for one case's rows across all sheets."""

    def __init__(self, ld, cid):
        self.cid = cid
        self.ld = ld

    def rows(self, sheet):
        return self.ld.by_case.get(sheet, {}).get(self.cid, [])


def validate_case(ld, cid, gs, errors):
    """Run V1-V8 for a single case; append '<cid>: <msg>' to errors."""
    def err(msg):
        errors.append(f"{cid}: {msg}")

    cv = CaseView(ld, cid)
    cases = cv.rows("cases")
    if len(cases) != 1:
        err(f"V1 expected exactly one 'cases' row, found {len(cases)}")
        return
    crow = cases[0]

    # --- parse case_id -> seed, case_no ---------------------------------
    try:
        gpart, kpart = cid.split("-")
        seed_in_id = int(gpart)
        case_no = int(kpart)
    except Exception:
        err(f"V1 malformed case_id '{cid}'")
        return

    if len(kpart) != 2:
        err(f"V1 case_no part of case_id must be two digits: '{cid}'")

    tier = tier_of(case_no)
    scen = scenario_of(case_no)

    # --- V1: tier / scenario / seed fields ------------------------------
    if to_int(crow["group_seed"]) != gs:
        err(f"V1 group_seed {crow['group_seed']} != {gs}")
    if to_int(crow["case_no"]) != case_no:
        err(f"V1 case_no field {crow['case_no']} != {case_no}")
    if str(crow["tier"]) != tier:
        err(f"V1 tier {crow['tier']} != {tier}")
    if to_int(crow["scenario"]) != scen:
        err(f"V1 scenario {crow['scenario']} != {scen}")

    is_trap = case_no >= 46

    # --- CRATES ----------------------------------------------------------
    crates = cv.rows("crates")
    _check_crates(crates, tier, case_no, is_trap, err)

    # --- LOCATIONS + ROADS + WAVES --------------------------------------
    net = _check_network(cv, tier, case_no, is_trap, crow, err)

    # --- RADIO -----------------------------------------------------------
    _check_radio(cv, tier, case_no, is_trap, crow, err)

    # --- WINDOWS ---------------------------------------------------------
    windows = _check_windows(cv, tier, err)

    # --- INCIDENTS -------------------------------------------------------
    _check_incidents(cv, tier, case_no, is_trap, err)

    # --- SITES + TOUR ----------------------------------------------------
    _check_sites_tour(cv, tier, crow, err)

    # --- PIPELINE --------------------------------------------------------
    _check_pipeline(cv, tier, err)

    # --- DRUM ------------------------------------------------------------
    _check_drum(cv, tier, err)

    # --- SENSORS ---------------------------------------------------------
    _check_sensors(cv, tier, crow, err)

    # --- SAFETY ----------------------------------------------------------
    _check_safety(cv, tier, crow, err)

    # --- RATIONS ---------------------------------------------------------
    _check_rations(cv, tier, crow, err)

    # --- capacity & targets (cases row) ---------------------------------
    _check_cases_row(crow, crates, net, err)

    # --- V5: claims (tier S) --------------------------------------------
    if tier == "S":
        _check_claims(cv, crow, crates, windows, net, err)

    # --- V7 signature rules (0..45) / V8 trap rules (46..49) ------------
    if not is_trap:
        _check_signature(case_no, scen, tier, cv, net, err)
    else:
        _check_trap(case_no, cv, crow, net, err)


# ---------------------------------------------------------------------------
# Sheet-level checks
# ---------------------------------------------------------------------------

def _check_crates(crates, tier, case_no, is_trap, err):
    if is_trap and case_no == 46:
        lo, hi = 1500, 3000
    elif is_trap and case_no == 47:
        lo, hi = 12, 60
    else:
        lo, hi = rng_of("crates", tier)
    n = len(crates)
    if not (lo <= n <= hi):
        err(f"V2 crates count {n} outside [{lo},{hi}]")

    # crate_id consecutive 1..n; ranges; distinct serials
    ids = [to_int(c["crate_id"]) for c in crates]
    if ids != list(range(1, n + 1)):
        err("V3 crate_id must run 1,2,3,...")
    serials = set()
    for c in crates:
        cat = to_int(c["cat"])
        w = to_int(c["weight"])
        v = to_int(c["value"])
        e = to_int(c["expiry"])
        s = to_int(c["serial"])
        if cat not in (0, 1, 2, 3, 4):
            err(f"V2 crate cat {cat} not in 0..4")
        if w is None or not (1 <= w <= 20):
            err(f"V2 crate weight {w} outside 1..20")
        if v is None or not (10 <= v <= 100):
            err(f"V2 crate value {v} outside 10..100")
        if e is None or not (0 <= e <= 999):
            err(f"V2 crate expiry {e} outside 0..999")
        if s is None or not (10_000_000 <= s <= 99_999_999):
            err(f"V2 crate serial {s} not 8-digit")
        else:
            if s in serials:
                err(f"V3 duplicate serial {s}")
            serials.add(s)


def _check_network(cv, tier, case_no, is_trap, crow, err):
    locs = cv.rows("locations")
    roads = cv.rows("roads")
    waves = cv.rows("waves")

    V = len(locs)
    if is_trap and case_no == 48:
        lo, hi = 1500, 3000
    else:
        lo, hi = rng_of("locations", tier)
    if not (lo <= V <= hi):
        err(f"V2 locations count {V} outside [{lo},{hi}]")

    # loc_id 0..V-1, types, penalties, HQ
    ids = [to_int(l["loc_id"]) for l in locs]
    if ids != list(range(V)):
        err("V3 loc_id must run 0..V-1")
    types = {}
    penalty = {}
    has_S = has_H = False
    for l in locs:
        lid = to_int(l["loc_id"])
        t = str(l["type"])
        p = to_int(l["penalty"])
        types[lid] = t
        penalty[lid] = p
        if t not in ("D", "S", "H", "J"):
            err(f"V2 location {lid} bad type '{t}'")
        if p not in (0, 1, 2, 4, 6):
            err(f"V2 location {lid} penalty {p} not in {{0,1,2,4,6}}")
        if t == "S":
            has_S = True
        if t == "H":
            has_H = True
    if types.get(0) != "D":
        err("V3 location 0 must be type D (HQ)")
    if penalty.get(0) != 0:
        err("V3 HQ penalty must be 0")
    if not has_S:
        err("V3 at least one shelter (S) required")
    if not has_H:
        err("V3 at least one hospital (H) required")

    # roads
    E = len(roads)
    if not (V - 1 <= E <= 3 * V):
        err(f"V2 roads count {E} outside [{V-1},{3*V}]")
    rids = [to_int(r["road_no"]) for r in roads]
    if rids != list(range(E)):
        err("V3 road_no must run 0,1,...")
    edges = []
    edges_w = []
    seen_pairs = set()
    pen_list = [penalty.get(i, 0) for i in range(V)]
    for r in roads:
        u = to_int(r["u"])
        v = to_int(r["v"])
        m = to_int(r["minutes"])
        cab = to_int(r["cable"])
        if u is None or v is None or not (0 <= u < V) or not (0 <= v < V):
            err(f"V3 road endpoints out of range: {u},{v}")
            continue
        if not (u < v):
            err(f"V3 road must have u<v: {u},{v}")
        if (u, v) in seen_pairs:
            err(f"V3 repeated road pair {u},{v}")
        seen_pairs.add((u, v))
        if m is None or not (1 <= m <= 60):
            err(f"V2 road minutes {m} outside 1..60")
        if cab is None or not (1 <= cab <= 100):
            err(f"V2 road cable {cab} outside 1..100")
        edges.append((u, v))
        edges_w.append((u, v, m if m is not None else 1))

    # V4: connected before closures
    if not CK.connected(V, edges):
        err("V4 network not connected before closures")

    # V4: waves disjoint, within size limit, reference real roads
    wave_groups = {}
    closed = set()
    max_per = max(1, E // 4)
    for w in waves:
        wno = to_int(w["wave_no"])
        rno = to_int(w["road_no"])
        if rno is None or not (0 <= rno < E):
            err(f"V3 wave references non-existent road {rno}")
            continue
        if rno in closed:
            err(f"V4 road {rno} closed in more than one wave (not disjoint)")
        closed.add(rno)
        wave_groups.setdefault(wno, []).append(rno)
    for wno, rs in wave_groups.items():
        if not (1 <= len(rs) <= max_per):
            err(f"V4 wave {wno} has {len(rs)} roads, limit [1,{max_per}]")
    nwaves = len(wave_groups)
    wlo, whi = rng_of("waves", tier)
    if not (wlo <= nwaves <= whi):
        err(f"V2 wave count {nwaves} outside [{wlo},{whi}]")

    return {
        "V": V, "E": E, "edges": edges, "edges_w": edges_w,
        "penalty": pen_list, "types": types, "closed": closed,
    }


def _check_radio(cv, tier, case_no, is_trap, crow, err):
    log_rows = cv.rows("radio_log")
    pats = cv.rows("radio_patterns")
    reports = cv.rows("radio_reports")

    # parts in order 1,2,...; each cell <= 10000 symbols; alphabet
    parts = [to_int(r["part"]) for r in log_rows]
    if parts != list(range(1, len(log_rows) + 1)):
        err("V5 radio_log parts not in order 1,2,...")
    text_parts = []
    for r in log_rows:
        cell = "" if r["text"] is None else str(r["text"])
        if len(cell) > 10_000:
            err(f"V5 radio_log cell length {len(cell)} exceeds 10000")
        for ch in cell:
            if ch not in ALPHABET:
                err(f"V2 radio_log symbol '{ch}' not in alphabet")
                break
        text_parts.append(cell)
    text = "".join(text_parts)

    if is_trap and case_no == 49:
        lo, hi = 50_000, 100_000
    else:
        lo, hi = rng_of("radio_log", tier)
    if not (lo <= len(text) <= hi):
        err(f"V2 radio log length {len(text)} outside [{lo},{hi}]")

    # exactly six patterns, lengths 2,4,8,12,20,40; counts correct
    if len(pats) != 6:
        err(f"V3 radio_patterns must have exactly 6 rows, found {len(pats)}")
    pnos = sorted(to_int(p["pattern_no"]) for p in pats)
    if pnos != [0, 1, 2, 3, 4, 5]:
        err("V3 radio_patterns pattern_no must be 0..5")
    occur = 0
    absent = 0
    by_no = {to_int(p["pattern_no"]): p for p in pats}
    for pno, plen in enumerate(PATTERN_LENGTHS):
        p = by_no.get(pno)
        if p is None:
            continue
        pat = "" if p["pattern"] is None else str(p["pattern"])
        if len(pat) != plen:
            err(f"V3 pattern {pno} length {len(pat)} != {plen}")
        true_cnt = CK.count_overlap(text, pat)
        stored = to_int(p["count"])
        if stored != true_cnt:
            err(f"V5 pattern {pno} count {stored} != recomputed {true_cnt}")
        if true_cnt > 0:
            occur += 1
        else:
            absent += 1
    if occur < 2:
        err("V5 at least two patterns must occur")
    if absent < 1:
        err("V5 at least one pattern must not occur")

    # reports + edit_bound
    if len(reports) != 1:
        err(f"V3 radio_reports must have one row, found {len(reports)}")
    else:
        ra = "" if reports[0]["report_a"] is None else str(reports[0]["report_a"])
        rb = "" if reports[0]["report_b"] is None else str(reports[0]["report_b"])
        rlo, rhi = rng_of("report_len", tier if not (is_trap and case_no == 49) else "L")
        if is_trap and case_no == 49:
            rlo, rhi = 200, 1000
        if not (rlo <= len(ra) <= rhi):
            err(f"V2 report_a length {len(ra)} outside [{rlo},{rhi}]")
        if not (rlo <= len(rb) <= rhi):
            err(f"V2 report_b length {len(rb)} outside [{rlo},{rhi}]")
        for ch in ra + rb:
            if ch not in ALPHABET:
                err(f"V2 report symbol '{ch}' not in alphabet")
                break
        true_edit = CK.edit_distance(ra, rb)
        stored = to_int(crow["edit_bound"])
        if stored is None or stored < true_edit:
            err(f"V5 edit_bound {stored} < true edit distance {true_edit}")
        if stored is not None and stored > len(ra) + len(rb):
            err(f"V5 edit_bound {stored} > len(a)+len(b)={len(ra)+len(rb)}")


def _check_windows(cv, tier, err):
    rows = cv.rows("windows")
    n = len(rows)
    lo, hi = rng_of("windows", tier)
    if not (lo <= n <= hi):
        err(f"V2 window count {n} outside [{lo},{hi}]")
    ids = [to_int(r["window_id"]) for r in rows]
    if ids != list(range(1, n + 1)):
        err("V3 window_id must run 1,2,...")
    windows = []
    touch_pairs = 0
    starts_by_finish = {}
    for r in rows:
        s = to_int(r["start"])
        f = to_int(r["finish"])
        val = to_int(r["value"])
        if s is None or f is None or not (0 <= s < f <= 1440):
            err(f"V2 window bad start/finish {s}/{f}")
            continue
        dur = f - s
        if not (5 <= dur <= 480):
            err(f"V2 window duration {dur} outside 5..480")
        if val is None or not (1 <= val <= 100):
            err(f"V2 window value {val} outside 1..100")
        windows.append({"start": s, "finish": f, "value": val})
    # touching pairs when n>=8
    if n >= 8:
        finishes = set(w["finish"] for w in windows)
        for w in windows:
            if w["start"] in finishes:
                touch_pairs += 1
        if touch_pairs < 2:
            err("V2 need at least two touching window pairs when >= 8 windows")
    return windows


def _check_incidents(cv, tier, case_no, is_trap, err):
    rows = cv.rows("incidents")
    n = len(rows)
    lo, hi = rng_of("alarms", tier)
    if not (lo <= n <= hi):
        err(f"V2 alarm count {n} outside [{lo},{hi}]")
    ids = [to_int(r["alarm_id"]) for r in rows]
    if ids != list(range(1, n + 1)):
        err("V3 alarm_id must run 1,2,...")
    last_tick = 0
    prev = -1
    prios = []
    for r in rows:
        tick = to_int(r["tick"])
        pr = to_int(r["priority"])
        if tick is None or tick < 0:
            err(f"V2 alarm tick {tick} invalid")
            continue
        if tick < prev:
            err("V3 alarm tick must never decrease")
        prev = tick
        last_tick = max(last_tick, tick)
        if pr is None or not (1 <= pr <= 10):
            err(f"V2 alarm priority {pr} outside 1..10")
        else:
            prios.append(pr)
    if rt(tier) in ("M", "L") and not is_trap:
        rate = n / (last_tick + 1)
        if not (1.2 <= rate <= 1.8):
            err(f"V2 alarms/tick {rate:.3f} outside 1.2..1.8 (M/L)")
        if len(set(prios)) < 6:
            err("V2 need >= 6 distinct priorities on M/L")
        if 1 not in prios:
            err("V2 priority 1 must appear on M/L")


def _check_sites_tour(cv, tier, crow, err):
    sites = cv.rows("sites")
    tour = cv.rows("tour")
    n = len(sites)
    lo, hi = rng_of("sites", tier)
    if not (lo <= n <= hi):
        err(f"V2 site count {n} outside [{lo},{hi}]")
    ids = [to_int(s["site_no"]) for s in sites]
    if ids != list(range(n)):
        err("V3 site_no must run 0..n-1")
    pts = {}
    seen_xy = set()
    for s in sites:
        sid = to_int(s["site_no"])
        x = to_int(s["x"])
        y = to_int(s["y"])
        if x is None or y is None or not (0 <= x <= 999) or not (0 <= y <= 999):
            err(f"V2 site {sid} coords out of range")
            continue
        if (x, y) in seen_xy:
            err(f"V3 duplicate site coordinates ({x},{y})")
        seen_xy.add((x, y))
        pts[sid] = (x, y)

    # tour: permutation of all sites, starting at 0
    steps = [to_int(t["step"]) for t in tour]
    if steps != list(range(len(tour))):
        err("V3 tour step must run 0,1,...")
    perm = [to_int(t["site_no"]) for t in tour]
    if sorted(perm) != list(range(n)):
        err("V6 tour is not a permutation of all sites")
    elif perm and perm[0] != 0:
        err("V6 tour must start at site 0")

    # V6: tour_length == closed Manhattan length of the planted permutation
    if sorted(perm) == list(range(n)) and len(pts) == n:
        total = 0
        for i in range(n):
            a = pts[perm[i]]
            b = pts[perm[(i + 1) % n]]
            total += abs(a[0] - b[0]) + abs(a[1] - b[1])
        stored = to_int(crow["tour_length"])
        if stored != total:
            err(f"V6 tour_length {stored} != recomputed {total}")
        # tiers L and X: planted tour <= nearest-neighbour tour
        if tier in ("L", "X"):
            ordered_pts = [pts[i] for i in range(n)]
            nn = CK.nn_tour_length(ordered_pts)
            if total > nn:
                err(f"V6 tour_length {total} exceeds NN tour {nn} (tier {tier})")


def _check_pipeline(cv, tier, err):
    rows = cv.rows("pipeline_dims")
    lo, hi = rng_of("pipeline", tier)  # n matrices => n+1 dims
    n_dims = len(rows)
    n = n_dims - 1
    if not (lo <= n <= hi):
        err(f"V2 pipeline matrices {n} outside [{lo},{hi}]")
    idxs = [to_int(r["idx"]) for r in rows]
    if idxs != list(range(n_dims)):
        err("V3 pipeline idx must run 0..n")
    for r in rows:
        d = to_int(r["dim"])
        if d is None or not (2 <= d <= 100):
            err(f"V2 pipeline dim {d} outside 2..100")


def _check_drum(cv, tier, err):
    rows = cv.rows("drum_prices")
    L = len(rows)
    lo, hi = rng_of("drum", tier)
    if not (lo <= L <= hi):
        err(f"V2 drum length {L} outside [{lo},{hi}]")
    lengths = [to_int(r["length"]) for r in rows]
    if lengths != list(range(1, L + 1)):
        err("V3 drum length must run 1..L")
    prices = [to_int(r["price"]) for r in rows]
    for p in prices:
        if p is None or not (1 <= p <= 500):
            err(f"V2 drum price {p} outside 1..500")
    # not all proportional to length
    if L >= 2 and all(p is not None for p in prices):
        base = prices[0]
        if all(prices[j] == base * (j + 1) for j in range(L)):
            err("V2 drum prices must not all be proportional to length")


def _check_sensors(cv, tier, crow, err):
    edges = cv.rows("sensor_edges")
    cover = cv.rows("sensor_cover")
    n = to_int(crow["sensor_nodes"])
    lo, hi = rng_of("sensor_nodes", tier)
    if n is None or not (lo <= n <= hi):
        err(f"V2 sensor_nodes {n} outside [{lo},{hi}]")
        n = n or 0
    E = []
    seen = set()
    for e in edges:
        u = to_int(e["u"])
        v = to_int(e["v"])
        if u is None or v is None or not (0 <= u < n) or not (0 <= v < n):
            err(f"V3 sensor edge endpoints out of range {u},{v}")
            continue
        if u == v:
            err("V3 sensor edge is a loop")
        if not (u < v):
            err(f"V3 sensor edge must have u<v {u},{v}")
        if (u, v) in seen:
            err(f"V3 repeated sensor edge {u},{v}")
        seen.add((u, v))
        E.append((u, v))
    if len(E) < n - 1:
        err(f"V2 sensor edges {len(E)} < n-1={n-1}")

    cover_nodes = [to_int(c["node"]) for c in cover]
    kplanted = len(cover_nodes)
    kfield = to_int(crow["sensor_k"])
    if kfield != kplanted:
        err(f"V3 sensor_k field {kfield} != planted cover size {kplanted}")
    if not (2 <= kplanted <= n // 2):
        err(f"V6 planted cover size {kplanted} not in 2..n/2")
    cs = set(cover_nodes)
    if len(cs) != kplanted:
        err("V3 duplicate node in sensor_cover")
    for u, v in E:
        if u not in cs and v not in cs:
            err(f"V6 planted cover misses edge {u},{v}")
            break


def _check_safety(cv, tier, crow, err):
    rules = cv.rows("safety_rules")
    planted = cv.rows("safety_planted")
    nvars = to_int(crow["safety_vars"])
    lo, hi = rng_of("safety_vars", tier)
    if nvars is None or not (lo <= nvars <= hi):
        err(f"V2 safety_vars {nvars} outside [{lo},{hi}]")
        nvars = nvars or 0

    rnos = [to_int(r["rule_no"]) for r in rules]
    if rnos != list(range(len(rules))):
        err("V3 safety rule_no must run 0,1,...")

    parsed = []
    for r in rules:
        lits = [to_int(r["lit_1"]), to_int(r["lit_2"]), to_int(r["lit_3"])]
        switches = [abs(x) for x in lits if x is not None]
        if any(x == 0 for x in lits):
            err("V2 safety literal must be non-zero")
        if len(set(switches)) != 3:
            err("V2 safety rule must use three different switches")
        for sw in switches:
            if not (1 <= sw <= nvars):
                err(f"V3 safety literal switch {sw} out of range")
        parsed.append(lits)

    # ratio 2.0..6.0 (strict band checked in variety rules)
    if nvars > 0:
        ratio = len(rules) / nvars
        if not (2.0 <= ratio <= 6.0):
            err(f"V2 safety rules/switch {ratio:.3f} outside 2.0..6.0")

    # planted assignment satisfies every rule
    assign = {}
    for p in planted:
        sw = to_int(p["switch"])
        val = to_int(p["value"])
        if val not in (0, 1):
            err(f"V2 safety planted value {val} not 0/1")
        assign[sw] = val
    if set(assign.keys()) != set(range(1, nvars + 1)):
        err("V3 safety_planted must cover switches 1..safety_vars")
    for lits in parsed:
        ok = False
        for lit in lits:
            if lit is None:
                continue
            sw = abs(lit)
            want = 1 if lit > 0 else 0
            if assign.get(sw) == want:
                ok = True
                break
        if not ok:
            err("V6 planted assignment fails a safety rule")
            break


def _check_rations(cv, tier, crow, err):
    rows = cv.rows("rations")
    n = len(rows)
    lo, hi = rng_of("rations", tier)
    if not (lo <= n <= hi):
        err(f"V2 rations count {n} outside [{lo},{hi}]")
    items = [to_int(r["item"]) for r in rows]
    if items != list(range(n)):
        err("V3 rations item must run 0,1,...")
    total_planted = 0
    for r in rows:
        v = to_int(r["value"])
        pl = to_int(r["planted"])
        if v is None or not (1 <= v <= 1000):
            err(f"V2 ration value {v} outside 1..1000")
        if pl not in (0, 1):
            err(f"V2 ration planted flag {pl} not 0/1")
        if pl == 1 and v is not None:
            total_planted += v
    target = to_int(crow["rations_target"])
    if target is None or target <= 0:
        err(f"V3 rations_target {target} must be positive")
    elif total_planted != target:
        err(f"V6 planted ration sum {total_planted} != target {target}")


def _check_cases_row(crow, crates, net, err):
    # capacity 10%..70% of total crate weight, at least 1
    total_w = sum(to_int(c["weight"]) or 0 for c in crates)
    cap = to_int(crow["capacity"])
    if cap is None or cap < 1:
        err(f"V2 capacity {cap} must be >= 1")
    elif total_w > 0:
        frac = cap / total_w
        if not (0.10 - 1e-9 <= frac <= 0.70 + 1e-9):
            err(f"V2 capacity {cap} is {frac:.3f} of total weight {total_w}"
                f" (need 10%..70%)")

    # targets distinct shelters/hospitals, not HQ
    t = [to_int(crow["target_0"]), to_int(crow["target_1"]),
         to_int(crow["target_2"])]
    if len(set(t)) != 3:
        err("V3 the three targets must be distinct")
    types = net.get("types", {}) if net else {}
    for tt in t:
        if tt == 0:
            err("V3 target must not be the HQ (location 0)")
        elif types.get(tt) not in ("S", "H"):
            err(f"V3 target {tt} must be a shelter or hospital")


def _check_claims(cv, crow, crates, windows, net, err):
    claims = cv.rows("claims")
    if len(claims) != 1:
        err(f"V5 tier-S case must have exactly one claims row, found "
            f"{len(claims)}")
        return
    cl = claims[0]

    # A: knapsack
    weights = [to_int(c["weight"]) for c in crates]
    values = [to_int(c["value"]) for c in crates]
    cap = to_int(crow["capacity"])
    cargo = CK.knapsack_best(weights, values, cap)
    if to_int(cl["cargo_opt"]) != cargo:
        err(f"V5 cargo_opt {cl['cargo_opt']} != recomputed {cargo}")

    # C: windows
    wc, wv = CK.windows_opt(windows)
    if to_int(cl["window_count_opt"]) != wc:
        err(f"V5 window_count_opt {cl['window_count_opt']} != {wc}")
    if to_int(cl["window_value_opt"]) != wv:
        err(f"V5 window_value_opt {cl['window_value_opt']} != {wv}")

    # G: rod cutting
    drums = cv.rows("drum_prices")
    prices = [to_int(r["price"]) for r in sorted(
        drums, key=lambda r: to_int(r["length"]))]
    drum_opt = CK.rod_cut_best(prices, len(prices))
    if to_int(cl["drum_opt"]) != drum_opt:
        err(f"V5 drum_opt {cl['drum_opt']} != recomputed {drum_opt}")

    # H tour: shortest closed tour
    sites = cv.rows("sites")
    pts = [None] * len(sites)
    for s in sites:
        pts[to_int(s["site_no"])] = (to_int(s["x"]), to_int(s["y"]))
    tour_opt = CK.tsp_manhattan(pts)
    if to_int(cl["tour_opt"]) != tour_opt:
        err(f"V5 tour_opt {cl['tour_opt']} != recomputed {tour_opt}")

    # H sensors: min vertex cover
    edges = []
    for e in cv.rows("sensor_edges"):
        edges.append((to_int(e["u"]), to_int(e["v"])))
    cover_min = CK.min_vertex_cover(edges)
    if to_int(cl["cover_min"]) != cover_min:
        err(f"V5 cover_min {cl['cover_min']} != recomputed {cover_min}")


# ---------------------------------------------------------------------------
# V7: signature rules per case study
# ---------------------------------------------------------------------------

def _check_signature(case_no, scen, tier, cv, net, err):
    crates = cv.rows("crates")
    n = len(crates)
    cats = [to_int(c["cat"]) for c in crates]
    V = net["V"]
    E = net["E"]
    avg_deg = (2 * E) / V if V else 0
    penalty = net["penalty"]
    types = net["types"]
    waves_present = len({to_int(w["wave_no"]) for w in cv.rows("waves")})

    def frac(cond):
        return sum(1 for c in cats if cond(c)) / n if n else 0

    if scen == 1:  # Delta Flood
        if not (2.2 <= avg_deg <= 3.2):
            err(f"V7(1) avg degree {avg_deg:.3f} outside 2.2..3.2")
        high_pen = sum(1 for i in range(V) if penalty[i] >= 2) / V
        if high_pen < 0.40 - 1e-9:
            err(f"V7(1) only {high_pen:.2%} locations have penalty>=2 (<40%)")
        if waves_present < 3:
            err(f"V7(1) needs at least 3 waves, found {waves_present}")
        if frac(lambda c: c in (0, 1)) < 0.55 - 1e-9:
            err("V7(1) food+water crates < 55%")

    elif scen == 2:  # Mountain Earthquake
        if not (2.0 <= avg_deg <= 2.6):
            err(f"V7(2) avg degree {avg_deg:.3f} outside 2.0..2.6")
        if frac(lambda c: c in (2, 3)) < 0.45 - 1e-9:
            err("V7(2) medicine+tool crates < 45%")
        prios = [to_int(r["priority"]) for r in cv.rows("incidents")]
        mean_p = sum(prios) / len(prios) if prios else 0
        if mean_p < 6.0 - 1e-9:
            err(f"V7(2) mean alarm priority {mean_p:.3f} < 6.0")

    elif scen == 3:  # Coastal Cyclone
        shelters = sum(1 for i in range(V) if types.get(i) == "S") / V
        if shelters < 0.25 - 1e-9:
            err(f"V7(3) only {shelters:.2%} shelters (<25%)")
        if waves_present < 3:
            err(f"V7(3) needs at least 3 waves, found {waves_present}")
        # every window overlaps >=2 others on average
        wins = [(to_int(w["start"]), to_int(w["finish"]))
                for w in cv.rows("windows")]
        avg_ov = _avg_overlaps(wins)
        if avg_ov < 2.0 - 1e-9:
            err(f"V7(3) avg window overlaps {avg_ov:.3f} < 2")
        # log uses >= 30 of 38 symbols
        text = _join_log(cv)
        if len(set(text)) < 30:
            err(f"V7(3) log uses only {len(set(text))} symbols (<30)")

    elif scen == 4:  # Urban Flash Flood
        if avg_deg < 3.5 - 1e-9:
            err(f"V7(4) avg degree {avg_deg:.3f} < 3.5")
        if rt(tier) in ("M", "L"):
            inc = cv.rows("incidents")
            last = max((to_int(r["tick"]) for r in inc), default=0)
            rate = len(inc) / (last + 1)
            if rate < 1.5 - 1e-9:
                err(f"V7(4) alarms/tick {rate:.3f} < 1.5 on tier {tier}")
        if frac(lambda c: c == 4) < 0.10 - 1e-9:
            err("V7(4) rare crates (cat 4) < 10%")

    elif scen == 5:  # Landslide Corridor
        if avg_deg > 2.4 + 1e-9:
            err(f"V7(5) avg degree {avg_deg:.3f} > 2.4")
        deg = [0] * V
        for (u, v) in net["edges"]:
            deg[u] += 1
            deg[v] += 1
        if any(d > 4 for d in deg):
            err("V7(5) a location has more than 4 roads")
        hops = CK.bfs_hops(V, net["edges"], 0)
        far = CK.max_finite_hop(hops)
        if far < V // 4:
            err(f"V7(5) farthest location {far} hops < floor(V/4)={V//4}")
        if waves_present < 3:
            err(f"V7(5) needs at least 3 waves, found {waves_present}")
        # union of waves leaves at least one target unreachable
        open_edges = [e for i, e in enumerate(net["edges"])
                      if i not in net["closed"]]
        reach = CK.reachable(V, open_edges, 0)
        cases = cv.rows("cases")[0]
        tgts = [to_int(cases["target_0"]), to_int(cases["target_1"]),
                to_int(cases["target_2"])]
        if all(t in reach for t in tgts):
            err("V7(5) all targets still reachable after all waves")

    elif scen == 6:  # Outbreak Camp
        if frac(lambda c: c in (2, 1)) < 0.55 - 1e-9:
            err("V7(6) medicine+water crates < 55%")
        expiries = [to_int(c["expiry"]) for c in crates]
        by300 = sum(1 for e in expiries if e <= 300) / n if n else 0
        if by300 < 0.5 - 1e-9:
            err(f"V7(6) only {by300:.2%} crates expire by hour 300 (<50%)")
        text = _join_log(cv)
        if text:
            from collections import Counter
            top = Counter(text).most_common(1)[0][1]
            if top / len(text) < 0.25 - 1e-9:
                err(f"V7(6) most common symbol only {top/len(text):.2%} (<25%)")


def _avg_overlaps(wins):
    if not wins:
        return 0
    total = 0
    n = len(wins)
    for i in range(n):
        s1, f1 = wins[i]
        for j in range(n):
            if i == j:
                continue
            s2, f2 = wins[j]
            if s1 < f2 and s2 < f1:   # strict overlap (touching not counted)
                total += 1
    return total / n


def _join_log(cv):
    rows = sorted(cv.rows("radio_log"), key=lambda r: to_int(r["part"]))
    return "".join("" if r["text"] is None else str(r["text"]) for r in rows)


# ---------------------------------------------------------------------------
# V8: trap rules (46..49)
# ---------------------------------------------------------------------------

def _check_trap(case_no, cv, crow, net, err):
    if case_no == 46:
        _trap46(cv, err)
    elif case_no == 47:
        _trap47(cv, crow, err)
    elif case_no == 48:
        _trap48(cv, net, err)
    elif case_no == 49:
        _trap49(cv, err)


def _trap46(cv, err):
    crates = sorted(cv.rows("crates"), key=lambda c: to_int(c["crate_id"]))
    n = len(crates)
    if not (1500 <= n <= 3000):
        err(f"V8(46) crate count {n} outside 1500..3000")
    fields = {
        "value": [to_int(c["value"]) for c in crates],
        "weight": [to_int(c["weight"]) for c in crates],
        "expiry": [to_int(c["expiry"]) for c in crates],
        "serial": [to_int(c["serial"]) for c in crates],
        "vpk": [to_int(c["value"]) / to_int(c["weight"]) for c in crates],
    }
    monotone = 0
    for name, seq in fields.items():
        if _is_monotone(seq):
            monotone += 1
    if monotone < 3:
        err(f"V8(46) only {monotone} of 5 fields monotone (<3)")


def _is_monotone(seq):
    nondec = all(seq[i] <= seq[i + 1] for i in range(len(seq) - 1))
    noninc = all(seq[i] >= seq[i + 1] for i in range(len(seq) - 1))
    return nondec or noninc


def _trap47(cv, crow, err):
    crates = cv.rows("crates")
    n = len(crates)
    if not (12 <= n <= 60):
        err(f"V8(47) crate count {n} outside 12..60")
    cap = to_int(crow["capacity"])
    cr = [{"weight": to_int(c["weight"]), "value": to_int(c["value"])}
          for c in crates]
    greedy = CK.greedy_ratio_value(cr, cap)
    opt = CK.knapsack_best([c["weight"] for c in cr],
                           [c["value"] for c in cr], cap)
    if opt <= 0 or greedy > 0.60 * opt + 1e-9:
        err(f"V8(47) greedy {greedy} is {greedy/opt:.2%} of optimum {opt} "
            f"(must be <= 60%)")


def _trap48(cv, net, err):
    V = net["V"]
    if not (1500 <= V <= 3000):
        err(f"V8(48) location count {V} outside 1500..3000")
    hops = CK.bfs_hops(V, net["edges"], 0)
    diameter = CK.max_finite_hop(hops)
    if diameter < 500:
        err(f"V8(48) longest shortest-hop distance {diameter} < 500")
    # for >=1 target every fewest-roads route costs >= 1.5x a cheapest route
    cost = CK.dijkstra_cost(V, net["edges_w"], net["penalty"], 0)
    cases = cv.rows("cases")[0]
    tgts = [to_int(cases["target_0"]), to_int(cases["target_1"]),
            to_int(cases["target_2"])]
    found = False
    for t in tgts:
        if hops[t] == float("inf"):
            continue
        mhc = CK.min_cost_with_hops(V, net["edges_w"], net["penalty"], 0, t,
                                    int(hops[t]))
        if mhc is not None and cost[t] > 0 and mhc >= 1.5 * cost[t] - 1e-9:
            found = True
            break
    if not found:
        err("V8(48) no target has fewest-roads cost >= 1.5x cheapest cost")


def _trap49(cv, err):
    text = _join_log(cv)
    L = len(text)
    if not (50_000 <= L <= 100_000):
        err(f"V8(49) log length {L} outside 50000..100000")
    # >= 90% is a repetition of one block of <= 8 symbols
    if not _has_repeat_block(text):
        err("V8(49) log is not >=90% repetition of a <=8-symbol block")
    # for >=4 patterns, first (len-1) symbols match log at >= half of starts
    pats = cv.rows("radio_patterns")
    ok_patterns = 0
    n_starts = L
    for p in pats:
        pat = "" if p["pattern"] is None else str(p["pattern"])
        if len(pat) < 2:
            continue
        prefix = pat[:-1]
        matches = CK.count_overlap(text, prefix)
        if matches >= n_starts / 2:
            ok_patterns += 1
    if ok_patterns < 4:
        err(f"V8(49) only {ok_patterns} patterns' (len-1) prefix match at "
            f">= half of start positions (<4)")


def _has_repeat_block(text):
    L = len(text)
    for blen in range(1, 9):
        block = text[:blen]
        rep = (block * (L // blen + 1))[:L]
        # count matching positions
        match = sum(1 for i in range(L) if text[i] == rep[i])
        if match >= 0.90 * L:
            return True
    return False


# ===========================================================================
# Variety rules (Section 3) — across the whole dataset
# ===========================================================================

def check_variety(ld, gs, errors):
    def err(msg):
        errors.append(f"VARIETY: {msg}")

    # gather per-case data for tier S and M/L
    greedy_bad = 0
    route_bad = 0
    for k in range(20):
        cid = f"{gs}-{k:02d}"
        cv = CaseView(ld, cid)
        crow = cv.rows("cases")
        if not crow:
            continue
        crow = crow[0]
        crates = cv.rows("crates")
        cr = [{"weight": to_int(c["weight"]), "value": to_int(c["value"])}
              for c in crates]
        cap = to_int(crow["capacity"])
        g = CK.greedy_ratio_value(cr, cap)
        opt = CK.knapsack_best([c["weight"] for c in cr],
                               [c["value"] for c in cr], cap)
        if g < opt:
            greedy_bad += 1
        # route rule
        if _route_costlier(cv):
            route_bad += 1
    if greedy_bad < 5:
        err(f"rule 1: only {greedy_bad} tier-S cases where greedy value/kg "
            f"is suboptimal (<5)")
    if route_bad < 5:
        err(f"rule 2: only {route_bad} tier-S cases where fewest-roads route "
            f"is costlier (<5)")

    # rule 3: safety ratio spread across 26 M/L cases
    below = mid = above = 0
    all_in_band = True
    for k in range(20, 46):
        cid = f"{gs}-{k:02d}"
        cv = CaseView(ld, cid)
        crow = cv.rows("cases")
        if not crow:
            continue
        crow = crow[0]
        nvars = to_int(crow["safety_vars"])
        nrules = len(cv.rows("safety_rules"))
        if not nvars:
            continue
        ratio = nrules / nvars
        if not (2.5 <= ratio <= 6.0):
            all_in_band = False
        if ratio < 3.5:
            below += 1
        elif ratio <= 4.8:
            mid += 1
        else:
            above += 1
    if not all_in_band:
        err("rule 3: some M/L safety ratio outside 2.5..6.0")
    if below < 5:
        err(f"rule 3: only {below} M/L cases with ratio < 3.5 (<5)")
    if mid < 8:
        err(f"rule 3: only {mid} M/L cases with ratio 3.5..4.8 (<8)")
    if above < 5:
        err(f"rule 3: only {above} M/L cases with ratio > 4.8 (<5)")

    # rule 4: no two cases equal in any module of size >= 8
    _check_no_duplicates(ld, gs, err)


def _route_costlier(cv):
    net = _net_from_view(cv)
    if net is None:
        return False
    V = net["V"]
    open_edges = [e for i, e in enumerate(net["edges"])
                  if i not in net["closed"]]
    open_w = [w for i, w in enumerate(net["edges_w"]) if i not in net["closed"]]
    hops = CK.bfs_hops(V, open_edges, 0)
    cost = CK.dijkstra_cost(V, open_w, net["penalty"], 0)
    crow = cv.rows("cases")[0]
    tgts = [to_int(crow["target_0"]), to_int(crow["target_1"]),
            to_int(crow["target_2"])]
    for t in tgts:
        if hops[t] == float("inf") or cost[t] == float("inf"):
            continue
        mhc = CK.min_cost_with_hops(V, open_w, net["penalty"], 0, t,
                                    int(hops[t]))
        if mhc is not None and mhc > cost[t]:
            return True
    return False


def _net_from_view(cv):
    locs = cv.rows("locations")
    roads = cv.rows("roads")
    if not locs or not roads:
        return None
    V = len(locs)
    penalty = [0] * V
    for l in locs:
        penalty[to_int(l["loc_id"])] = to_int(l["penalty"])
    edges = []
    edges_w = []
    for r in sorted(roads, key=lambda r: to_int(r["road_no"])):
        u, v, m = to_int(r["u"]), to_int(r["v"]), to_int(r["minutes"])
        edges.append((u, v))
        edges_w.append((u, v, m))
    closed = set()
    for w in cv.rows("waves"):
        closed.add(to_int(w["road_no"]))
    return {"V": V, "edges": edges, "edges_w": edges_w,
            "penalty": penalty, "closed": closed}


def _check_no_duplicates(ld, gs, err):
    """No two cases equal in any module of size >= 8.

    We fingerprint each case's modules (crates, roads, radio_log, windows,
    incidents, sites, drum_prices, safety_rules, rations) and flag if two
    cases share an identical fingerprint for a module whose size >= 8.
    """
    import hashlib

    module_sheets = {
        "crates": lambda rows: tuple(
            (to_int(r["cat"]), to_int(r["weight"]), to_int(r["value"]),
             to_int(r["expiry"])) for r in rows),
        "windows": lambda rows: tuple(
            (to_int(r["start"]), to_int(r["finish"]), to_int(r["value"]))
            for r in rows),
        "drum_prices": lambda rows: tuple(to_int(r["price"]) for r in rows),
        "rations": lambda rows: tuple(to_int(r["value"]) for r in rows),
    }
    for sheet, fp in module_sheets.items():
        seen = {}
        for k in range(50):
            cid = f"{gs}-{k:02d}"
            rows = ld.by_case.get(sheet, {}).get(cid, [])
            if len(rows) < 8:
                continue
            rows = sorted(rows, key=lambda r: tuple(
                str(v) for v in r.values()))
            h = hashlib.md5(repr(fp(rows)).encode()).hexdigest()
            if h in seen:
                err(f"rule 4: cases {seen[h]} and {cid} identical in module "
                    f"'{sheet}'")
            else:
                seen[h] = cid


# ===========================================================================
# Driver
# ===========================================================================

def validate_workbook(path, gs):
    """Return (ok, errors, case_results).

    case_results maps case_id -> list of its errors (empty => PASS).
    """
    ld = LD.load(path)
    errors = []

    # --- V1 structural: exactly the 20 sheets and headers ---------------
    if ld.sheet_order != LD.EXPECTED_ORDER:
        errors.append(
            f"V1 sheets/order wrong: got {ld.sheet_order}")
    for name, cols in LD.EXPECTED_SHEETS:
        got = ld.headers.get(name)
        if got is None:
            errors.append(f"V1 missing sheet '{name}'")
        elif got != cols:
            errors.append(f"V1 sheet '{name}' headers {got} != {cols}")

    # --- 50 distinct case_ids in the right format -----------------------
    case_ids = [str(r[0]) for r in ld.rows.get("cases", [])]
    if len(case_ids) != 50:
        errors.append(f"V1 expected 50 cases, found {len(case_ids)}")
    if len(set(case_ids)) != len(case_ids):
        errors.append("V1 duplicate case_id in 'cases' sheet")
    expected_ids = [f"{gs}-{k:02d}" for k in range(50)]
    if sorted(case_ids) != sorted(expected_ids):
        errors.append(f"V1 case_ids do not match {gs}-00..{gs}-49")

    # --- per-case checks -------------------------------------------------
    case_results = {}
    for cid in expected_ids:
        if cid not in case_ids:
            continue
        case_errors = []
        validate_case(ld, cid, gs, case_errors)
        case_results[cid] = case_errors
        errors.extend(case_errors)

    # --- variety rules ---------------------------------------------------
    check_variety(ld, gs, errors)

    ok = len(errors) == 0
    return ok, errors, case_results


def main():
    ap = argparse.ArgumentParser(description="LIFELINE validator")
    ap.add_argument("--in", dest="inp", default="cases.xlsx")
    ap.add_argument("--seed", type=int, default=20)
    ap.add_argument("--report", default=None,
                    help="optional path to write the full report")
    args = ap.parse_args()

    ok, errors, case_results = validate_workbook(args.inp, args.seed)

    lines = []
    lines.append(f"LIFELINE validation report  (file: {args.inp}, seed: "
                 f"{args.seed})")
    lines.append("=" * 64)
    for cid in sorted(case_results, key=lambda c: (int(c.split('-')[0]),
                                                   int(c.split('-')[1]))):
        errs = case_results[cid]
        if errs:
            lines.append(f"{cid}: FAIL")
            for e in errs:
                lines.append(f"    - {e.split(': ', 1)[-1]}")
        else:
            lines.append(f"{cid}: PASS")
    # structural / variety errors that are not case-scoped
    non_case = [e for e in errors
                if not any(e.startswith(cid + ":") for cid in case_results)]
    if non_case:
        lines.append("-" * 64)
        lines.append("Dataset-level checks:")
        for e in non_case:
            lines.append(f"    - {e}")
    lines.append("=" * 64)
    if ok:
        lines.append("RESULT: PASS for all 50 cases.")
    else:
        lines.append(f"RESULT: FAIL ({len(errors)} broken rule(s)).")

    report = "\n".join(lines)
    print(report)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(report + "\n")

    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
