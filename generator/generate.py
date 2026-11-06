"""
LIFELINE dataset generator — main entry point.

Reproduce cases.xlsx with:

    python -m generator.generate --seed 20 --out cases.xlsx

All randomness derives from the group seed and the case number (Section 1).
The generator builds 50 cases across the six case studies and four trap cases,
plants every optimum by construction, and enforces the signature and variety
rules of Section 3 before writing the 20-sheet workbook.
"""

from __future__ import annotations

import argparse
import os

from . import config as C
from . import builders as B
from . import claims as CL
from . import traps as T
from .rng import make_rng


# ---------------------------------------------------------------------------
# One ordinary case (studies 1..6, case_no 0..45)
# ---------------------------------------------------------------------------

def build_case(gs, k, salt=0):
    """Build every sheet-fragment for one non-trap case.

    ``salt`` lets the driver re-roll a case deterministically to satisfy a
    cross-case variety quota without disturbing other cases.
    """
    tier = C.tier_of(k)
    scenario = C.scenario_of(k)
    cid = C.case_id(gs, k)

    r_cr = make_rng(gs, k, 100 + salt)
    r_net = make_rng(gs, k, 200 + salt)
    r_radio = make_rng(gs, k, 300 + salt)
    r_win = make_rng(gs, k, 400 + salt)
    r_inc = make_rng(gs, k, 500 + salt)
    r_site = make_rng(gs, k, 600 + salt)
    r_pipe = make_rng(gs, k, 700 + salt)
    r_drum = make_rng(gs, k, 800 + salt)
    r_sens = make_rng(gs, k, 900 + salt)
    r_safe = make_rng(gs, k, 1000 + salt)
    r_rat = make_rng(gs, k, 1100 + salt)
    r_case = make_rng(gs, k, 1200 + salt)

    crate_rows, crates = B.build_crates(gs, k, tier, scenario, r_cr)
    net = B.build_network(gs, k, tier, scenario, r_net)
    radio = B.build_radio(gs, k, tier, scenario, r_radio)
    win = B.build_windows(gs, k, tier, scenario, r_win)
    inc = B.build_incidents(gs, k, tier, scenario, r_inc)
    sites = B.build_sites_tour(gs, k, tier, scenario, r_site)
    pipe = B.build_pipeline(gs, k, tier, r_pipe)
    drum = B.build_drum(gs, k, tier, r_drum)
    sens = B.build_sensors(gs, k, tier, r_sens)
    safe = B.build_safety(gs, k, tier, scenario, k, r_safe)
    rat = B.build_rations(gs, k, tier, r_rat)

    # capacity: 10%..70% of total crate weight, at least 1.
    total_w = sum(c["weight"] for c in crates)
    cap_frac = r_case.uniform(0.10, 0.70)
    capacity = max(1, int(round(cap_frac * total_w)))

    bundle = {
        "case_id": cid, "case_no": k, "tier": tier, "scenario": scenario,
        "capacity": capacity,
        "crate_rows": crate_rows, "crates": crates,
        "net": net, "radio": radio, "win": win, "inc": inc, "sites": sites,
        "pipe": pipe, "drum": drum, "sens": sens, "safe": safe, "rat": rat,
        "edit_bound": radio["edit_bound"],
        "targets": net["targets"],
        "tour_length": sites["tour_length"],
    }
    return bundle


# ---------------------------------------------------------------------------
# One trap case (46..49)
# ---------------------------------------------------------------------------

