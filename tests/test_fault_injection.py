"""
test_fault_injection.py — Fault injection tests for LIFELINE Phase 2.

Deliberately corrupts CaseData objects and verifies that:
  1. The validation layer catches the fault.
  2. The decision modules degrade gracefully (no crashes).

Run with: python -m pytest tests/test_fault_injection.py -v
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import copy
import unittest

from src.data_loader import (
    CaseData, CaseHeader, Crate, Location, Road, Wave, Window,
    Incident, Site, TourStep, RadioPattern, SafetyRule, SafetyAssignment,
    RationItem, Claims,
)
from src.validation_layer import validate_case
from src.decision_modules import (
    module_a_cargo, module_b_routes, module_c_scheduling,
    module_d_dispatch, module_e_radio, module_f_network,
    module_g_pipeline_drum, module_h_safety_sensors,
)


# ---------------------------------------------------------------------------
# Base minimal case builder
# ---------------------------------------------------------------------------

def _base_case() -> CaseData:
    h = CaseHeader(
        case_id="20-00", group_seed=20, case_no=0, tier="S", scenario=1,
        capacity=50, target_0=1, target_1=2, target_2=3,
        edit_bound=1, tour_length=10, sensor_nodes=4, sensor_k=2,
        safety_vars=3, rations_target=100,
    )
    case = CaseData(header=h)

    # 3 crates
    case.crates = [
        Crate(1, 0, 10, 50, 500, 11000001),
        Crate(2, 1, 20, 80, 300, 11000002),
        Crate(3, 2, 5, 30, 999, 11000003),
    ]

    # 4 locations (0=HQ, 1=S, 2=H, 3=J)
    case.locations = [
        Location(0, "D", 0),
        Location(1, "S", 2),
        Location(2, "H", 0),
        Location(3, "J", 1),
    ]

    # 3 roads forming a connected graph
    case.roads = [
        Road(0, 0, 1, 10, 5),
        Road(1, 1, 2, 20, 8),
        Road(2, 2, 3, 15, 3),
    ]

    # 1 wave closing road 2
    case.waves = [Wave(0, 2)]

    # Radio
    case.radio_log = ["ABCDEFGHIJ"]
    case.radio_patterns = [
        RadioPattern(0, "AB", 1),
        RadioPattern(1, "ABCD", 1),
        RadioPattern(2, "ABCDEFGH", 1),
        RadioPattern(3, "ZZZZZZZZZZZZ", 0),
        RadioPattern(4, "ABCDEFGHIJKLMNOPQRST", 0),
        RadioPattern(5, "ABCDEFGHIJKLMNOPQRSTABCDEFGHIJKLMNOPQRST", 0),
    ]
    case.radio_reports = ("ABCD", "AXCD")

    # Windows
    case.windows = [
        Window(1, 0, 60, 30),
        Window(2, 60, 120, 50),
        Window(3, 50, 80, 20),
    ]

    # Incidents
    case.incidents = [
        Incident(1, 0, 7),
        Incident(2, 0, 3),
        Incident(3, 1, 10),
    ]

    # Sites + tour (3 sites)
    case.sites = [Site(0, 100, 200), Site(1, 300, 400), Site(2, 500, 100)]
    case.tour = [TourStep(0, 0), TourStep(1, 1), TourStep(2, 2)]

    # Pipeline dims
    case.pipeline_dims = [10, 30, 5, 60]

    # Drum prices
    case.drum_prices = {1: 1, 2: 5, 3: 8, 4: 9}

    # Sensor
    case.sensor_edges = [(0, 1), (1, 2), (0, 3)]
    case.sensor_cover = [0, 1]

    # Safety
    case.safety_rules = [
        SafetyRule(0, 1, -2, 3),
        SafetyRule(1, -1, 2, 3),
    ]
    case.safety_planted = [
        SafetyAssignment(1, 1),
        SafetyAssignment(2, 0),
        SafetyAssignment(3, 1),
    ]

    # Rations: item 0 is planted, sum = 100
    case.rations = [
        RationItem(0, 100, 1),
        RationItem(1, 50, 0),
    ]

    return case


# ---------------------------------------------------------------------------
# Validation fault-injection tests
# ---------------------------------------------------------------------------

class TestValidationFaultInjection(unittest.TestCase):

    def test_negative_capacity_rejected(self):
        case = _base_case()
        case.header.capacity = -1
        result = validate_case(case)
        self.assertFalse(result.passed)
        self.assertTrue(any("capacity" in e for e in result.errors))

    def test_invalid_tier_rejected(self):
        case = _base_case()
        case.header.tier = "Z"
        result = validate_case(case)
        self.assertFalse(result.passed)

    def test_invalid_scenario_rejected(self):
        case = _base_case()
        case.header.scenario = 9
        result = validate_case(case)
        self.assertFalse(result.passed)

    def test_duplicate_serial_rejected(self):
        case = _base_case()
        case.crates[1] = Crate(2, 1, 5, 20, 300, case.crates[0].serial)  # duplicate serial
        result = validate_case(case)
        self.assertFalse(result.passed)
        self.assertTrue(any("serial" in e.lower() for e in result.errors))

    def test_bad_weight_rejected(self):
        case = _base_case()
        case.crates[0] = Crate(1, 0, 25, 50, 500, 11000001)  # weight > 20
        result = validate_case(case)
        self.assertFalse(result.passed)

    def test_bad_hq_type_rejected(self):
        case = _base_case()
        case.locations[0] = Location(0, "J", 0)  # HQ should be "D"
        result = validate_case(case)
        self.assertFalse(result.passed)

    def test_wave_bad_road_rejected(self):
        case = _base_case()
        case.waves = [Wave(0, 999)]  # road_no 999 does not exist
        result = validate_case(case)
        self.assertFalse(result.passed)

    def test_bad_window_rejected(self):
        case = _base_case()
        case.windows.append(Window(99, 100, 50, 10))  # finish < start
        result = validate_case(case)
        self.assertFalse(result.passed)

    def test_incident_priority_out_of_range(self):
        case = _base_case()
        case.incidents[0] = Incident(1, 0, 11)  # priority > 10
        result = validate_case(case)
        self.assertFalse(result.passed)

    def test_uncovered_sensor_edge_rejected(self):
        case = _base_case()
        case.sensor_edges.append((2, 3))  # edge not covered by cover [0,1]
        result = validate_case(case)
        self.assertFalse(result.passed)
        self.assertTrue(any("covered" in e for e in result.errors))

    def test_unsatisfied_safety_rule_rejected(self):
        case = _base_case()
        # Add a rule that planted assignment can't satisfy
        # Rule: sw1 must be OFF, sw2 must be ON, sw3 must be OFF
        # But assignment: sw1=1, sw2=0, sw3=1 → all three literals false
        case.safety_rules.append(SafetyRule(99, -1, 2, -3))
        result = validate_case(case)
        self.assertFalse(result.passed)

    def test_ration_sum_mismatch_rejected(self):
        case = _base_case()
        case.rations[0] = RationItem(0, 50, 1)  # planted sum = 50, target = 100
        result = validate_case(case)
        self.assertFalse(result.passed)

    def test_valid_base_case_passes(self):
        case = _base_case()
        result = validate_case(case)
        self.assertTrue(result.passed,
                        f"Base case should pass but got: {result.errors}")


# ---------------------------------------------------------------------------
# Decision module fault-injection tests
# ---------------------------------------------------------------------------

class TestModuleFaultInjection(unittest.TestCase):
    """
    Decision modules must NOT crash on malformed or empty data.
    They should return a Measurement with a result dict (possibly empty/default).
    """

    def test_module_a_zero_capacity(self):
        case = _base_case()
        case.header.capacity = 0
        # Should not crash; best value = 0 (nothing fits)
        m = module_a_cargo(case)
        self.assertIsNotNone(m)
        self.assertEqual(m.result["best_value"], 0)

    def test_module_a_no_crates(self):
        case = _base_case()
        case.crates = []
        m = module_a_cargo(case)
        self.assertIsNotNone(m)
        self.assertEqual(m.result["best_value"], 0)

    def test_module_b_all_roads_closed(self):
        case = _base_case()
        # Close all roads
        case.waves = [Wave(w, r.road_no) for w, r in enumerate(case.roads)]
        m = module_b_routes(case)
        self.assertIsNotNone(m)
        # All targets should be UNREACHABLE or no valid routes
        for info in m.result["routes"].values():
            if info["status"] == "UNREACHABLE":
                self.assertIsNone(info["cost"])

    def test_module_b_no_roads(self):
        case = _base_case()
        case.roads = []
        case.waves = []
        m = module_b_routes(case)
        self.assertIsNotNone(m)

    def test_module_c_empty_windows(self):
        case = _base_case()
        case.windows = []
        m = module_c_scheduling(case)
        self.assertEqual(m.result["max_count"], 0)
        self.assertEqual(m.result["max_value"], 0)

    def test_module_c_single_window(self):
        case = _base_case()
        case.windows = [Window(1, 0, 60, 99)]
        m = module_c_scheduling(case)
        self.assertEqual(m.result["max_count"], 1)
        self.assertEqual(m.result["max_value"], 99)

    def test_module_d_empty_incidents(self):
        case = _base_case()
        case.incidents = []
        m = module_d_dispatch(case)
        self.assertEqual(m.result["dispatch_order"], [])
        self.assertEqual(m.result["max_backlog"], 0)

    def test_module_e_empty_radio(self):
        case = _base_case()
        case.radio_log = [""]
        m = module_e_radio(case)
        self.assertIsNotNone(m)

    def test_module_f_no_locations(self):
        case = _base_case()
        case.locations = []
        case.roads = []
        m = module_f_network(case)
        self.assertIsNotNone(m)
        self.assertEqual(m.result["mst_cable_cost"], 0)

    def test_module_g_empty_drums(self):
        case = _base_case()
        case.drum_prices = {}
        m = module_g_pipeline_drum(case)
        self.assertIsNotNone(m)
        self.assertEqual(m.result["rod_best_value"], 0)

    def test_module_h_no_safety_rules(self):
        case = _base_case()
        case.safety_rules = []
        m = module_h_safety_sensors(case)
        # No rules → trivially satisfied
        self.assertTrue(m.result["safety_satisfied"])

    def test_module_h_no_sensor_edges(self):
        case = _base_case()
        case.sensor_edges = []
        m = module_h_safety_sensors(case)
        self.assertEqual(m.result["sensor_vertex_cover_size"], 0)

    def test_module_h_no_rations(self):
        case = _base_case()
        case.rations = []
        case.header.rations_target = 0
        m = module_h_safety_sensors(case)
        # Empty rations, target=0 → feasible
        self.assertIsNotNone(m)

    def test_all_modules_no_crash_on_base(self):
        """All modules must run without exception on the base case."""
        case = _base_case()
        for fn in [module_a_cargo, module_b_routes, module_c_scheduling,
                   module_d_dispatch, module_e_radio, module_f_network,
                   module_g_pipeline_drum, module_h_safety_sensors]:
            try:
                fn(case)
            except Exception as ex:
                self.fail(f"{fn.__name__} raised {type(ex).__name__}: {ex}")


if __name__ == "__main__":
    unittest.main()
