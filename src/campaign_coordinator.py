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
            "H_time_ms": t(self.mod_h),
            "H_memory_kb": mem(self.mod_h),
            "H_cover_match": self.claims_check.get("cover_match"),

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
        return self.validation_results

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
        return self.case_results

    def run(self, verbose_validation: bool = False, skip_invalid: bool = False):
        """Full pipeline: load → validate → run modules."""
        self.load()
        self.validate(verbose=verbose_validation)
        self.run_all(skip_invalid=skip_invalid)
        return self