def build_trap_case(gs, k):
    tier = "X"
    scenario = C.scenario_of(k)       # column value still (k mod 6)+1
    cid = C.case_id(gs, k)

    r = lambda salt: make_rng(gs, k, salt)

    # Start from an ordinary tier-X (==L) skeleton for the non-trap sheets.
    base = build_case(gs, k, salt=0)

    if k == 46:   # dock-order trap (study 5 story), crates overridden
        crate_rows, crates = T.trap46_crates(gs, k, r(2100))
        base["crate_rows"] = crate_rows
        base["crates"] = crates
        total_w = sum(c["weight"] for c in crates)
        base["capacity"] = max(1, int(round(0.4 * total_w)))

    elif k == 47:  # best-looking-crate trap (study 6), crates + capacity
        crate_rows, crates, cap, _opt = T.trap47_crates(gs, k, r(2200))
        base["crate_rows"] = crate_rows
        base["crates"] = crates
        base["capacity"] = cap

    elif k == 48:  # shortest-looks-cheapest (study 1), network overridden
        net = T._trap48_clean(gs, k, r(2300))
        base["net"] = net
        base["targets"] = net["targets"]

    elif k == 49:  # near-miss trap (study 2), radio overridden
        radio = T.trap49_radio(gs, k, r(2400))
        base["radio"] = radio
        base["edit_bound"] = radio["edit_bound"]

    base["tier"] = tier
    return base


# ---------------------------------------------------------------------------
# Claims (tier S only)
# ---------------------------------------------------------------------------

def compute_claims(bundle):
    """Return the claims row values for a tier-S bundle."""
    crates = bundle["crates"]
    cargo_opt = CL.knapsack_best_value(
        [c["weight"] for c in crates],
        [c["value"] for c in crates], bundle["capacity"])

    wcount, wvalue = CL.windows_best_count_and_value(bundle["win"]["windows"])

    drum_opt = CL.rod_cut_best(bundle["drum"]["prices"], bundle["drum"]["L"])

    tour_opt = CL.tsp_shortest_manhattan(bundle["sites"]["points"])

    cover_min = CL.min_vertex_cover(
        bundle["sens"]["n_nodes"], bundle["sens"]["edges"])

    return cargo_opt, wcount, wvalue, drum_opt, tour_opt, cover_min


# ---------------------------------------------------------------------------
# Variety helpers (Section 3)
# ---------------------------------------------------------------------------

def greedy_ratio_value(crates, cap):
    order = sorted(crates, key=lambda c: c["value"] / c["weight"], reverse=True)
    rem, total = cap, 0
    for c in order:
        if c["weight"] <= rem:
            rem -= c["weight"]
            total += c["value"]
    return total


def greedy_suboptimal(bundle):
    """True if greedy value/kg (skip-if-no-fit) is NOT optimal for this case."""
    crates = bundle["crates"]
    cap = bundle["capacity"]
    g = greedy_ratio_value(crates, cap)
    opt = CL.knapsack_best_value([c["weight"] for c in crates],
                                 [c["value"] for c in crates], cap)
    return g < opt


def fewest_roads_costlier(bundle):
    """True if for at least one target, every fewest-roads route costs more
    than a cheapest-cost route (variety rule 2)."""
    from . import graphs as Gr
    net = bundle["net"]
    V = net["V"]
    closed = net["closed_roads"]
    # open edges after closures
    edges_all = net["edges"]
    edges_open = [e for i, e in enumerate(edges_all) if i not in closed]
    edges_w_open = [(u, v, m) for i, (u, v, m) in enumerate(net["edges_w"])
                    if i not in closed]
    hops = Gr.bfs_hops(V, edges_open, 0)
    cost = Gr.dijkstra_cost(V, edges_w_open, net["penalty"], 0)

    # For a target, compare: the cheapest-cost among min-hop routes vs cheapest
    # overall cost.  "every fewest-roads route costs more than a cheapest
    # route" means min-hop-constrained cheapest > unconstrained cheapest.
    for t in net["targets"]:
        if hops[t] == float("inf") or cost[t] == float("inf"):
            continue
        mhc = _min_cost_with_hops(V, edges_w_open, net["penalty"], 0, t,
                                  int(hops[t]))
        if mhc is not None and mhc > cost[t]:
            return True
    return False


