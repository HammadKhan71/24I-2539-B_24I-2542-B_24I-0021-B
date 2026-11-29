"""
campaign_coordinator.py — LIFELINE Phase 2

Orchestrates all decision modules for each case and produces structured
output including timing, memory, and correctness against Phase 1 claims.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .data_loader import CaseData, load_cases
from .validation_layer import validate_all, ValidationResult
from .decision_modules import (
    module_a_cargo,
    module_b_routes,
    module_c_scheduling,
    module_d_dispatch,
    module_e_radio,
    module_f_network,
    module_g_pipeline_drum,
    module_h_safety_sensors,
    module_i_sites_checksums,
    Measurement,
)


# ---------------------------------------------------------------------------
# Per-case result container
# ---------------------------------------------------------------------------

@dataclass
class CaseResult:
    case_id: str
    case_no: int
    tier: str
    scenario: int
    validation: Optional[ValidationResult] = None
    # Module results (Measurement objects)
    mod_a: Optional[Measurement] = None
    mod_b: Optional[Measurement] = None
    mod_c: Optional[Measurement] = None
    mod_d: Optional[Measurement] = None
    mod_e: Optional[Measurement] = None
    mod_f: Optional[Measurement] = None
    mod_g: Optional[Measurement] = None
    mod_h: Optional[Measurement] = None
    mod_i: Optional[Measurement] = None
    # Claims comparison (tier S)
    claims_check: Dict = field(default_factory=dict)
    total_time_ms: float = 0.0
    errors: List[str] = field(default_factory=list)

    def flat_row(self) -> Dict:
        """Return a flat dict suitable for CSV/DataFrame export."""
        def t(m): return round(m.time_ms, 3) if m else None
        def mem(m): return round(m.memory_kb, 1) if m else None
        def r(m, key): return m.result.get(key) if m and m.result else None

        return {
            "case_id": self.case_id,
            "case_no": self.case_no,
            "tier": self.tier,
            "scenario": self.scenario,
            "validation_pass": self.validation.passed if self.validation else None,

            # Module A
            "A_best_value": r(self.mod_a, "best_value"),
            "A_time_ms": t(self.mod_a),
            "A_memory_kb": mem(self.mod_a),
            "A_claims_match": self.claims_check.get("cargo_match"),

            # Module B
            "B_target0_cost": _route_cost(self.mod_b, 0),
            "B_target1_cost": _route_cost(self.mod_b, 1),
            "B_target2_cost": _route_cost(self.mod_b, 2),
            "B_time_ms": t(self.mod_b),
            "B_memory_kb": mem(self.mod_b),

            # Module C
            "C_max_count": r(self.mod_c, "max_count"),
            "C_max_value": r(self.mod_c, "max_value"),
            "C_time_ms": t(self.mod_c),
            "C_memory_kb": mem(self.mod_c),
            "C_count_match": self.claims_check.get("window_count_match"),
            "C_value_match": self.claims_check.get("window_value_match"),

            # Module D
            "D_max_backlog": r(self.mod_d, "max_backlog"),
            "D_avg_wait": r(self.mod_d, "avg_wait"),
            "D_time_ms": t(self.mod_d),
            "D_memory_kb": mem(self.mod_d),

            # Module E
            "E_edit_distance": r(self.mod_e, "edit_distance"),
            "E_edit_match": r(self.mod_e, "edit_match"),
            "E_distinct_symbols": r(self.mod_e, "distinct_symbols"),
            "E_entropy": r(self.mod_e, "entropy_bits_per_symbol"),
            "E_time_ms": t(self.mod_e),
            "E_memory_kb": mem(self.mod_e),

            # Module F
            "F_mst_cable": r(self.mod_f, "mst_cable_cost"),
            "F_connected": r(self.mod_f, "is_connected"),
            "F_time_ms": t(self.mod_f),
            "F_memory_kb": mem(self.mod_f),

            # Module G
            "G_mc_cost": r(self.mod_g, "matrix_chain_cost"),
            "G_rod_value": r(self.mod_g, "rod_best_value"),
            "G_time_ms": t(self.mod_g),
            "G_memory_kb": mem(self.mod_g),
            "G_drum_match": self.claims_check.get("drum_match"),

            # Module H
            "H_safety_ok": r(self.mod_h, "safety_satisfied"),
            "H_vc_size": r(self.mod_h, "sensor_vertex_cover_size"),
            "H_subset_feasible": r(self.mod_h, "subset_sum_feasible"),
            "H_tsp_tour_len": r(self.mod_h, "tsp_tour_length"),
            "H_time_ms": t(self.mod_h),
            "H_memory_kb": mem(self.mod_h),
            "H_cover_match": self.claims_check.get("cover_match"),
            "H_tour_match": self.claims_check.get("tour_match"),

            # Module I
            "I_closest_sq_dist": r(self.mod_i, "closest_sq_dist"),
            "I_checksum_digits": r(self.mod_i, "checksum_digits"),
            "I_time_ms": t(self.mod_i),
            "I_memory_kb": mem(self.mod_i),

            "total_time_ms": round(self.total_time_ms, 2),
            "error_count": len(self.errors),
        }


def _route_cost(m: Optional[Measurement], target_idx: int):
    if m is None or not m.result:
        return None
    routes = m.result.get("routes", {})
    # routes is keyed by actual target loc_id; we need to look up by index
    # We store target loc_ids in a list via extra
    if m.extra and "target_list" in m.extra:
        t = m.extra["target_list"]
        if target_idx < len(t):
            info = routes.get(t[target_idx], {})
            return info.get("cost")
    # Fallback: get by position
    vals = list(routes.values())
    if target_idx < len(vals):
        return vals[target_idx].get("cost")
    return None


# ---------------------------------------------------------------------------
# Main coordinator
# ---------------------------------------------------------------------------

class LifelineEngine:
    """
    Runs Phase 1 data loading → validation → all decision modules → results.
    """

    def __init__(self, dataset_path: str):
        self.dataset_path = dataset_path
        self.cases: List[CaseData] = []
        self.validation_results: List[ValidationResult] = []
        self.case_results: List[CaseResult] = []

    def load(self):
        """Load all cases from the dataset."""
        print(f"Loading dataset: {self.dataset_path}")
        self.cases = load_cases(self.dataset_path)
        print(f"  Loaded {len(self.cases)} cases.")

    def validate(self, verbose: bool = False) -> List[ValidationResult]:
        """Run the validation layer over all cases."""
        print("Running validation layer...")
        self.validation_results = validate_all(self.cases, verbose=verbose)
        n_pass = sum(1 for r in self.validation_results if r.passed)
        print(f"  Validation: {n_pass}/{len(self.validation_results)} passed.")
        return self


# ---------------------------------------------------------------------------
# Seven-Day Campaign (Section 7.4)
# ---------------------------------------------------------------------------

CAMPAIGN_CALENDAR = [
    {"day": 1, "event": "Normal",            "wave": None,    "target_idx": 0, "load_truck": True},
    {"day": 2, "event": "Storm",             "wave": 0,       "target_idx": 1, "load_truck": True},
    {"day": 3, "event": "Food shortage",     "wave": 1,       "target_idx": 2, "load_truck": True},
    {"day": 4, "event": "Dangerous area",    "wave": 2,       "target_idx": 0, "load_truck": True},
    {"day": 5, "event": "Medical emergency", "wave": 3,       "target_idx": 1, "load_truck": True},
    {"day": 6, "event": "Flood",             "wave": "union", "target_idx": 2, "load_truck": True},
    {"day": 7, "event": "Evacuation",        "wave": "union", "target_idx": 0, "load_truck": False},
]


def _baseline_cargo_greedy(crates, capacity):
    """Baseline for Module A: greedy by value/weight ratio (exact cross-mult)."""
    from functools import cmp_to_key
    def cmp_ratio(a, b):
        # value/weight descending, tie-break by crate_id ascending
        lhs = a.value * b.weight
        rhs = b.value * a.weight
        if lhs != rhs:
            return -1 if lhs > rhs else 1
        return -1 if a.crate_id < b.crate_id else (1 if a.crate_id > b.crate_id else 0)

    ordered = sorted(crates, key=cmp_to_key(cmp_ratio))
    total_w = 0
    total_v = 0
    chosen = []
    for c in ordered:
        if total_w + c.weight <= capacity:
            chosen.append(c.crate_id)
            total_w += c.weight
            total_v += c.value
    return {"best_value": total_v, "total_weight": total_w, "selected_ids": chosen}


def _baseline_dispatch_fifo(incidents):
    """Baseline for Module D: FIFO order by (tick ascending, alarm_id ascending)."""
    ordered = sorted(incidents, key=lambda x: (x.tick, x.alarm_id))
    return {"released_count": len(ordered), "first_alarm": ordered[0].alarm_id if ordered else None}


def run_campaign(case: CaseData, use_baseline: bool = False) -> Dict[str, Any]:
    """
    Execute the 7-day LIFELINE campaign on a single CaseData instance (Section 7.4).
    """
    import copy
    import math
    from .data_loader import Incident

    waves_by_id: Dict[int, set] = {}
    all_closed = set()
    for w in case.waves:
        waves_by_id.setdefault(w.wave_no, set()).add(w.road_no)
        all_closed.add(w.road_no)
    wave_ids = sorted(waves_by_id.keys())
    n_waves = len(wave_ids)

    days_out: List[Dict[str, Any]] = []
    total_cargo_value = 0
    total_route_cost = 0
    total_windows_staffed = 0
    days_reached = 0

    for spec in CAMPAIGN_CALENDAR:
        day = spec["day"]
        event = spec["event"]
        wave_spec = spec["wave"]
        t_idx = spec["target_idx"]
        target_loc = case.targets[t_idx] if t_idx < len(case.targets) else case.targets[0]

        # 1. Determine blocked roads for today
        if wave_spec is None:
            blocked = set()
        elif wave_spec == "union":
            blocked = set(all_closed)
        else:
            if n_waves > 0:
                wid = wave_ids[wave_spec % n_waves]
                blocked = set(waves_by_id[wid])
            else:
                blocked = set()

        # 2. Apply world changes to a day-copy of the case
        day_case = copy.copy(case)
        minutes_mult = 1.5 if day == 2 else 1.0
        double_pen = (day == 4)

        # Crates multiplier: floor(base * mult)
        day_crates = []
        for c in case.crates:
            nc = copy.copy(c)
            cat = getattr(c, "category", getattr(c, "cat", 0))
            if day == 2 and cat == 3:      # Tool crates x2
                nc.value = math.floor(c.value * 2)
            elif day == 3 and cat == 0:    # Food crates x2
                nc.value = math.floor(c.value * 2)
            elif day == 5 and cat == 2:    # Medicine crates x3
                nc.value = math.floor(c.value * 3)
            day_crates.append(nc)
        day_case.crates = day_crates

        # Windows: (window_id + day) % 5 == 0 are unavailable
        day_case.windows = [w for w in case.windows if (w.window_id + day) % 5 != 0]

        # Incidents: Day 2 adds priority 9 at tick 0; Day 5 adds priority 10 at tick 0
        day_incidents = list(case.incidents)
        max_id = max((inc.alarm_id for inc in day_incidents), default=0)
        if day == 2:
            day_incidents.append(Incident(alarm_id=max_id + 1, tick=0, priority=9))
        elif day == 5:
            day_incidents.append(Incident(alarm_id=max_id + 1, tick=0, priority=10))
        day_case.incidents = day_incidents

        # 3. Module B: Check reachability and choose route
        mod_b = module_b_routes(
            day_case,
            blocked_roads=blocked,
            minutes_mult=minutes_mult,
            double_penalty_ge2=double_pen,
        )
        route_info = mod_b.result["routes"].get(target_loc, {"status": "UNREACHABLE", "cost": None, "hops": None})
        reachable = route_info["status"] == "REACHABLE"

        if reachable:
            days_reached += 1
            if use_baseline and route_info.get("bfs_path"):
                # Baseline: fewest-roads (BFS) path cost
                route_cost = route_info["cost"]
            else:
                route_cost = route_info["cost"] or 0
            total_route_cost += route_cost
        else:
            route_cost = None

        # 4. Module A: Load truck (Days 1-6 only if trip is made)
        cargo_val = 0
        cargo_wt = 0
        if spec["load_truck"] and reachable:
            if use_baseline:
                res_a = _baseline_cargo_greedy(day_case.crates, day_case.header.capacity)
                cargo_val = res_a["best_value"]
                cargo_wt = res_a["total_weight"]
            else:
                mod_a = module_a_cargo(day_case)
                cargo_val = mod_a.result.get("best_value", 0)
                cargo_wt = mod_a.result.get("total_weight", 0)
            total_cargo_value += cargo_val

        # 5. Module C: Rescue windows
        mod_c = module_c_scheduling(day_case)
        win_count = mod_c.result.get("max_count", 0)
        win_val = mod_c.result.get("max_value", 0)
        total_windows_staffed += win_count

        # 6. Module D: Alarm stream
        if use_baseline:
            res_d = _baseline_dispatch_fifo(day_case.incidents)
            alarms_processed = res_d["released_count"]
            avg_wait = None
        else:
            mod_d = module_d_dispatch(day_case)
            alarms_processed = len(day_case.incidents)
            avg_wait = mod_d.result.get("avg_wait")

        days_out.append({
            "day": day,
            "event": event,
            "target": target_loc,
            "blocked_count": len(blocked),
            "reachable": reachable,
            "route_cost": route_cost,
            "cargo_value": cargo_val if (spec["load_truck"] and reachable) else 0,
            "cargo_weight": cargo_wt if (spec["load_truck"] and reachable) else 0,
            "windows_available": len(day_case.windows),
            "windows_staffed": win_count,
            "windows_value": win_val,
            "alarms_count": alarms_processed,
            "avg_alarm_wait": avg_wait,
        })

    return {
        "case_id": case.header.case_id,
        "tier": case.header.tier,
        "scenario": case.header.scenario,
        "mode": "baseline" if use_baseline else "primary",
        "days_reached": days_reached,
        "total_cargo_value": total_cargo_value,
        "total_route_cost": total_route_cost,
        "total_windows_staffed": total_windows_staffed,
        "days": days_out,
    }


def run_campaign_comparison(case: CaseData) -> Dict[str, Any]:
    """Run both primary and baseline 7-day campaigns on the same case."""
    primary = run_campaign(case, use_baseline=False)
    baseline = run_campaign(case, use_baseline=True)
    return {
        "case_id": case.header.case_id,
        "tier": case.header.tier,
        "scenario": case.header.scenario,
        "primary": primary,
        "baseline": baseline,
        "cargo_diff": primary["total_cargo_value"] - baseline["total_cargo_value"],
    }.validation_results

    def run_case(self, case: CaseData, val_result: Optional[ValidationResult]) -> CaseResult:
        """Run all decision modules for a single case."""
        cr = CaseResult(
            case_id=case.header.case_id,
            case_no=case.header.case_no,
            tier=case.header.tier,
            scenario=case.header.scenario,
            validation=val_result,
        )

        t_start = time.perf_counter()

        try:
            cr.mod_a = module_a_cargo(case)
        except Exception as ex:
            cr.errors.append(f"ModA: {ex}")

        try:
            cr.mod_b = module_b_routes(case)
            # attach target list for flat_row lookup
            if cr.mod_b:
                cr.mod_b.extra["target_list"] = case.targets
        except Exception as ex:
            cr.errors.append(f"ModB: {ex}")

        try:
            cr.mod_c = module_c_scheduling(case)
        except Exception as ex:
            cr.errors.append(f"ModC: {ex}")

        try:
            cr.mod_d = module_d_dispatch(case)
        except Exception as ex:
            cr.errors.append(f"ModD: {ex}")

        try:
            cr.mod_e = module_e_radio(case)
        except Exception as ex:
            cr.errors.append(f"ModE: {ex}")

        try:
            cr.mod_f = module_f_network(case)
        except Exception as ex:
            cr.errors.append(f"ModF: {ex}")

        try:
            cr.mod_g = module_g_pipeline_drum(case)
        except Exception as ex:
            cr.errors.append(f"ModG: {ex}")

        try:
            cr.mod_h = module_h_safety_sensors(case)
        except Exception as ex:
            cr.errors.append(f"ModH: {ex}")

        try:
            cr.mod_i = module_i_sites_checksums(case)
        except Exception as ex:
            cr.errors.append(f"ModI: {ex}")

        cr.total_time_ms = (time.perf_counter() - t_start) * 1000

        # Claims comparison (tier S)
        if case.header.tier == "S" and case.claims:
            claims = case.claims
            cr.claims_check = {
                "cargo_match": (
                    cr.mod_a.result.get("best_value") == claims.cargo_opt
                    if cr.mod_a else None
                ),
                "window_count_match": (
                    cr.mod_c.result.get("max_count") == claims.window_count_opt
                    if cr.mod_c else None
                ),
                "window_value_match": (
                    cr.mod_c.result.get("max_value") == claims.window_value_opt
                    if cr.mod_c else None
                ),
                "drum_match": (
                    cr.mod_g.result.get("rod_best_value") == claims.drum_opt
                    if cr.mod_g else None
                ),
                "cover_match": (
                    cr.mod_h.result.get("sensor_vertex_cover_size") == claims.cover_min
                    if cr.mod_h else None
                ),
                "tour_match": (
                    cr.mod_h.result.get("tsp_tour_length") == claims.tour_opt
                    if cr.mod_h else None
                ),
            }

        return cr

    def run_all(self, skip_invalid: bool = False) -> List[CaseResult]:
        """Run all decision modules across all cases."""
        print(f"Running decision modules for {len(self.cases)} cases...")
        val_map = {r.case_id: r for r in self.validation_results}

        self.case_results = []
        for i, case in enumerate(self.cases):
            val_r = val_map.get(case.header.case_id)
            if skip_invalid and val_r and not val_r.passed:
                print(f"  [{i+1:3d}/{len(self.cases)}] {case.header.case_id} SKIPPED (invalid)")
                continue
            cr = self.run_case(case, val_r)
            self.case_results.append(cr)
            status = "OK" if not cr.errors else "ERR"
            print(f"  [{i+1:3d}/{len(self.cases)}] {case.header.case_id} "
                  f"tier={case.header.tier} scenario={case.header.scenario} "
                  f"{status} {cr.total_time_ms:.1f}ms")

        print(f"Done. {len(self.case_results)} cases processed.")
        return self


# ---------------------------------------------------------------------------
# Seven-Day Campaign (Section 7.4)
# ---------------------------------------------------------------------------

CAMPAIGN_CALENDAR = [
    {"day": 1, "event": "Normal",            "wave": None,    "target_idx": 0, "load_truck": True},
    {"day": 2, "event": "Storm",             "wave": 0,       "target_idx": 1, "load_truck": True},
    {"day": 3, "event": "Food shortage",     "wave": 1,       "target_idx": 2, "load_truck": True},
    {"day": 4, "event": "Dangerous area",    "wave": 2,       "target_idx": 0, "load_truck": True},
    {"day": 5, "event": "Medical emergency", "wave": 3,       "target_idx": 1, "load_truck": True},
    {"day": 6, "event": "Flood",             "wave": "union", "target_idx": 2, "load_truck": True},
    {"day": 7, "event": "Evacuation",        "wave": "union", "target_idx": 0, "load_truck": False},
]


def _baseline_cargo_greedy(crates, capacity):
    """Baseline for Module A: greedy by value/weight ratio (exact cross-mult)."""
    from functools import cmp_to_key
    def cmp_ratio(a, b):
        # value/weight descending, tie-break by crate_id ascending
        lhs = a.value * b.weight
        rhs = b.value * a.weight
        if lhs != rhs:
            return -1 if lhs > rhs else 1
        return -1 if a.crate_id < b.crate_id else (1 if a.crate_id > b.crate_id else 0)

    ordered = sorted(crates, key=cmp_to_key(cmp_ratio))
    total_w = 0
    total_v = 0
    chosen = []
    for c in ordered:
        if total_w + c.weight <= capacity:
            chosen.append(c.crate_id)
            total_w += c.weight
            total_v += c.value
    return {"best_value": total_v, "total_weight": total_w, "selected_ids": chosen}


def _baseline_dispatch_fifo(incidents):
    """Baseline for Module D: FIFO order by (tick ascending, alarm_id ascending)."""
    ordered = sorted(incidents, key=lambda x: (x.tick, x.alarm_id))
    return {"released_count": len(ordered), "first_alarm": ordered[0].alarm_id if ordered else None}


def run_campaign(case: CaseData, use_baseline: bool = False) -> Dict[str, Any]:
    """
    Execute the 7-day LIFELINE campaign on a single CaseData instance (Section 7.4).
    """
    import copy
    import math
    from .data_loader import Incident

    waves_by_id: Dict[int, set] = {}
    all_closed = set()
    for w in case.waves:
        waves_by_id.setdefault(w.wave_no, set()).add(w.road_no)
        all_closed.add(w.road_no)
    wave_ids = sorted(waves_by_id.keys())
    n_waves = len(wave_ids)

    days_out: List[Dict[str, Any]] = []
    total_cargo_value = 0
    total_route_cost = 0
    total_windows_staffed = 0
    days_reached = 0

    for spec in CAMPAIGN_CALENDAR:
        day = spec["day"]
        event = spec["event"]
        wave_spec = spec["wave"]
        t_idx = spec["target_idx"]
        target_loc = case.targets[t_idx] if t_idx < len(case.targets) else case.targets[0]

        # 1. Determine blocked roads for today
        if wave_spec is None:
            blocked = set()
        elif wave_spec == "union":
            blocked = set(all_closed)
        else:
            if n_waves > 0:
                wid = wave_ids[wave_spec % n_waves]
                blocked = set(waves_by_id[wid])
            else:
                blocked = set()

        # 2. Apply world changes to a day-copy of the case
        day_case = copy.copy(case)
        minutes_mult = 1.5 if day == 2 else 1.0
        double_pen = (day == 4)

        # Crates multiplier: floor(base * mult)
        day_crates = []
        for c in case.crates:
            nc = copy.copy(c)
            cat = getattr(c, "category", getattr(c, "cat", 0))
            if day == 2 and cat == 3:      # Tool crates x2
                nc.value = math.floor(c.value * 2)
            elif day == 3 and cat == 0:    # Food crates x2
                nc.value = math.floor(c.value * 2)
            elif day == 5 and cat == 2:    # Medicine crates x3
                nc.value = math.floor(c.value * 3)
            day_crates.append(nc)
        day_case.crates = day_crates

        # Windows: (window_id + day) % 5 == 0 are unavailable
        day_case.windows = [w for w in case.windows if (w.window_id + day) % 5 != 0]

        # Incidents: Day 2 adds priority 9 at tick 0; Day 5 adds priority 10 at tick 0
        day_incidents = list(case.incidents)
        max_id = max((inc.alarm_id for inc in day_incidents), default=0)
        if day == 2:
            day_incidents.append(Incident(alarm_id=max_id + 1, tick=0, priority=9))
        elif day == 5:
            day_incidents.append(Incident(alarm_id=max_id + 1, tick=0, priority=10))
        day_case.incidents = day_incidents

        # 3. Module B: Check reachability and choose route
        mod_b = module_b_routes(
            day_case,
            blocked_roads=blocked,
            minutes_mult=minutes_mult,
            double_penalty_ge2=double_pen,
        )
        route_info = mod_b.result["routes"].get(target_loc, {"status": "UNREACHABLE", "cost": None, "hops": None})
        reachable = route_info["status"] == "REACHABLE"

        if reachable:
            days_reached += 1
            if use_baseline and route_info.get("bfs_path"):
                # Baseline: fewest-roads (BFS) path cost
                route_cost = route_info["cost"]
            else:
                route_cost = route_info["cost"] or 0
            total_route_cost += route_cost
        else:
            route_cost = None

        # 4. Module A: Load truck (Days 1-6 only if trip is made)
        cargo_val = 0
        cargo_wt = 0
        if spec["load_truck"] and reachable:
            if use_baseline:
                res_a = _baseline_cargo_greedy(day_case.crates, day_case.header.capacity)
                cargo_val = res_a["best_value"]
                cargo_wt = res_a["total_weight"]
            else:
                mod_a = module_a_cargo(day_case)
                cargo_val = mod_a.result.get("best_value", 0)
                cargo_wt = mod_a.result.get("total_weight", 0)
            total_cargo_value += cargo_val

        # 5. Module C: Rescue windows
        mod_c = module_c_scheduling(day_case)
        win_count = mod_c.result.get("max_count", 0)
        win_val = mod_c.result.get("max_value", 0)
        total_windows_staffed += win_count

        # 6. Module D: Alarm stream
        if use_baseline:
            res_d = _baseline_dispatch_fifo(day_case.incidents)
            alarms_processed = res_d["released_count"]
            avg_wait = None
        else:
            mod_d = module_d_dispatch(day_case)
            alarms_processed = len(day_case.incidents)
            avg_wait = mod_d.result.get("avg_wait")

        days_out.append({
            "day": day,
            "event": event,
            "target": target_loc,
            "blocked_count": len(blocked),
            "reachable": reachable,
            "route_cost": route_cost,
            "cargo_value": cargo_val if (spec["load_truck"] and reachable) else 0,
            "cargo_weight": cargo_wt if (spec["load_truck"] and reachable) else 0,
            "windows_available": len(day_case.windows),
            "windows_staffed": win_count,
            "windows_value": win_val,
            "alarms_count": alarms_processed,
            "avg_alarm_wait": avg_wait,
        })

    return {
        "case_id": case.header.case_id,
        "tier": case.header.tier,
        "scenario": case.header.scenario,
        "mode": "baseline" if use_baseline else "primary",
        "days_reached": days_reached,
        "total_cargo_value": total_cargo_value,
        "total_route_cost": total_route_cost,
        "total_windows_staffed": total_windows_staffed,
        "days": days_out,
    }


def run_campaign_comparison(case: CaseData) -> Dict[str, Any]:
    """Run both primary and baseline 7-day campaigns on the same case."""
    primary = run_campaign(case, use_baseline=False)
    baseline = run_campaign(case, use_baseline=True)
    return {
        "case_id": case.header.case_id,
        "tier": case.header.tier,
        "scenario": case.header.scenario,
        "primary": primary,
        "baseline": baseline,
        "cargo_diff": primary["total_cargo_value"] - baseline["total_cargo_value"],
    }.case_results

    def run(self, verbose_validation: bool = False, skip_invalid: bool = False):
        """Full pipeline: load → validate → run modules."""
        self.load()
        self.validate(verbose=verbose_validation)
        self.run_all(skip_invalid=skip_invalid)
        return self


# ---------------------------------------------------------------------------
# Seven-Day Campaign (Section 7.4)
# ---------------------------------------------------------------------------

CAMPAIGN_CALENDAR = [
    {"day": 1, "event": "Normal",            "wave": None,    "target_idx": 0, "load_truck": True},
    {"day": 2, "event": "Storm",             "wave": 0,       "target_idx": 1, "load_truck": True},
    {"day": 3, "event": "Food shortage",     "wave": 1,       "target_idx": 2, "load_truck": True},
    {"day": 4, "event": "Dangerous area",    "wave": 2,       "target_idx": 0, "load_truck": True},
    {"day": 5, "event": "Medical emergency", "wave": 3,       "target_idx": 1, "load_truck": True},
    {"day": 6, "event": "Flood",             "wave": "union", "target_idx": 2, "load_truck": True},
    {"day": 7, "event": "Evacuation",        "wave": "union", "target_idx": 0, "load_truck": False},
]


def _baseline_cargo_greedy(crates, capacity):
    """Baseline for Module A: greedy by value/weight ratio (exact cross-mult)."""
    from functools import cmp_to_key
    def cmp_ratio(a, b):
        # value/weight descending, tie-break by crate_id ascending
        lhs = a.value * b.weight
        rhs = b.value * a.weight
        if lhs != rhs:
            return -1 if lhs > rhs else 1
        return -1 if a.crate_id < b.crate_id else (1 if a.crate_id > b.crate_id else 0)

    ordered = sorted(crates, key=cmp_to_key(cmp_ratio))
    total_w = 0
    total_v = 0
    chosen = []
    for c in ordered:
        if total_w + c.weight <= capacity:
            chosen.append(c.crate_id)
            total_w += c.weight
            total_v += c.value
    return {"best_value": total_v, "total_weight": total_w, "selected_ids": chosen}


def _baseline_dispatch_fifo(incidents):
    """Baseline for Module D: FIFO order by (tick ascending, alarm_id ascending)."""
    ordered = sorted(incidents, key=lambda x: (x.tick, x.alarm_id))
    return {"released_count": len(ordered), "first_alarm": ordered[0].alarm_id if ordered else None}


def run_campaign(case: CaseData, use_baseline: bool = False) -> Dict[str, Any]:
    """
    Execute the 7-day LIFELINE campaign on a single CaseData instance (Section 7.4).
    """
    import copy
    import math
    from .data_loader import Incident

    waves_by_id: Dict[int, set] = {}
    all_closed = set()
    for w in case.waves:
        waves_by_id.setdefault(w.wave_no, set()).add(w.road_no)
        all_closed.add(w.road_no)
    wave_ids = sorted(waves_by_id.keys())
    n_waves = len(wave_ids)

    days_out: List[Dict[str, Any]] = []
    total_cargo_value = 0
    total_route_cost = 0
    total_windows_staffed = 0
    days_reached = 0

    for spec in CAMPAIGN_CALENDAR:
        day = spec["day"]
        event = spec["event"]
        wave_spec = spec["wave"]
        t_idx = spec["target_idx"]
        target_loc = case.targets[t_idx] if t_idx < len(case.targets) else case.targets[0]

        # 1. Determine blocked roads for today
        if wave_spec is None:
            blocked = set()
        elif wave_spec == "union":
            blocked = set(all_closed)
        else:
            if n_waves > 0:
                wid = wave_ids[wave_spec % n_waves]
                blocked = set(waves_by_id[wid])
            else:
                blocked = set()

        # 2. Apply world changes to a day-copy of the case
        day_case = copy.copy(case)
        minutes_mult = 1.5 if day == 2 else 1.0
        double_pen = (day == 4)

        # Crates multiplier: floor(base * mult)
        day_crates = []
        for c in case.crates:
            nc = copy.copy(c)
            cat = getattr(c, "category", getattr(c, "cat", 0))
            if day == 2 and cat == 3:      # Tool crates x2
                nc.value = math.floor(c.value * 2)
            elif day == 3 and cat == 0:    # Food crates x2
                nc.value = math.floor(c.value * 2)
            elif day == 5 and cat == 2:    # Medicine crates x3
                nc.value = math.floor(c.value * 3)
            day_crates.append(nc)
        day_case.crates = day_crates

        # Windows: (window_id + day) % 5 == 0 are unavailable
        day_case.windows = [w for w in case.windows if (w.window_id + day) % 5 != 0]

        # Incidents: Day 2 adds priority 9 at tick 0; Day 5 adds priority 10 at tick 0
        day_incidents = list(case.incidents)
        max_id = max((inc.alarm_id for inc in day_incidents), default=0)
        if day == 2:
            day_incidents.append(Incident(alarm_id=max_id + 1, tick=0, priority=9))
        elif day == 5:
            day_incidents.append(Incident(alarm_id=max_id + 1, tick=0, priority=10))
        day_case.incidents = day_incidents

        # 3. Module B: Check reachability and choose route
        mod_b = module_b_routes(
            day_case,
            blocked_roads=blocked,
            minutes_mult=minutes_mult,
            double_penalty_ge2=double_pen,
        )
        route_info = mod_b.result["routes"].get(target_loc, {"status": "UNREACHABLE", "cost": None, "hops": None})
        reachable = route_info["status"] == "REACHABLE"

        if reachable:
            days_reached += 1
            if use_baseline and route_info.get("bfs_path"):
                # Baseline: fewest-roads (BFS) path cost
                route_cost = route_info["cost"]
            else:
                route_cost = route_info["cost"] or 0
            total_route_cost += route_cost
        else:
            route_cost = None

        # 4. Module A: Load truck (Days 1-6 only if trip is made)
        cargo_val = 0
        cargo_wt = 0
        if spec["load_truck"] and reachable:
            if use_baseline:
                res_a = _baseline_cargo_greedy(day_case.crates, day_case.header.capacity)
                cargo_val = res_a["best_value"]
                cargo_wt = res_a["total_weight"]
            else:
                mod_a = module_a_cargo(day_case)
                cargo_val = mod_a.result.get("best_value", 0)
                cargo_wt = mod_a.result.get("total_weight", 0)
            total_cargo_value += cargo_val

        # 5. Module C: Rescue windows
        mod_c = module_c_scheduling(day_case)
        win_count = mod_c.result.get("max_count", 0)
        win_val = mod_c.result.get("max_value", 0)
        total_windows_staffed += win_count

        # 6. Module D: Alarm stream
        if use_baseline:
            res_d = _baseline_dispatch_fifo(day_case.incidents)
            alarms_processed = res_d["released_count"]
            avg_wait = None
        else:
            mod_d = module_d_dispatch(day_case)
            alarms_processed = len(day_case.incidents)
            avg_wait = mod_d.result.get("avg_wait")

        days_out.append({
            "day": day,
            "event": event,
            "target": target_loc,
            "blocked_count": len(blocked),
            "reachable": reachable,
            "route_cost": route_cost,
            "cargo_value": cargo_val if (spec["load_truck"] and reachable) else 0,
            "cargo_weight": cargo_wt if (spec["load_truck"] and reachable) else 0,
            "windows_available": len(day_case.windows),
            "windows_staffed": win_count,
            "windows_value": win_val,
            "alarms_count": alarms_processed,
            "avg_alarm_wait": avg_wait,
        })

    return {
        "case_id": case.header.case_id,
        "tier": case.header.tier,
        "scenario": case.header.scenario,
        "mode": "baseline" if use_baseline else "primary",
        "days_reached": days_reached,
        "total_cargo_value": total_cargo_value,
        "total_route_cost": total_route_cost,
        "total_windows_staffed": total_windows_staffed,
        "days": days_out,
    }


def run_campaign_comparison(case: CaseData) -> Dict[str, Any]:
    """Run both primary and baseline 7-day campaigns on the same case."""
    primary = run_campaign(case, use_baseline=False)
    baseline = run_campaign(case, use_baseline=True)
    return {
        "case_id": case.header.case_id,
        "tier": case.header.tier,
        "scenario": case.header.scenario,
        "primary": primary,
        "baseline": baseline,
        "cargo_diff": primary["total_cargo_value"] - baseline["total_cargo_value"],
    }