def _min_cost_with_hops(V, edges_w, penalty, src, dst, target_hops):
    """Cheapest cost among routes using exactly ``target_hops`` edges.

    DP over (node, hops).  Small enough for our cases on the open graph.
    """
    adj = [[] for _ in range(V)]
    for u, v, m in edges_w:
        adj[u].append((v, m))
        adj[v].append((u, m))
    INF = float("inf")
    # dp[h][node]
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
# Driver
# ---------------------------------------------------------------------------

def generate_all(gs):
    """Build all 50 case bundles, enforcing cross-case variety rules."""
    bundles = [None] * 50

    # --- tier S (0..19): enforce variety rules 1 and 2 -------------------
    # Rule 1: >=5 tier-S cases where greedy value/kg is not optimal.
    # Rule 2: >=5 tier-S cases where fewest-roads route is costlier for a
    #         target.  We re-roll salts until quotas are met.
    greedy_bad = 0
    route_bad = 0
    need_greedy, need_route = 7, 7   # build a margin above the required 5

    for k in range(20):
        chosen = None
        for salt in range(0, 40):
            b = build_case(gs, k, salt)
            g_ok = greedy_suboptimal(b)
            r_ok = fewest_roads_costlier(b)
            if chosen is None:
                chosen = b
            # Prefer a salt that advances whichever quota is still short.
            want_g = greedy_bad < need_greedy
            want_r = route_bad < need_route
            if (want_g and g_ok) or (want_r and r_ok):
                chosen = b
                break
        bundles[k] = chosen
        if greedy_suboptimal(chosen):
            greedy_bad += 1
        if fewest_roads_costlier(chosen):
            route_bad += 1

    # --- tiers M (20..39) and L (40..45): enforce safety-ratio spread ----
    # Variety rule 3: across the 26 M/L cases, safety rules/switch in
    # [2.5, 6.0], with >=5 below 3.5, >=8 in [3.5,4.8], >=5 above 4.8.
    ml_indices = list(range(20, 46))
    # We will assign target bands to specific cases and pick salts that hit
    # them.  Bands: 'low' (2.5..3.4), 'mid' (3.5..4.8), 'high' (4.81..6.0).
    bands = (["low"] * 7) + (["mid"] * 12) + (["high"] * 7)  # 26 total

    for idx, k in enumerate(ml_indices):
        band = bands[idx]
        chosen = None
        for salt in range(0, 60):
            b = build_case(gs, k, salt)
            ratio = b["safe"]["ratio"]
            if chosen is None:
                chosen = b
            if _ratio_in_band(ratio, band):
                chosen = b
                break
        bundles[k] = chosen

    # --- trap cases (46..49) ---------------------------------------------
    for k in range(46, 50):
        bundles[k] = build_trap_case(gs, k)

    return bundles


def _ratio_in_band(ratio, band):
    if band == "low":
        return 2.5 <= ratio < 3.5
    if band == "mid":
        return 3.5 <= ratio <= 4.8
    return 4.8 < ratio <= 6.0


# ---------------------------------------------------------------------------
# Row assembly for all 20 sheets
# ---------------------------------------------------------------------------

def assemble_rows(bundles, gs):
    sheets = {name: [] for name in C.SHEET_NAMES}

    for b in bundles:
        cid = b["case_id"]
        k = b["case_no"]
        tier = b["tier"]

        # cases row
        targets = b["targets"]
        sheets["cases"].append([
            cid, gs, k, tier, b["scenario"], b["capacity"],
            targets[0], targets[1], targets[2], b["edit_bound"],
            b["tour_length"], b["sens"]["n_nodes"], b["sens"]["k"],
            b["safe"]["nvars"], b["rat"]["target"],
        ])

        sheets["crates"].extend(b["crate_rows"])
        sheets["locations"].extend(b["net"]["loc_rows"])
        sheets["roads"].extend(b["net"]["road_rows"])
        sheets["waves"].extend(b["net"]["wave_rows"])
        sheets["radio_log"].extend(b["radio"]["log_rows"])
        sheets["radio_patterns"].extend(b["radio"]["pattern_rows"])
        sheets["radio_reports"].extend(b["radio"]["report_rows"])
        sheets["windows"].extend(b["win"]["window_rows"])
        sheets["incidents"].extend(b["inc"]["incident_rows"])
        sheets["sites"].extend(b["sites"]["site_rows"])
        sheets["tour"].extend(b["sites"]["tour_rows"])
        sheets["pipeline_dims"].extend(b["pipe"]["pipeline_rows"])
        sheets["drum_prices"].extend(b["drum"]["drum_rows"])
        sheets["sensor_edges"].extend(b["sens"]["sensor_edge_rows"])
        sheets["sensor_cover"].extend(b["sens"]["sensor_cover_rows"])
        sheets["safety_rules"].extend(b["safe"]["safety_rule_rows"])
        sheets["safety_planted"].extend(b["safe"]["safety_planted_rows"])
        sheets["rations"].extend(b["rat"]["ration_rows"])

        # claims — tier S only
        if tier == "S":
            cargo, wc, wv, drum_opt, tour_opt, cover = compute_claims(b)
            sheets["claims"].append([cid, cargo, wc, wv, drum_opt,
                                     tour_opt, cover])

    # sort each sheet by case_id then second column (Section 3)
    for name, cols in C.SHEETS:
        rows = sheets[name]
        rows.sort(key=lambda r: (_cid_key(r[0]),
                                 _second_key(r)))
    return sheets


def _cid_key(cid):
    gs, k = cid.split("-")
    return (int(gs), int(k))


def _second_key(row):
    if len(row) < 2:
        return 0
    v = row[1]
    return v if isinstance(v, (int, float)) else str(v)


# ---------------------------------------------------------------------------
# Excel writing
# ---------------------------------------------------------------------------

def write_workbook(sheets, out_path):
    from openpyxl import Workbook
    from openpyxl.cell.cell import WriteOnlyCell

    wb = Workbook(write_only=True)
    text_cols = {
        "cases": {"case_id", "tier"},
        "crates": {"case_id"},
        "locations": {"case_id", "type"},
        "roads": {"case_id"},
        "waves": {"case_id"},
        "radio_log": {"case_id", "text"},
        "radio_patterns": {"case_id", "pattern"},
        "radio_reports": {"case_id", "report_a", "report_b"},
        "windows": {"case_id"},
        "incidents": {"case_id"},
        "sites": {"case_id"},
        "tour": {"case_id"},
        "pipeline_dims": {"case_id"},
        "drum_prices": {"case_id"},
        "sensor_edges": {"case_id"},
        "sensor_cover": {"case_id"},
        "safety_rules": {"case_id"},
        "safety_planted": {"case_id"},
        "rations": {"case_id"},
        "claims": {"case_id"},
    }

    for name, cols in C.SHEETS:
        ws = wb.create_sheet(title=name)
        ws.append(cols)
        force_text = text_cols.get(name, set())
        text_idx = {i for i, c in enumerate(cols) if c in force_text}
        for row in sheets[name]:
            out = []
            for i, val in enumerate(row):
                if i in text_idx:
                    c = WriteOnlyCell(ws, value=str(val))
                    c.data_type = "s"
                    out.append(c)
                else:
                    out.append(val)
            ws.append(out)

    wb.save(out_path)


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description="LIFELINE dataset generator")
    ap.add_argument("--seed", type=int, default=20,
                    help="group seed s (default 20)")
    ap.add_argument("--out", default="cases.xlsx", help="output workbook path")
    args = ap.parse_args()

    gs = args.seed
    print(f"Generating LIFELINE dataset with group seed s={gs} ...")
    bundles = generate_all(gs)
    print("  built 50 cases; assembling 20 sheets ...")
    sheets = assemble_rows(bundles, gs)
    out_path = os.path.abspath(args.out)
    write_workbook(sheets, out_path)
    print(f"  wrote {out_path}")
    # quick totals
    for name, _ in C.SHEETS:
        print(f"    {name:16s} {len(sheets[name]):>8d} rows")
    print("Done.")


if __name__ == "__main__":
    main()
